"""
timetable.problems.ufes.contexto
==============================

Montagem canonica do pipeline de dados do problema.

Historicamente a sequencia ``load_ctt -> expandir_aulas -> dominios ->
construir_cache_hard -> Avaliador`` era remontada a mao em varios pontos
(runner, scripts de analise), cada um com sua propria copia
dos pesos. Este módulo exige um perfil explícito e centraliza a montagem em uma única
funcao, ``montar_contexto``, que devolve um :class:`ContextoPipeline`
imutavel na estrutura (os objetos internos continuam mutaveis, como o
``Avaliador``).

Uso tipico::

    from timetable.problems.ufes.contexto import montar_contexto

    ctx = montar_contexto(Path("data/instances/toy_UFES.ctt"))
    resc = construir_solucao("guloso_restricao_mrv_lcv", ctx.problema,
                             ctx.aulas, ctx.doms, cache=ctx.cache,
                             avaliador=ctx.avaliador, rng=rng)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from timetable.problems.ufes.constraints.hard_preprocess import construir_cache_hard
from timetable.problems.ufes.domain.dominio import dominios
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.expansion.expandir_aulas import expandir_aulas
from timetable.problems.ufes.parsing.parser_ctt import load_ctt

from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos, validar_pesos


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
        Pesos efetivos do perfil obrigatório congelado para esta execução.
    """

    problema: Any
    aulas: List[Any]
    doms: Dict[str, Any]
    cache: Any
    avaliador: Avaliador
    pesos_soft: Dict[str, float]
    perfil_pesos: dict = field(default_factory=dict)


def montar_contexto(
    caminho_instancia: Path | str,
    *,
    variante_janelas: str = "periodos_vagos",
    pesos_soft: Optional[Dict[str, float]] = None,
    debug: bool = False,
    perfil_pesos: Optional[dict] = None,
) -> ContextoPipeline:
    """
    Monta o pipeline canonico para uma instancia.

    Parameters
    ----------
    caminho_instancia : Path | str
        Caminho do arquivo ``.ctt``/``.txt`` da instancia.
    variante_janelas : str
        Variante da soft ``janelas_professor`` (producao usa apenas "periodos_vagos").
    pesos_soft : dict[str, float], optional
        Pesos das soft constraints. ``None`` (default) = usa os pesos
        do perfil obrigatório config/pesos_soft.toml. A instância é só registro.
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

    perfil = perfil_pesos if perfil_pesos is not None else carregar_perfil_pesos()
    pesos_efetivos = validar_pesos(perfil["pesos_soft"])
    if pesos_soft is not None:
        # Uso explícito em experimentos sintéticos; nunca mescla ou completa pesos.
        pesos_efetivos = validar_pesos(pesos_soft)
        perfil = {"arquivo": "explícito em memória", "pesos_soft": pesos_efetivos}
    # O solver também consulta Problema.pesos_soft: deve ver a mesma fonte efetiva.
    problema.pesos_soft = dict(pesos_efetivos)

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
        perfil_pesos=perfil,
    )
