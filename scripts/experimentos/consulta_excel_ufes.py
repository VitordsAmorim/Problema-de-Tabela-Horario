"""Consulta visual: uma execução ALNS por instância UFES, com iniciais novas e Excel."""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import platform
import subprocess
import sys
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.armazenamento import area_teste, caminho_teste  # noqa: E402
from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo  # noqa: E402
from timetable.experiments.brkga import assinatura_execucao  # noqa: E402
from timetable.experiments.construcao import CONSTRUTIVOS  # noqa: E402
from timetable.experiments.iniciais import registrar_manifesto  # noqa: E402
from timetable.experiments.lote_ufes import preparar_parametros  # noqa: E402
from timetable.experiments.persistencia import escrever_atomico, serializar_json  # noqa: E402
from timetable.experiments.registros import consolidar_registros  # noqa: E402
from timetable.experiments.runner import ExperimentConfig, run_instance  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos  # noqa: E402
from timetable.visualization.resultado_excel import exportar_resultado_excel  # noqa: E402

CONFIGURACAO = RAIZ / "config/ufes/alns_selecionado.json"
PROTOCOLO = RAIZ / "config/ufes/protocolo.toml"
PESOS = RAIZ / "config/ufes/pesos_soft.toml"


def entradas(nomes: list[str] | None = None) -> list[tuple[Path, str]]:
    """Resolve instâncias e partições e confere os hashes aprovados das entradas reservadas."""
    protocolo = tomllib.loads(PROTOCOLO.read_text(encoding="utf-8"))
    particoes = {n: p for p in ("treino", "avaliacao_final") for n in protocolo[p]}
    particoes["toy_UFES"] = "controle"
    escolhidas = nomes if nomes is not None else list(particoes)
    if not escolhidas or len(set(escolhidas)) != len(escolhidas):
        raise ValueError("Informe instâncias distintas e não vazias")
    if set(escolhidas) - particoes.keys():
        raise ValueError("Use nomes do protocolo UFES ou toy_UFES")
    saida = []
    for nome in escolhidas:
        extensao = ".ctt" if nome == "toy_UFES" else ".txt"
        arquivo = RAIZ / "data/instances/ufes" / f"{nome}{extensao}"
        if not arquivo.is_file():
            raise FileNotFoundError(arquivo)
        if particoes[nome] == "avaliacao_final":
            if sha256_arquivo(arquivo) != protocolo["instancias"][nome]["sha256"]:
                raise ValueError(f"Instância diferente da aprovação por hash: {nome}")
        saida.append((arquivo, particoes[nome]))
    return saida


def conferir_ambiente() -> None:
    """Exige a .venv local e recusa variáveis herdadas de uma campanha preservada."""
    if (platform.python_version() != "3.11.9"
            or Path(sys.prefix).resolve() != (RAIZ / ".venv").resolve()
            or os.environ.get("PYTHONHASHSEED") != "0"):
        raise ValueError("Use a .venv Python 3.11.9 com PYTHONHASHSEED=0")
    if any(n.startswith("TIMETABLE_") for n in os.environ):
        raise ValueError("Execute no checkout local, sem variáveis TIMETABLE_ de campanha")


def plano_consulta(nomes: list[str] | None, tempo_s: float, seed: int) -> dict:
    """Identifica a consulta exploratória, suas fontes e parâmetros sem tratá-la como avaliação
    final.
    """
    if not math.isfinite(tempo_s) or tempo_s <= 0 or seed < 1:
        raise ValueError("Tempo e semente devem ser positivos e finitos")
    selecionada = json.loads(CONFIGURACAO.read_bytes())
    if (selecionada.get("tipo") != "configuracao_selecionada_ufes"
            or selecionada.get("configuracao") != "r03_c374"):
        raise ValueError("A consulta exige a configuração identificada r03_c374")
    arquivos = entradas(nomes)
    fontes = [CONFIGURACAO, PROTOCOLO, PESOS, *[p for p, _ in arquivos]]
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=RAIZ, check=True, capture_output=True, text=True,
    ).stdout.strip()
    return {
        "tipo": "consulta_visual_alns_ufes", "exploratorio": True,
        "avaliacao_final": False, "usar_para_selecao": False,
        "finalidade": "Inspeção visual; não constitui resultado do artigo/dissertação",
        "configuracao": selecionada, "seed_alns": seed, "seed_construcao": 42,
        "criterio_parada": "tempo", "tempo_busca_s": tempo_s,
        "horizonte_termico": 740, "instancias": [
            {"nome": p.stem, "arquivo": p.relative_to(RAIZ).as_posix(), "particao": particao}
            for p, particao in arquivos
        ],
        "fontes_sha256": {p.relative_to(RAIZ).as_posix(): sha256_arquivo(p) for p in fontes},
        "solver_sha256": assinatura_execucao(), "commit": commit,
        "working_tree": "consulta local; pode conter alterações não commitadas",
        "python": platform.python_version(), "maquina": platform.node(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "iniciais": "Construção explícita nova; não usa nem sobrescreve as de produção",
    }


def conferir_fontes(plano: dict) -> None:
    """Interrompe a consulta se o código ou as entradas mudarem durante o lote."""
    if assinatura_execucao() != plano["solver_sha256"] or any(
        sha256_arquivo(RAIZ / p) != h for p, h in plano["fontes_sha256"].items()
    ):
        raise RuntimeError("Código ou entradas mudaram durante a consulta; não continuar")


def executar(destino: Path, plano: dict) -> None:
    """Cria iniciais próprias da consulta e exporta resultados ALNS para inspeção visual."""
    def gravar(nome: str, dados: object) -> None:
        """Publica metadados da consulta por escrita atômica no destino escolhido."""
        escrever_atomico(destino / nome, serializar_json(dados))

    gravar("consulta.json", plano)
    perfil = carregar_perfil_pesos(PESOS)
    iniciais = destino / "iniciais"
    print("Etapa 1/2: construindo e salvando novas iniciais, semente 42.", flush=True)
    for item in plano["instancias"]:
        conferir_fontes(plano)
        run_instance(
            caminho_instancia=RAIZ / item["arquivo"], run_id="construcao_consulta",
            args=argparse.Namespace(elite=0.5), raiz=RAIZ, seed_utilizada=42,
            construtivos_a_executar=list(CONSTRUTIVOS), config=ExperimentConfig(
                etapa="construir", dir_construtivos=str(iniciais),
                construcao_exclusiva=True, perfil_pesos=perfil,
            ),
        )
    registrar_manifesto(iniciais)
    print("Etapa 2/2: ALNS r03_c374; uma execução por instância.", flush=True)
    linhas = []
    for item in plano["instancias"]:
        conferir_fontes(plano)
        arquivo = RAIZ / item["arquivo"]
        inicial = iniciais / item["nome"] / "melhor.json"
        ctx = montar_contexto(arquivo, perfil_pesos=perfil)
        sol, _ = carregar_inicial(
            inicial, arquivo, ctx, seed_esperada=42, manifesto_obrigatorio=True,
        )
        av = ctx.avaliador.avaliar(sol)
        if not av.hard_ok or sol.total_alocadas() != len(ctx.aulas):
            raise ValueError(f"Inicial incompleta/não factível: {item['nome']}; consulte iniciais/")
        parametros, cronograma = preparar_parametros(plano["configuracao"]["parametros"],
                                                   av.objetivo)
        parametros["tempo_max_s"] = plano["tempo_busca_s"]
        gravar(f"parametros/{item['nome']}.json", {
            "parametros": parametros, "cronograma_original": cronograma,
            "inicial_sha256": sha256_arquivo(inicial),
        })
        r = run_instance(
            caminho_instancia=arquivo, run_id=f"consulta_s{plano['seed_alns']}",
            args=argparse.Namespace(), raiz=RAIZ, seed_utilizada=plano["seed_alns"],
            construtivos_a_executar=[], config=ExperimentConfig(
                criterio_parada="tempo", parametros_alns=parametros,
                solucao_inicial=str(inicial), seed_construcao_esperada=42,
                inicial_sha256_esperado=sha256_arquivo(inicial),
                manifesto_iniciais_obrigatorio=True, perfil_pesos=perfil,
                diretorio_resultados=str(destino / "resultados"),
                protocolo={"finalidade": "consulta_visual", "avaliacao_final": False,
                           "usar_para_selecao": False, "particao": item["particao"]},
            ),
        )
        conferir_fontes(plano)
        if r["execucao_status"] != "concluida":
            raise InterruptedError("Execução interrompida; registro parcial preservado")
        excel = exportar_resultado_excel(r, destino / "excel")
        comparacao = r["comparacao"]
        linhas.append({
            "instancia": item["nome"], "particao": item["particao"],
            "configuracao": "r03_c374", "seed_alns": plano["seed_alns"],
            "seed_construcao": 42, "fo_inicial": comparacao["fo_antes"],
            "fo_final": comparacao["fo_depois"], "factivel": r["depois"]["avaliacao"]["hard_ok"],
            "faltantes": r["depois"]["solucao"]["nao_alocadas"],
            "aulas_alteradas": comparacao["aulas_alteradas"],
            "tempo_alns_s": r["tempos_s"]["alns"],
            "iteracoes": r["orcamento"]["iteracoes_executadas"],
            "tempo_solicitado_s": plano["tempo_busca_s"],
            **{f"fo_{k}": v for k, v in r["depois"]["avaliacao"]["soft_custos"].items()},
            "excel": excel.relative_to(destino).as_posix(),
        })
        with (destino / "resumo.csv").open("w", encoding="utf-8-sig", newline="") as arq:
            escritor = csv.DictWriter(arq, fieldnames=list(linhas[0]))
            escritor.writeheader()
            escritor.writerows(linhas)
    consolidar_registros(destino / "resultados")
    conferir_fontes(plano)


def main(argv: list[str] | None = None) -> None:
    """Confere ou executa a consulta no slot substituível, mantendo sua finalidade exploratória."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--conferir", action="store_true", help="Lista o plano, sem criar ou executar")
    ap.add_argument("--instancias", nargs="+", help="Padrão: dez reais do protocolo e toy_UFES")
    ap.add_argument("--tempo-s", type=float, default=180.0)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)
    conferir_ambiente()
    plano = plano_consulta(args.instancias, args.tempo_s, args.seed)
    print(f"Consulta visual r03_c374: {len(plano['instancias'])} instâncias, "
          f"{args.tempo_s:g} s de ALNS cada, semente {args.seed}.", flush=True)
    print("Não usar para escolher parâmetros nem como avaliação final.", flush=True)
    for item in plano["instancias"]:
        print(f"  {item['nome']} ({item['particao']})", flush=True)
    if args.conferir:
        print("Conferência concluída; nenhuma inicial ou busca executada.")
        return
    with area_teste(RAIZ, "alns") as destino:
        executar(destino, plano)
    final = caminho_teste(RAIZ, "alns") / "atual"
    print(f"Excel por instância: {final / 'excel'}")
    print(f"FO por componente, factibilidade e orçamento: {final / 'resumo.csv'}")
    print("Arquivos locais prontos para envio à pasta 02 do Drive.")


if __name__ == "__main__":
    main()
