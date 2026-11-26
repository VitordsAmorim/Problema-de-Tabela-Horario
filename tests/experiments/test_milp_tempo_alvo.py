"""Mensuração do primeiro alcance do ótimo externo na campanha complementar UFES."""

import csv
from pathlib import Path

import pytest

from timetable.experiments.milp_referencias import _medir_alvo, exportar_referencias

pytestmark = pytest.mark.rapido

TAREFA = {
    "fo_alvo": 25.0, "modelo_sha256": "modelo", "linear_sha256": "matriz",
    "instancia": "Micro", "solver": "glpk", "grupo": "toy", "seed_solver": 7,
}


def medir(
    eventos: list[tuple[float, float]], *, fo: float | None = 25.0,
    tempo: float | None = 100.0, provou: bool = False, **campos: object,
) -> dict:
    linha = {
        "modelo_sha256": "modelo", "linear_sha256": "matriz", "erro": None,
        "status": "otimo_comprovado" if provou else "factivel_sem_prova",
        "execucao_status": "concluida", "orcamento_completo": True,
        "tempo_max_solver_s": 100.0, "tempo_solver_s": tempo, "fo": fo,
        "otimo_comprovado": provou, "limite_inferior": None, **campos,
    }
    milp = {"eventos_melhoria": [{"tempo_s": t, "fo_solver": v} for t, v in eventos],
            "tempo_parede_supervisionado_s": tempo}
    return _medir_alvo(TAREFA, linha, {"milp": milp})


def test_primeira_chegada_e_prova_sao_tempos_distintos():
    dados = medir([(3, 80), (32, 25.00000001), (75, 25)], tempo=90, provou=True)
    assert dados["atingiu_alvo_no_prazo"] and not dados["censurado_ao_limite"]
    assert dados["tempo_ate_alvo_s"] == dados["tempo_melhor_fo_no_prazo_s"] == 32
    assert dados["tempo_ate_prova_s"] == dados["tempo_parede_supervisionado_s"] == 90
    assert dados["melhor_fo_no_prazo"] == 25 and dados["desvio_absoluto_alvo"] == 0


def test_tempo_de_prova_ausente_quando_apenas_encontrou_o_otimo():
    dados = medir([(45, 25)])
    assert dados["tempo_ate_alvo_s"] == 45 and dados["tempo_ate_prova_s"] is None


@pytest.mark.parametrize("tempo_alvo,esperado", [(100.0, True), (100.01, False)])
def test_corte_inclusivo_e_melhoria_posterior(tempo_alvo, esperado):
    dados = medir([(30, 70), (80, 35), (tempo_alvo, 25)], tempo=103, provou=True)
    assert dados["excedente_tempo_solver_s"] == 3 and dados["tempo_ate_prova_s"] is None
    assert dados["atingiu_alvo_no_prazo"] is esperado
    assert dados["censurado_ao_limite"] is (not esperado)
    assert dados["melhor_fo_no_prazo"] == (25 if esperado else 35)
    assert dados["fo_no_prazo_confere_com_grade_final"] is esperado
    assert dados["tempo_melhor_fo_no_prazo_s"] == (tempo_alvo if esperado else 80)
    assert dados["desvio_absoluto_alvo"] == (0 if esperado else 10)


@pytest.mark.parametrize("tempo,estado", [
    (90, "atingido_sem_instante"), (102, "instante_desconhecido"), (None, "instante_desconhecido"),
])
def test_final_otima_sem_evento_nao_inventa_instante(tempo, estado):
    dados = medir([], tempo=tempo)
    assert dados["situacao_alvo"] == estado
    assert dados["tempo_ate_alvo_s"] is None and dados["tempo_melhor_fo_no_prazo_s"] is None
    if estado == "instante_desconhecido":
        assert dados["atingiu_alvo_no_prazo"] is dados["censurado_ao_limite"] is None


def test_sem_alvo_e_sem_incumbente_sao_censuras_quando_observacao_cobre_o_prazo():
    dados = medir([(28, 70), (59, 35)], fo=35, tempo=101)
    assert dados["situacao_alvo"] == "nao_atingido_no_prazo"
    assert dados["tempo_ate_alvo_s"] is dados["tempo_ate_prova_s"] is None
    assert dados["melhor_fo_no_prazo"] == 35 and dados["tempo_melhor_fo_no_prazo_s"] == 59
    sem_grade = medir([], fo=None, status="sem_solucao_encontrada")
    assert sem_grade["censurado_ao_limite"] and sem_grade["melhor_fo_no_prazo"] is None


def test_fim_antecipado_e_falha_nao_sao_censuras_de_tres_horas():
    assert medir([], fo=50, tempo=80)["situacao_alvo"] == "observacao_incompleta"
    falha = medir([], fo=None, tempo=None, execucao_status="falhou", orcamento_completo=False)
    assert falha["situacao_alvo"] == "execucao_incompleta" and falha["censurado_ao_limite"] is None


@pytest.mark.parametrize("campos", [
    {"linear_sha256": "outra"}, {"modelo_sha256": "outro"}, {"fo": 10},
    {"limite_inferior": 40}, {"status": "inviavel_comprovado"}, {"provou": True, "fo": 30},
])
def test_rejeita_contradicao_com_certificado_externo(campos):
    with pytest.raises(ValueError, match="referência|certificado"):
        medir([], **campos)


def test_exportacao_pendente_preserva_alvo_sem_inventar_observacao(tmp_path: Path):
    exportar_referencias(tmp_path, [TAREFA])
    with (tmp_path / "analise/execucoes.csv").open(encoding="utf-8-sig", newline="") as arquivo:
        linha, = csv.DictReader(arquivo)
    assert linha["situacao_alvo"] == "pendente" and linha["fo_alvo"] == "25.0"
    assert linha["censurado_ao_limite"] == linha["tempo_ate_alvo_s"] == ""
