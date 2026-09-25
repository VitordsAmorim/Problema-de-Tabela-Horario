"""Cenários de preservação capturados antes da refatoração de 23/09/2026."""

import json
from dataclasses import asdict
from itertools import count
from unittest.mock import patch

from scripts.manutencao.controle_toy import entrada_controle
from tests.solver.controle_ufes import RAIZ, RandomAuditado, digest
from timetable.experiments.artefatos import carregar_inicial, estado_solucao
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.solution.operacoes import desalocar
from timetable.solver.base import SOLVERS
from timetable.utils.operator_metrics import OperatorMetricsCollector

CENARIOS = {
    "padrao": {},
    "sem_iteracoes": {"iters": 0},
    "estagnacao": {"max_iters_sem_melhoria": 2},
    "tempo": {"tempo_max_s": 0.025},
    "parcial_adaptativa": {
        "penalidade_adaptativa": True,
        "penalidade_alpha": 1.1,
        "penalidade_p_max": 120.0,
        "destroy_limit_decrescente": True,
        "destroy_pct_inicial": 0.4,
        "destroy_delta": 2,
    },
    "reheat": {
        "reheat_ativo": True,
        "reheat_iters": 2,
        "destroy_limit_decrescente": True,
        "destroy_pct_inicial": 0.4,
    },
    "resfriamento_adaptativo": {"resfriamento_modo": "adaptativo", "tempo_max_s": 0.9},
    "portfolio": {
        "destroy_ops_ativos": ["random_destroy", "worst_destroy"],
        "repair_ops_ativos": ["regret_noise_repair", "best_insertion_repair"],
        "avaliacao_incremental": False,
        "repair_p_max_noise": 25.0,
    },
    "cronograma_derivado": {"temperatura_inicial_modo": "auto", "razao_declinio": 0.02},
}


def executar_variante(nome, parametros_base):
    referencia = json.loads(
        (RAIZ / "tests/fixtures/regressao_toy_740/referencia.json").read_bytes()
    )
    instancia = entrada_controle(RAIZ, referencia)
    inicial = (
        RAIZ
        / "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909"
        / "construtivos/toy_UFES/melhor.json"
    )
    ctx = montar_contexto(instancia)
    sol, _ = carregar_inicial(inicial, instancia, ctx, seed_esperada=42, manifesto_obrigatorio=True)
    if nome == "parcial_adaptativa":
        for aula in ctx.aulas[:4]:
            desalocar(sol, ctx.problema, aula)
    rng = RandomAuditado(42)
    progresso = []
    metricas = OperatorMetricsCollector()
    ticks = count()
    # Relógio artificial preserva também a ordem das medições e a parada por tempo.
    with patch("time.perf_counter", side_effect=lambda: next(ticks) / 1024):
        resultado = SOLVERS["alns_proposto"](
            sol,
            ctx,
            params={**parametros_base, "iters": 80, "selecao_reativa_b": 5, **CENARIOS[nome]},
            rng=rng,
            progresso=progresso.append,
            operator_metrics=metricas,
        ).resultado_bruto
    return {
        "solucao": digest(estado_solucao(sol, ctx)),
        "resultado_completo": digest(asdict(resultado)),
        "progresso": digest(progresso),
        "metricas": digest(metricas.linhas_operadores_resumo()),
        "rng_chamadas": rng.chamadas,
        "rng_sequencia": rng.hash.hexdigest(),
        "rng_estado_final": digest(rng.getstate()),
        "iteracoes": resultado.iteracoes,
        "reheats": resultado.n_reheats,
        "fo": resultado.avaliacao_final.objetivo,
    }
