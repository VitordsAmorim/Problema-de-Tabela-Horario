"""
timetable.experiments.pipeline
==============================

Montagem canonica do pipeline de dados do problema.

Historicamente a sequencia ``load_ctt -> expandir_aulas -> dominios ->
construir_cache_hard -> Avaliador`` era remontada a mao em varios pontos
(runner, scripts de analise), cada um com sua propria copia
dos pesos default. Este modulo centraliza essa montagem em uma unica
funcao, ``montar_contexto``, que devolve um :class:`ContextoPipeline`
imutavel na estrutura (os objetos internos continuam mutaveis, como o
``Avaliador``).

Uso tipico::

    from timetable.experiments.pipeline import montar_contexto

    ctx = montar_contexto(Path("data/instances/toy_UFES.ctt"))
    resc = construir_solucao("guloso_restricao_mrv_lcv", ctx.problema,
                             ctx.aulas, ctx.doms, cache=ctx.cache,
                             avaliador=ctx.avaliador, rng=rng)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios
from timetable.evaluation.avaliador import Avaliador
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.parsing.parser_ctt import load_ctt

# Pesos default das soft constraints, usados quando a instancia nao define
# a secao PESOS. Fonte unica: runner, app e scripts importam daqui.
PESOS_SOFT_PADRAO: Dict[str, float] = {
    "estabilidade_sala": 2.0,
    "janelas_professor": 1.0,
    "estabilidade_horario": 3.0,
    "compactacao_curriculo": 1.0,
    "optativas_turno": 1.0,
    "sobrecarga_professor": 1.0,  # antes implícito no combinador; valor preservado
}


@dataclass
class ContextoPipeline:
    """
    Bundle com todos os objetos da montagem do pipeline para UMA instancia.

    Attributes
    ----------
    problema : Problema
        Instancia parseada (``load_ctt``).
    aulas : list[Aula]
        Aulas expandidas (uma por encontro semanal).
    doms : dict[str, list[Timeslot]]
        Dominio estatico de cada aula.
    cache : HardCache
        Estruturas pre-processadas das restricoes hard.
    avaliador : Avaliador
        Avaliador da FO configurado com ``pesos_soft`` e a variante de
        janelas escolhida.
    pesos_soft : dict[str, float]
        Pesos efetivos das soft constraints (da instancia ou padrao).
    """

    problema: Any
    aulas: List[Any]
    doms: Dict[str, Any]
    cache: Any
    avaliador: Avaliador
    pesos_soft: Dict[str, float]


def montar_contexto(
    caminho_instancia: Path | str,
    *,
    variante_janelas: str = "v3",
    pesos_soft: Optional[Dict[str, float]] = None,
    debug: bool = False,
) -> ContextoPipeline:
    """
    Monta o pipeline canonico para uma instancia.

    Parameters
    ----------
    caminho_instancia : Path | str
        Caminho do arquivo ``.ctt``/``.txt`` da instancia.
    variante_janelas : str
        Variante da soft ``janelas_professor`` (producao usa apenas "v3").
    pesos_soft : dict[str, float], optional
        Pesos das soft constraints. ``None`` (default) = usa os pesos
        declarados na instancia; se a instancia nao declara,
        cai em :data:`PESOS_SOFT_PADRAO`.
    debug : bool
        Repassa o modo verboso ao parser (``load_ctt``).

    Returns
    -------
    ContextoPipeline
        Bundle pronto para construtivos e solvers.
    """
    problema = load_ctt(Path(caminho_instancia), debug=debug)
    aulas = expandir_aulas(problema)
    doms = dominios(problema, aulas)
    cache = construir_cache_hard(problema)

    pesos_efetivos = pesos_soft if pesos_soft else (problema.pesos_soft or PESOS_SOFT_PADRAO)

    avaliador = Avaliador(
        problema,
        aulas,
        cache_hard=cache,
        pesos_soft=pesos_efetivos,
        variante_janelas=variante_janelas,
    )
    return ContextoPipeline(
        problema=problema,
        aulas=aulas,
        doms=doms,
        cache=cache,
        avaliador=avaliador,
        pesos_soft=pesos_efetivos,
    )
