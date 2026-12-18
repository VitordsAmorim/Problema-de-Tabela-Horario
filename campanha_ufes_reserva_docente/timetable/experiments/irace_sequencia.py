"""Sequência preservada VIX: preparação, ALNS e BRKGA API, cinco dias estimados por método."""

import argparse
import copy
import ctypes
import json
import os
import platform
import shutil
import sys
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from timetable.experiments import irace_brkga_api
from timetable.experiments import irace_sequencia_preparacao as preparacao
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao import analise, campanha, sintonia
from timetable.experiments.comparacao.exposicao import TREINO_UFES, TREINO_UFES_HISTORICO
from timetable.experiments.comparacao.protocolo import ambiente, nome_seguro, validar_racing
from timetable.experiments.execucao_dedicada import impedir_suspensao, proteger_processos
from timetable.experiments.irace_vix import (
    conferir_confirmacao,
    etapa_preservada,
    medir_piloto,
)
from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.experiments.revisoes import raiz_dados
from timetable.solver.brkga.compilar_api import compilar, conferir_binario

CONFIG = "config/ufes/irace_sequencia_5dias.json"
CONFIG_UMA_CHAVE = "config/ufes/irace_brkga_uma_chave_vix.json"
TREINO = set(TREINO_UFES)
THREADS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")


def metodos(config: dict) -> tuple[str, ...]:
    return ("alns", "brkga") if "alns" in config else ("brkga",)


def conferir_config(config: dict, plano: dict) -> None:
    nome_seguro(config["nome"])
    apenas_brkga = metodos(config) == ("brkga",)
    if (config["versao"] != 1 or config["maquina"] != "VIXNBK235659"
            or config["tempo_total_s"] != 180 or config["parallel"] != 1
            or plano["tempo_total_s"] != 180 or plano["parallel"] != 1
            or config["avaliacao_final"] or not plano["iniciais_fixas"]
            or plano["espaco_parametros"] != "alns_ufes_11"
            or set(config["instancias"]) != TREINO
            or set(plano["instancias"]) != TREINO
            or set(plano["particoes"]["treino"]) != TREINO
            or TREINO.intersection(plano["particoes"]["avaliacao_final"])
            or len(config["instancias"]) != len(TREINO)
            or len(config["novas_iniciais"]) != 2
            or set(config["novas_iniciais"]) != TREINO - set(TREINO_UFES_HISTORICO)
            or config["sementes_construcao"] != [1001, 1100]):
        raise ValueError("Perfil diverge da sequência autorizada para seis instâncias de treino")
    if apenas_brkga:
        if ("alns" in config or config["brkga"].get("genes_por_aula") != 1
                or config["brkga"]["nome"] == config["nome"]):
            raise ValueError("O perfil de uma chave exige somente BRKGA e pastas distintas")
    elif (config["brkga"].get("genes_por_aula", 2) != 2
          or len(config["alns"]["sementes_confirmacao"]) != 2
          or config["alns"]["dominio_b"] != [80, 140]):
        raise ValueError("Perfil diverge da sequência de cinco dias por método")
    sementes = []
    for metodo in metodos(config):
        p = config[metodo]
        nome_seguro(p["nome"])
        if (p["max_experiments"] != 900 or len(p["seeds_irace"]) != 2
                or len(p["sementes_piloto"]) != 2 or len(p["sementes_selecao"]) != 5):
            raise ValueError("Exige duas rodadas de 900 e cinco sementes de seleção")
        validar_racing({"racing": p["racing"], "instancias": config["instancias"]})
        for campo in ("sementes_piloto", "sementes_confirmacao", "seeds_irace",
                      "sementes_selecao"):
            sementes.extend(p.get(campo, []))
    if (any(type(s) is not int or not 1100 < s < 2147483647 for s in sementes)
            or len(sementes) != len(set(sementes)) or 1234567 in sementes):
        raise ValueError("Sementes de etapas distintas devem ser inéditas e disjuntas")


def conferir_ambiente(raiz: Path, config: dict, rscript: str) -> dict:
    atual = ambiente()
    if platform.node().casefold() != config["maquina"].casefold():
        raise ValueError("Execute o BAT na VIXNBK235659; esta máquina serve para preparação")
    if (atual["python"] != "3.11.9" or atual["pythonhashseed"] != "0"
            or Path(sys.prefix).resolve() != (raiz / ".venv").resolve()
            or any(os.environ.get(v) != "1" for v in THREADS)):
        raise ValueError("Use a .venv local Python 3.11.9; HASHSEED=0 e threads=1 pelo BAT")
    dependencias = {}
    for linha in (raiz / "requirements-lock.txt").read_text(encoding="utf-8").splitlines():
        if "==" not in linha or linha.lstrip().startswith("#"):
            continue
        nome, esperado = linha.strip().split("==", 1)
        try:
            instalado = version(nome)
        except PackageNotFoundError:
            instalado = "ausente"
        if instalado != esperado:
            raise ValueError(f"Dependência {nome}: {instalado}; lock exige {esperado}")
        dependencias[nome] = instalado
    irace_brkga_api.conferir_r(rscript)
    atual.update(dependencias=dependencias, r="4.6.1", irace="4.4.3",
                 rscript=str(Path(rscript).resolve()),
                 threads={v: os.environ[v] for v in THREADS})
    return atual


def pastas(raiz: Path, config: dict) -> dict[str, Path]:
    ativos = metodos(config)
    return {
        "controle": raiz / f"outputs/ufes/{ativos[0]}/irace" / config["nome"],
        **{m: raiz / f"outputs/ufes/{m}/irace" / config[m]["nome"]
           for m in ativos},
    }


def congelar(arquivo: Path, valor: dict) -> None:
    if arquivo.exists():
        if campanha.ler(arquivo) != valor:
            raise ValueError(f"Retomada exige os mesmos arquivos, código e ambiente: {arquivo}")
    else:
        campanha.gravar(arquivo, valor)


def conferir_carregamento_api(binario: Path) -> None:
    """Confere arquitetura, dependências nativas e símbolo da ponte antes dos dias de ALNS."""
    biblioteca = ctypes.CDLL(str(binario))
    if not callable(biblioteca.executar_brkga):
        raise RuntimeError("Ponte BRKGA sem função executar_brkga")


def auditar_sementes(raiz: Path, config: dict, locais: dict) -> dict:
    """Confere somente identidade/semente dos registros disponíveis, sem escolher por FO."""
    contagens = {}
    for metodo in metodos(config):
        p = config[metodo]
        reservadas = {s for k in ("sementes_piloto", "sementes_confirmacao", "seeds_irace",
                                  "sementes_selecao") for s in p.get(k, [])}
        contagens[metodo] = 0
        for registro in listar_registros(raiz / f"outputs/ufes/{metodo}"):
            if registro.is_relative_to(locais[metodo]):
                continue
            r = ler_registro(registro)
            contagens[metodo] += 1
            if r.get(f"seed_{metodo}") in reservadas:
                raise ValueError(f"Semente reservada já usada: {registro}")
    return {"registros_conferidos": contagens,
            "escopo": "Registros locais disponíveis; não certifica acervos ausentes da máquina."}


def registrar_estado(pasta: Path, etapa: str, status: str, **campos) -> None:
    valor = {"etapa": etapa, "status": status,
             "atualizado_em": datetime.now(timezone.utc).isoformat(),
             "pid": os.getpid(), **campos}
    campanha.gravar(pasta / "estado.json", valor)
    with (pasta / "execucao.log").open("a", encoding="utf-8") as log:
        log.write(json.dumps(valor, ensure_ascii=False) + "\n")
    print(f"[{status}] {etapa}", flush=True)


def concluir_metodo(plano: dict, pasta: Path, perfil: dict, rscript: str) -> dict:
    corrida = pasta / "sintonia"
    manifesto = campanha.preparar(plano, corrida)
    recibo = corrida / "verificacao_irace/r01/verificada.json"
    esperado = {"manifesto_sha256": manifesto["sha256"],
                "seed_irace": perfil["seeds_irace"][0], "seed_target": 1234567}
    if recibo.exists():
        if campanha.ler(recibo) != esperado:
            raise ValueError("Verificação irace pertence a outra campanha")
    else:
        sintonia.rodar_irace(corrida, rscript, check=True)
    sintonia.rodar_irace(corrida, rscript)
    selecao = sintonia.plano_selecao(corrida, nome=perfil["nome"] + "_selecao",
                                    sementes=perfil["sementes_selecao"])
    n = len(selecao["configuracoes"])
    print(f"Seleção: {n} candidatas × 6 instâncias × 5 sementes; {n * 1.5:g} h nominais.",
          flush=True)
    destino = pasta / "selecao"
    campanha.preparar(selecao, destino)
    campanha.executar_plano(destino)
    resumo = analise.resumir(destino)
    vencedor = resumo["vencedor_sem_empate"]
    resultado = {
        "resumo": str(destino / "resumo.json"), "vencedor_sem_empate": vencedor,
        "configuracao": next((c for c in selecao["configuracoes"] if c["id"] == vencedor),
                             None),
        "decisao_pendente": vencedor is None, "avaliacao_final": False,
        "sementes_selecao": perfil["sementes_selecao"],
    }
    congelar(pasta / "concluido.json", resultado)
    return resultado


def conferir_preparacao(config: dict, plano: dict, raiz: Path) -> dict:
    """Valida as quatro referências disponíveis sem construir nem executar buscas."""
    from timetable.experiments.artefatos import carregar_inicial
    from timetable.problems.ufes.contexto import montar_contexto

    existentes = [n for n in config["instancias"] if n not in config["novas_iniciais"]]
    for nome in existentes:
        entrada = plano["entradas"][nome]
        arquivo = raiz / entrada["arquivo"]
        carregar_inicial(
            raiz / entrada["inicial"], arquivo, montar_contexto(arquivo),
            seed_esperada=entrada["seed_construcao"],
            sha256_esperado=entrada["inicial_sha256"], manifesto_obrigatorio=True,
        )
    return {"referencias_conferidas": existentes,
            "preparacao_pendente": config["novas_iniciais"], "buscas_executadas": 0}


def executar(config: dict, plano: dict, rscript: str) -> Path:
    raiz = raiz_dados().resolve()
    conferir_config(config, plano)
    atual = conferir_ambiente(raiz, config, rscript)
    codigo = campanha.codigo_atual()
    locais = pastas(raiz, config)
    pasta = locais["controle"]
    with travar_diretorio(raiz / "outputs/ufes/alns/irace/controle_sequencia"):
        # Compilar só na primeira preparação. Retomadas nunca trocam o binário congelado.
        manifesto = pasta / "fluxo.json"
        if not manifesto.exists():
            auditoria = auditar_sementes(raiz, config, locais)
            try:
                conferir_binario()
            except (OSError, RuntimeError, ValueError):
                compilar()
            campanha.gravar(pasta / "auditoria_sementes.json", auditoria)
        binario, compilacao = conferir_binario()
        conferir_carregamento_api(binario)
        perfil_json = CONFIG_UMA_CHAVE if metodos(config) == ("brkga",) else CONFIG
        fontes = {perfil_json: sha256_arquivo(raiz / perfil_json),
                  config["plano_base"]: sha256_arquivo(raiz / config["plano_base"])}
        congelar(manifesto, {"config": config, "plano_base": plano, "codigo": codigo,
                             "ambiente": atual, "fontes": fontes, "api": compilacao})
        etapa = "preparacao_comum"
        try:
            with impedir_suspensao():
                registrar_estado(pasta, etapa, "executando")
                base = preparacao.preparar_iniciais(
                    config, plano, pasta / "preparacao", raiz, codigo)
                base["fontes_auxiliares_sha256"] = {
                    **base.get("fontes_auxiliares_sha256", {}), **fontes,
                    binario.relative_to(raiz).as_posix(): sha256_arquivo(binario),
                }
                resultados = {}
                for metodo in metodos(config):
                    perfil = config[metodo]
                    etapa = metodo + "_calibracao"
                    registrar_estado(pasta, etapa, "executando")
                    if campanha.codigo_atual() != codigo or conferir_binario()[1] != compilacao:
                        raise ValueError("Revisão ou compilação mudou durante a sequência")
                    if metodo == "alns":
                        area = locais[metodo] / "preparacao"
                        resumo = etapa_preservada(area, "piloto", lambda d, p=perfil: medir_piloto(
                            base, d, p["sementes_piloto"], representativas=True))
                        pronto = preparacao.calibrar_alns(base, resumo, perfil)
                        confirmacao = etapa_preservada(
                            area, "confirmacao", lambda d, p=perfil, b=pronto: medir_piloto(
                                b, d, p["sementes_confirmacao"], representativas=False))
                        conferir_confirmacao(confirmacao, pronto, perfil)
                    else:
                        calibracao = preparacao.plano_brkga(base, perfil, compilacao)
                        area = locais[metodo] / "calibracao"
                        campanha.preparar(calibracao, area)
                        campanha.executar_plano(area)
                        prova = irace_brkga_api.obter_calibracao(area)
                        congelar(area / "calibracao.json", prova)
                        pronto = preparacao.configurar_sintonia(calibracao, perfil)
                        pronto.update(calibracao_temporal=prova, medir_desempenho=False,
                                      configuracoes=[{"id": "referencia", "referencia": True,
                                                      "parametros": copy.deepcopy(
                                                          perfil["referencia"])}])
                        pronto["configuracoes"][0]["parametros"]["populacao"] = min(
                            perfil["referencia"]["populacao"], prova["dominio"][1])
                    etapa = metodo + "_irace_e_selecao"
                    registrar_estado(pasta, etapa, "executando")
                    resultados[metodo] = concluir_metodo(pronto, locais[metodo], perfil, rscript)
                    registrar_estado(pasta, metodo, "concluido", resultado=resultados[metodo])
                congelar(pasta / "concluido.json", resultados)
                registrar_estado(pasta, "sequencia", "concluido", resultados=resultados)
        except BaseException as exc:
            registrar_estado(pasta, etapa, "interrompido", erro=f"{type(exc).__name__}: {exc}")
            raise
    return pasta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=["conferir", "executar", "status"])
    ap.add_argument("--config", choices=[CONFIG, CONFIG_UMA_CHAVE], default=CONFIG)
    ap.add_argument("--rscript", default=shutil.which("Rscript") or
                    "C:/Program Files/R/R-4.6.1/bin/Rscript.exe")
    args = ap.parse_args()
    raiz = raiz_dados().resolve()
    config = campanha.ler(raiz / args.config)
    plano = campanha.ler(raiz / config["plano_base"])
    conferir_config(config, plano)
    locais = pastas(raiz, config)
    if args.etapa == "status":
        estado = locais["controle"] / "estado.json"
        print(json.dumps(campanha.ler(estado) if estado.exists() else {"status": "não iniciada"},
                         ensure_ascii=False, indent=2))
        for metodo in metodos(config):
            corrida = locais[metodo] / "sintonia"
            if (corrida / "manifesto.json").exists():
                print(json.dumps(irace_brkga_api.status(corrida), ensure_ascii=False, indent=2))
        return 0
    duracao = ("BRKGA com uma chave, aproximadamente 5 dias."
               if metodos(config) == ("brkga",) else "Preparação comum + aproximadamente 10 dias.")
    print(f"Destino: VIXNBK235659 dedicada. {duracao}\n"
          "Treino 3x3: preparação explícita das referências ALG_20251 e VIX_20251.\n"
          "Cada método: 2 × 900 avaliações de 180 s, uma execução por vez.\n"
          "Sem corte às 120 h e sem executar a avaliação final de 20/N sementes.", flush=True)
    if args.etapa == "conferir":
        conferir_ambiente(raiz, config, args.rscript)
        campanha.codigo_atual()
        print(json.dumps(conferir_preparacao(config, plano, raiz),
                         ensure_ascii=False, indent=2))
        print("Ambiente e revisão OK; nenhum algoritmo executado. "
              "A API será conferida/compilada na preparação.")
    else:
        proteger_processos()
        print(f"Resultados: {executar(config, plano, args.rscript)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
