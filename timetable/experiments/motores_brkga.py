"""Piloto temporal UFES: Python e API C++ com o mesmo decodificador e duas chaves."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from timetable.experiments import chaves_brkga as comum
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.brkga import executar
from timetable.experiments.catalogo import encerrar_campanha, registrar_campanha, registrar_tarefa
from timetable.experiments.chaves_brkga import (
    ambiente_execucao,
    auditar_sementes,
    conferir_fontes,
    executar_processo,
    pasta_campanha,
    referencias,
)
from timetable.experiments.comparacao.protocolo import caminho, nome_seguro
from timetable.experiments.persistencia import (
    escrever_atomico,
    serializar_json,
    sha256_bytes,
    travar_diretorio,
)
from timetable.experiments.registros import ler_registro, listar_registros, registro_existe
from timetable.experiments.revisoes import identificar
from timetable.solver.brkga.compilar_api import conferir_binario
from timetable.solver.brkga.motor import ParametrosBRKGA

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = "config/ufes/piloto_motores_brkga.json"
TIPO = "piloto_motores_brkga_ufes"
MOTORES = ("python", "api_cpp")


def validar_config(config: dict, raiz: Path) -> None:
    comum.validar_config(config, raiz, tipo=TIPO, n_sementes=10)
    if config.get("motores") != list(MOTORES) or config.get("genes_por_aula") != 2:
        raise ValueError("O piloto exige Python e API C++, ambos com duas chaves")
    if any(s >= 2**32 for s in config["sementes"]):
        raise ValueError("Sementes da API devem caber em uint32")


def tarefas(config: dict) -> list[dict]:
    return comum.tarefas(config, variantes=MOTORES)


def conferir(config: dict, raiz: Path) -> dict:
    """Somente leitura: não compila, constrói referências nem inicia a matriz."""
    validar_config(config, raiz)
    entradas, _, pendencias = referencias(config, raiz)
    auditoria = auditar_sementes(raiz, config["sementes"])
    if auditoria["conflitos"] or auditoria["erros"]:
        pendencias.append("Auditoria local de sementes tem conflitos ou registros ilegíveis")
    for verificar in (lambda: ambiente_execucao(config), lambda: identificar(raiz),
                      conferir_binario):
        try:
            verificar()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            pendencias.append(str(exc))
    return {"tipo": TIPO, "buscas_executadas": 0,
            "pronto_para_preparar_nesta_maquina": not pendencias,
            "execucoes_previstas": len(tarefas(config)),
            "orcamento_nominal_h": len(tarefas(config)) * config["limite_total_s"] / 3600,
            "referencias_compativeis": list(entradas), "auditoria_sementes": auditoria,
            "pendencias": pendencias}

def preparar_campanha(config_path: Path, nome: str, raiz: Path = RAIZ) -> Path:
    config = json.loads(config_path.read_bytes())
    validar_config(config, raiz)
    atual, codigo = ambiente_execucao(config), identificar(raiz)
    entradas, hashes, pendencias = referencias(config, raiz)
    auditoria = auditar_sementes(raiz, config["sementes"])
    if pendencias or auditoria["conflitos"] or auditoria["erros"]:
        raise ValueError(json.dumps({"pendencias": pendencias, "sementes": auditoria},
                                    ensure_ascii=False))
    for path in (config_path, raiz / "config/ufes/protocolo.toml",
                 raiz / "config/ufes/pesos_soft.toml"):
        hashes[path.resolve().relative_to(raiz.resolve()).as_posix()] = sha256_arquivo(path)
    hashes.update({ref["arquivo"]: ref["instancia_sha256"] for ref in entradas.values()})
    plano = {**config, "nome": nome_seguro(nome), "instancias": entradas,
             "codigo": codigo, "ambiente": atual, "entradas_sha256": hashes,
             "tarefas": tarefas(config), "auditoria_sementes": auditoria,
             "compilacao_api": conferir_binario()[1]}
    conferir_fontes(plano, raiz)
    if conferir_binario()[1] != plano["compilacao_api"]:
        raise ValueError("Binário mudou durante a preparação")
    if identificar(raiz) != codigo:
        raise ValueError("Revisão mudou durante a preparação")
    pasta = pasta_campanha(raiz, nome)
    pasta.mkdir(parents=True, exist_ok=False)
    dados = serializar_json(plano)
    escrever_atomico(pasta / "plano.json", dados)
    escrever_atomico(pasta / "plano.sha256", sha256_bytes(dados).encode("ascii"))
    registrar_campanha(
        pasta, problema="ufes", algoritmo="brkga", finalidade="piloto",
        tarefas=plano["tarefas"], metadados={"tipo": config["tipo"],
                                          "plano_sha256": sha256_bytes(dados)},
    )
    return pasta


def ler_plano(pasta: Path) -> dict:
    dados = (pasta / "plano.json").read_bytes()
    if sha256_bytes(dados) != (pasta / "plano.sha256").read_text(encoding="ascii").strip():
        raise ValueError("Plano alterado após congelamento")
    plano = json.loads(dados)
    if plano.get("tipo") != "piloto_motores_brkga_ufes" or plano["tarefas"] != tarefas(plano):
        raise ValueError("Plano ou ordem de execução divergente")
    return plano


def conferir_execucao(plano: dict, raiz: Path) -> None:
    if ambiente_execucao(plano) != plano["ambiente"]:
        raise ValueError("Ambiente diverge do plano congelado")
    if identificar(raiz) != plano["codigo"]:
        raise ValueError("Revisão diverge do plano congelado")
    conferir_fontes(plano, raiz)
    if conferir_binario()[1] != plano["compilacao_api"]:
        raise ValueError("Compilação nativa diverge do plano congelado")


def trabalhador(pasta: Path, tarefa_id: str, tentativa: int) -> None:
    """Um processo novo por braço; chamado apenas pela execução explícita da matriz."""
    plano = ler_plano(pasta)
    conferir_execucao(plano, RAIZ)
    tarefa = next(t for t in plano["tarefas"] if t["id"] == tarefa_id)
    if tentativa < 1:
        raise ValueError("Tentativa inválida")
    nome, variante, seed = tarefa["instancia"], tarefa["grupo"], tarefa["seed"]
    run_id = f"{variante}_s{seed}_p{tentativa}"
    destino = pasta / "resultados"
    if registro_existe(destino / nome / f"{run_id}.json"):
        raise ValueError("Tentativa já registrada; não sobrescrever evidência")
    ref = plano["instancias"][nome]
    r = executar(
        "ufes", RAIZ / ref["arquivo"], seed=seed,
        parametros=ParametrosBRKGA(**plano["parametros"]), codigo=plano["codigo"],
        destino=destino, run_id=run_id, referencia=RAIZ / ref["referencia"],
        seed_referencia=plano["seed_referencia"], rcl_tamanho=plano["rcl"],
        tempo_total_s=plano["limite_total_s"], motor=variante, chave_compartilhada=False,
        protocolo={"tipo": plano["tipo"], "variante": variante, "tarefa_id": tarefa_id,
                   "par_id": tarefa["par_id"], "tentativa_par": tentativa,
                   "inicio_utc": datetime.now(timezone.utc).isoformat(),
                   "maquina": plano["ambiente"]["maquina"]},
    )
    conferir_execucao(plano, RAIZ)
    if not r["orcamento"]["orcamento_completo"]:
        raise InterruptedError("Braço interrompido; repetir o par inteiro na retomada")


def executar_campanha(pasta: Path, raiz: Path = RAIZ) -> None:
    from timetable.experiments.motores_brkga_analise import resumir, selecionar_pares

    plano = ler_plano(pasta)
    conferir_execucao(plano, raiz)
    auditoria = auditar_sementes(raiz, plano["sementes"], excluir=pasta)
    if auditoria["conflitos"] or auditoria["erros"]:
        raise ValueError("Sementes usadas fora desta campanha ou auditoria local incompleta")
    with travar_diretorio(pasta):
        registros = [ler_registro(p) for p in listar_registros(pasta / "resultados")]
        selecionados, _ = selecionar_pares(registros, plano)
        concluidos = {r["protocolo"]["par_id"] for r in selecionados}
        blocos = defaultdict(list)
        for tarefa in plano["tarefas"]:
            blocos[tarefa["par_id"]].append(tarefa)
        em_execucao: list[dict] = []

        def registrar_par(registros_par: list[dict]) -> None:
            for r in registros_par:
                av = r["depois"]["avaliacao"] if r["depois"] else None
                registrar_tarefa(pasta, r["protocolo"]["tarefa_id"], valido=True,
                                 factivel=av is not None, fo=av["objetivo"] if av else None,
                                 tentativa_par=r["protocolo"]["tentativa_par"])

        try:
            registrar_par(selecionados)
            for par_id, bloco in blocos.items():
                if par_id in concluidos:
                    continue
                conferir_execucao(plano, raiz)
                em_execucao = bloco
                tentativa = 1 + max((r["protocolo"]["tentativa_par"] for r in registros
                                     if r["protocolo"]["par_id"] == par_id), default=0)
                for tarefa in bloco:
                    registrar_tarefa(pasta, tarefa["id"], estado="em_execucao", valido=False,
                                     tentativa_par=tentativa)
                    print(f"{tarefa['id']} | tentativa do par {tentativa}", flush=True)
                    executar_processo(
                        [sys.executable, "-B", "-m", "timetable.experiments.motores_brkga",
                         "--trabalhador", pasta.name, "--tarefa", tarefa["id"],
                         "--tentativa", str(tentativa)], raiz,
                    )
                registros = [ler_registro(p) for p in listar_registros(pasta / "resultados")]
                selecionados, _ = selecionar_pares(registros, plano)
                concluidos = {r["protocolo"]["par_id"] for r in selecionados}
                if par_id not in concluidos:
                    raise ValueError("Processos encerraram sem um par completo válido")
                registrar_par([r for r in selecionados if r["protocolo"]["par_id"] == par_id])
                em_execucao = []
            conferir_execucao(plano, raiz)
            resumir(pasta, plano)
        except BaseException as exc:
            for tarefa in em_execucao:
                registrar_tarefa(pasta, tarefa["id"], estado="interrompida", valido=False,
                                 motivo=str(exc))
            encerrar_campanha(raiz, pasta, mover=False, motivo=str(exc))
            raise
        encerrar_campanha(raiz, pasta, mover=False)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    modos = ap.add_mutually_exclusive_group(required=True)
    modos.add_argument("--conferir", action="store_true", help="Somente leitura, sem buscas.")
    modos.add_argument("--preparar", metavar="NOME", help="Congela plano; não executa buscas.")
    modos.add_argument("--executar", metavar="NOME", help="Executa ou retoma pares do plano.")
    modos.add_argument("--analisar", metavar="NOME", help="Analisa somente registros salvos.")
    modos.add_argument("--trabalhador", help=argparse.SUPPRESS)
    ap.add_argument("--config", type=Path, default=Path(CONFIG))
    ap.add_argument("--tarefa", help=argparse.SUPPRESS)
    ap.add_argument("--tentativa", type=int, help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.conferir or args.preparar:
        config_path = caminho(RAIZ, args.config.as_posix())
        if args.conferir:
            print(json.dumps(conferir(json.loads(config_path.read_bytes()), RAIZ),
                             indent=2, ensure_ascii=False))
        else:
            print(f"Plano preparado, sem buscas: {preparar_campanha(config_path, args.preparar)}")
        return
    nome = args.executar or args.analisar or args.trabalhador
    pasta = pasta_campanha(RAIZ, nome)
    if args.executar:
        executar_campanha(pasta)
    elif args.analisar:
        from timetable.experiments.motores_brkga_analise import resumir

        with travar_diretorio(pasta):
            resumo = resumir(pasta, ler_plano(pasta))
        print(json.dumps(resumo, ensure_ascii=False, indent=2))
    else:
        if not args.tarefa or args.tentativa is None:
            ap.error("Trabalhador exige tarefa e tentativa")
        trabalhador(pasta, args.tarefa, args.tentativa)


if __name__ == "__main__":
    main()
