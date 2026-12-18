"""
timetable.solver.alns.ufes.reparos.soft
=============================

Reparos soft-específicos: reinserem cada aula a reinserir na posição VIÁVEL que
minimiza o custo de UMA restrição soft-alvo (desempate pela FO).

Projeto (mesmo espírito dos destrutivos dedicados):

- **Viabilidade primeiro:** só entram posições hard-viáveis (via o mesmo
  ``listar_candidatos`` usado pelos demais reparos). Se uma aula não tem posição
  viável, permanece não alocada (como nos outros reparos).
- **Critério de escolha:** entre as posições viáveis, escolhe a de menor custo
  ponderado da soft-alvo; empate é resolvido pela FO total (``avaliar_soft`` já
  devolve a FO no 1º elemento). Assim, melhora a soft-alvo sem piorar a FO
  desnecessariamente.
- **Ordem de inserção:** aulas "mais difíceis" primeiro (menos posições
  viáveis), reutiliza o ``ordenar_aulas`` dos demais reparos.
- **Sem dependência circular:** os utilitários de candidatura/ordenação são
  recebidos por injeção (parâmetros ``listar_candidatos`` / ``ordenar_aulas``),
  de modo que este módulo não importa ``timetable.solver.alns.ufes.algoritmo``.

Uso típico: pareado com o destrutivo da mesma soft (ex.: ``sobrecarga_professor_destroy``
+ ``sobrecarga_professor_repair``), formando um movimento "conserta esta soft".
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Sequence, Tuple

from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Solucao


def _repair_por_soft(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, Any],
    avaliador: Any,
    cache: Any,
    checar_regras_de_dominio: bool,
    nome_soft: str,
    listar_candidatos: Callable[..., List[Tuple[Any, str]]],
    ordenar_aulas: Callable[..., List[Aula]],
) -> List[str]:
    """
    Núcleo compartilhado: reinsere cada aula a reinserir na posição viável de menor
    custo da soft ``nome_soft`` (desempate pela FO). Retorna as ids inseridas.
    """
    inseridas: List[str] = []

    for aula in ordenar_aulas(ids_aulas_a_reinserir, aula_por_id, doms):
        if sol.esta_alocada(aula.id_aula):
            continue

        candidatos = listar_candidatos(
            sol=sol,
            problema=problema,
            aula=aula,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not candidatos:
            continue

        melhor: Tuple[Any, str] | None = None
        melhor_chave: Tuple[float, float] | None = None
        incremental = getattr(avaliador, "insercao_incremental", None)
        for op, professor in candidatos:
            if incremental is not None:
                # Para esta posição, obtenho as seis contagens da grade após a inserção.
                # Aplico os pesos para comparar tanto a parcela escolhida como a FO.
                penalidades = incremental.penalidades_insercao(
                    sol, aula, op.periodo, op.recurso, professor
                )
                custos = {nome: float(valor) * float(avaliador.pesos_soft[nome])
                          for nome, valor in penalidades.items()}
                total = 0.0
                for custo in custos.values():
                    total += custo
            else:
                alocar(sol, problema, aula, op.periodo, op.recurso, professor)
                try:
                    total, custos, _, _ = avaliador.avaliar_soft(sol)
                finally:
                    desalocar(sol, problema, aula)
            # Primeiro favoreço a posição de menor custo no critério deste reparo.
            # Se duas posições empatam nesse critério, escolho a de menor FO total.
            chave = (float(custos.get(nome_soft, 0.0)), float(total))
            if melhor_chave is None or chave < melhor_chave:
                melhor_chave = chave
                melhor = (op, professor)

        if melhor is None:
            continue
        op, professor = melhor
        alocar(sol, problema, aula, op.periodo, op.recurso, professor)
        inseridas.append(aula.id_aula)

    return inseridas


def repair_sobrecarga_professor(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, Any],
    avaliador: Any,
    cache: Any,
    checar_regras_de_dominio: bool,
    listar_candidatos: Callable[..., List[Tuple[Any, str]]],
    ordenar_aulas: Callable[..., List[Aula]],
) -> List[str]:
    """Reinsere minimizando a soft ``sobrecarga_professor`` (dupla jornada,
    noturno→matutino). Desempate pela FO."""
    return _repair_por_soft(
        sol=sol,
        problema=problema,
        ids_aulas_a_reinserir=ids_aulas_a_reinserir,
        aula_por_id=aula_por_id,
        doms=doms,
        avaliador=avaliador,
        cache=cache,
        checar_regras_de_dominio=checar_regras_de_dominio,
        nome_soft="sobrecarga_professor",
        listar_candidatos=listar_candidatos,
        ordenar_aulas=ordenar_aulas,
    )


def repair_compactacao_curriculo(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, Any],
    avaliador: Any,
    cache: Any,
    checar_regras_de_dominio: bool,
    listar_candidatos: Callable[..., List[Tuple[Any, str]]],
    ordenar_aulas: Callable[..., List[Aula]],
) -> List[str]:
    """Reinsere minimizando a soft ``compactacao_curriculo`` (aulas isoladas no
    dia dentro do currículo). Desempate pela FO."""
    return _repair_por_soft(
        sol=sol,
        problema=problema,
        ids_aulas_a_reinserir=ids_aulas_a_reinserir,
        aula_por_id=aula_por_id,
        doms=doms,
        avaliador=avaliador,
        cache=cache,
        checar_regras_de_dominio=checar_regras_de_dominio,
        nome_soft="compactacao_curriculo",
        listar_candidatos=listar_candidatos,
        ordenar_aulas=ordenar_aulas,
    )


def repair_janelas_professor(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, Any],
    avaliador: Any,
    cache: Any,
    checar_regras_de_dominio: bool,
    listar_candidatos: Callable[..., List[Tuple[Any, str]]],
    ordenar_aulas: Callable[..., List[Aula]],
) -> List[str]:
    """Reinsere minimizando a soft ``janelas_professor`` (períodos vagos entre
    aulas consecutivas do professor no mesmo dia; zero/uma aula custa zero).
    Escolhe o menor custo total dessa componente entre posições viáveis,
    com desempate pela FO. Pode preencher uma lacuna interna. Espelho do
    ``janelas_professor_destroy``."""
    return _repair_por_soft(
        sol=sol,
        problema=problema,
        ids_aulas_a_reinserir=ids_aulas_a_reinserir,
        aula_por_id=aula_por_id,
        doms=doms,
        avaliador=avaliador,
        cache=cache,
        checar_regras_de_dominio=checar_regras_de_dominio,
        nome_soft="janelas_professor",
        listar_candidatos=listar_candidatos,
        ordenar_aulas=ordenar_aulas,
    )


def repair_optativas_turno(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, Any],
    avaliador: Any,
    cache: Any,
    checar_regras_de_dominio: bool,
    listar_candidatos: Callable[..., List[Tuple[Any, str]]],
    ordenar_aulas: Callable[..., List[Aula]],
) -> List[str]:
    """Reinsere minimizando a soft ``optativas_turno`` (disciplina apenas
    optativa alocada fora do turno preferido do currículo optativo). Prefere,
    entre as posições viáveis, um período dentro do turno do currículo;
    desempate pela FO. Espelho, no reparo, do ``optativas_turno_destroy``."""
    return _repair_por_soft(
        sol=sol,
        problema=problema,
        ids_aulas_a_reinserir=ids_aulas_a_reinserir,
        aula_por_id=aula_por_id,
        doms=doms,
        avaliador=avaliador,
        cache=cache,
        checar_regras_de_dominio=checar_regras_de_dominio,
        nome_soft="optativas_turno",
        listar_candidatos=listar_candidatos,
        ordenar_aulas=ordenar_aulas,
    )
