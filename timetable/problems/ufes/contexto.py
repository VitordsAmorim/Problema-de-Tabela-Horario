"""Montagem do contexto UFES compartilhado pela construção, busca e avaliação."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from timetable.problems.ufes.constraints.hard_preprocess import HardCache, construir_cache_hard
from timetable.problems.ufes.domain.dominio import Timeslot, dominios
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos, validar_pesos
from timetable.problems.ufes.expansion.expandir_aulas import expandir_aulas
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.parsing.parser_ctt import load_ctt


@dataclass
class ContextoPipeline:
    """Dados de uma instância, com os domínios e os índices usados pelo avaliador."""

    problema: Problema
    aulas: list[Aula]
    doms: dict[str, list[Timeslot]]
    cache: HardCache
    avaliador: Avaliador
    pesos_soft: dict[str, float]
    perfil_pesos: dict = field(default_factory=dict)


def montar_contexto(
    caminho_instancia: Path | str,
    *,
    variante_janelas: str = "periodos_vagos",
    pesos_soft: dict[str, float] | None = None,
    debug: bool = False,
    perfil_pesos: dict | None = None,
) -> ContextoPipeline:
    """Prepara a instância com o mesmo perfil de pesos no problema e no avaliador.

    Usa o perfil fornecido ou carrega config/ufes/pesos_soft.toml. Pesos passados
    em memória substituem o perfil completo e têm sua origem registrada no contexto.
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
