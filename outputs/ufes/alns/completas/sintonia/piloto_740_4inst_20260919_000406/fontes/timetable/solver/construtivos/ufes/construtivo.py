from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

if TYPE_CHECKING:
    from timetable.visualization.snapshots import SnapshotCollector

from timetable.problems.ufes.constraints.hard_checks import violacoes_hard
from timetable.problems.ufes.constraints.hard_preprocess import HardCache, construir_cache_hard
from timetable.solver.construtivos.ufes.explosao import calcular_max_profundidade, tentar_explosao
from timetable.problems.ufes.domain.dominio import Timeslot
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.construtivos.ufes.candidatos import candidatos_ordenados
from timetable.utils.operator_metrics import (
    OperatorMetricsCollector,
    formatar_recurso,
    formatar_slot,
)

OPERADOR_INSERCAO = "insercao"
VARIANTE_INSERCAO = "mrv_lcv"
DESCRICAO_INSERCAO = (
    "Insere uma aula escolhida por MRV dinamico com candidato selecionado por LCV aproximado."
)


@dataclass
class FalhaAlocacao:
    id_aula: str
    tentativas: int
    motivo_exemplo: Optional[str] = None


@dataclass
class ResultadoConstrutivo:
    solucao: Solucao
    falhas: List[FalhaAlocacao]
    # Métricas do mecanismo de reparo por cadeia de ejeção (explosão).
    # n_explosoes_tentadas : nº de vezes em que tentar_explosao() foi acionada.
    # n_explosoes_sucesso  : nº de vezes em que a cadeia terminou alocando a aula.
    n_explosoes_tentadas: int = 0
    n_explosoes_sucesso: int = 0


def _contar_opcoes_distintas(cands: List[Tuple[Timeslot, str]]) -> int:
    """
    Conta opcoes (periodo,recurso) distintas; ignora duplicidade por professor.
    """
    return len({(op.periodo.dia, op.periodo.horario, op.recurso.codigo) for op, _ in cands})


def _contar_opcoes_cpp_mrv(
    sol: Solucao,
    aula: Aula,
    opcoes: List[Timeslot],
    horarios_por_dia: int,
) -> int:
    """
    Conta opções disponíveis no estilo C++ (construtor_ic):
    verifica recurso + currículo obrigatório + curso, mas NÃO professor.

    No C++, `contaQtdTimeSlotsDisponiveis` marca a disciplina como
    mais ou menos restrita sem considerar a disponibilidade do professor.
    O professor é verificado apenas na hora da alocação efetiva.

    Usar este count no MRV de fo_gulosa_cpp reproduz a ordenação do C++
    e evita deadlocks causados pela diferença de ordenação.
    """
    slots_livres: set = set()
    t_ocupado_recurso = sol.ocupado_recurso
    t_ocupado_curriculo = sol.ocupado_curriculo
    t_ocupado_curso = getattr(sol, "ocupado_curso", {})
    # Todos os currículos da aula (consistente com operacoes.py)
    currs_efetivos = aula.curriculos

    for op in opcoes:
        t = op.periodo.id_global(horarios_por_dia)

        if (t, op.recurso.codigo) in t_ocupado_recurso:
            continue
        if any((t, cur) in t_ocupado_curriculo for cur in currs_efetivos):
            continue
        if (t, aula.codigo_curso) in t_ocupado_curso:
            continue

        slots_livres.add((op.periodo.dia, op.periodo.horario, op.recurso.codigo))

    return len(slots_livres)


def _conflita_lcv(
    aula_a: Aula,
    op_a: Timeslot,
    prof_a: str,
    aula_b: Aula,
    op_b: Timeslot,
    prof_b: str,
) -> bool:
    """
    Aproximacao de LCV: conta eliminacoes por conflito em mesmo periodo.
    """
    if op_a.periodo.dia != op_b.periodo.dia or op_a.periodo.horario != op_b.periodo.horario:
        return False
    if op_a.recurso.codigo == op_b.recurso.codigo:
        return True
    if prof_a == prof_b:
        return True
    if aula_a.codigo_curso == aula_b.codigo_curso:
        return True
    if set(aula_a.curriculos) & set(aula_b.curriculos):
        return True
    return False


def _escolher_candidato_lcv(
    *,
    aula_escolhida: Aula,
    candidatos_validos: List[Tuple[Timeslot, str]],
    validos_por_aula: Dict[str, List[Tuple[Timeslot, str]]],
    aula_por_id: Dict[str, Aula],
) -> Tuple[Timeslot, str]:
    """
    Escolhe o candidato com menor impacto estimado sobre os dominios restantes.
    """
    melhor_cand = candidatos_validos[0]
    melhor_impacto = float("inf")

    for op, prof in candidatos_validos:
        impacto = 0
        for outro_id, outros in validos_por_aula.items():
            if outro_id == aula_escolhida.id_aula:
                continue
            aula_outro = aula_por_id[outro_id]
            for op2, prof2 in outros:
                if _conflita_lcv(aula_escolhida, op, prof, aula_outro, op2, prof2):
                    impacto += 1

        chave = (op.periodo.horario, op.periodo.dia, op.recurso.codigo, prof)
        chave_melhor = (
            melhor_cand[0].periodo.horario,
            melhor_cand[0].periodo.dia,
            melhor_cand[0].recurso.codigo,
            melhor_cand[1],
        )
        if impacto < melhor_impacto or (impacto == melhor_impacto and chave < chave_melhor):
            melhor_impacto = impacto
            melhor_cand = (op, prof)

    return melhor_cand


def construir_solucao_guloso_restricao_mrv_lcv(
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    *,
    cache: Optional[HardCache] = None,
    avaliador: Optional[Any] = None,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    rng: Optional[random.Random] = None,
    explosao_config: Optional[Dict[str, Any]] = None,
) -> ResultadoConstrutivo:
    """
    Construtivo guloso orientado por restricao (MRV + LCV).

    A cada iteracao:
      - recalcula candidatos validos de cada aula nao alocada;
      - escolhe a proxima aula por MRV dinamico (dominio mais restrito);
      - escolhe o candidato por LCV aproximado (menor impacto nos dominios
        das aulas pendentes).

    Greedy sobre VIABILIDADE (conflito com dominios remanescentes),
    nao sobre a FO soft. Totalmente deterministico: sem uso de rng.
    """
    sol = Solucao()
    if cache is None:
        cache = construir_cache_hard(problema)

    # Explosão (ejection chain repair)
    _cfg_exp = explosao_config or {}
    _explosao_ativada = _cfg_exp.get("ativada", False)
    _max_profundidade_exp = calcular_max_profundidade(_cfg_exp, len(aulas))
    _rng_exp = rng if rng is not None else random.Random()

    # Contadores do mecanismo de explosão (reportados em ResultadoConstrutivo).
    n_explosoes_tentadas = 0
    n_explosoes_sucesso = 0

    aula_por_id = {a.id_aula: a for a in aulas}
    ordem_original = {a.id_aula: i for i, a in enumerate(aulas)}
    ids_pendentes = [a.id_aula for a in aulas]

    tentativas_por_aula: Dict[str, int] = {a.id_aula: 0 for a in aulas}
    primeiro_motivo_por_aula: Dict[str, Optional[str]] = {a.id_aula: None for a in aulas}
    falhas: List[FalhaAlocacao] = []
    ids_falha = set()
    iteracao_construtivo = 0

    while ids_pendentes:
        validos_por_aula: Dict[str, List[Tuple[Timeslot, str]]] = {}
        opcoes_validas_por_aula: Dict[str, int] = {}
        proximos_pendentes: List[str] = []
        reiniciar_varredura = False

        for id_aula in ids_pendentes:
            aula = aula_por_id[id_aula]
            opcoes = doms.get(id_aula, [])

            if not opcoes:
                if id_aula not in ids_falha:
                    ids_falha.add(id_aula)
                    falhas.append(
                        FalhaAlocacao(
                            id_aula=id_aula,
                            tentativas=tentativas_por_aula[id_aula],
                            motivo_exemplo="Dominio vazio",
                        )
                    )
                continue

            candidatos = candidatos_ordenados(problema, aula, opcoes)
            candidatos_validos: List[Tuple[Timeslot, str]] = []

            for op, prof in candidatos:
                inicio_tentativa = time.perf_counter()
                tentativas_por_aula[id_aula] += 1
                erros = violacoes_hard(
                    sol=sol,
                    problema=problema,
                    aula=aula,
                    periodo=op.periodo,
                    recurso=op.recurso,
                    professor=prof,
                    cache=cache,
                    checar_regras_de_dominio=True,
                )
                duracao_tentativa = time.perf_counter() - inicio_tentativa

                if operator_metrics is not None:
                    operator_metrics.registrar_tentativa(
                        nome_operador=OPERADOR_INSERCAO,
                        variante=VARIANTE_INSERCAO,
                        descricao_curta=DESCRICAO_INSERCAO,
                        viavel=not erros,
                        duracao_s=duracao_tentativa,
                    )
                if not erros:
                    candidatos_validos.append((op, prof))
                elif primeiro_motivo_por_aula[id_aula] is None:
                    primeiro_motivo_por_aula[id_aula] = erros[0]

            if not candidatos_validos:
                if _explosao_ativada and id_aula not in ids_falha:
                    n_explosoes_tentadas += 1
                    if tentar_explosao(
                        aula,
                        aula_por_id,
                        sol,
                        doms,
                        problema,
                        _rng_exp,
                        _max_profundidade_exp,
                    ):
                        n_explosoes_sucesso += 1
                        reiniciar_varredura = True
                        break  # a explosão invalida TODOS os candidatos já calculados
                if id_aula not in ids_falha:
                    ids_falha.add(id_aula)
                    falhas.append(
                        FalhaAlocacao(
                            id_aula=id_aula,
                            tentativas=tentativas_por_aula[id_aula],
                            motivo_exemplo=primeiro_motivo_por_aula[id_aula],
                        )
                    )
                continue

            validos_por_aula[id_aula] = candidatos_validos
            opcoes_validas_por_aula[id_aula] = _contar_opcoes_distintas(candidatos_validos)
            proximos_pendentes.append(id_aula)

        if reiniciar_varredura:
            ids_pendentes = [
                i for i in ids_pendentes if not sol.esta_alocada(i) and i not in ids_falha
            ]
            continue
        ids_pendentes = proximos_pendentes
        if not ids_pendentes:
            break

        id_escolhida = min(
            ids_pendentes,
            key=lambda id_a: (
                opcoes_validas_por_aula[id_a],
                -len(aula_por_id[id_a].curriculos),
                -aula_por_id[id_a].alunos,
                ordem_original[id_a],
            ),
        )
        aula_escolhida = aula_por_id[id_escolhida]
        candidatos_validos = validos_por_aula[id_escolhida]

        op_escolhida, prof_escolhido = _escolher_candidato_lcv(
            aula_escolhida=aula_escolhida,
            candidatos_validos=candidatos_validos,
            validos_por_aula=validos_por_aula,
            aula_por_id=aula_por_id,
        )

        iteracao_construtivo += 1
        objetivo_antes = None
        objetivo_depois = None
        observacao_objetivo = None

        if avaliador is not None:
            objetivo_antes = avaliador.avaliar_soft(sol)[0]
            observacao_objetivo = "FO medida em solucao parcial durante o construtivo."

        inicio_aceite = time.perf_counter()
        alocar(
            sol=sol,
            problema=problema,
            aula=aula_escolhida,
            periodo=op_escolhida.periodo,
            recurso=op_escolhida.recurso,
            professor=prof_escolhido,
        )
        duracao_aceite = time.perf_counter() - inicio_aceite

        if avaliador is not None:
            objetivo_depois = avaliador.avaliar_soft(sol)[0]

        if operator_metrics is not None:
            operator_metrics.registrar_aceite(
                nome_operador=OPERADOR_INSERCAO,
                variante=VARIANTE_INSERCAO,
                descricao_curta=DESCRICAO_INSERCAO,
                duracao_s=duracao_aceite,
                objetivo_antes=objetivo_antes,
                objetivo_depois=objetivo_depois,
                acumular_objetivos=True,
                observacoes=observacao_objetivo,
            )
            operator_metrics.registrar_movimento(
                etapa="construtivo",
                iteracao=iteracao_construtivo,
                nome_operador=OPERADOR_INSERCAO,
                variante=VARIANTE_INSERCAO,
                descricao_curta=DESCRICAO_INSERCAO,
                aula_1=aula_escolhida.id_aula,
                aula_2=None,
                slot_antes=None,
                slot_depois=formatar_slot(op_escolhida.periodo),
                recurso_antes=None,
                recurso_depois=formatar_recurso(op_escolhida.recurso),
                objetivo_antes=objetivo_antes,
                objetivo_depois=objetivo_depois,
                aceito=True,
                viavel=True,
                motivo="Insercao aceita pelo construtivo guloso_restricao_mrv_lcv.",
                duracao_ms=duracao_aceite * 1000.0,
            )

        ids_pendentes.remove(id_escolhida)

    return ResultadoConstrutivo(
        solucao=sol,
        falhas=falhas,
        n_explosoes_tentadas=n_explosoes_tentadas,
        n_explosoes_sucesso=n_explosoes_sucesso,
    )


# ======================================================================
# Construtivos variantes (2, 3 e 4)
#
# Os três construtivos abaixo compartilham a mesma lógica de ordenação
# MRV dinâmica e de filtragem hard do construtivo original. A diferença
# está exclusivamente na estratégia de seleção do candidato final:
#
#   Construtivo 2 (aleatorio),   escolha aleatória entre os viáveis.
#   Construtivo 3 (fo_guloso):   escolha pelo menor impacto na FO.
#   Construtivo 4 (fo_elite):    escolha aleatória dentro da elite da FO.
#
# O construtivo original (guloso_restricao_mrv_lcv) é mantido intacto
# como baseline e referência experimental.
# ======================================================================


# ----------------------------------------------------------------------
# Constantes de identificação para rastreamento de métricas
# ----------------------------------------------------------------------

VARIANTE_ALEATORIO = "mrv_aleatorio"
VARIANTE_FO_GULOSO = "mrv_fo_gulosa_cpp"
VARIANTE_FO_ELITE = "mrv_fo_elite"

DESCRICAO_ALEATORIO = (
    "Insere aula escolhida por MRV dinâmico com candidato aleatório entre os viáveis."
)
DESCRICAO_FO_GULOSO = (
    "Insere aula escolhida por MRV dinâmico com candidato de menor impacto na FO soft."
    " Equivalente ao construtor_ic (C++)."
)
DESCRICAO_FO_ELITE = (
    "Insere aula escolhida por MRV dinâmico com candidato aleatório dentro da elite de menor FO."
)


# ----------------------------------------------------------------------
# Estratégias de seleção de candidato
# ----------------------------------------------------------------------


def _selecionar_candidato_aleatorio(
    candidatos_validos: List[Tuple[Timeslot, str]],
    *,
    rng: random.Random,
) -> Tuple[Timeslot, str]:
    """
    Estratégia de seleção aleatória uniforme (Construtivo 2).

    Escolhe uniformemente entre todos os candidatos viáveis. Caso haja
    apenas um candidato, ele é retornado diretamente sem chamar o rng.

    Args:
        candidatos_validos: Lista de pares (opção, professor) que passaram
            pelas verificações de restrições hard.
        rng: Instância de ``random.Random`` com seed controlada.

    Returns:
        Um par (opção, professor) selecionado uniformemente.
    """
    if len(candidatos_validos) == 1:
        return candidatos_validos[0]
    return rng.choice(candidatos_validos)


def _selecionar_candidato_menor_fo(
    candidatos_validos: List[Tuple[Timeslot, str]],
    *,
    aula: Aula,
    sol: Solucao,
    problema: Problema,
    avaliador: Any,
    rng: random.Random,
) -> Tuple[Timeslot, str]:
    """
    Estratégia de menor impacto na FO com desempate aleatório (Construtivo 3).

    Para cada candidato viável, realiza uma avaliação incremental:

        1. Aloca temporariamente a aula no candidato;
        2. Avalia a FO soft da solução parcial resultante;
        3. Desaloca (rollback completo);
        4. Compara o delta da FO.

    Ao final, seleciona o candidato cujo impacto na FO é mínimo. Em caso
    de empate numérico (diferença < 1e-9), desempata aleatoriamente entre
    todos os empatados.

    Nota sobre custo computacional:
        A avaliação é O(|candidatos| × custo_avaliador). Para instâncias
        grandes com muitos candidatos, pode ser mais custosa que o LCV.
        A versão prioriza correção e clareza sobre eficiência.

    Args:
        candidatos_validos: Lista de pares (opção, professor) viáveis.
        aula: Aula sendo posicionada.
        sol: Solução parcial atual. Modificada temporariamente e restaurada
            ao estado original ao final de cada tentativa.
        problema: Instância do problema.
        avaliador: Avaliador da FO (reutiliza a infraestrutura do projeto).
        rng: Instância de ``random.Random`` com seed controlada.

    Returns:
        O par (opção, professor) com menor impacto na FO soft.
    """
    melhor_objetivo: float = float("inf")
    empatados: List[Tuple[Timeslot, str]] = []

    for op, prof in candidatos_validos:
        # Avaliação incremental: alocar → avaliar → desalocar (rollback)
        alocar(sol, problema, aula, op.periodo, op.recurso, prof)
        objetivo = avaliador.avaliar_soft(sol)[0]
        desalocar(sol, problema, aula)

        if objetivo < melhor_objetivo - 1e-9:
            # Novo melhor: reinicia lista de empatados
            melhor_objetivo = objetivo
            empatados = [(op, prof)]
        elif abs(objetivo - melhor_objetivo) <= 1e-9:
            # Empate numérico: adiciona à lista
            empatados.append((op, prof))

    # Um único melhor: retorna diretamente; vários: desempata aleatoriamente
    if len(empatados) == 1:
        return empatados[0]
    return rng.choice(empatados)


def _selecionar_candidato_elite(
    candidatos_validos: List[Tuple[Timeslot, str]],
    *,
    aula: Aula,
    sol: Solucao,
    problema: Problema,
    avaliador: Any,
    rng: random.Random,
    percentual_elite: float,
) -> Tuple[Timeslot, str]:
    """
    Estratégia de seleção aleatória dentro dos melhores candidatos (Construtivo 4).

    Combina avaliação pela FO (como no Construtivo 3) com aleatoriedade
    controlada (como no Construtivo 2):

        1. Avalia o impacto na FO para cada candidato viável;
        2. Ordena candidatos do melhor para o pior impacto (índice original
           como desempate para garantir ordem estável e reprodutibilidade);
        3. Recorta os top ``percentual_elite`` como conjunto elite;
        4. Seleciona aleatoriamente dentro da elite.

    Garantia de borda:
        O conjunto elite sempre contém pelo menos 1 candidato, mesmo quando
        ``percentual_elite`` é muito pequeno ou há poucos candidatos.

    Relação com os outros construtivos:
        - ``percentual_elite = 1.0``: equivale ao Construtivo 2 (totalmente
          aleatório sobre todos os viáveis).
        - ``percentual_elite → 0``: converge para o Construtivo 3 (escolha
          determinística do melhor).

    Args:
        candidatos_validos: Lista de pares (opção, professor) viáveis.
        aula: Aula sendo posicionada.
        sol: Solução parcial atual (modificada e restaurada por avaliação).
        problema: Instância do problema.
        avaliador: Avaliador da FO.
        rng: Instância de ``random.Random`` com seed controlada.
        percentual_elite: Fração de candidatos considerada elite (0 < p ≤ 1).

    Returns:
        Um par (opção, professor) escolhido aleatoriamente dentro da elite.
    """
    # Avalia todos os candidatos; índice original garante ordenação estável
    avaliados: List[Tuple[float, int, Timeslot, str]] = []

    for idx, (op, prof) in enumerate(candidatos_validos):
        alocar(sol, problema, aula, op.periodo, op.recurso, prof)
        objetivo = avaliador.avaliar_soft(sol)[0]
        desalocar(sol, problema, aula)
        avaliados.append((objetivo, idx, op, prof))

    # Ordena do menor impacto (melhor) para o maior; desempate por idx original
    avaliados.sort(key=lambda item: (item[0], item[1]))

    # Calcula tamanho do grupo elite (mínimo 1 candidato garantido)
    n_elite = max(1, int(len(avaliados) * percentual_elite))
    elite = [(op, prof) for _, _, op, prof in avaliados[:n_elite]]

    return rng.choice(elite)


# ----------------------------------------------------------------------
# Laço MRV compartilhado para os construtivos variantes (2, 3 e 4)
# ----------------------------------------------------------------------


def _construir_solucao_variante(
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    *,
    cache: Optional[HardCache] = None,
    avaliador: Optional[Any] = None,
    rng: Optional[random.Random] = None,
    variante: str,
    descricao_variante: str,
    percentual_elite: float = 0.5,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    snapshot_collector: Optional["SnapshotCollector"] = None,
    mrv_sem_professor: bool = False,
    explosao_config: Optional[Dict[str, Any]] = None,
) -> ResultadoConstrutivo:
    """
    Construtivo genérico com MRV dinâmico e estratégia de seleção parametrizada.

    Esta função implementa o laço principal compartilhado pelos Construtivos 2,
    3 e 4. A ordenação das aulas (MRV dinâmico) e a filtragem de candidatos
    viáveis (verificações hard) são idênticas ao construtivo guloso_restricao_mrv_lcv. A
    diferença reside exclusivamente na estratégia de seleção do candidato final,
    controlada pelo parâmetro ``variante``.

    Fluxo de cada iteração do laço:

        **Fase 1, Filtragem de candidatos (idêntica ao original):**
            Para cada aula pendente, expande os pares (opção × professor) e
            aplica ``violacoes_hard`` para identificar candidatos viáveis.
            Aulas sem candidatos viáveis são registradas como falha.

        **Fase 2, Seleção da aula por MRV dinâmico (idêntica ao original):**
            A próxima aula a ser posicionada é aquela com o menor número de
            opções viáveis distintas (domínio mais restrito). Desempates
            seguem: maior número de currículos → maior turma → ordem original.

        **Fase 3, Seleção do candidato (varia por variante):**
            - ``mrv_aleatorio`` : seleção aleatória uniforme entre viáveis.
            - ``mrv_fo_guloso`` : candidato de menor impacto na FO soft.
            - ``mrv_fo_elite``  : aleatório dentro dos top ``percentual_elite``.

        **Fase 4, Alocação e métricas:**
            Aloca a aula no candidato escolhido e registra métricas se
            ``operator_metrics`` for fornecido.

    Args:
        problema: Instância do problema de timetabling.
        aulas: Lista expandida de aulas a serem alocadas.
        doms: Dicionário de domínios estáticos por ``id_aula``.
        cache: Cache de restrições hard pré-computadas. Se None, reconstrói.
        avaliador: Avaliador da FO. Obrigatório para fo_guloso e fo_elite.
        rng: Gerador de números aleatórios com seed controlada. Se None, cria
            uma nova instância sem seed (não reprodutível).
        variante: Identificador da estratégia de seleção.
        descricao_variante: Descrição textual para registros de métricas.
        percentual_elite: Fração de elite para ``mrv_fo_elite`` (padrão 0.5).
        operator_metrics: Coletor de métricas de operadores (opcional).
        debug: Se True, imprime linhas de depuração por iteração.
        checar_regras_de_dominio: Aplica verificações extras de domínio.

    Returns:
        ``ResultadoConstrutivo`` contendo a solução parcial/completa e a lista
        de falhas de alocação.
    """
    sol = Solucao()
    if cache is None:
        cache = construir_cache_hard(problema)
    if rng is None:
        rng = random.Random()

    # Explosão (ejection chain repair)
    _cfg_exp = explosao_config or {}
    _explosao_ativada = _cfg_exp.get("ativada", False)
    _max_profundidade_exp = calcular_max_profundidade(_cfg_exp, len(aulas))

    # Contadores do mecanismo de explosão (reportados em ResultadoConstrutivo).
    n_explosoes_tentadas = 0
    n_explosoes_sucesso = 0

    aula_por_id: Dict[str, Aula] = {a.id_aula: a for a in aulas}
    ordem_original: Dict[str, int] = {a.id_aula: i for i, a in enumerate(aulas)}
    ids_pendentes: List[str] = [a.id_aula for a in aulas]

    tentativas_por_aula: Dict[str, int] = {a.id_aula: 0 for a in aulas}
    primeiro_motivo_por_aula: Dict[str, Optional[str]] = {a.id_aula: None for a in aulas}
    falhas: List[FalhaAlocacao] = []
    ids_falha: set = set()
    iteracao_construtivo = 0

    while ids_pendentes:
        # ------------------------------------------------------------------
        # FASE 1: Filtragem de candidatos viáveis para cada aula pendente
        # Idêntica ao construtivo guloso_restricao_mrv_lcv.
        # ------------------------------------------------------------------
        validos_por_aula: Dict[str, List[Tuple[Timeslot, str]]] = {}
        opcoes_validas_por_aula: Dict[str, int] = {}
        proximos_pendentes: List[str] = []
        reiniciar_varredura = False

        for id_aula in ids_pendentes:
            aula = aula_por_id[id_aula]
            opcoes = doms.get(id_aula, [])

            if not opcoes:
                if id_aula not in ids_falha:
                    ids_falha.add(id_aula)
                    falhas.append(
                        FalhaAlocacao(
                            id_aula=id_aula,
                            tentativas=tentativas_por_aula[id_aula],
                            motivo_exemplo="Domínio vazio",
                        )
                    )
                continue

            candidatos = candidatos_ordenados(problema, aula, opcoes)
            candidatos_validos: List[Tuple[Timeslot, str]] = []

            for op, prof in candidatos:
                inicio_tentativa = time.perf_counter()
                tentativas_por_aula[id_aula] += 1
                erros = violacoes_hard(
                    sol=sol,
                    problema=problema,
                    aula=aula,
                    periodo=op.periodo,
                    recurso=op.recurso,
                    professor=prof,
                    cache=cache,
                    checar_regras_de_dominio=True,
                )
                duracao_tentativa = time.perf_counter() - inicio_tentativa

                if operator_metrics is not None:
                    operator_metrics.registrar_tentativa(
                        nome_operador=OPERADOR_INSERCAO,
                        variante=variante,
                        descricao_curta=descricao_variante,
                        viavel=not erros,
                        duracao_s=duracao_tentativa,
                    )
                if not erros:
                    candidatos_validos.append((op, prof))
                elif primeiro_motivo_por_aula[id_aula] is None:
                    primeiro_motivo_por_aula[id_aula] = erros[0]

            if not candidatos_validos:
                if _explosao_ativada and id_aula not in ids_falha:
                    n_explosoes_tentadas += 1
                    if tentar_explosao(
                        aula,
                        aula_por_id,
                        sol,
                        doms,
                        problema,
                        rng,
                        _max_profundidade_exp,
                    ):
                        n_explosoes_sucesso += 1
                        reiniciar_varredura = True
                        break  # a explosão invalida TODOS os candidatos já calculados
                if id_aula not in ids_falha:
                    ids_falha.add(id_aula)
                    falhas.append(
                        FalhaAlocacao(
                            id_aula=id_aula,
                            tentativas=tentativas_por_aula[id_aula],
                            motivo_exemplo=primeiro_motivo_por_aula[id_aula],
                        )
                    )
                continue

            validos_por_aula[id_aula] = candidatos_validos

            if mrv_sem_professor:
                # MRV no estilo C++: conta (periodo, recurso) disponíveis ignorando
                # a disponibilidade do professor, igual ao construtor_ic.
                opcoes_validas_por_aula[id_aula] = _contar_opcoes_cpp_mrv(
                    sol, aula, doms.get(id_aula, []), problema.horarios_por_dia
                )
            else:
                opcoes_validas_por_aula[id_aula] = _contar_opcoes_distintas(candidatos_validos)

            proximos_pendentes.append(id_aula)

        if reiniciar_varredura:
            ids_pendentes = [
                i for i in ids_pendentes if not sol.esta_alocada(i) and i not in ids_falha
            ]
            continue
        ids_pendentes = proximos_pendentes
        if not ids_pendentes:
            break

        # ------------------------------------------------------------------
        # FASE 2: Seleção da próxima aula por MRV dinâmico
        # Critério principal: domínio mais restrito (menos opções viáveis).
        # Desempates: maior nº de currículos → maior turma → ordem original.
        # Idêntica ao construtivo guloso_restricao_mrv_lcv.
        # ------------------------------------------------------------------
        id_escolhida = min(
            ids_pendentes,
            key=lambda id_a: (
                opcoes_validas_por_aula[id_a],
                -len(aula_por_id[id_a].curriculos),
                -aula_por_id[id_a].alunos,
                ordem_original[id_a],
            ),
        )
        aula_escolhida = aula_por_id[id_escolhida]
        candidatos_validos = validos_por_aula[id_escolhida]

        # ------------------------------------------------------------------
        # FASE 3: Seleção do candidato conforme a estratégia da variante
        # Esta é a única fase que difere entre os construtivos 2, 3 e 4.
        # ------------------------------------------------------------------
        if variante == VARIANTE_ALEATORIO:
            op_escolhida, prof_escolhido = _selecionar_candidato_aleatorio(
                candidatos_validos,
                rng=rng,
            )
        elif variante == VARIANTE_FO_GULOSO:
            op_escolhida, prof_escolhido = _selecionar_candidato_menor_fo(
                candidatos_validos,
                aula=aula_escolhida,
                sol=sol,
                problema=problema,
                avaliador=avaliador,
                rng=rng,
            )
        elif variante == VARIANTE_FO_ELITE:
            op_escolhida, prof_escolhido = _selecionar_candidato_elite(
                candidatos_validos,
                aula=aula_escolhida,
                sol=sol,
                problema=problema,
                avaliador=avaliador,
                rng=rng,
                percentual_elite=percentual_elite,
            )
        else:
            raise ValueError(f"Variante desconhecida: '{variante}'.")

        # ------------------------------------------------------------------
        # FASE 4: Alocação definitiva e registro de métricas
        # ------------------------------------------------------------------
        iteracao_construtivo += 1

        # ---------- snapshot (zero overhead quando None) ----------
        if snapshot_collector is not None:
            from timetable.visualization.snapshots import (
                AlocacaoSnapshot,
                AulaRestante,
                CandidatoEscolhido,
                FalhaSnapshot,
                StepConstrucao,
            )

            restantes_ordenadas = sorted(
                [id_a for id_a in ids_pendentes if id_a != id_escolhida],
                key=lambda id_a: (opcoes_validas_por_aula.get(id_a, 0), id_a),
            )
            snapshot_collector.registrar(
                StepConstrucao(
                    iteracao=iteracao_construtivo,
                    id_aula_atual=id_escolhida,
                    codigo_curso_atual=aula_escolhida.codigo_curso,
                    curriculos_aula_atual=list(getattr(aula_escolhida, "curriculos", [])),
                    candidato_escolhido=CandidatoEscolhido(
                        dia=op_escolhida.periodo.dia,
                        horario=op_escolhida.periodo.horario,
                        recurso=op_escolhida.recurso.codigo,
                        professor=prof_escolhido,
                        impacto_lcv=0,  # variantes FO/aleatório não usam LCV
                    ),
                    candidatos_validos_count=len(candidatos_validos),
                    dominio_total_aula=len(doms.get(id_escolhida, [])),
                    aulas_restantes=[
                        AulaRestante(
                            id_aula=id_a,
                            codigo_curso=aula_por_id[id_a].codigo_curso,
                            opcoes_validas=opcoes_validas_por_aula.get(id_a, 0),
                            dominio_total=len(doms.get(id_a, [])),
                        )
                        for id_a in restantes_ordenadas
                    ],
                    alocacoes_atuais=[
                        AlocacaoSnapshot(
                            id_aula=id_al,
                            codigo_curso=aula_por_id[id_al].codigo_curso,
                            dia=al.periodo.dia,
                            horario=al.periodo.horario,
                            recurso=al.recurso.codigo,
                            professor=al.professor,
                            curriculos=list(getattr(aula_por_id[id_al], "curriculos", [])),
                        )
                        for id_al, al in sol.alocacoes.items()
                        if id_al in aula_por_id
                    ],
                    total_alocadas=sol.total_alocadas(),
                    total_restantes=len(restantes_ordenadas),
                    falhas_ate_agora=[
                        FalhaSnapshot(
                            id_aula=id_f,
                            codigo_curso=(
                                aula_por_id[id_f].codigo_curso if id_f in aula_por_id else id_f
                            ),
                        )
                        for id_f in ids_falha
                    ],
                )
            )
        # ----------------------------------------------------------

        # Avaliação do objetivo antes da alocação (métricas, solução parcial)
        objetivo_antes: Optional[float] = None
        objetivo_depois: Optional[float] = None
        if avaliador is not None:
            objetivo_antes = avaliador.avaliar_soft(sol)[0]

        inicio_aceite = time.perf_counter()
        alocar(
            sol=sol,
            problema=problema,
            aula=aula_escolhida,
            periodo=op_escolhida.periodo,
            recurso=op_escolhida.recurso,
            professor=prof_escolhido,
        )
        duracao_aceite = time.perf_counter() - inicio_aceite

        if avaliador is not None:
            objetivo_depois = avaliador.avaliar_soft(sol)[0]

        if operator_metrics is not None:
            operator_metrics.registrar_aceite(
                nome_operador=OPERADOR_INSERCAO,
                variante=variante,
                descricao_curta=descricao_variante,
                duracao_s=duracao_aceite,
                objetivo_antes=objetivo_antes,
                objetivo_depois=objetivo_depois,
                acumular_objetivos=True,
                observacoes="FO medida em solução parcial durante o construtivo.",
            )
            operator_metrics.registrar_movimento(
                etapa="construtivo",
                iteracao=iteracao_construtivo,
                nome_operador=OPERADOR_INSERCAO,
                variante=variante,
                descricao_curta=descricao_variante,
                aula_1=aula_escolhida.id_aula,
                aula_2=None,
                slot_antes=None,
                slot_depois=formatar_slot(op_escolhida.periodo),
                recurso_antes=None,
                recurso_depois=formatar_recurso(op_escolhida.recurso),
                objetivo_antes=objetivo_antes,
                objetivo_depois=objetivo_depois,
                aceito=True,
                viavel=True,
                motivo=f"Inserção aceita pelo construtivo variante '{variante}'.",
                duracao_ms=duracao_aceite * 1000.0,
            )

        ids_pendentes.remove(id_escolhida)

    return ResultadoConstrutivo(
        solucao=sol,
        falhas=falhas,
        n_explosoes_tentadas=n_explosoes_tentadas,
        n_explosoes_sucesso=n_explosoes_sucesso,
    )


# ======================================================================
# Funções públicas: wrappers por construtivo
# ======================================================================


def construir_solucao_aleatoria(
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    *,
    cache: Optional[HardCache] = None,
    avaliador: Optional[Any] = None,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    rng: Optional[random.Random] = None,
    explosao_config: Optional[Dict[str, Any]] = None,
) -> ResultadoConstrutivo:
    """
    Construtivo 2, MRV dinâmico com seleção aleatória entre candidatos viáveis.

    Mantém exatamente a mesma ordenação de aulas do construtivo guloso_restricao_mrv_lcv
    (MRV dinâmico) e a mesma filtragem de candidatos (verificações hard). A única
    diferença está na escolha do candidato final: em vez do LCV aproximado, sorteia
    uniformemente entre todos os candidatos que passaram nas restrições hard.

    Comportamento:
        - Se há apenas 1 candidato viável, ele é usado diretamente (sem chamar rng).
        - Com N candidatos viáveis, escolhe 1 uniformemente (cada um com prob. 1/N).

    Uso experimental:
        Permite múltiplas execuções com seeds diferentes para estimar a variabilidade
        natural da qualidade construtiva, servindo como baseline estocástico para
        comparação com o guloso determinístico e os construtivos baseados na FO.

    Args:
        problema: Instância do problema de timetabling.
        aulas: Lista expandida de aulas a serem alocadas.
        doms: Dicionário de domínios estáticos por ``id_aula``.
        cache: Cache de restrições hard pré-computadas.
        avaliador: Avaliador da FO (opcional; usado apenas para métricas).
        operator_metrics: Coletor de métricas de operadores (opcional).
        rng: Gerador de números aleatórios com seed controlada.
        debug: Ativa prints de depuração por iteração.
        checar_regras_de_dominio: Aplica verificações extras de domínio.

    Returns:
        ``ResultadoConstrutivo`` com solução e lista de falhas.
    """
    return _construir_solucao_variante(
        problema,
        aulas,
        doms,
        cache=cache,
        avaliador=avaliador,
        rng=rng,
        variante=VARIANTE_ALEATORIO,
        descricao_variante=DESCRICAO_ALEATORIO,
        operator_metrics=operator_metrics,
        explosao_config=explosao_config,
    )


def construir_solucao_fo_gulosa_cpp(
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    *,
    cache: Optional[HardCache] = None,
    avaliador: Any,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    rng: Optional[random.Random] = None,
    snapshot_collector: Optional["SnapshotCollector"] = None,
    explosao_config: Optional[Dict[str, Any]] = None,
) -> ResultadoConstrutivo:
    """
    Construtivo 3, MRV dinâmico com seleção pelo menor impacto na FO soft.

    Para cada aula selecionada por MRV, avalia o impacto de cada candidato viável
    na função objetivo parcial via avaliação incremental (alocar → avaliar → desalocar)
    e escolhe o de menor impacto. Em caso de empate numérico, desempata aleatoriamente
    com seed controlada.

    Diferença em relação ao construtivo guloso_restricao_mrv_lcv (LCV):
        - O LCV aproximado estima conflitos com outras aulas pendentes olhando
          para o domínio dos vizinhos. Ele não mede a FO diretamente.
        - Este construtivo mede o impacto real na FO soft, capturando penalidades
          de janelas de professor, estabilidade de sala, compactação de currículo etc.
        - A ordenação das aulas (MRV) é idêntica nos dois casos.

    Custo computacional:
        O(|candidatos| × custo_avaliador) por aula alocada. Mais custoso que o LCV
        para instâncias grandes, mas semanticamente mais preciso em relação à FO.

    Args:
        avaliador: Avaliador da FO, obrigatório para esta variante.
        (demais parâmetros: ver ``construir_solucao_aleatoria``.)

    Returns:
        ``ResultadoConstrutivo`` com solução e lista de falhas.
    """
    return _construir_solucao_variante(
        problema,
        aulas,
        doms,
        cache=cache,
        avaliador=avaliador,
        rng=rng,
        variante=VARIANTE_FO_GULOSO,
        descricao_variante=DESCRICAO_FO_GULOSO,
        operator_metrics=operator_metrics,
        snapshot_collector=snapshot_collector,
        explosao_config=explosao_config,
    )


def construir_solucao_fo_elite(
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    *,
    cache: Optional[HardCache] = None,
    avaliador: Any,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    rng: Optional[random.Random] = None,
    percentual_elite: float = 0.5,
    explosao_config: Optional[Dict[str, Any]] = None,
) -> ResultadoConstrutivo:
    """
    Construtivo 4, MRV dinâmico com seleção aleatória dentro da elite pela FO.

    Combina a avaliação pela FO do Construtivo 3 com a aleatoriedade controlada
    do Construtivo 2: avalia todos os candidatos viáveis, ordena pelo impacto na FO
    e, em seguida, sorteia aleatoriamente dentro do subconjunto elite (os
    ``percentual_elite`` × 100% melhores).

    Motivação:
        Balancear diversificação (exploração do espaço de soluções) e intensificação
        (escolha de bons candidatos). Útil para gerar múltiplas soluções iniciais
        diversas e de boa qualidade, por exemplo em esquemas multi-start.

    Relação com os outros construtivos:
        - ``percentual_elite = 1.0`` → equivale ao Construtivo 2 (totalmente aleatório).
        - ``percentual_elite → 0`` → converge para o Construtivo 3 (totalmente guloso).
        - ``percentual_elite = 0.5`` (padrão) → balanceia os dois extremos.

    Parâmetro controlado pelo cli.py:
        ``--elite 0.5``  (passado como ``percentual_elite``)

    Args:
        avaliador: Avaliador da FO, obrigatório para esta variante.
        percentual_elite: Fração do conjunto de candidatos considerada elite
            (padrão: 0.5). Deve estar em (0, 1]. Pelo menos 1 candidato é
            sempre garantido.
        (demais parâmetros: ver ``construir_solucao_aleatoria``.)

    Returns:
        ``ResultadoConstrutivo`` com solução e lista de falhas.
    """
    return _construir_solucao_variante(
        problema,
        aulas,
        doms,
        cache=cache,
        avaliador=avaliador,
        rng=rng,
        variante=VARIANTE_FO_ELITE,
        descricao_variante=DESCRICAO_FO_ELITE,
        percentual_elite=percentual_elite,
        operator_metrics=operator_metrics,
        explosao_config=explosao_config,
    )


# ======================================================================
# Dispatcher: seleciona e executa o construtivo pelo nome
# ======================================================================

# Mapeamento de nomes aceitos (incluindo apelidos provisórios)
CONSTRUTIVOS_DISPONIVEIS: Dict[str, str] = {
    # Construtivo 1, guloso orientado por restrição (MRV + LCV deterministico)
    "guloso_restricao_mrv_lcv": "guloso_restricao_mrv_lcv",
    "aleatorio": VARIANTE_ALEATORIO,  # Construtivo 2, MRV + aleatório
    "fo_gulosa_cpp": VARIANTE_FO_GULOSO,  # Construtivo 3, MRV + menor FO (equiv. C++; Python puro)
    "fo_gulosa": VARIANTE_FO_GULOSO,  # alias sem o sufixo _cpp (mesmo construtivo)
    "fo_elite": VARIANTE_FO_ELITE,  # Construtivo 4, MRV + elite FO
    # Apelidos legados para compatibilidade
    "guloso": "guloso_restricao_mrv_lcv",  # apelido antigo
    "construtivo2": VARIANTE_ALEATORIO,
    "construtivo3": VARIANTE_FO_GULOSO,
    "construtivo4": VARIANTE_FO_ELITE,
}


def construir_solucao(
    nome_construtivo: str,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    *,
    cache: Optional[HardCache] = None,
    avaliador: Optional[Any] = None,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    rng: Optional[random.Random] = None,
    percentual_elite: float = 0.5,
    snapshot_collector: Optional["SnapshotCollector"] = None,
    explosao_config: Optional[Dict[str, Any]] = None,
) -> ResultadoConstrutivo:
    """
    Dispatcher: seleciona e executa o construtivo pelo nome.

    Ponto de entrada unificado para todos os construtivos. Permite que o
    ``cli.py`` escolha o algoritmo construtivo por nome, sem conhecer os
    detalhes de cada implementação.

    Nomes aceitos:
        - ``"guloso_restricao_mrv_lcv"`` : Construtivo 1, guloso orientado por restrição
                                           (MRV dinâmico + LCV aproximado, determinístico).
        - ``"aleatorio"``                : Construtivo 2, MRV + seleção aleatória entre viáveis.
        - ``"fo_gulosa_cpp"``            : Construtivo 3, MRV + candidato de menor impacto
                                           na FO (equivalente ao construtor_ic C++).
        - ``"fo_elite"``                 : Construtivo 4, MRV + aleatório dentro da elite da FO.
        - ``"guloso"``                   : Apelido legado para ``"guloso_restricao_mrv_lcv"``.
        - ``"construtivo2"``             : Apelido para ``"aleatorio"``.
        - ``"construtivo3"``             : Apelido para ``"fo_gulosa_cpp"``.
        - ``"construtivo4"``             : Apelido para ``"fo_elite"``.

    Args:
        nome_construtivo: Nome (ou apelido) do construtivo a executar.
        problema: Instância do problema de timetabling.
        aulas: Lista expandida de aulas.
        doms: Dicionário de domínios estáticos.
        cache: Cache de restrições hard pré-computadas.
        avaliador: Avaliador da FO. Obrigatório para fo_guloso e fo_elite.
        operator_metrics: Coletor de métricas (opcional).
        rng: Gerador de números aleatórios com seed controlada.
        percentual_elite: Fração de elite para o Construtivo 4 (padrão: 0.5).
        debug: Ativa prints de depuração.
        checar_regras_de_dominio: Aplica verificações extras de domínio.

    Returns:
        ``ResultadoConstrutivo`` com solução e lista de falhas.

    Raises:
        ValueError: Se ``nome_construtivo`` não corresponder a nenhum disponível.
    """
    variante = CONSTRUTIVOS_DISPONIVEIS.get(nome_construtivo)
    if variante is None:
        disponiveis = ", ".join(f'"{k}"' for k in sorted(CONSTRUTIVOS_DISPONIVEIS))
        raise ValueError(
            f"Construtivo desconhecido: '{nome_construtivo}'. Opções disponíveis: {disponiveis}."
        )

    if variante == "guloso_restricao_mrv_lcv":
        return construir_solucao_guloso_restricao_mrv_lcv(
            problema,
            aulas,
            doms,
            cache=cache,
            avaliador=avaliador,
            operator_metrics=operator_metrics,
            rng=rng,
            explosao_config=explosao_config,
        )

    if variante == VARIANTE_ALEATORIO:
        return construir_solucao_aleatoria(
            problema,
            aulas,
            doms,
            cache=cache,
            avaliador=avaliador,
            operator_metrics=operator_metrics,
            rng=rng,
            explosao_config=explosao_config,
        )

    if variante == VARIANTE_FO_GULOSO:
        return construir_solucao_fo_gulosa_cpp(
            problema,
            aulas,
            doms,
            cache=cache,
            avaliador=avaliador,
            operator_metrics=operator_metrics,
            rng=rng,
            snapshot_collector=snapshot_collector,
            explosao_config=explosao_config,
        )

    if variante == VARIANTE_FO_ELITE:
        return construir_solucao_fo_elite(
            problema,
            aulas,
            doms,
            cache=cache,
            avaliador=avaliador,
            operator_metrics=operator_metrics,
            rng=rng,
            percentual_elite=percentual_elite,
            explosao_config=explosao_config,
        )

    # Caminho nunca deveria ser atingido dado o CONSTRUTIVOS_DISPONIVEIS
    raise RuntimeError(f"Variante interna não tratada: '{variante}'.")
