"""
timetable.solver.ruin_recriate
==============================

Operador de "ruin & recreate" usado como mecanismo de diversificacao na
Busca Tabu hibrida (ver timetable.solver.tabu_search) e tambem chamavel
de forma standalone.

Remove uma fracao (fracao_ruina) das aulas alocadas - possivelmente
guiada por criterios de pior soft - e tenta reinseri-las usando o mesmo
ordenamento de candidatos do construtivo. Devolve um ResultadoRuinRecriate
com contadores uteis para analise.
"""
from __future__ import annotations

import logging

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from timetable.constraints.hard_checks import violacoes_hard
from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import OpcaoAlocacao, filtrar_dominio
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Solucao
from timetable.solver.candidatos import candidatos_ordenados


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RuinRecriateConfig:
    fracao_ruina: float = 0.10
    minimo_ruina: int = 1
    max_tentativas_por_aula: Optional[int] = None
    priorizar_nao_alocadas: bool = True
    debug: bool = False
    checar_regras_de_dominio: bool = True


@dataclass(frozen=True)
class ResultadoRuinRecriate:
    removidas: int
    reinseridas: int
    nao_alocadas_antes: int
    nao_alocadas_depois: int
    aulas_removidas: Tuple[str, ...]
    aulas_reinseridas: Tuple[str, ...]
    aulas_fora_final: Tuple[str, ...]


def _ordem_mrv(
    aulas: Sequence[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
) -> List[Aula]:
    return sorted(
        aulas,
        key=lambda a: (len(doms.get(a.id_aula, [])), -len(a.curriculos), -a.alunos),
    )


def _tentar_alocar_aula(
    *,
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    max_tentativas: Optional[int],
    checar_regras_de_dominio: bool,
) -> bool:
    opcoes_estaticas = doms.get(aula.id_aula, [])
    if not opcoes_estaticas:
        return False

    # Filtragem dinâmica: elimina opções trivialmente inviáveis
    # (sem professor, pois a aula ainda não está alocada)
    opcoes = filtrar_dominio(sol, problema, aula, opcoes_estaticas)
    if not opcoes:
        return False

    tentativas = 0
    for op, prof in candidatos_ordenados(problema, aula, opcoes, priorizar_turnos=False):
        tentativas += 1
        if max_tentativas is not None and tentativas > max_tentativas:
            break

        erros = violacoes_hard(
            sol=sol,
            problema=problema,
            aula=aula,
            slot=op.slot,
            recurso=op.recurso,
            professor=prof,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not erros:
            alocar(sol, problema, aula, op.slot, op.recurso, prof)
            return True

    return False


def ruin_and_recriate(
    *,
    sol: Solucao,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    rng: Optional[random.Random] = None,
    config: Optional[RuinRecriateConfig] = None,
) -> ResultadoRuinRecriate:
    """
    Aplica uma etapa de Ruin-and-Recriate sobre a solução atual.

    Estratégia:
    1) Ruína: remove uma fração das aulas atualmente alocadas.
    2) Recriação: tenta alocar novamente, priorizando aulas não alocadas.
    """
    if config is None:
        config = RuinRecriateConfig()
    rng_obj: Any = rng if rng is not None else random

    aula_por_id: Dict[str, Aula] = {a.id_aula: a for a in aulas}
    ids_todas: Set[str] = set(aula_por_id.keys())
    ids_alocadas_antes: Set[str] = set(sol.alocacoes.keys())
    ids_nao_alocadas_antes: Set[str] = ids_todas - ids_alocadas_antes

    qtd_alocadas = len(ids_alocadas_antes)
    qtd_ruina = int(round(qtd_alocadas * config.fracao_ruina))
    qtd_ruina = max(0, qtd_ruina)
    if qtd_alocadas > 0:
        qtd_ruina = max(config.minimo_ruina, qtd_ruina)
    qtd_ruina = min(qtd_ruina, qtd_alocadas)

    ids_alocadas_lista = list(ids_alocadas_antes)
    rng_obj.shuffle(ids_alocadas_lista)
    ids_removidas = ids_alocadas_lista[:qtd_ruina]

    for id_aula in ids_removidas:
        aula = aula_por_id.get(id_aula)
        if aula is not None:
            desalocar(sol, problema, aula)

    ids_nao_alocadas_agora = ids_todas - set(sol.alocacoes.keys())

    candidatos_reconstrucao: List[Aula] = []
    if config.priorizar_nao_alocadas:
        candidatos_reconstrucao.extend(
            _ordem_mrv(
                [aula_por_id[i] for i in ids_nao_alocadas_agora if i in aula_por_id],
                doms,
            )
        )
    else:
        candidatos_reconstrucao.extend(
            _ordem_mrv(
                [aula_por_id[i] for i in ids_removidas if i in aula_por_id],
                doms,
            )
        )

    # Garante que toda removida também tenha chance de voltar.
    ids_ja_listadas = {a.id_aula for a in candidatos_reconstrucao}
    faltantes = [
        aula_por_id[i]
        for i in ids_removidas
        if i in aula_por_id and i not in ids_ja_listadas
    ]
    candidatos_reconstrucao.extend(_ordem_mrv(faltantes, doms))

    ids_reinseridas: List[str] = []
    for aula in candidatos_reconstrucao:
        if sol.esta_alocada(aula.id_aula):
            continue
        ok = _tentar_alocar_aula(
            sol=sol,
            problema=problema,
            aula=aula,
            doms=doms,
            cache=cache,
            max_tentativas=config.max_tentativas_por_aula,
            checar_regras_de_dominio=config.checar_regras_de_dominio,
        )
        if ok:
            ids_reinseridas.append(aula.id_aula)

    ids_fora_final = sorted(ids_todas - set(sol.alocacoes.keys()))

    if config.debug:
        logger.info(
            "[RUIN_RECRIATE] "
            f"removidas={len(ids_removidas)} "
            f"reinseridas={len(ids_reinseridas)} "
            f"nao_alocadas_antes={len(ids_nao_alocadas_antes)} "
            f"nao_alocadas_depois={len(ids_fora_final)}"
        )

    return ResultadoRuinRecriate(
        removidas=len(ids_removidas),
        reinseridas=len(ids_reinseridas),
        nao_alocadas_antes=len(ids_nao_alocadas_antes),
        nao_alocadas_depois=len(ids_fora_final),
        aulas_removidas=tuple(ids_removidas),
        aulas_reinseridas=tuple(ids_reinseridas),
        aulas_fora_final=tuple(ids_fora_final),
    )
