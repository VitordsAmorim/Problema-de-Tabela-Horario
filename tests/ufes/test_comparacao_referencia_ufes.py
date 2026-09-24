from pathlib import Path

import pytest

from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.referencia_institucional import (
    COMPONENTES,
    construir_solucao_referencia,
    detalhar_penalidades,
)

RAIZ = Path(__file__).resolve().parents[2]
INSTANCIA = RAIZ / "data/instances/ufes/VIX_20262.txt"
REFERENCIA = RAIZ / "data/pacotes_instancias/ufes/VIX_20262/referencia_ufes.csv"


pytestmark = pytest.mark.rapido


def test_referencia_ufes_projetada_e_factivel_e_auditavel():
    ctx = montar_contexto(INSTANCIA)
    solucao, linhas = construir_solucao_referencia(REFERENCIA, ctx)
    avaliacao = ctx.avaliador.avaliar(solucao)
    eventos = detalhar_penalidades(avaliacao, ctx.pesos_soft)

    assert avaliacao.hard_ok
    assert avaliacao.stats == {"total_aulas": 135, "alocadas": 135}
    assert len(linhas) == 135
    # A oferta só tem Mat/Vesp: a regra institucional exclui as 13 ocorrências
    # de manhã+tarde (13 * 1000) que integravam os 19615 da definição anterior.
    assert avaliacao.objetivo == 6615
    assert avaliacao.soft_penalidades == {
        "estabilidade_sala": 0,
        "janelas_professor": 17,
        "estabilidade_horario": 13,
        "compactacao_curriculo": 57,
        "optativas_turno": 0,
        "sobrecarga_professor": 0,
    }
    for componente in COMPONENTES:
        penalidade = sum(
            evento["penalidade"]
            for evento in eventos
            if evento["componente"] == componente
        )
        custo = sum(
            evento["custo"] for evento in eventos if evento["componente"] == componente
        )
        assert penalidade == avaliacao.soft_penalidades[componente]
        assert custo == avaliacao.soft_custos[componente]
