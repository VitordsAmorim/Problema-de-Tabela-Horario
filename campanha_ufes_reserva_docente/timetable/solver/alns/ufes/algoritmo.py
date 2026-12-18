"""Orquestração do ALNS UFES com seleção reativa e preservação da incumbente.

Preparação, operadores e acompanhamento têm módulos próprios. A ordem das chamadas
ao RNG e dos checkpoints é parte do contrato experimental, inclusive nos empates.
"""

from __future__ import annotations

import copy
import logging
import random
import time
from collections.abc import Callable
from typing import Any

from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.alns.mecanismos import (
    Orcamento,
    aceitar_candidata,
    capturar_incumbente,
    chave_incumbente,
    cooling_rate_iteracao,
    resfriar,
)
from timetable.utils.operator_metrics import OperatorMetricsCollector

from .acompanhamento import montar_resultado, registrar_checkpoint, registrar_metricas

# Reexportados para consumidores do catálogo anteriores à separação dos módulos.
from .catalogo import DESTROY_OPERATOR_STATES as DESTROY_OPERATOR_STATES
from .catalogo import REPAIR_OPERATOR_STATES as REPAIR_OPERATOR_STATES
from .estado import (
    AvaliacaoPasso,
    CandidataALNS,
    ContextoALNS,
    ExecucaoALNS,
    pontuacao_aceitacao,
)
from .operadores import _aplicar_destroy
from .parametros import ParametrosALNS, ParametrosTemperaturaLegada
from .preparacao import preparar_busca
from .reparacao import _aplicar_repair
from .resultado import ALNSOperatorStat as ALNSOperatorStat
from .resultado import EtapaTentativa
from .resultado import ResultadoALNS as ResultadoALNS
from .resultado import TrajetoriaALNS as TrajetoriaALNS

logger = logging.getLogger(__name__)


def _interromper_se_expirou(
    execucao: ExecucaoALNS,
    candidata: CandidataALNS,
    iteracao: int,
    etapa: EtapaTentativa,
    instante: float | None = None,
) -> bool:
    orcamento = execucao.busca.controle.orcamento
    if orcamento.limite_iteracoes is not None:
        return False
    agora = orcamento.relogio() if instante is None else instante
    if not orcamento.expirou(agora):
        return False
    execucao.busca.acompanhamento.tentativa_interrompida = {
        "iteracao": iteracao,
        "operador_destroy": candidata.destroy.nome_operador,
        "operador_repair": candidata.repair.nome_operador,
        "etapa": etapa,
        "tempo_s": agora - orcamento.inicio,
        "credito_registrado": etapa == "copia_incumbente",
    }
    return True


def _gerar_candidata(execucao: ExecucaoALNS, iteracao: int) -> CandidataALNS:
    busca, ctx, rng = execucao.busca, execucao.contexto, execucao.rng
    portfolio, controle = busca.portfolio, busca.controle
    destruicao, reparo = execucao.parametros.destruicao, execucao.parametros.reparo
    operador_destroy = portfolio.mapa_destroy[portfolio.seletor_destroy.escolher()]
    operador_repair = portfolio.mapa_repair[portfolio.seletor_repair.escolher()]
    operador_destroy.vezes_usado += 1
    operador_repair.vezes_usado += 1
    candidata = copy.deepcopy(execucao.solucao)
    qtd_alocadas = candidata.total_alocadas()
    if controle.destroy_limit is not None:
        iter_efetiva = max(1, iteracao - controle.destroy_limit_offset)
        n_max_iter = controle.destroy_limit.n_max(iter_efetiva)
        n_max_iter = min(n_max_iter, qtd_alocadas)
        k = rng.randint(destruicao.minimo_destroy, max(destruicao.minimo_destroy, n_max_iter))
    else:
        k = max(destruicao.minimo_destroy, int(round(qtd_alocadas * destruicao.fracao_destroy)))
    k = min(k, qtd_alocadas)

    inicio_destroy = time.perf_counter()
    removidas = _aplicar_destroy(
        operador=operador_destroy,
        sol=candidata,
        problema=ctx.problema,
        aulas=ctx.aulas,
        aula_por_id=busca.aula_por_id,
        doms=ctx.doms,
        avaliador=ctx.avaliador,
        k=k,
        rng=rng,
        worst_sample_size=destruicao.worst_sample_size,
        kappa=destruicao.destroy_kappa,
        beta=destruicao.destroy_beta,
        conflitos_por_par=busca.conflitos_por_par,
    )
    duracao_destroy = time.perf_counter() - inicio_destroy
    inicio_repair = time.perf_counter()
    inseridas, total_a_reinserir = _aplicar_repair(
        operador=operador_repair,
        sol=candidata,
        problema=ctx.problema,
        aulas=ctx.aulas,
        aula_por_id=busca.aula_por_id,
        doms=ctx.doms,
        avaliador=ctx.avaliador,
        cache=ctx.cache,
        ids_removidas=removidas,
        checar_regras_de_dominio=reparo.checar_regras_de_dominio,
        rng=rng,
        repair_k_regret=reparo.repair_k_regret,
        repair_noise_insercao=reparo.repair_noise_insercao,
        repair_p_max_noise=controle.repair_p_max_noise,
        repair_noise_prioridade=reparo.repair_noise_prioridade,
    )
    duracao_repair = time.perf_counter() - inicio_repair
    return CandidataALNS(
        candidata,
        operador_destroy,
        operador_repair,
        k,
        removidas,
        inseridas,
        total_a_reinserir,
        duracao_destroy,
        duracao_repair,
    )


def _avaliar_e_aceitar(
    execucao: ExecucaoALNS,
    candidata: CandidataALNS,
    iteracao: int,
) -> AvaliacaoPasso | None:
    busca, sol = execucao.busca, execucao.solucao
    estado, controle, portfolio = busca.estado, busca.controle, busca.portfolio
    acompanhamento = busca.acompanhamento
    objetivo_antes = estado.avaliacao.objetivo
    penalidade = (
        controle.penalidade.valor()
        if controle.penalidade is not None
        else execucao.parametros.penalidade.penalidade_nao_alocada
    )
    # Comparo as duas grades com o mesmo custo por aula faltante nesta iteração.
    estado.pontuacao = pontuacao_aceitacao(estado.avaliacao, sol, busca.total_aulas, penalidade)
    # Reavalio a grade que o reparo montou. Em Avaliador.avaliar_soft conto, para a
    # disciplina, salas extras e aulas fora do horário mais frequente. Para o professor,
    # conto períodos vagos entre aulas e eventos de sobrecarga. Para os currículos,
    # conto aulas isoladas e, para disciplinas apenas optativas, cada vínculo fora do turno.
    # Multiplico cada contagem pelo peso do perfil UFES e uso a soma como FO da grade.
    avaliacao = execucao.contexto.avaliador.avaliar(candidata.solucao)
    if _interromper_se_expirou(execucao, candidata, iteracao, "avaliacao"):
        return None
    pontuacao = pontuacao_aceitacao(avaliacao, candidata.solucao, busca.total_aulas, penalidade)

    # Informo aos operadores a pontuação da busca, que inclui o custo por aula faltante.
    portfolio.seletor_destroy.registrar(candidata.destroy.nome_operador, pontuacao)
    portfolio.seletor_repair.registrar(candidata.repair.nome_operador, pontuacao)
    if iteracao % execucao.parametros.selecao.selecao_reativa_b == 0:
        portfolio.seletor_destroy.atualizar()
        portfolio.seletor_repair.atualizar()
    registrar_metricas(candidata, avaliacao, objetivo_antes, execucao.operator_metrics)

    melhorou_corrente = pontuacao < estado.pontuacao - 1e-9
    # Durante a busca posso deixar aulas pendentes. Rejeito, por exemplo, uma candidata
    # que usa a mesma sala duas vezes no mesmo período, mesmo que a FO tenha diminuído.
    consistente = not any(
        not v.startswith("RF1: Aula não alocada:") for v in avaliacao.violacoes_hard
    )
    chave = chave_incumbente(
        avaliacao.hard_ok,
        busca.total_aulas - candidata.solucao.total_alocadas(),
        avaliacao.objetivo,
    )
    melhorou_global = consistente and chave < estado.best_chave
    aceito, _ = aceitar_candidata(
        consistente=consistente,
        melhorou_global=melhorou_global,
        melhorou_corrente=melhorou_corrente,
        score_candidata=pontuacao,
        score_atual=estado.pontuacao,
        temperatura=controle.temperatura,
        temperatura_minima=controle.temperatura_minima,
        rng=execucao.rng,
    )
    if aceito:
        sol.alocacoes = candidata.solucao.alocacoes
        sol.ocupado_recurso = candidata.solucao.ocupado_recurso
        sol.ocupado_professor = candidata.solucao.ocupado_professor
        sol.ocupado_curriculo = candidata.solucao.ocupado_curriculo
        sol.ocupado_curso = candidata.solucao.ocupado_curso
        estado.avaliacao = avaliacao
        estado.pontuacao = pontuacao
        acompanhamento.movimentos_aceitos += 1
        candidata.destroy.aceitos += 1
        candidata.repair.aceitos += 1
        if controle.penalidade is not None:
            faltantes = busca.total_aulas - candidata.solucao.total_alocadas()
            controle.penalidade.registrar_aceite(eh_inviavel=faltantes > 0)
        if melhorou_corrente:
            acompanhamento.melhorias_corrente += 1
            candidata.destroy.melhorias += 1
            candidata.repair.melhorias += 1
            ganho_fo = max(0.0, objetivo_antes - avaliacao.objetivo)
            candidata.destroy.ganho_fo += ganho_fo
            candidata.repair.ganho_fo += ganho_fo
        if melhorou_global:
            # Só registro a melhoria depois de copiar a grade inteira e conferir o prazo.
            incumbente = capturar_incumbente(candidata.solucao, avaliacao, chave, copy.deepcopy)
            tempo_publicacao = None
            if controle.orcamento.limite_iteracoes is None:
                instante = controle.orcamento.relogio()
                if _interromper_se_expirou(
                    execucao, candidata, iteracao, "copia_incumbente", instante
                ):
                    return None
                tempo_publicacao = instante - controle.orcamento.inicio
            estado.best_global, estado.best_chave, estado.best_sol = incumbente
            if estado.best_global.hard_ok and estado.best_chave[1] == 0:
                acompanhamento.historico_fo.append(
                    {
                        "tipo": "melhoria",
                        "iteracao": iteracao,
                        "tempo_s": (tempo_publicacao if tempo_publicacao is not None
                                    else controle.orcamento.relogio() - controle.orcamento.inicio),
                        "objetivo": float(estado.best_global.objetivo),
                        "hard_ok": True,
                        "nao_alocadas": 0,
                    }
                )
            acompanhamento.melhorias_best_global += 1
            estado.sem_melhoria = 0
        else:
            estado.sem_melhoria += 1
    else:
        estado.sem_melhoria += 1
    return AvaliacaoPasso(pontuacao, penalidade, aceito, melhorou_global)


def _atualizar_temperatura(execucao: ExecucaoALNS, passo: AvaliacaoPasso, iteracao: int) -> None:
    busca, parametros = execucao.busca, execucao.parametros
    controle, estado = busca.controle, busca.estado
    if controle.reheater is not None:
        controle.reheater.registrar_iteracao(melhorou_global=passo.melhorou_global)
        if controle.reheater.deve_reheat():
            controle.atualizar_temperatura(
                controle.reheater.reheat(objetivo_incumbente=estado.avaliacao.objetivo), iteracao,
            )
            controle.destroy_limit_offset = iteracao
            busca.acompanhamento.eventos_reheat.append(
                {
                    "iteracao": iteracao,
                    "objetivo_incumbente": estado.avaliacao.objetivo,
                    "objetivo_best_global": estado.best_global.objetivo,
                    "temperatura_nova": controle.temperatura,
                    "n_reheats_acumulados": controle.reheater.n_reheats_total,
                }
            )
            if parametros.avaliacao.debug:
                logger.info(f"[ALNS] REHEAT @ it={iteracao}: T={controle.temperatura:.4f}")
    termico = parametros.temperatura
    if (isinstance(termico, ParametrosTemperaturaLegada)
            and str(termico.resfriamento_modo).lower().strip() == "adaptativo"):
        rho = cooling_rate_iteracao(
            temperatura_atual=controle.temperatura,
            temperatura_alvo=controle.temperatura_minima,
            iteracao=iteracao,
            iters_total_esperadas=parametros.orcamento.iters,
            tempo_consumido_s=controle.orcamento.relogio() - controle.orcamento.inicio,
            tempo_max_s=parametros.orcamento.tempo_max_s,
            taxa_resfriamento_fallback=controle.taxa_resfriamento,
        )
    else:
        rho = controle.taxa_resfriamento
    controle.atualizar_temperatura(
        resfriar(controle.temperatura, controle.temperatura_minima, rho), iteracao,
    )


def alns_search(
    sol: Solucao,
    contexto: ContextoALNS,
    *,
    parametros: ParametrosALNS | None = None,
    rng: random.Random | None = None,
    progresso: Callable[[dict[str, Any]], None] | None = None,
    operator_metrics: OperatorMetricsCollector | None = None,
    criterio_parada: str = 'iteracoes',
    orcamento_temporal: Orcamento | None = None,
) -> ResultadoALNS:
    """Melhora a solução fornecida e restaura a melhor incumbente ao terminar.

    O contexto fornece o modelo, os domínios e a avaliação canônica. Os parâmetros
    são imutáveis e agrupados; dicionários externos são adaptados em solver/base.py.
    Sem parâmetros explícitos, usa extremos térmicos absolutos. Mapeamentos
    históricos explícitos preservam seus mecanismos pela conversão de parâmetros.
    A solução inicial não é construída aqui. Ctrl+C dentro da busca devolve a
    incumbente revalidada, com o número de checkpoints realmente concluídos.
    O orçamento temporal do executor fornece o prazo absoluto e a origem dos
    tempos do histórico. Chamadas diretas iniciam seu próprio orçamento de busca.
    """
    parametros = parametros or ParametrosALNS()
    rng = rng or random.Random()
    busca = preparar_busca(
        sol, contexto, parametros, rng, operator_metrics, criterio_parada, orcamento_temporal)
    execucao = ExecucaoALNS(sol, contexto, parametros, rng, busca, progresso, operator_metrics)
    try:
        for iteracao in busca.controle.orcamento.iteracoes():
            parada = busca.controle.orcamento.motivo_parada(busca.estado.sem_melhoria)
            if parada is not None:
                if parametros.avaliacao.debug:
                    logger.info(f"[ALNS] parada: {parada}.")
                break
            candidata = _gerar_candidata(execucao, iteracao)
            if _interromper_se_expirou(execucao, candidata, iteracao, "geracao"):
                break
            passo = _avaliar_e_aceitar(execucao, candidata, iteracao)
            if passo is None:
                break
            _atualizar_temperatura(execucao, passo, iteracao)
            registrar_checkpoint(execucao, candidata, passo, iteracao)
    except KeyboardInterrupt:
        busca.acompanhamento.interrompido = True
        # Descartar um checkpoint incompleto, conservando apenas iterações concluídas.
        for serie in vars(busca.acompanhamento.trajetoria).values():
            del serie[busca.acompanhamento.iteracoes_executadas :]
    return montar_resultado(execucao)
