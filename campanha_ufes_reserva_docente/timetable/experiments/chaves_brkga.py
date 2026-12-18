"""Comparação de representações UFES: planejamento sem busca e execução explícita."""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.brkga import executar
from timetable.experiments.brkga import preparar as preparar_decodificador
from timetable.experiments.catalogo import encerrar_campanha, registrar_campanha, registrar_tarefa
from timetable.experiments.comparacao.exposicao import TREINO_UFES_HISTORICO, protocolo_ufes
from timetable.experiments.comparacao.protocolo import caminho, nome_seguro
from timetable.experiments.iniciais import resolver_inicial
from timetable.experiments.lote_ufes import conferir_ambiente
from timetable.experiments.persistencia import (
    escrever_atomico,
    serializar_json,
    sha256_bytes,
    travar_diretorio,
)
from timetable.experiments.registros import ler_registro, listar_registros, registro_existe
from timetable.experiments.revisoes import identificar
from timetable.solver.brkga.motor import ParametrosBRKGA

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = "config/ufes/comparacao_chaves.json"
VARIANTES = ("duas_chaves", "compartilhada")
THREADS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")


def validar_config(config: dict, raiz: Path, *, tipo: str = "comparacao_chaves_ufes",
                   n_sementes: int = 30) -> None:
    """Recusa teste reservado, mudanças de entrada e configurações ambíguas."""
    if config.get("versao") != 1 or config.get("tipo") != tipo:
        raise ValueError("Protocolo de comparação de chaves desconhecido")
    motor = config.get("motor_brkga", "python")
    if motor not in {"python", "api_cpp"}:
        raise ValueError("Motor BRKGA desconhecido")
    if motor == "api_cpp":
        n_sementes = 20
        if config.get("genes_por_variante") != {"duas_chaves": 2, "compartilhada": 1}:
            raise ValueError("A API exige identidade explícita de uma e duas chaves")
        if config["limite_total_s"] != 180:
            raise ValueError("O estudo API exige 180 segundos totais")
        fonte = caminho(raiz, config["configuracao_base"])
        base = json.loads(fonte.read_bytes())["configuracao"]
        if sha256_bytes(serializar_json(base)) != config["configuracao_base_sha256"]:
            raise ValueError("Configuração base mudou; revisar o estudo antes de executar")
        selecionada = base["parametros"]
        if (config["rcl"] != selecionada["rcl_tamanho"]
                or any(config["parametros"].get(k) != v for k, v in selecionada.items()
                       if k != "rcl_tamanho")):
            raise ValueError("Os dois braços devem conservar os parâmetros da configuração base")
        if any(type(s) is not int or not 0 < s < 2**32 for s in config["sementes"]):
            raise ValueError("Sementes da API devem caber em uint32")
    vigente = protocolo_ufes(raiz)
    nomes = set(config["instancias"])
    if (nomes != set(TREINO_UFES_HISTORICO) or not nomes <= set(vigente["treino"])
            or nomes & set(vigente["avaliacao_final"])):
        raise ValueError("Comparação exige exclusivamente as quatro instâncias de treino históricas")
    seeds = config["sementes"]
    if (len(seeds) != n_sementes or len(set(seeds)) != n_sementes
            or any(type(s) is not int or s <= 0 for s in seeds)
            or set(seeds) & set(range(1, 31))):
        raise ValueError(f"Declare {n_sementes} sementes positivas distintas das 1 a 30 históricas")
    for campo in ("seed_ordem", "seed_referencia"):
        if type(config[campo]) is not int or config[campo] < 0:
            raise ValueError(f"Semente inválida: {campo}")
    if config["seed_referencia"] != 42:
        raise ValueError("Este protocolo exige referência de fixações com semente 42")
    estatistica = config["estatistica"]
    if (estatistica["alpha"] != 0.05
            or type(estatistica["bootstrap_replicas"]) is not int
            or estatistica["bootstrap_replicas"] < 2
            or type(estatistica["seed_bootstrap"]) is not int
            or estatistica["seed_bootstrap"] < 0):
        raise ValueError("Estatística exige alpha=0.05, réplicas >=2 e semente inteira não negativa")
    limite = config["limite_total_s"]
    if not isinstance(limite, (int, float)) or not math.isfinite(limite) or limite <= 0:
        raise ValueError("Orçamento deve ser positivo e finito")
    params = ParametrosBRKGA(**config["parametros"])
    params.validar()
    if params.criterio_parada != "tempo" or params.tempo_max_s != limite:
        raise ValueError("Os dois braços exigem o mesmo orçamento temporal")
    if type(config["rcl"]) is not int or config["rcl"] < 1:
        raise ValueError("RCL inválida")
    marcos = config["marcos_s"]
    if (not marcos or any(not math.isfinite(t) or not 0 < t <= limite for t in marcos)
            or sorted(set(marcos)) != marcos or marcos[-1] != limite):
        raise ValueError("Marcos devem ser únicos, crescentes e terminar no orçamento")
    alvos = config["alvos_relativos"]
    if not alvos or len(set(alvos)) != len(alvos) or any(
            not math.isfinite(a) or not 0 < a <= 1 for a in alvos):
        raise ValueError("Alvos relativos inválidos")
    if config["maquina"].casefold() not in {"vixnbk235659", "brisingr"}:
        raise ValueError("Use o perfil de Brisingr ou VIXNBK235659")
    caminho(raiz, config["dir_referencias"])
    for nome, ref in config["instancias"].items():
        if motor == "api_cpp" and (
                type(ref.get("seed_referencia")) is not int or ref["seed_referencia"] <= 0
                or not isinstance(ref.get("referencia_sha256"), str)
                or len(ref["referencia_sha256"]) != 64):
            raise ValueError(f"Referência API exige semente e hash explícitos: {nome}")
        if ref["arquivo"] != f"data/instances/ufes/{nome}.txt":
            raise ValueError(f"Caminho de treino divergente: {nome}")
        if sha256_arquivo(caminho(raiz, ref["arquivo"])) != ref["instancia_sha256"]:
            raise ValueError(f"Entrada diverge do protocolo: {nome}")
    if sha256_arquivo(raiz / "config/ufes/pesos_soft.toml") != config["pesos_sha256"]:
        raise ValueError("Pesos divergem do protocolo")


def tarefas(config: dict, *, variantes: tuple[str, str] = VARIANTES) -> list[dict]:
    """RNG de desenho separado da busca; metade dos pares em cada ordem."""
    rng = random.Random(config["seed_ordem"])
    blocos = []
    for nome in sorted(config["instancias"]):
        ordens = [False, True] * (len(config["sementes"]) // 2)
        rng.shuffle(ordens)
        for seed, inversa in zip(config["sementes"], ordens, strict=True):
            ordem = variantes[::-1] if inversa else variantes
            par_id = f"{nome}_s{seed}"
            blocos.append([
                {"id": f"{par_id}_{v}", "instancia": nome, "seed": seed,
                 "grupo": v, "par_id": par_id} for v in ordem
            ])
    rng.shuffle(blocos)
    return [t for bloco in blocos for t in bloco]


def auditar_sementes(raiz: Path, sementes: list[int], excluir: Path | None = None) -> dict:
    """Consulta apenas a identidade das buscas BRKGA disponíveis nesta máquina."""
    conflitos, erros = [], []
    base = raiz / "outputs/ufes/brkga"
    for path in listar_registros(base):
        if excluir is not None and path.is_relative_to(excluir):
            continue
        try:
            r = ler_registro(path)
            if r.get("seed_brkga") in sementes:
                conflitos.append({"registro": str(path.relative_to(raiz)),
                                  "seed": r["seed_brkga"]})
        except (OSError, ValueError, KeyError) as exc:
            erros.append({"registro": str(path.relative_to(raiz)), "erro": str(exc)})
    return {"conflitos": conflitos, "erros": erros,
            "escopo": "Registros locais UFES/BRKGA; conferir também a outra máquina e acervos."}


def ambiente_execucao(config: dict) -> dict:
    atual = conferir_ambiente()
    if atual["maquina"].casefold() != config["maquina"].casefold():
        raise ValueError(f"Perfil exige {config['maquina']}; máquina atual: {atual['maquina']}")
    if any(os.environ.get(v) != "1" for v in THREADS):
        raise ValueError("Defina OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=1")
    atual["threads_ambiente"] = {v: os.environ[v] for v in THREADS}
    return atual


def referencias(config: dict, raiz: Path) -> tuple[dict, dict, list[str]]:
    """Valida o conjunto salvo; nunca constrói nem decodifica cromossomos."""
    entradas, hashes, pendencias = {}, {}, []
    for nome, ref in config["instancias"].items():
        logico = caminho(raiz, f"{config['dir_referencias']}/{nome}/melhor.json")
        if not (logico.parent.parent / "manifesto.json").is_file():
            pendencias.append(
                f"Referência {nome}: conjunto citável ausente; usar a construção preservada "
                "descrita em docs/BRKGA_E_CPLEX.md antes de preparar a campanha."
            )
            continue
        try:
            seed = ref.get("seed_referencia", config["seed_referencia"])
            dec, entrada = preparar_decodificador(
                "ufes", caminho(raiz, ref["arquivo"]), referencia=logico,
                seed_referencia=seed, rcl_tamanho=config["rcl"],
            )
            if (ref.get("referencia_sha256") is not None
                    and entrada["referencia_fixas"]["sha256"] != ref["referencia_sha256"]):
                raise ValueError("Referência de fixações diverge do hash aprovado")
            # A referência já passou pela validação canônica ao preparar o decodificador.
            from timetable.experiments.artefatos import carregar_inicial

            sol, _ = carregar_inicial(
                logico, caminho(raiz, ref["arquivo"]), dec.ctx,
                seed_esperada=seed, manifesto_obrigatorio=True,
            )
            fo = dec.ctx.avaliador.avaliar(sol).objetivo
            fisico = resolver_inicial(logico).resolve()
            manifesto = logico.parent.parent / "manifesto.json"
            for path in (fisico, manifesto):
                hashes[path.relative_to(raiz).as_posix()] = sha256_arquivo(path)
            entradas[nome] = {
                **ref, "referencia": logico.relative_to(raiz).as_posix(),
                "referencia_sha256": entrada["referencia_fixas"]["sha256"],
                "fo_referencia": fo,
            }
        except (OSError, ValueError, KeyError) as exc:
            pendencias.append(f"Referência {nome}: {exc}")
    return entradas, hashes, pendencias


def conferir(config: dict, raiz: Path) -> dict:
    """Prévia somente leitura, inclusive quando ainda faltam referências ou revisão limpa."""
    validar_config(config, raiz)
    entradas, _, pendencias = referencias(config, raiz)
    auditoria = auditar_sementes(raiz, config["sementes"])
    if auditoria["conflitos"] or auditoria["erros"]:
        pendencias.append("Auditoria local de sementes tem conflitos ou registros ilegíveis")
    for verificar in (lambda: ambiente_execucao(config), lambda: identificar(raiz),
                      lambda: compilacao(config)):
        try:
            verificar()
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            pendencias.append(str(exc))
    return {"tipo": config["tipo"], "buscas_executadas": 0,
            "motor_brkga": config.get("motor_brkga", "python"),
            "genes_por_variante": {"duas_chaves": 2, "compartilhada": 1},
            "pronto_para_preparar_nesta_maquina": not pendencias,
            "execucoes_previstas": len(tarefas(config)),
            "orcamento_nominal_h": len(tarefas(config)) * config["limite_total_s"] / 3600,
            "referencias_compativeis": list(entradas), "auditoria_sementes": auditoria,
            "pendencias": pendencias}


def compilacao(config: dict) -> dict | None:
    """A compilação é explícita; a conferência nunca inicia g++ ou uma busca."""
    if config.get("motor_brkga", "python") == "api_cpp":
        from timetable.solver.brkga.compilar_api import conferir_binario

        return conferir_binario()[1]
    return None


def pasta_campanha(raiz: Path, nome: str) -> Path:
    return raiz / "outputs/ufes/brkga/campanhas" / nome_seguro(nome)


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
             "tarefas": tarefas(config), "auditoria_sementes": auditoria}
    if config.get("motor_brkga") == "api_cpp":
        plano["compilacao_api"] = compilacao(config)
        hashes[config["configuracao_base"]] = sha256_arquivo(
            caminho(raiz, config["configuracao_base"]))
    conferir_fontes(plano, raiz)
    if identificar(raiz) != codigo:
        raise ValueError("Revisão mudou durante a preparação")
    pasta = pasta_campanha(raiz, nome)
    pasta.mkdir(parents=True, exist_ok=False)
    dados = serializar_json(plano)
    escrever_atomico(pasta / "plano.json", dados)
    escrever_atomico(pasta / "plano.sha256", sha256_bytes(dados).encode("ascii"))
    registrar_campanha(
        pasta, problema="ufes", algoritmo="brkga", finalidade="sensibilidade",
        tarefas=plano["tarefas"], metadados={"tipo": config["tipo"],
                                          "plano_sha256": sha256_bytes(dados)},
    )
    return pasta


def ler_plano(pasta: Path) -> dict:
    dados = (pasta / "plano.json").read_bytes()
    if sha256_bytes(dados) != (pasta / "plano.sha256").read_text(encoding="ascii").strip():
        raise ValueError("Plano alterado após congelamento")
    plano = json.loads(dados)
    if plano.get("tipo") != "comparacao_chaves_ufes" or plano["tarefas"] != tarefas(plano):
        raise ValueError("Plano ou ordem de execução divergente")
    return plano


def conferir_fontes(plano: dict, raiz: Path) -> None:
    for relativo, sha in plano["entradas_sha256"].items():
        if sha256_arquivo(caminho(raiz, relativo)) != sha:
            raise ValueError(f"Entrada ou referência mudou: {relativo}")


def conferir_execucao(plano: dict, raiz: Path) -> None:
    if ambiente_execucao(plano) != plano["ambiente"]:
        raise ValueError("Ambiente diverge do plano congelado")
    if identificar(raiz) != plano["codigo"]:
        raise ValueError("Revisão diverge do plano congelado")
    conferir_fontes(plano, raiz)
    if plano.get("motor_brkga") == "api_cpp" and compilacao(plano) != plano["compilacao_api"]:
        raise ValueError("Compilação da API diverge do plano congelado")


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
        seed_referencia=ref.get("seed_referencia", plano["seed_referencia"]),
        rcl_tamanho=plano["rcl"], motor=plano.get("motor_brkga", "python"),
        tempo_total_s=plano["limite_total_s"], chave_compartilhada=variante == "compartilhada",
        protocolo={"tipo": plano["tipo"], "variante": variante, "tarefa_id": tarefa_id,
                   "par_id": tarefa["par_id"], "tentativa_par": tentativa,
                   "inicio_utc": datetime.now(timezone.utc).isoformat(),
                   "maquina": plano["ambiente"]["maquina"]},
    )
    conferir_execucao(plano, RAIZ)
    if not r["orcamento"]["orcamento_completo"]:
        raise InterruptedError("Braço interrompido; repetir o par inteiro na retomada")


def executar_processo(comando: list[str], raiz: Path) -> None:
    """Não libera a campanha enquanto um trabalhador interrompido ainda estiver vivo."""
    processo = subprocess.Popen(comando, cwd=raiz)
    try:
        retorno = processo.wait()
    except BaseException:
        if processo.poll() is None:
            processo.terminate()
        try:
            processo.wait(timeout=10)
        except subprocess.TimeoutExpired:
            processo.kill()
            processo.wait()
        raise
    if retorno:
        raise subprocess.CalledProcessError(retorno, comando)


def executar_campanha(pasta: Path, raiz: Path = RAIZ) -> None:
    from timetable.experiments.chaves_brkga_analise import resumir, selecionar_pares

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
                        [sys.executable, "-B", "-m", "timetable.experiments.chaves_brkga",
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
        from timetable.experiments.chaves_brkga_analise import resumir

        with travar_diretorio(pasta):
            resumo = resumir(pasta, ler_plano(pasta))
        print(json.dumps(resumo, ensure_ascii=False, indent=2))
    else:
        if not args.tarefa or args.tentativa is None:
            ap.error("Trabalhador exige tarefa e tentativa")
        trabalhador(pasta, args.tarefa, args.tentativa)


if __name__ == "__main__":
    main()
