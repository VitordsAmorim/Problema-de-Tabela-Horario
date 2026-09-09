from pathlib import Path

from timetable.experiments.comparacao_referencia import (
    COMPONENTES,
    construir_solucao_referencia,
    detalhar_penalidades,
)
from timetable.experiments.pipeline import montar_contexto


RAIZ = Path(__file__).resolve().parents[1]
INSTANCIA = RAIZ / "data/instances/VIX_20262.txt"
REFERENCIA = RAIZ / "outputs/solucoes/VIX_20262/referencia_ufes.csv"


def test_referencia_ufes_projetada_e_factivel_e_auditavel():
    ctx = montar_contexto(INSTANCIA)
    solucao, linhas = construir_solucao_referencia(REFERENCIA, ctx)
    avaliacao = ctx.avaliador.avaliar(solucao)
    eventos = detalhar_penalidades(avaliacao, ctx.pesos_soft)

    assert avaliacao.hard_ok
    assert avaliacao.stats == {"total_aulas": 135, "alocadas": 135}
    assert len(linhas) == 135
    assert avaliacao.objetivo == 19615
    assert avaliacao.soft_penalidades == {
        "estabilidade_sala": 0,
        "janelas_professor": 17,
        "estabilidade_horario": 13,
        "compactacao_curriculo": 57,
        "optativas_turno": 0,
        "sobrecarga_professor": 13,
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
