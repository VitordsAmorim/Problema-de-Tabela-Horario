"""Preparação de uma execução ALNS a partir da solução inicial fornecida."""

from __future__ import annotations

import copy
import math
import random
import time
from collections.abc import Sequence

from timetable.problems.ufes.evaluation.incremental import InsercaoIncremental
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.alns.mecanismos import (
    Orcamento,
    capturar_incumbente,
    chave_incumbente,
    criar_seletores,
    preparar_cronograma,
    preparar_cronograma_absoluto,
)
from timetable.utils.operator_metrics import OperatorMetricsCollector

from .catalogo import (
    DESTROY_OPERATOR_STATES,
    REPAIR_OPERATOR_STATES,
    _clonar_operadores,
    _OperatorState,
    _registrar_operadores_no_collector,
)
from .destrutivos import _precomputar_conflitos_entre_cursos
from .estado import (
    AcompanhamentoALNS,
    BuscaPreparada,
    ContextoALNS,
    ControleExecucao,
    EstadoBusca,
    PortfolioALNS,
    medir_piso,
    pontuacao_aceitacao,
)
from .features import DestroyLimitDecrescente, PenalidadeInviabAdaptativa, Reheater, estimar_p_max
from .parametros import ParametrosALNS, ParametrosTemperaturaLegada


def _preparar_operadores(
    definicoes: Sequence[_OperatorState],
    ativos: Sequence[str] | None,
    campo: str,
) -> list[_OperatorState]:
    if ativos is not None:
        nomes = set(ativos)
        validos = {op.nome_operador for op in definicoes}
        invalidos = sorted(nomes - validos)
        if invalidos:
            raise ValueError(
                f"{campo} contém nomes desconhecidos: {invalidos}. Válidos: {sorted(validos)}"
            )
        definicoes = [op for op in definicoes if op.nome_operador in nomes]
        if not definicoes:
            raise ValueError(f"{campo} não selecionou nenhum operador válido.")
    # A ordem do catálogo, não a ordem da configuração, governa os sorteios.
    return _clonar_operadores(definicoes)


def preparar_busca(
    sol: Solucao,
    contexto: ContextoALNS,
    parametros: ParametrosALNS,
    rng: random.Random,
    operator_metrics: OperatorMetricsCollector | None,
    criterio_parada: str = 'iteracoes',
    orcamento_temporal: Orcamento | None = None,
) -> BuscaPreparada:
    limites = parametros.orcamento
    if criterio_parada not in {'iteracoes', 'tempo'}:
        raise ValueError('Critério de parada ALNS UFES inválido')
    if criterio_parada == 'tempo':
        if (
            limites.tempo_max_s is None or not math.isfinite(limites.tempo_max_s)
            or limites.tempo_max_s <= 0 or limites.max_iters_sem_melhoria is not None
        ):
            raise ValueError("Modo tempo exige teto positivo e finito e não admite estagnação")
        if orcamento_temporal is None:
            orcamento_temporal = Orcamento(
                None, limites.tempo_max_s, None, time.perf_counter(), time.perf_counter,
            )
        elif (orcamento_temporal.limite_iteracoes is not None
              or orcamento_temporal.limite_sem_melhoria is not None):
            raise ValueError('Orçamento temporal do executor não admite parada por iterações')
    elif orcamento_temporal is not None:
        raise ValueError('O prazo do executor exige o critério tempo')
    aulas, avaliador = contexto.aulas, contexto.avaliador
    vincular_professores_fixos(sol, aulas)
    aula_por_id = {aula.id_aula: aula for aula in aulas}
    conflitos = _precomputar_conflitos_entre_cursos(aulas)
    total_aulas = len(aulas)

    destruicao, reparo, selecao = parametros.destruicao, parametros.reparo, parametros.selecao
    destroy = _preparar_operadores(
        DESTROY_OPERATOR_STATES,
        destruicao.destroy_ops_ativos,
        "destroy_ops_ativos",
    )
    repair = _preparar_operadores(
        REPAIR_OPERATOR_STATES,
        reparo.repair_ops_ativos,
        "repair_ops_ativos",
    )
    _registrar_operadores_no_collector(operator_metrics, destroy)
    _registrar_operadores_no_collector(operator_metrics, repair)
    mapa_destroy = {op.nome_operador: op for op in destroy}
    mapa_repair = {op.nome_operador: op for op in repair}
    seletor_destroy, seletor_repair = criar_seletores(
        list(mapa_destroy),
        list(mapa_repair),
        B=selecao.selecao_reativa_b,
        delta=selecao.selecao_reativa_delta,
        rng=rng,
    )
    portfolio = PortfolioALNS(
        destroy,
        repair,
        mapa_destroy,
        mapa_repair,
        seletor_destroy,
        seletor_repair,
    )

    # Extensão dinâmica preexistente, consultada por getattr nos operadores. Não alterar
    # o modelo canônico só para declará-la: isso invalidaria as assinaturas das iniciais.
    avaliador.insercao_incremental = (  # type: ignore[attr-defined]
        InsercaoIncremental(avaliador) if parametros.avaliacao.avaliacao_incremental else None
    )
    avaliacao = avaliador.avaliar(sol)
    if any(not v.startswith("RF1: Aula não alocada:") for v in avaliacao.violacoes_hard):
        raise ValueError(
            "Solução inicial contém violações duras: " + "; ".join(avaliacao.violacoes_hard)
        )
    pontuacao = pontuacao_aceitacao(
        avaliacao,
        sol,
        total_aulas,
        parametros.penalidade.penalidade_nao_alocada,
    )
    termico = parametros.temperatura
    if isinstance(termico, ParametrosTemperaturaLegada):
        temperatura, minima, taxa, cronograma = preparar_cronograma(
            score_atual=pontuacao,
            temperatura_inicial_modo=termico.temperatura_inicial_modo,
            temperatura_inicial=termico.temperatura_inicial,
            fracao_piora_inicial=termico.fracao_piora_inicial,
            temperatura_minima=termico.temperatura_minima,
            taxa_resfriamento=termico.taxa_resfriamento,
            razao_declinio=termico.razao_declinio,
            iters=parametros.orcamento.iters,
        )
    else:
        temperatura, minima, taxa, cronograma = preparar_cronograma_absoluto(
            temperatura_inicial=termico.temperatura_inicial,
            temperatura_minima=termico.temperatura_minima,
            iters=parametros.orcamento.iters,
        )
    piso_inicial = None
    if orcamento_temporal is not None and temperatura == minima:
        piso_inicial = medir_piso(orcamento_temporal, iteracao=0)
    best_global, best_chave, best_sol = capturar_incumbente(
        sol,
        avaliacao,
        chave_incumbente(avaliacao.hard_ok, total_aulas - sol.total_alocadas(), avaliacao.objetivo),
        copy.deepcopy,
    )
    captura_inicial = orcamento_temporal.relogio() if orcamento_temporal is not None else None
    estado = EstadoBusca(avaliacao, pontuacao, best_global, best_chave, best_sol)
    orcamento = orcamento_temporal or Orcamento(
        limites.iters, limites.tempo_max_s, limites.max_iters_sem_melhoria,
        time.perf_counter(), time.perf_counter,
    )
    acompanhamento = AcompanhamentoALNS(avaliacao, [{
        "tipo": "inicial",
        "iteracao": 0,
        "tempo_s": captura_inicial - orcamento.inicio if captura_inicial is not None else 0.0,
        "objetivo": float(avaliacao.objetivo),
        "hard_ok": bool(avaliacao.hard_ok),
        "nao_alocadas": best_chave[1],
    }])
    if captura_inicial is not None:
        evento_inicial = acompanhamento.historico_fo[0]
        evento_inicial["disponivel_no_prazo"] = not orcamento.expirou(captura_inicial)

    destroy_limit = None
    if destruicao.destroy_limit_decrescente:
        pct = (
            destruicao.destroy_pct_inicial
            if destruicao.destroy_pct_inicial is not None
            else destruicao.fracao_destroy
        )
        destroy_limit = DestroyLimitDecrescente(
            n_max_inicial=max(destruicao.minimo_destroy, int(round(pct * total_aulas))),
            delta=destruicao.destroy_delta,
            iters_esperadas=max(limites.iters, 1),
            ativo=True,
        )
    penalidade = None
    pena = parametros.penalidade
    if pena.penalidade_adaptativa:
        p_max = (
            estimar_p_max(pesos_soft=avaliador.pesos_soft)
            if pena.penalidade_p_max is None
            else pena.penalidade_p_max
        )
        penalidade = PenalidadeInviabAdaptativa(
            p_inicial=max(1.0, avaliacao.objetivo / max(total_aulas, 1)),
            p_max=p_max,
            alpha=pena.penalidade_alpha,
            ativo=True,
        )
    reheat = parametros.reaquecimento
    reheater = (
        Reheater(
            reheat_iters=reheat.reheat_iters,
            psi=reheat.reheat_psi,
            temperatura_alvo=minima,
            ativo=True,
        )
        if reheat.reheat_ativo
        else None
    )
    p_max_noise = reparo.repair_p_max_noise
    if p_max_noise is None:
        p_max_noise = estimar_p_max(pesos_soft=avaliador.pesos_soft)
    controle = ControleExecucao(
        orcamento,
        temperatura,
        minima,
        taxa,
        cronograma,
        destroy_limit,
        penalidade,
        reheater,
        p_max_noise,
        primeiro_piso=piso_inicial,
    )
    return BuscaPreparada(
        aula_por_id, conflitos, total_aulas, portfolio, estado, controle, acompanhamento
    )
