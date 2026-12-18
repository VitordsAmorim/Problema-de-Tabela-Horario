"""Busca CB-CTT com mecanismos comuns e operadores específicos; nunca reconstrói inicial."""

import math
import random
import time
from dataclasses import dataclass

from timetable.problems.itc2007.cb_ctt import Instancia, Solucao, avaliar
from timetable.problems.itc2007.cb_ctt.avaliacao import Avaliacao
from timetable.solver.alns.mecanismos import (
    Orcamento,
    aceitar_candidata,
    capturar_incumbente,
    chave_incumbente,
    criar_seletores,
    resfriar,
)

from .config import ParametrosALNS
from .estado import Estado
from .operadores import destruir, reparar


@dataclass(frozen=True)
class Resultado:
    solucao: Solucao
    avaliacao: Avaliacao
    iteracoes: int
    tempo_s: float
    motivo_parada: str
    trajetoria: dict
    historico_fo: list[dict]
    operadores: dict
    cronograma: dict


def buscar(instancia: Instancia, inicial: Solucao, *, seed: int,
           parametros: ParametrosALNS | None = None,
           orcamento_temporal: Orcamento | None = None) -> Resultado:
    """Executa o ALNS do ITC a partir de uma grade inicial factível até esgotar o tempo.

    Devolve a melhor grade factível encontrada, já reavaliada pelo avaliador completo
    (``avaliar``), com a trajetória da busca e as estatísticas dos operadores.
    """
    params = parametros or ParametrosALNS()
    params.validar()
    orcamento = orcamento_temporal or Orcamento(
        None, params.tempo_max_s, None, time.perf_counter(), time.perf_counter)
    if (orcamento.limite_iteracoes is not None or orcamento.limite_sem_melhoria is not None
            or orcamento.teto_tempo_s != params.tempo_max_s):
        raise ValueError('Orçamento ITC incompatível com o limite de tempo da busca')
    inicio = orcamento.inicio
    # Confiro a inicial com o avaliador completo: o ALNS do ITC só parte de grade factível.
    av = avaliar(instancia, inicial)
    if not av.hard_ok:
        raise ValueError('ALNS-ITC exige uma inicial salva e completamente factível')
    rng = random.Random(seed)
    atual = Estado(instancia, inicial)
    av_best, chave_best, melhor = capturar_incumbente(
        atual, av, chave_incumbente(True, 0, av.objetivo), lambda s: s.copiar())
    sd, sr = criar_seletores(params.destroy_ops, params.repair_ops,
                             B=params.selecao_reativa_b, delta=params.selecao_reativa_delta,
                             rng=rng)
    t, piso, taxa, cronograma = params.cronograma()
    traj: dict[str, list[int | float | bool | str]] = {
        k: [] for k in ('iteracoes', 'fo_corrente', 'n_aulas_inviaveis', 'pontuacao_candidata',
                        'aceito', 'destroy_limit', 'n_removidas', 'n_inseridas', 'fo_best_global',
                        'best_hard_ok', 'n_faltantes_best', 'destroy', 'repair', 'temperatura')
    }
    historico = [{'iteracao': 0, 'tempo_s': 0.0, 'objetivo': av.objetivo}]
    motivo = 'tempo'
    executadas = 0
    try:
        for it in orcamento.iteracoes():
            if orcamento.motivo_parada(0):
                motivo = 'tempo'
                break
            # Cada iteração trabalha sobre uma cópia da grade corrente: sorteio um destrutivo
            # e um reparo, removo k aulas e tento reinseri-las.
            candidata = atual.copiar()
            destroy, repair = sd.escolher(), sr.escolher()
            k = max(1, math.ceil(instancia.total_aulas * rng.uniform(
                params.destroy_fracao_min, params.destroy_fracao_max)))
            removidas = destruir(candidata, destroy, k, rng, params.destroy_kappa)
            inseridas = reparar(candidata, repair, rng, regret_k=params.regret_k,
                                ruido=params.ruido,
                                interromper=lambda: orcamento.motivo_parada(0) is not None)
            if orcamento.motivo_parada(0):
                # Não creditar uma iteração abortada como observação completa do operador.
                motivo = 'tempo'
                break
            if params.verificar_cada and it % params.verificar_cada == 0:
                candidata.conferir()
                if orcamento.motivo_parada(0):
                    break
            # Para aceitar um movimento, somo à FO dos quatro critérios do ITC um custo
            # por aula pendente. Ao registrar a FO, guardo só os custos oficiais da grade.
            score = candidata.objetivo + params.penalidade_nao_alocada * candidata.faltantes
            score_atual = atual.objetivo + params.penalidade_nao_alocada * atual.faltantes
            chave = chave_incumbente(not candidata.faltantes, candidata.faltantes,
                                     candidata.objetivo)
            melhora = chave < chave_best
            aceito, _ = aceitar_candidata(
                consistente=True, melhorou_global=melhora, melhorou_corrente=score < score_atual,
                score_candidata=score, score_atual=score_atual, temperatura=t,
                temperatura_minima=piso, rng=rng)
            if melhora:
                # Antes de guardar a melhoria, reavalio as quatro parcelas e confirmo
                # que todas as aulas foram alocadas respeitando as regras obrigatórias.
                validada = candidata.conferir()
                if not validada.hard_ok:
                    raise ValueError('Tentativa de publicar incumbente inviável')
                if orcamento.motivo_parada(0):
                    motivo = 'tempo'
                    break
                incumbente = capturar_incumbente(
                    candidata, validada, chave, lambda s: s.copiar())
                instante_publicacao = orcamento.relogio()
                if orcamento.expirou(instante_publicacao):
                    motivo = 'tempo'
                    break
                av_best, chave_best, melhor = incumbente
                historico.append({'iteracao': it, 'tempo_s': instante_publicacao - inicio,
                                  'objetivo': av_best.objetivo})
            if aceito:
                atual = candidata
            # Seleção reativa: os dois operadores recebem o custo da candidata, aceita ou não.
            sd.registrar(destroy, score)
            sr.registrar(repair, score)
            if it % params.selecao_reativa_b == 0:
                sd.atualizar()
                sr.atualizar()
            valores: tuple[int | float | bool | str, ...] = (
                it, atual.objetivo, atual.faltantes, score, aceito, k, len(removidas),
                inseridas, av_best.objetivo, av_best.hard_ok, melhor.faltantes, destroy, repair, t)
            for nome, valor in zip(traj, valores, strict=False):
                traj[nome].append(valor)
            executadas = it
            t = resfriar(t, piso, taxa)
    except KeyboardInterrupt:
        motivo = 'interrompida'
    # Conferência final independente: reavalio do zero a melhor grade, que precisa ser
    # factível e coincidir com a avaliação guardada durante a busca.
    final = melhor.solucao()
    validada = avaliar(instancia, final)
    if not validada.hard_ok or validada != av_best or validada.objetivo > av.objetivo:
        raise ValueError('Melhor solução ITC não passou na validação independente final')
    return Resultado(final, validada, executadas, orcamento.relogio() - inicio, motivo,
                     traj, historico,
                     {'destroy': sd.snapshot_estatisticas(), 'repair': sr.snapshot_estatisticas()},
                     cronograma)
