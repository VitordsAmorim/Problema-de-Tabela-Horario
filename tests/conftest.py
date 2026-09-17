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

DIR_INSTANCIAS = RAIZ / "data" / "instances" / "ufes"
INSTANCIA_TOY = DIR_INSTANCIAS / "toy_UFES.ctt"

@pytest.fixture(scope="session")
def ctx_toy():
    """Pipeline montado sobre a toy_UFES: problema, aulas, domínios, cache, avaliador."""
    from timetable.problems.ufes.contexto import montar_contexto
    ctx = montar_contexto(INSTANCIA_TOY)
    return {"problema": ctx.problema, "aulas": ctx.aulas, "doms": ctx.doms,
            "cache": ctx.cache, "avaliador": ctx.avaliador}



@pytest.fixture()
def solucao_construtivo_toy(ctx_toy):
    """Solução do construtivo guloso MRV/LCV com seed fixa (7)."""
    from timetable.solver.construtivos.ufes.construtivo import (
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
