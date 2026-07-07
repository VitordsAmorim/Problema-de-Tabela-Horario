"""
timetable.solver.tabu_search
============================

Implementação da Busca Tabu (amostrada) para o problema de timetabling.

Este módulo oferece duas variantes da mesma Busca Tabu, controladas pelo
parâmetro ``usar_ruin_recriate``:

Variante 1 – Tabu Pura (``usar_ruin_recriate=False``)
------------------------------------------------------
Busca Tabu clássica amostrada:
- A cada iteração, sorteia N pares (aula, posição_destino) como candidatos.
- Avalia cada candidato computando a FO resultante (com rollback).
- Aplica o melhor candidato não-tabu (ou tabu se bate o melhor global — aspiração).
- Mesmo que nenhum candidato melhore a FO atual, o melhor entre os avaliados é
  aplicado. Isso permite escapar de platôs locais (intensificação sem aspiração).
- Ao final, restaura sempre a melhor solução global encontrada.

Variante 2 – Tabu Híbrida com Ruin-and-Recreate (``usar_ruin_recriate=True``)
------------------------------------------------------------------------------
Idêntica à variante pura, mas com um mecanismo de **diversificação** acionado
quando a busca fica ``max_iters_sem_melhoria`` iterações sem melhorar o best global:
- Ruin-and-Recreate: remove uma fração das aulas alocadas e reconstrói de forma
  gulosa, tentando inserir aulas não alocadas no processo.
- Após a perturbação, a lista tabu é limpa para não bloquear saídas novas.
- Se a solução pós-perturbação for melhor que o best global, atualiza-o.
- O contator de iterações sem melhoria é zerado após cada perturbação.

Papel da lista tabu
-------------------
A lista tabu armazena pares (id_aula, posição_anterior): impede que a mesma aula
volte para o periodo/recurso de onde acabou de sair, durante os próximos ``tenure``
passos. Isso força a busca a explorar novas regiões em vez de oscilar.

Critério de aspiração
---------------------
Uma entrada tabu pode ser ignorada se o movimento resultante superar o best global
conhecido. Isso garante que boas soluções não sejam descartadas por restrições tabu.

Relação com a FO e com as restrições hard
-----------------------------------------
- Apenas movimentos viáveis (que não violam restrições hard) são considerados.
- A FO avaliada é a soma ponderada das componentes soft definidas no ``Avaliador``.
- Restrições hard são verificadas via ``pode_alocar_hard`` antes de qualquer
  avaliação, eliminando candidatos inviáveis sem custo de avaliação completa.

Vizinhança explorada
--------------------
A cada iteração, são amostrados ``amostras_por_iter`` candidatos, cada um sendo:
  - **Relocate** (prob. ``p_relocate``): move uma aula para outro (periodo, recurso)
    do seu domínio, preservando o professor já atribuído.
  - **Swap** (prob. ``1 - p_relocate``): troca completas de periodo+recurso entre
    duas aulas já alocadas.

A amostragem (em vez da enumeração completa) mantém o custo computacional por
iteração controlado, mesmo em instâncias grandes.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

import copy
import random
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple, Union, Literal

from timetable.constraints.hard_checks import pode_alocar as pode_alocar_hard
from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import Timeslot, filtrar_dominio
from timetable.domain.recursos import Recurso
from timetable.domain.slots import Periodo
from timetable.evaluation.avaliador import Avaliador, ResultadoAvaliacao
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Solucao
from timetable.solver.moves import tentar_swap_completo
from timetable.solver.ruin_recriate import (
    RuinRecriateConfig,
    ResultadoRuinRecriate,
    ruin_and_recriate,
)
from timetable.utils.operator_metrics import (
    OperatorMetricsCollector,
    formatar_alocacao,
    formatar_recurso,
    formatar_slot,
)

# ----------------------------------------------------------------------
# Identificadores dos operadores (para rastreamento de métricas)
# ----------------------------------------------------------------------

OPERADOR_RELOCATE = "relocate"
VARIANTE_RELOCATE_BASE = "tradicional_tabu"
DESCRICAO_RELOCATE = (
    "Move uma aula alocada para outra opcao viavel do dominio, amostrado dentro da Tabu Search."
)

OPERADOR_SWAP = "swap"
VARIANTE_SWAP_BASE = "tradicional_tabu"
DESCRICAO_SWAP = "Troca completa entre duas aulas ja alocadas, amostrada dentro da Tabu Search."

OPERADOR_RUIN = "ruin_recriate"
VARIANTE_RUIN_BASE = "padrao_mrv"
DESCRICAO_RUIN = (
    "Remove subconjunto de aulas e reconstrui tentando melhorar FO e inserir nao alocadas."
)


# ----------------------------------------------------------------------
# Tipos e helpers internos
# ----------------------------------------------------------------------

# Chave tabu: identifica a posição da qual a aula acabou de sair.
# Semântica: "não devolver esta aula a esta posição durante os próximos
# 'tenure' passos."
TabuKey = Tuple[str, int, int, str]  # (id_aula, dia, horario, recurso_codigo)

# Estado anterior de um relocate, necessário para rollback.
EstadoRelocate = Tuple[Periodo, Recurso, str]  # (slot_ant, recurso_ant, prof_ant)


def _pos_key(sol: Solucao, id_aula: str) -> Optional[TabuKey]:
    al = sol.alocacoes.get(id_aula)
    if al is None:
        return None
    return (id_aula, al.periodo.dia, al.periodo.horario, al.recurso.codigo)


def _relocate_apply(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    op: Timeslot,
    cache: HardCache,
    *,
    checar_regras_de_dominio: bool,
) -> Optional[EstadoRelocate]:
    """
    Aplica o movimento relocate, preservando o professor já atribuído à aula.

    O relocate move a aula de sua posição atual para o par (op.periodo, op.recurso),
    mantendo o mesmo professor. Antes de confirmar, verifica as restrições hard.
    Se a verificação falhar, faz rollback imediato e retorna None.

    Este padrão "aplica temporariamente → verifica → confirma ou rollback" é
    usado tanto para avaliação de candidatos (em que há rollback posterior) quanto
    para aplicação definitiva do movimento selecionado.

    Args:
        sol: Solução atual (modificada in-place).
        problema: Instância do problema.
        aula: Aula a ser movida.
        op: Opção de alocação destino (periodo + recurso).
        cache: Cache de restrições hard pré-computadas.
        checar_regras_de_dominio: Se True, aplica verificações extras.

    Returns:
        Estado anterior ``(periodo, recurso, professor)`` para rollback se o
        movimento foi aplicado; ``None`` se a posição não mudou ou se as
        restrições hard falharam.
    """
    al_ant = sol.alocacoes.get(aula.id_aula)
    if al_ant is None:
        return None

    # não muda nada
    if al_ant.periodo == op.periodo and al_ant.recurso.codigo == op.recurso.codigo:
        return None

    slot_ant: Periodo = al_ant.periodo
    recurso_ant: Recurso = al_ant.recurso
    prof_ant: str = al_ant.professor

    # remove
    desalocar(sol, problema, aula)

    # checa HARD + regras de domínio
    ok = pode_alocar_hard(
        sol,
        problema,
        aula,
        op.periodo,
        op.recurso,
        prof_ant,
        cache,
        checar_regras_de_dominio,
    )
    if not ok:
        # rollback imediato
        alocar(sol, problema, aula, slot_ant, recurso_ant, prof_ant)
        return None

    # confirma
    alocar(sol, problema, aula, op.periodo, op.recurso, prof_ant)
    return (slot_ant, recurso_ant, prof_ant)


def _relocate_rollback(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    estado: EstadoRelocate,
) -> None:
    """
    Desfaz um relocate, restaurando a aula à posição anterior.

    Usada após avaliar um candidato de movimento: uma vez que o valor da FO
    foi obtido, a solução é restaurada ao estado pré-tentativa para que o
    próximo candidato seja avaliado de forma independente.
    """
    slot_ant, recurso_ant, prof_ant = estado
    desalocar(sol, problema, aula)
    alocar(sol, problema, aula, slot_ant, recurso_ant, prof_ant)


# ----------------------------
# Resultado
# ----------------------------


@dataclass
class ResultadoTabu:
    avaliacao_inicial: ResultadoAvaliacao
    avaliacao_final: ResultadoAvaliacao
    avaliacao_best_global: ResultadoAvaliacao
    modo: str

    iters: int
    vizinhanca_avaliada: int
    movimentos_aplicados: int
    melhorias_best_global: int
    ruin_recriate_aplicacoes: int
    ruin_recriate_melhorias_best_global: int
    ruin_recriate_ultima: Optional[ResultadoRuinRecriate] = None


@dataclass(frozen=True)
class AcaoRelocate:
    kind: Literal["rel"]
    aula_id: str
    op: Timeslot
    key_volta: TabuKey
    obj: float
    objetivo_antes: float
    duracao_s: float
    slot_antes: Optional[str]
    slot_depois: Optional[str]
    recurso_antes: Optional[str]
    recurso_depois: Optional[str]


@dataclass(frozen=True)
class AcaoSwap:
    kind: Literal["swp"]
    aula_a: str
    aula_b: str
    key_a: TabuKey
    key_b: TabuKey
    obj: float
    objetivo_antes: float
    duracao_s: float
    slot_antes: Optional[str]
    slot_depois: Optional[str]
    recurso_antes: Optional[str]
    recurso_depois: Optional[str]


Acao = Union[AcaoRelocate, AcaoSwap]


def _configurar_modo_tabu(usar_ruin_recriate: bool) -> Tuple[str, str, str, str, str]:
    nome_modo = "tabu_hibrido" if usar_ruin_recriate else "tabu_puro"
    prefixo_log = "[TABU+RR]" if usar_ruin_recriate else "[TABU_PURO]"
    variante_relocate = f"{VARIANTE_RELOCATE_BASE}_{nome_modo}"
    variante_swap = f"{VARIANTE_SWAP_BASE}_{nome_modo}"
    variante_ruin = f"{VARIANTE_RUIN_BASE}_{nome_modo}"
    return nome_modo, prefixo_log, variante_relocate, variante_swap, variante_ruin


# ----------------------------
# Tabu Search
# ----------------------------


def tabu_search(
    sol: Solucao,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    *,
    iters: int = 200,
    amostras_por_iter: int = 1200,
    tenure: int = 25,
    p_relocate: float = 0.7,
    debug: bool = False,
    debug_intervalo: int = 10,
    checar_regras_de_dominio: bool = True,
    usar_ruin_recriate: bool = True,
    max_iters_sem_melhoria: int = 30,
    ruin_recriate_config: Optional[RuinRecriateConfig] = None,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    rng: Optional[random.Random] = None,
    nome_etapa: Optional[str] = None,
) -> ResultadoTabu:
    """
    Busca Tabu amostrada para o problema de timetabling.

    Estratégia geral
    ----------------
    A cada iteração, sorteia ``amostras_por_iter`` candidatos de movimento
    (relocate ou swap), avalia a FO de cada um via aplicação temporária +
    rollback, e aplica o melhor candidato não-tabu. Mesmo que o melhor
    candidato piore a FO atual, ele é aplicado — isso permite sair de platôs
    e evitar ciclos (comportamento caracterísico da Busca Tabu em oposição ao
    Hill Climbing).

    Exploração da vizinhança (amostragem)
    --------------------------------------
    Em vez de enumerar toda a vizinhança (custoso para instâncias reais), a
    busca sorteia ``amostras_por_iter`` pares aleatórios a cada iteração:

      - **Relocate** (prob. ``p_relocate``): sorteia uma aula alocada e uma
        opção do seu domínio estático (filtrado dinamicamente). Move a aula
        para o novo par (periodo, recurso), preservando o professor.
      - **Swap** (prob. ``1 - p_relocate``): sorteia duas aulas alocadas e
        tenta trocar completamente seus pares (periodo, recurso). Ambas devem
        ser viáveis na nova posição para o swap ser aceito.

    Viabilidade
    -----------
    Apenas movimentos que não violam restrições hard são considerados
    candidatos válidos. A verificação usa ``pode_alocar_hard``, que é mais
    rápida que a avaliação completa de hard via ``violacoes_hard``, pois
    aproveita os índices de ocupação mantidos pela solução.

    Lista tabu (intensificação + anti-ciclagem)
    -------------------------------------------
    A lista tabu armazena chaves ``(id_aula, dia, horario, recurso)``
    correspondentes à posição de *origem* de cada movimento aplicado.
    Enquanto a chave estiver ativa (por ``tenure`` iterações), o movimento
    reverso (devolver a aula àquela posição) é proibido.

    Objetivo: impedir que a busca desfaça imediatamente o que acabou de
    fazer, forçando-a a explorar outras regiões do espaço de soluções.

    Critério de aspiração
    ---------------------
    Um movimento tabu é aceito mesmo assim se resultar em FO menor que o
    melhor global encontrado até então (``best_global``). Isso evita perder
    soluções ótimas por causa de restrições tabu excessivamente conservadoras.

    Melhor solução global
    ---------------------
    A solução corrente pode piorar a FO iteração a iteração (para escapar de
    platôs). O melhor estado já visto é mantido em ``best_sol`` / ``best_global``
    e restaurado ao final da busca, garantindo que o resultado seja a melhor
    solução encontrada em toda a trajetória.

    Diversificação via Ruin-and-Recreate (variante híbrida)
    --------------------------------------------------------
    Quando ``usar_ruin_recriate=True`` e a busca fica ``max_iters_sem_melhoria``
    iterações sem melhorar o best global, aplica-se uma perturbação:

      1. **Ruin**: remove uma fração (``fracao_ruina``) das aulas alocadas,
         priorizando aulas não alocadas como candidatas a receber espaço.
      2. **Recreate**: reconstrói via heurística gulosa MRV, tentando alocar
         também as aulas que estavam fora da solução.
      3. A lista tabu é limpa após a perturbação para não bloquear novas saídas.
      4. O contador de iterações sem melhoria é zerado.

    O papel do construtivo no fluxo híbrido é justamente fornecer o mecanismo
    de reparo: ele reconstrói a solução destruída de forma estruturada, o que é
    mais eficaz do que simples perturbações aleatórias.

    Relação com a FO
    ----------------
    A FO minimizada é a soma ponderada das penalidades soft: estabilidade de
    sala, janelas de professor, estabilidade de horário, compactação de currículo
    e alocação de optativas no turno correto. A FO é avaliada via o ``Avaliador``
    injetado, que mantém os pesos configurados no ``cli.py``.

    Args:
        sol: Solução inicial (modificada in-place; ao final contém o best global).
        problema: Instância do problema de timetabling.
        aulas: Lista expandida de aulas.
        doms: Domínios estáticos por ``id_aula``.
        avaliador: Avaliador da FO com pesos soft configurados.
        cache: Cache de restrições hard pré-computadas.
        iters: Número máximo de iterações.
        amostras_por_iter: Candidatos avaliados por iteração (tamanho da amostra
            da vizinhança).
        tenure: Duração (em iterações) de cada entrada na lista tabu.
        p_relocate: Probabilidade de sortear um relocate (vs. swap).
        debug: Ativa prints de progresso.
        debug_intervalo: Frequência de prints de debug (a cada N iterações).
        checar_regras_de_dominio: Aplica verificações extras de domínio.
        usar_ruin_recriate: Se True, ativa a variante híbrida com perturbação.
        max_iters_sem_melhoria: Limiar para acionar o Ruin-and-Recreate.
        ruin_recriate_config: Configuração detalhada do Ruin-and-Recreate.
        operator_metrics: Coletor de métricas de operadores (opcional).
        rng: Gerador de números aleatórios com seed controlada.
        nome_etapa: Rótulo da etapa para registros de métricas.

    Returns:
        ``ResultadoTabu`` com avaliações inicial/final/best e estatísticas
        de movimentos e perturbações.
    """
    aula_por_id = {a.id_aula: a for a in aulas}
    rng_obj: Any = rng if rng is not None else random
    nome_modo, prefixo_log, variante_relocate, variante_swap, variante_ruin = _configurar_modo_tabu(
        usar_ruin_recriate
    )
    etapa_movimentos = nome_etapa or nome_modo

    # ------------------------------------------------------------------
    # Inicialização: estado corrente, best global e lista tabu
    # ------------------------------------------------------------------
    aval_atual = avaliador.avaliar(sol)
    aval_inicial = aval_atual
    best_global = aval_atual
    best_sol = copy.deepcopy(sol)  # snapshot da melhor solução já encontrada

    # Dicionário tabu: TabuKey → iteração em que a proibição expira.
    # Um movimento está ativo se tabu[key] > it_atual.
    tabu: Dict[TabuKey, int] = {}

    def tabu_ativo(key: TabuKey, it: int) -> bool:
        """Retorna True se o movimento identificado por 'key' ainda está proibido."""
        return tabu.get(key, -1) > it

    def tabu_adicionar(key: TabuKey, it: int) -> None:
        """Marca 'key' como tabu pelas próximas 'tenure' iterações."""
        tabu[key] = it + tenure

    # Contadores de métricas
    viz_avaliada = 0  # candidatos avaliados ao longo de toda a busca
    movs_aplicados = 0  # movimentos aceitos e aplicados
    melhoras_best = 0  # vezes que o best global foi atualizado
    ruin_apps = 0  # vezes que o Ruin-and-Recreate foi acionado
    ruin_melhoras_best = 0  # melhorias do best global via perturbação
    iters_sem_melhoria = 0  # contador de iterações consecutivas sem melhoria
    ultimo_ruin_result: Optional[ResultadoRuinRecriate] = None

    if ruin_recriate_config is None:
        ruin_recriate_config = RuinRecriateConfig(
            fracao_ruina=0.10,
            minimo_ruina=1,
            max_tentativas_por_aula=200,
            priorizar_nao_alocadas=True,
            debug=debug,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )

    # ==================================================================
    # Laço principal da Busca Tabu
    # ==================================================================
    for it in range(1, iters + 1):
        # Remove entradas expiradas da lista tabu (manutenção do tabu)
        tabu = {k: exp for k, exp in tabu.items() if exp >= it}

        ids = list(sol.alocacoes.keys())
        if len(ids) < 2:
            break

        # Melhor ação encontrada nesta iteração (minimização da FO)
        melhor_obj = float("inf")
        melhor_acao: Optional[Acao] = None

        # ------------------------------------------------------------------
        # AMOSTRAGEM DA VIZINHANÇA
        # Sorteia 'amostras_por_iter' candidatos de movimento e avalia cada
        # um via aplicação temporária + rollback. Mantém o melhor não-tabu.
        # ------------------------------------------------------------------
        for _ in range(amostras_por_iter):
            viz_avaliada += 1

            if rng_obj.random() < p_relocate:
                # ------ CANDIDATO RELOCATE ------
                # Move uma aula para outro (periodo, recurso) do seu domínio,
                # preservando o professor já atribuído.
                a_id = rng_obj.choice(ids)
                aula = aula_por_id.get(a_id)
                if aula is None:
                    continue

                opcoes_estaticas = doms.get(a_id, [])
                if not opcoes_estaticas:
                    continue

                # Filtragem dinâmica: elimina opções trivialmente inviáveis
                al_atual = sol.alocacoes.get(a_id)
                prof_atual = al_atual.professor if al_atual else None
                opcoes = filtrar_dominio(sol, problema, aula, opcoes_estaticas, prof_atual)
                if not opcoes:
                    continue

                op = rng_obj.choice(opcoes)

                key_volta = _pos_key(sol, a_id)
                if key_volta is None:
                    continue

                alocacao_antes = sol.alocacoes.get(a_id)
                slot_antes, recurso_antes = formatar_alocacao(alocacao_antes)
                inicio_tentativa = time.perf_counter()
                # aplica temporariamente
                estado_ant = _relocate_apply(
                    sol,
                    problema,
                    aula,
                    op,
                    cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )
                duracao_tentativa = time.perf_counter() - inicio_tentativa
                if estado_ant is None:
                    if operator_metrics is not None:
                        operator_metrics.registrar_tentativa(
                            nome_operador=OPERADOR_RELOCATE,
                            variante=variante_relocate,
                            descricao_curta=DESCRICAO_RELOCATE,
                            viavel=False,
                            duracao_s=duracao_tentativa,
                        )
                    continue

                cand = avaliador.avaliar(sol)
                _relocate_rollback(sol, problema, aula, estado_ant)

                if operator_metrics is not None:
                    operator_metrics.registrar_tentativa(
                        nome_operador=OPERADOR_RELOCATE,
                        variante=variante_relocate,
                        descricao_curta=DESCRICAO_RELOCATE,
                        viavel=True,
                        duracao_s=duracao_tentativa,
                        objetivo_antes=aval_atual.objetivo,
                        objetivo_depois=cand.objetivo,
                    )

                # Verificação tabu + critério de aspiração:
                # - Se o movimento é tabu E não supera o best global → rejeita.
                # - Se o movimento é tabu MAS supera o best global → aceita
                #   (aspiração: boas soluções não são bloqueadas pela lista tabu).
                eh_tabu = tabu_ativo(key_volta, it)
                if eh_tabu and cand.objetivo >= best_global.objetivo:
                    continue

                if cand.objetivo < melhor_obj:
                    melhor_obj = cand.objetivo
                    melhor_acao = AcaoRelocate(
                        kind="rel",
                        aula_id=a_id,
                        op=op,
                        key_volta=key_volta,
                        obj=cand.objetivo,
                        objetivo_antes=aval_atual.objetivo,
                        duracao_s=duracao_tentativa,
                        slot_antes=slot_antes,
                        slot_depois=formatar_slot(op.periodo),
                        recurso_antes=recurso_antes,
                        recurso_depois=formatar_recurso(op.recurso),
                    )

            else:
                # ------ CANDIDATO SWAP ------
                # Troca completa de (periodo, recurso) entre duas aulas alocadas.
                a_id, b_id = rng_obj.sample(ids, 2)
                aula_a = aula_por_id.get(a_id)
                aula_b = aula_por_id.get(b_id)
                if aula_a is None or aula_b is None:
                    continue

                key_a = _pos_key(sol, a_id)
                key_b = _pos_key(sol, b_id)
                if key_a is None or key_b is None:
                    continue

                alocacao_a_antes = sol.alocacoes.get(a_id)
                alocacao_b_antes = sol.alocacoes.get(b_id)
                slot_a_antes, recurso_a_antes = formatar_alocacao(alocacao_a_antes)
                slot_b_antes, recurso_b_antes = formatar_alocacao(alocacao_b_antes)
                inicio_tentativa = time.perf_counter()
                # aplica temporariamente
                r = tentar_swap_completo(
                    sol,
                    problema,
                    aula_a,
                    aula_b,
                    cache=cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )
                duracao_tentativa = time.perf_counter() - inicio_tentativa
                if not r.ok:
                    if operator_metrics is not None:
                        operator_metrics.registrar_tentativa(
                            nome_operador=OPERADOR_SWAP,
                            variante=variante_swap,
                            descricao_curta=DESCRICAO_SWAP,
                            viavel=False,
                            duracao_s=duracao_tentativa,
                        )
                    continue

                cand = avaliador.avaliar(sol)

                # rollback (swap de volta)
                back = tentar_swap_completo(
                    sol,
                    problema,
                    aula_a,
                    aula_b,
                    cache=cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )
                if not back.ok:
                    raise RuntimeError("Rollback swap falhou durante avaliação de candidato.")

                duracao_tentativa = time.perf_counter() - inicio_tentativa

                if operator_metrics is not None:
                    operator_metrics.registrar_tentativa(
                        nome_operador=OPERADOR_SWAP,
                        variante=variante_swap,
                        descricao_curta=DESCRICAO_SWAP,
                        viavel=True,
                        duracao_s=duracao_tentativa,
                        objetivo_antes=aval_atual.objetivo,
                        objetivo_depois=cand.objetivo,
                    )

                # Verificação tabu + critério de aspiração (análogo ao relocate):
                # um swap é tabu se qualquer uma das duas chaves de origem estiver
                # ativa. A aspiração libera o swap se ele bate o best global.
                eh_tabu = tabu_ativo(key_a, it) or tabu_ativo(key_b, it)
                if eh_tabu and cand.objetivo >= best_global.objetivo:
                    continue

                if cand.objetivo < melhor_obj:
                    melhor_obj = cand.objetivo
                    melhor_acao = AcaoSwap(
                        kind="swp",
                        aula_a=a_id,
                        aula_b=b_id,
                        key_a=key_a,
                        key_b=key_b,
                        obj=cand.objetivo,
                        objetivo_antes=aval_atual.objetivo,
                        duracao_s=duracao_tentativa,
                        slot_antes=f"{a_id}:{slot_a_antes} | {b_id}:{slot_b_antes}",
                        slot_depois=f"{a_id}:{slot_b_antes} | {b_id}:{slot_a_antes}",
                        recurso_antes=f"{a_id}:{recurso_a_antes} | {b_id}:{recurso_b_antes}",
                        recurso_depois=f"{a_id}:{recurso_b_antes} | {b_id}:{recurso_a_antes}",
                    )
        # Se não houve nenhum candidato viável e não-tabu, encerra a busca.
        # Isso pode ocorrer se a solução for muito pequena ou o tenure muito alto.
        if melhor_acao is None:
            if debug:
                logger.debug(f"{prefixo_log} it={it:03d} sem candidato")
            break

        if melhor_acao.kind == "rel":
            aula = aula_por_id[melhor_acao.aula_id]

            inicio_aplicacao = time.perf_counter()
            estado_ant_real = _relocate_apply(
                sol,
                problema,
                aula,
                melhor_acao.op,
                cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if estado_ant_real is None:
                continue

            movs_aplicados += 1
            aval_atual = avaliador.avaliar(sol)
            duracao_aplicacao = time.perf_counter() - inicio_aplicacao
            tabu_adicionar(melhor_acao.key_volta, it)

            if operator_metrics is not None:
                operator_metrics.registrar_aceite(
                    nome_operador=OPERADOR_RELOCATE,
                    variante=variante_relocate,
                    descricao_curta=DESCRICAO_RELOCATE,
                    duracao_s=duracao_aplicacao,
                    objetivo_antes=melhor_acao.objetivo_antes,
                    objetivo_depois=aval_atual.objetivo,
                    acumular_objetivos=False,
                )
                operator_metrics.registrar_movimento(
                    etapa=etapa_movimentos,
                    iteracao=it,
                    nome_operador=OPERADOR_RELOCATE,
                    variante=variante_relocate,
                    descricao_curta=DESCRICAO_RELOCATE,
                    aula_1=melhor_acao.aula_id,
                    aula_2=None,
                    slot_antes=melhor_acao.slot_antes,
                    slot_depois=melhor_acao.slot_depois,
                    recurso_antes=melhor_acao.recurso_antes,
                    recurso_depois=melhor_acao.recurso_depois,
                    objetivo_antes=melhor_acao.objetivo_antes,
                    objetivo_depois=aval_atual.objetivo,
                    aceito=True,
                    viavel=True,
                    motivo="Melhor relocate da iteracao aplicado pela Tabu Search.",
                    duracao_ms=(melhor_acao.duracao_s + duracao_aplicacao) * 1000.0,
                )

        elif melhor_acao.kind == "swp":
            aula_a = aula_por_id[melhor_acao.aula_a]
            aula_b = aula_por_id[melhor_acao.aula_b]

            inicio_aplicacao = time.perf_counter()
            r = tentar_swap_completo(
                sol,
                problema,
                aula_a,
                aula_b,
                cache=cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if not r.ok:
                continue

            movs_aplicados += 1
            aval_atual = avaliador.avaliar(sol)
            duracao_aplicacao = time.perf_counter() - inicio_aplicacao
            tabu_adicionar(melhor_acao.key_a, it)
            tabu_adicionar(melhor_acao.key_b, it)

            if operator_metrics is not None:
                operator_metrics.registrar_aceite(
                    nome_operador=OPERADOR_SWAP,
                    variante=variante_swap,
                    descricao_curta=DESCRICAO_SWAP,
                    duracao_s=duracao_aplicacao,
                    objetivo_antes=melhor_acao.objetivo_antes,
                    objetivo_depois=aval_atual.objetivo,
                    acumular_objetivos=False,
                )
                operator_metrics.registrar_movimento(
                    etapa=etapa_movimentos,
                    iteracao=it,
                    nome_operador=OPERADOR_SWAP,
                    variante=variante_swap,
                    descricao_curta=DESCRICAO_SWAP,
                    aula_1=melhor_acao.aula_a,
                    aula_2=melhor_acao.aula_b,
                    slot_antes=melhor_acao.slot_antes,
                    slot_depois=melhor_acao.slot_depois,
                    recurso_antes=melhor_acao.recurso_antes,
                    recurso_depois=melhor_acao.recurso_depois,
                    objetivo_antes=melhor_acao.objetivo_antes,
                    objetivo_depois=aval_atual.objetivo,
                    aceito=True,
                    viavel=True,
                    motivo="Melhor swap da iteracao aplicado pela Tabu Search.",
                    duracao_ms=(melhor_acao.duracao_s + duracao_aplicacao) * 1000.0,
                )

        else:
            raise RuntimeError(f"kind inválido em melhor_acao: {melhor_acao.kind}")

        # ------------------------------------------------------------------
        # Atualização do best global e controle de diversificação
        # ------------------------------------------------------------------
        melhorou_best_global = aval_atual.objetivo < best_global.objetivo

        if melhorou_best_global:
            # Nova melhor solução global: atualiza snapshot
            best_global = aval_atual
            best_sol = copy.deepcopy(sol)
            melhoras_best += 1

        if debug and (it == 1 or it % debug_intervalo == 0 or it == iters or melhorou_best_global):
            logger.info(
                f"{prefixo_log} it={it:03d} obj={aval_atual.objetivo:.4f} "
                f"best={best_global.objetivo:.4f} tabu={len(tabu)}"
            )

        if melhorou_best_global:
            iters_sem_melhoria = 0
        else:
            iters_sem_melhoria += 1

        if (
            usar_ruin_recriate
            and max_iters_sem_melhoria > 0
            and iters_sem_melhoria >= max_iters_sem_melhoria
        ):
            # ------------------------------------------------------------------
            # DIVERSIFICAÇÃO: Ruin-and-Recreate (variante híbrida)
            # Acionada quando a busca fica 'max_iters_sem_melhoria' iterações
            # sem melhorar o best global. Perturba a solução para escapar de
            # bacias de atração locais que a lista tabu já não consegue evitar.
            #
            # Após a perturbação:
            #   - A lista tabu é limpa (novas saídas não devem ser bloqueadas).
            #   - O contador iters_sem_melhoria é zerado.
            #   - Se a perturbação melhorou o best global, atualiza-o.
            # ------------------------------------------------------------------
            objetivo_antes_ruin = aval_atual.objetivo
            inicio_ruin = time.perf_counter()
            ultimo_ruin_result = ruin_and_recriate(
                sol=sol,
                problema=problema,
                aulas=aulas,
                doms=doms,
                cache=cache,
                rng=rng_obj,
                config=ruin_recriate_config,
            )
            ruin_apps += 1
            aval_atual = avaliador.avaliar(sol)
            duracao_ruin = time.perf_counter() - inicio_ruin

            if operator_metrics is not None:
                observacoes_ruin = (
                    f"removidas={ultimo_ruin_result.removidas}; "
                    f"reinseridas={ultimo_ruin_result.reinseridas}; "
                    f"fora_final={ultimo_ruin_result.nao_alocadas_depois}"
                )
                operator_metrics.registrar_tentativa(
                    nome_operador=OPERADOR_RUIN,
                    variante=variante_ruin,
                    descricao_curta=DESCRICAO_RUIN,
                    viavel=True,
                    duracao_s=duracao_ruin,
                    objetivo_antes=objetivo_antes_ruin,
                    objetivo_depois=aval_atual.objetivo,
                    observacoes=observacoes_ruin,
                )
                operator_metrics.registrar_aceite(
                    nome_operador=OPERADOR_RUIN,
                    variante=variante_ruin,
                    descricao_curta=DESCRICAO_RUIN,
                    objetivo_antes=objetivo_antes_ruin,
                    objetivo_depois=aval_atual.objetivo,
                    observacoes=observacoes_ruin,
                )
                operator_metrics.registrar_movimento(
                    etapa=etapa_movimentos,
                    iteracao=it,
                    nome_operador=OPERADOR_RUIN,
                    variante=variante_ruin,
                    descricao_curta=DESCRICAO_RUIN,
                    aula_1=f"removidas:{ultimo_ruin_result.removidas}",
                    aula_2=f"reinseridas:{ultimo_ruin_result.reinseridas}",
                    slot_antes=None,
                    slot_depois=None,
                    recurso_antes=None,
                    recurso_depois=None,
                    objetivo_antes=objetivo_antes_ruin,
                    objetivo_depois=aval_atual.objetivo,
                    aceito=True,
                    viavel=True,
                    motivo=observacoes_ruin,
                    duracao_ms=duracao_ruin * 1000.0,
                )

            if aval_atual.objetivo < best_global.objetivo:
                best_global = aval_atual
                best_sol = copy.deepcopy(sol)
                melhoras_best += 1
                ruin_melhoras_best += 1

            iters_sem_melhoria = 0
            tabu.clear()

            if debug:
                logger.info(
                    f"{prefixo_log} it={it:03d} "
                    f"obj={aval_atual.objetivo:.4f} "
                    f"best={best_global.objetivo:.4f} "
                    f"removidas={ultimo_ruin_result.removidas} "
                    f"reinseridas={ultimo_ruin_result.reinseridas} "
                    f"fora={ultimo_ruin_result.nao_alocadas_depois}"
                )

    # ------------------------------------------------------------------
    # Restauração da melhor solução global
    # A busca pode ter terminado em um estado pior que o best global (pois
    # aceita movimentos que pioram a FO para escapar de platôs). Aqui
    # restauramos o snapshot da melhor solução encontrada em toda a trajetória.
    # ------------------------------------------------------------------
    sol.alocacoes = best_sol.alocacoes
    sol.ocupado_recurso = best_sol.ocupado_recurso
    sol.ocupado_professor = best_sol.ocupado_professor
    sol.ocupado_curriculo = best_sol.ocupado_curriculo
    sol.ocupado_curso = best_sol.ocupado_curso

    aval_final = avaliador.avaliar(sol)

    return ResultadoTabu(
        avaliacao_inicial=aval_inicial,
        avaliacao_final=aval_final,
        avaliacao_best_global=best_global,
        modo=nome_modo,
        iters=it,
        vizinhanca_avaliada=viz_avaliada,
        movimentos_aplicados=movs_aplicados,
        melhorias_best_global=melhoras_best,
        ruin_recriate_aplicacoes=ruin_apps,
        ruin_recriate_melhorias_best_global=ruin_melhoras_best,
        ruin_recriate_ultima=ultimo_ruin_result,
    )
