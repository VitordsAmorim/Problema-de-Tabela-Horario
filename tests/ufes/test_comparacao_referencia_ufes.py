"""Confere factibilidade e rastreabilidade da projeção da grade institucional UFES."""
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
    assert avaliacao.stats == {"total_aulas": 72, "alocadas": 72}
    assert len(linhas) == 72
    # Manhã e vespertino não geram sobrecarga de manhã/noite.
    assert avaliacao.objetivo == 1535
    assert avaliacao.soft_penalidades == {
        "estabilidade_sala": 0,
        "janelas_professor": 6,
        "estabilidade_horario": 7,
        "compactacao_curriculo": 12,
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
