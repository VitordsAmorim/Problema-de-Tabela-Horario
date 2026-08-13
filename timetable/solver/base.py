"""
timetable.solver.base
=====================

Interface comum ("porta unica") para os algoritmos de melhoria do projeto.

Cada solver real (``alns_search``, ``alns_sbpo_search``, ``tabu_search``)
tem assinatura e objeto de retorno proprios. Este modulo NAO altera os
solvers: apenas define adaptadores finos com assinatura uniforme

    adaptador(sol, ctx, *, params: dict, rng: random.Random, **extras)
        -> ResultadoSolver

registrados no dicionario :data:`SOLVERS`. O ``params`` e um dict no
formato dos ``PARAMETROS_*`` de ``timetable/solver/config.py``; chaves que
o solver real nao aceita sao ignoradas (filtro pela assinatura), e chaves
ausentes assumem os defaults do proprio solver.

O resultado bruto do solver (``ResultadoALNS``/``ResultadoTabu``) fica
preservado em ``ResultadoSolver.resultado_bruto`` — os exportadores que
consomem trajetoria, estatisticas de operadores etc. continuam funcionando
sem mudanca.
"""

from __future__ import annotations

import inspect
import random
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Dict

from timetable.solver.alns import alns_search

# NOTA (2026-08-12): ``alns_sbpo``, ``tabu_search`` e ``ruin_recriate`` NAO sao
# mais importados no topo deste modulo. Os adaptadores ``solver_alns_sbpo`` e
# ``solver_tabu`` continuam definidos abaixo, mas foram retirados do registro
# SOLVERS e fazem seus imports de forma tardia (dentro da funcao). Ver o bloco
# "Solvers desvinculados da producao" no final do arquivo.

if TYPE_CHECKING:  # apenas para type hints — evita ciclo de import
    from timetable.experiments.pipeline import ContextoPipeline


@dataclass
class ResultadoSolver:
    """
    Resultado normalizado de uma execucao de solver.

    Attributes
    ----------
    nome_solver : str
        Chave do solver no registro :data:`SOLVERS`.
    avaliacao_final : ResultadoAvaliacao
        Avaliacao da solucao ao final da busca (best restaurado in-place).
    avaliacao_best : ResultadoAvaliacao
        Avaliacao do melhor global encontrado durante a busca.
    solucao_best : Solucao
        A solucao (o mesmo objeto ``sol`` passado, modificado in-place
        pelos solvers — todos restauram o best global ao final).
    iteracoes : int
        Iteracoes efetivamente executadas.
    resultado_bruto : Any
        Objeto original do solver (``ResultadoALNS``/``ResultadoTabu``),
        preservado para os exportadores (trajetoria, operadores, reheats).
    """

    nome_solver: str
    avaliacao_final: Any
    avaliacao_best: Any
    solucao_best: Any
    iteracoes: int
    resultado_bruto: Any


def _filtrar_params(func: Callable[..., Any], params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Filtra ``params`` mantendo apenas chaves aceitas pela assinatura de
    ``func``. Permite passar dicts de configuracao "gordos" (com chaves
    extras/meta) sem TypeError, preservando os defaults do solver para as
    chaves ausentes.
    """
    aceitos = set(inspect.signature(func).parameters)
    return {k: v for k, v in params.items() if k in aceitos}


# ──────────────────────────────────────────────────────────────────────────────
# Adaptadores — normalizam a chamada de cada solver real
# ──────────────────────────────────────────────────────────────────────────────


def solver_alns_proposto(
    sol: Any,
    ctx: "ContextoPipeline",
    *,
    params: Dict[str, Any],
    rng: random.Random,
    **extras: Any,
) -> ResultadoSolver:
    """
    Adaptador do ALNS proposto do projeto (``timetable.solver.alns``).

    ``params`` segue o formato de ``PARAMETROS_ALNS`` — TODAS as chaves
    presentes e aceitas por ``alns_search`` sao repassadas (inclusive
    ``tempo_max_s`` e ``normalizar_pesos_por_tempo`` quando presentes, como
    faz ``scripts/baseline_pre_unificacao.py``).
    """
    kwargs = _filtrar_params(alns_search, params)
    res = alns_search(
        sol=sol,
        problema=ctx.problema,
        aulas=ctx.aulas,
        doms=ctx.doms,
        avaliador=ctx.avaliador,
        cache=ctx.cache,
        rng=rng,
        **kwargs,
        **extras,
    )
    return ResultadoSolver(
        nome_solver="alns_proposto",
        avaliacao_final=res.avaliacao_final,
        avaliacao_best=res.avaliacao_best_global,
        solucao_best=sol,  # alns_search restaura o best global in-place
        iteracoes=int(res.iteracoes),
        resultado_bruto=res,
    )


def solver_alns_sbpo(
    sol: Any,
    ctx: "ContextoPipeline",
    *,
    params: Dict[str, Any],
    rng: random.Random,
    **extras: Any,
) -> ResultadoSolver:
    """
    Adaptador do ALNS fiel ao artigo SBPO 2024
    (``timetable.solver.alns_sbpo``). ``params`` segue o formato de
    ``PARAMETROS_ALNS_SBPO``.

    DESVINCULADO DA PRODUCAO em 2026-08-12: esta funcao NAO esta registrada em
    :data:`SOLVERS`. Continua aqui, intacta e testavel, para reativacao futura
    (ver o bloco no final deste arquivo). O import e tardio de proposito, para
    que ``timetable.solver.base`` nao carregue ``alns_sbpo`` no import.
    """
    from timetable.solver.alns_sbpo import alns_sbpo_search

    kwargs = _filtrar_params(alns_sbpo_search, params)
    res = alns_sbpo_search(
        sol,
        ctx.problema,
        ctx.aulas,
        ctx.doms,
        ctx.avaliador,
        ctx.cache,
        rng=rng,
        **kwargs,
        **extras,
    )
    return ResultadoSolver(
        nome_solver="alns_sbpo",
        avaliacao_final=res.avaliacao_final,
        avaliacao_best=res.avaliacao_best_global,
        solucao_best=sol,  # alns_sbpo_search restaura o best global in-place
        iteracoes=int(res.iteracoes),
        resultado_bruto=res,
    )


def solver_tabu(
    sol: Any,
    ctx: "ContextoPipeline",
    *,
    params: Dict[str, Any],
    rng: random.Random,
    **extras: Any,
) -> ResultadoSolver:
    """
    Adaptador da Busca Tabu (``timetable.solver.tabu_search``).

    ``params`` segue o formato de ``PARAMETROS_TABU``; a sub-tabela
    ``ruin_recriate_config`` (dict) e convertida para
    :class:`RuinRecriateConfig` automaticamente. A escolha entre tabu puro
    e hibrido vem de ``params["usar_ruin_recriate"]``.

    DESVINCULADO DA PRODUCAO em 2026-08-12: esta funcao NAO esta registrada em
    :data:`SOLVERS`. Continua aqui, intacta e testavel, para reativacao futura
    (ver o bloco no final deste arquivo). Os imports sao tardios de proposito,
    para que ``timetable.solver.base`` nao carregue ``tabu_search`` nem
    ``ruin_recriate`` no import.
    """
    from timetable.solver.ruin_recriate import RuinRecriateConfig
    from timetable.solver.tabu_search import tabu_search

    kwargs = _filtrar_params(tabu_search, params)

    rr_cfg = kwargs.get("ruin_recriate_config")
    if isinstance(rr_cfg, dict):
        kwargs["ruin_recriate_config"] = RuinRecriateConfig(
            fracao_ruina=rr_cfg["fracao_ruina"],
            minimo_ruina=rr_cfg["minimo_ruina"],
            max_tentativas_por_aula=rr_cfg["max_tentativas_por_aula"],
            priorizar_nao_alocadas=rr_cfg["priorizar_nao_alocadas"],
            debug=rr_cfg["debug"],
            checar_regras_de_dominio=rr_cfg["checar_regras_de_dominio"],
        )

    res = tabu_search(
        sol=sol,
        problema=ctx.problema,
        aulas=ctx.aulas,
        doms=ctx.doms,
        avaliador=ctx.avaliador,
        cache=ctx.cache,
        rng=rng,
        **kwargs,
        **extras,
    )
    return ResultadoSolver(
        nome_solver="tabu",
        avaliacao_final=res.avaliacao_final,
        avaliacao_best=res.avaliacao_best_global,
        solucao_best=sol,  # tabu_search restaura o best global in-place
        iteracoes=int(res.iters),
        resultado_bruto=res,
    )


# ──────────────────────────────────────────────────────────────────────────────
# Registro publico
# ──────────────────────────────────────────────────────────────────────────────

SOLVERS: Dict[str, Callable[..., ResultadoSolver]] = {
    "alns_proposto": solver_alns_proposto,
}

# ──────────────────────────────────────────────────────────────────────────────
# Solvers desvinculados da producao — 2026-08-12
# ──────────────────────────────────────────────────────────────────────────────
# Decisao: a campanha de sintonia (irace) comeca pelo ALNS proposto, que passa
# a ser o UNICO metodo de melhoria alcancavel. O ALNS-SBPO e a Busca Tabu nao
# devem ser executaveis por engano enquanto isso. NADA foi apagado:
#
#   ALNS-SBPO
#     - ``timetable/solver/alns_sbpo.py`` ............ intacto
#     - ``PARAMETROS_ALNS_SBPO`` (solver/config.py) .. intacto
#     - ``solver_alns_sbpo`` (acima) ................. intacto, import tardio
#     - cenario irace .............. tuning/irace/scenarios/_futuro/alns_sbpo/
#
#   BUSCA TABU
#     - ``timetable/solver/tabu_search.py`` .......... intacto
#     - ``timetable/solver/ruin_recriate.py`` ........ intacto
#     - ``timetable/solver/busca_local.py`` .......... intacto
#     - ``PARAMETROS_TABU`` (solver/config.py) ....... intacto
#     - ``solver_tabu`` (acima) ...................... intacto, import tardio
#
# So as CHAVES do registro foram retiradas. Consequencia deliberada: qualquer
# tentativa de alcancar esses solvers (cli.py, runner.py, target_runner.py do
# irace) falha com erro explicito em vez de rodar silenciosamente.
#
# PARA REATIVAR — uma linha por solver:
#     SOLVERS["alns_sbpo"] = solver_alns_sbpo
#     SOLVERS["tabu"] = solver_tabu
# e reverter os bloqueios em timetable/cli.py e timetable/experiments/runner.py
# (marcados com "SBPO desvinculado (2026-08-12)" e "Tabu desvinculado
# (2026-08-12)"), alem dos testes-guarda em tests/test_solver_interface.py.
# ──────────────────────────────────────────────────────────────────────────────
