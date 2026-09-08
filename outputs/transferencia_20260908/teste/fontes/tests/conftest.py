"""
Configuração compartilhada da suíte de testes.

Fixtures de montagem do pipeline sobre a instância toy_UFES (pequena e
rápida), usadas pelos testes de sanidade e de regressão.

Execução:
    pytest                          # suíte completa (asserts robustos)
    PYTHONHASHSEED=0 pytest        # inclui asserts bit-a-bit da regressão
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

# Garante que a raiz do repositório está no sys.path mesmo sem instalação
# do pacote (pip install -e .).
RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

DIR_INSTANCIAS = RAIZ / "data" / "instances"
INSTANCIA_TOY = DIR_INSTANCIAS / "toy_UFES.ctt"

# Pesos default usados quando a instância não define PESOS (mesmos do runner).
PESOS_SOFT_DEFAULT = {
    "estabilidade_sala": 2.0,
    "janelas_professor": 1.0,
    "estabilidade_horario": 3.0,
    "compactacao_curriculo": 1.0,
    "optativas_turno": 1.0,
}


@pytest.fixture(scope="session")
def ctx_toy():
    """Pipeline montado sobre a toy_UFES: problema, aulas, domínios, cache, avaliador."""
    from timetable.constraints.hard_preprocess import construir_cache_hard
    from timetable.domain.dominio import dominios
    from timetable.evaluation.avaliador import Avaliador
    from timetable.expansion.expandir_aulas import expandir_aulas
    from timetable.parsing.parser_ctt import load_ctt

    problema = load_ctt(str(INSTANCIA_TOY))
    aulas = expandir_aulas(problema)
    doms = dominios(problema, aulas)
    cache = construir_cache_hard(problema)
    pesos = problema.pesos_soft or PESOS_SOFT_DEFAULT
    avaliador = Avaliador(
        problema, aulas, cache_hard=cache, pesos_soft=pesos, variante_janelas="v3"
    )
    return {
        "problema": problema,
        "aulas": aulas,
        "doms": doms,
        "cache": cache,
        "avaliador": avaliador,
    }


@pytest.fixture()
def solucao_construtivo_toy(ctx_toy):
    """Solução do construtivo guloso MRV/LCV com seed fixa (7)."""
    from timetable.solver.construtivo import (
        construir_solucao_guloso_restricao_mrv_lcv,
    )

    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=ctx_toy["problema"],
        aulas=ctx_toy["aulas"],
        doms=ctx_toy["doms"],
        cache=ctx_toy["cache"],
        avaliador=ctx_toy["avaliador"],
        rng=random.Random(7),
    )
    return resc
