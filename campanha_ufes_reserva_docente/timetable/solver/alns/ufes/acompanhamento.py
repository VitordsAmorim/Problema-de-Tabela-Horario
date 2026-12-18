"""Métricas, checkpoints e montagem do resultado do ALNS UFES."""

from __future__ import annotations

import logging

from timetable.problems.ufes.evaluation.avaliador import ResultadoAvaliacao
from timetable.utils.operator_metrics import OperatorMetricsCollector

from .catalogo import DESTROY_VARIANTE, REPAIR_VARIANTE
from .estado import AvaliacaoPasso, CandidataALNS, ExecucaoALNS, PortfolioALNS
from .resultado import ALNSOperatorStat, ResultadoALNS, ResultadoALNSTemporal

logger = logging.getLogger("timetable.solver.alns.ufes.algoritmo")


def registrar_metricas(
    candidata: CandidataALNS,
    avaliacao: ResultadoAvaliacao,
    objetivo_antes: float,
    collector: OperatorMetricsCollector | None,
) -> None:
    if collector is None:
        return
    collector.registrar_tentativa(
        nome_operador=candidata.destroy.nome_operador,
        variante=DESTROY_VARIANTE,
        descricao_curta=candidata.destroy.descricao_curta,
        viavel=bool(candidata.removidas),
        duracao_s=candidata.duracao_destroy,
        objetivo_antes=objetivo_antes,
        objetivo_depois=avaliacao.objetivo,
        observacoes=f"removidas={len(candidata.removidas)}",
    )
    collector.registrar_tentativa(
        nome_operador=candidata.repair.nome_operador,
        variante=REPAIR_VARIANTE,
        descricao_curta=candidata.repair.descricao_curta,
        viavel=len(candidata.inseridas) > 0 or candidata.total_a_reinserir == 0,
        duracao_s=candidata.duracao_repair,
        objetivo_antes=objetivo_antes,
        objetivo_depois=avaliacao.objetivo,
        observacoes=(
            f"a_reinserir={candidata.total_a_reinserir}; inseridas={len(candidata.inseridas)}"
        ),
    )


def registrar_checkpoint(
    execucao: ExecucaoALNS,
    candidata: CandidataALNS,
    passo: AvaliacaoPasso,
    iteracao: int,
) -> None:
    busca = execucao.busca
    estado, controle, acompanhamento = busca.estado, busca.controle, busca.acompanhamento
    nao_alocadas = busca.total_aulas - execucao.solucao.total_alocadas()
    nao_alocadas_candidata = busca.total_aulas - candidata.solucao.total_alocadas()
    if nao_alocadas_candidata > 0:
        acompanhamento.n_inviaveis_geradas += 1
        if passo.aceito:
            acompanhamento.n_inviaveis_aceitas += 1

    trajetoria = acompanhamento.trajetoria
    trajetoria.iteracoes.append(iteracao)
    trajetoria.fo_corrente.append(estado.avaliacao.objetivo)
    trajetoria.fo_best_global.append(estado.best_global.objetivo)
    trajetoria.best_hard_ok.append(estado.best_global.hard_ok)
    trajetoria.n_faltantes_best.append(estado.best_chave[1])
    trajetoria.temperatura.append(controle.temperatura)
    trajetoria.destroy_limit.append(int(candidata.k))
    trajetoria.penalidade_inviavel.append(float(passo.penalidade))
    trajetoria.n_aulas_inviaveis.append(nao_alocadas)
    trajetoria.aceito.append(bool(passo.aceito))
    trajetoria.operador_destroy.append(candidata.destroy.nome_operador)
    trajetoria.operador_repair.append(candidata.repair.nome_operador)
    trajetoria.n_removidas.append(len(candidata.removidas))
    trajetoria.n_inseridas.append(len(candidata.inseridas))
    trajetoria.pontuacao_candidata.append(passo.pontuacao)

    parametros = execucao.parametros
    if parametros.avaliacao.debug and (
        iteracao == 1
        or iteracao % parametros.avaliacao.debug_intervalo == 0
        or iteracao == parametros.orcamento.iters
        or passo.melhorou_global
    ):
        logger.info(
            f"[ALNS] it={iteracao:03d} "
            f"obj={estado.avaliacao.objetivo:.4f} best={estado.best_global.objetivo:.4f} "
            f"T={controle.temperatura:.4f} nao_alocadas={nao_alocadas} aceito={passo.aceito}"
        )
    # O checkpoint está completo antes do callback, inclusive quando ele interrompe.
    acompanhamento.iteracoes_executadas = iteracao
    if execucao.progresso is not None:
        execucao.progresso(
            {
                "iteracao": iteracao,
                "total": parametros.orcamento.iters,
                "fo_best": estado.best_global.objetivo,
                "hard_ok": estado.best_global.hard_ok,
                "tempo_s": controle.orcamento.relogio() - controle.orcamento.inicio,
            }
        )


def estatisticas_operadores(portfolio: PortfolioALNS) -> list[ALNSOperatorStat]:
    stats_d = portfolio.seletor_destroy.snapshot_estatisticas()
    stats_r = portfolio.seletor_repair.snapshot_estatisticas()
    linhas = []
    for operador in list(portfolio.destroy) + list(portfolio.repair):
        origem = stats_d if operador.tipo_operador == DESTROY_VARIANTE else stats_r
        info = origem.get(operador.nome_operador)
        linhas.append(
            ALNSOperatorStat(
                tipo_operador=operador.tipo_operador,
                nome_operador=operador.nome_operador,
                vezes_usado=operador.vezes_usado,
                melhorias=operador.melhorias,
                aceitos=operador.aceitos,
                peso_final=round(operador.peso, 6),
                ganho_fo_total=round(operador.ganho_fo, 6),
                prob_selecao=info["prob"] if info else None,
                pontuacao_media_execucao=info["pontuacao_media_execucao"] if info else None,
                ultima_atualizacao=info["ultima_atualizacao"] if info else None,
                n_usos_pendentes=info["n_usos_pendentes"] if info else 0,
            )
        )
    return linhas


def montar_resultado(execucao: ExecucaoALNS) -> ResultadoALNS:
    sol, busca = execucao.solucao, execucao.busca
    estado, controle, acompanhamento = busca.estado, busca.controle, busca.acompanhamento
    sol.alocacoes = estado.best_sol.alocacoes
    sol.ocupado_recurso = estado.best_sol.ocupado_recurso
    sol.ocupado_professor = estado.best_sol.ocupado_professor
    sol.ocupado_curriculo = estado.best_sol.ocupado_curriculo
    sol.ocupado_curso = estado.best_sol.ocupado_curso
    avaliacao = execucao.contexto.avaliador.avaliar(sol)
    if acompanhamento.interrompido:
        # A referência é sempre a grade restaurada, inclusive com Ctrl+C durante uma cópia.
        estado.best_global = avaliacao
    acompanhamento.historico_fo.append(
        {
            "tipo": "final",
            "iteracao": max(
                acompanhamento.iteracoes_executadas, acompanhamento.historico_fo[-1]["iteracao"]
            ),
            "tempo_s": controle.orcamento.relogio() - controle.orcamento.inicio,
            "objetivo": float(avaliacao.objetivo),
            "hard_ok": bool(avaliacao.hard_ok),
            "nao_alocadas": busca.total_aulas - sol.total_alocadas(),
        }
    )
    temporal = controle.orcamento.limite_iteracoes is None
    if temporal:
        # O encerramento revalida a grade restaurada; sua FO já tem evento de disponibilidade.
        acompanhamento.historico_fo[-1]["disponivel_no_prazo"] = False
    tipo_resultado = ResultadoALNSTemporal if temporal else ResultadoALNS
    resultado = tipo_resultado(
        avaliacao_inicial=acompanhamento.avaliacao_inicial,
        avaliacao_final=avaliacao,
        avaliacao_best_global=estado.best_global,
        iteracoes=acompanhamento.iteracoes_executadas,
        melhorias_best_global=acompanhamento.melhorias_best_global,
        melhorias_corrente=acompanhamento.melhorias_corrente,
        movimentos_aceitos=acompanhamento.movimentos_aceitos,
        estatisticas_operadores=estatisticas_operadores(busca.portfolio),
        trajetoria=acompanhamento.trajetoria,
        historico_fo=acompanhamento.historico_fo,
        n_reheats=controle.reheater.n_reheats_total if controle.reheater is not None else 0,
        n_inviaveis_geradas=acompanhamento.n_inviaveis_geradas,
        n_inviaveis_aceitas=acompanhamento.n_inviaveis_aceitas,
        eventos_reheat=acompanhamento.eventos_reheat,
        cronograma_efetivo=controle.cronograma_efetivo,
        interrompido=acompanhamento.interrompido,
    )
    if isinstance(resultado, ResultadoALNSTemporal):
        resultado.tentativa_interrompida = acompanhamento.tentativa_interrompida
        resultado.primeiro_piso = controle.primeiro_piso
    return resultado
