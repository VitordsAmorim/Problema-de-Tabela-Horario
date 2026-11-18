"""Adaptador de seleção: importa o solver somente da revisão histórica indicada."""

from __future__ import annotations

import argparse
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path


def main() -> int:
    """Executa uma tarefa de seleção importando o solver da revisão histórica indicada."""
    tarefa = json.load(sys.stdin)
    fontes = Path(tarefa["fontes"]).resolve()
    sys.path.insert(0, str(fontes))
    import timetable

    if not Path(timetable.__file__).resolve().is_relative_to(fontes):
        raise ValueError("Solver importado fora da revisão histórica.")
    from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo
    from timetable.experiments.protocolo_irace import (
        carregar_protocolo,
        conferir_ambiente,
        parametros_protocolo,
    )
    from timetable.problems.ufes.contexto import montar_contexto
    from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos

    plano = tarefa["plano"]
    conferir_ambiente(plano["ambiente"])
    perfil = carregar_perfil_pesos(fontes / "config/ufes/pesos_soft.toml")
    protocolo = carregar_protocolo(
        fontes / "tuning/irace/scenarios" / plano["cenario"] / "protocolo.toml")
    efetivos = {nome: parametros_protocolo(protocolo, valores)
                for nome, valores in plano["configuracoes"].items()}
    if (protocolo["iters"] != plano["protocolo"]["iters"]
            or protocolo["tempo_max_s"] != plano["protocolo"]["tempo"]):
        raise ValueError("Horizonte do racing difere do protocolo histórico.")
    if tarefa["modo"] == "conferir":
        for nome, ref in plano["iniciais"].items():
            entrada = fontes / ref["instancia"]
            inicial = Path(tarefa["iniciais_fisicas"][nome])
            ctx = montar_contexto(entrada, perfil_pesos=perfil)
            sol, _ = carregar_inicial(
                inicial, entrada, ctx, seed_esperada=42, sha256_esperado=ref["sha256"],
                manifesto_obrigatorio=True)
            if not ctx.avaliador.avaliar(sol).hard_ok or sol.total_alocadas() != len(ctx.aulas):
                raise ValueError("Inicial incompleta ou infactível.")
        print(json.dumps(efetivos, ensure_ascii=False, allow_nan=False))
        return 0
    from timetable.experiments.runner import ExperimentConfig, run_instance

    if efetivos != plano["parametros_efetivos"]:
        raise ValueError("Parâmetros efetivos divergentes do plano.")
    item = tarefa["item"]
    ref = plano["iniciais"][Path(item["instancia"]).stem]
    entrada = fontes / ref["instancia"]
    inicial = Path(tarefa["iniciais_fisicas"][entrada.stem])
    if (sha256_arquivo(entrada) != ref["instancia_sha256"]
            or sha256_arquivo(inicial) != ref["sha256"]):
        raise ValueError("Entrada ou inicial alterada antes da execução.")
    with redirect_stdout(sys.stderr):
        resultado = run_instance(
            caminho_instancia=entrada, run_id=f"{item['config']}_seed{item['seed']}",
            args=argparse.Namespace(), raiz=Path(tarefa["destino"]),
            seed_utilizada=item["seed"], construtivos_a_executar=[],
            config=ExperimentConfig(
                solucao_inicial=str(inicial), seed_construcao_esperada=42,
                inicial_sha256_esperado=ref["sha256"], manifesto_iniciais_obrigatorio=True,
                parametros_alns=efetivos[item["config"]], perfil_pesos=perfil))
    return 0 if (resultado["orcamento"]["orcamento_completo"]
                 and resultado["depois"]["avaliacao"]["hard_ok"]
                 and resultado["depois"]["solucao"]["nao_alocadas"] == 0
                 and resultado["execucao_status"] == "concluida") else 1


if __name__ == "__main__":
    if os.environ.get("PYTHONDONTWRITEBYTECODE") != "1":
        raise SystemExit("O worker exige cache de revisão sem escrita de bytecode.")
    raise SystemExit(main())
