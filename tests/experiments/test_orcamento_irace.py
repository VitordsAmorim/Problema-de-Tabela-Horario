"""Cronologia do diagnóstico de orçamento, sem executar irace nem ALNS."""
from datetime import datetime

import pytest

from scripts.analises.analisar_orcamento_irace import ler_lotes

pytestmark = pytest.mark.rapido

LOG = """# 2026-09-20 00:00:02 -03: Iteration 1 of 1
# 2026-09-20 00:00:03 -03: Launch race
|x| 1| 2| 1| 100| 2|00:00:05|NA|NA|NA|
|x| 2| 2| 1| 90| 4|00:00:07|NA|NA|NA|
# 2026-09-20 00:00:16 -03: Elite configurations
# 2026-09-20 00:00:16 -03: End of iteration 1
# Iteration: 2
# 2026-09-20 00:00:17 -03: Starting post-selection:
|.| 1| 2| 1| 100| 0|00:00:00|NA|NA|NA|
|x| 3| 2| 1| 85| 2|00:00:06|NA|NA|NA|
# 2026-09-20 00:00:24 -03: Elite configurations
"""


def test_pos_selecao_soma_orcamento_sem_recontar_casos_reutilizados():
    inicio = datetime.fromisoformat("2026-09-20T03:00:00+00:00")
    lotes, etapas = ler_lotes(LOG, inicio)
    assert [lote["avaliacoes"] for lote in lotes] == [2, 4, 4, 6]
    assert [lote["novas"] for lote in lotes] == [2, 2, 0, 2]
    assert [lote["tempo_aprox_s"] for lote in lotes] == [8, 15, 17, 23]
    assert etapas[1]["fim_s"] == 16
    assert etapas[2]["fim_s"] == 24
    assert etapas[2]["pos_selecao"]


def test_nao_aceita_orcamento_decrescente_dentro_do_race():
    inicio = datetime.fromisoformat("2026-09-20T03:00:00+00:00")
    with pytest.raises(ValueError, match="não monotônica"):
        ler_lotes(LOG.replace("90| 4|", "90| 1|"), inicio)
