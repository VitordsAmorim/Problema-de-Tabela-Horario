"""Certificados e limites que poderão servir de referência para as metaheurísticas."""

import csv
from pathlib import Path

import pytest

from timetable.experiments.milp_referencias import IDENTIDADES, _referencia, exportar_referencias

pytestmark = pytest.mark.rapido


def linha(solver: str, fo: float | None, lb: float | None, status: str) -> dict:
    return {
        "instancia": "Micro", "grupo": "treino", "solver": solver, "registro": f"{solver}.json",
        "status": status, "erro": None, "factivel": fo is not None, "fo": fo,
        "limite_inferior": lb, "orcamento_completo": True,
        "otimo_comprovado": status == "otimo_comprovado",
        **dict.fromkeys(IDENTIDADES, "mesma_identidade"),
    }


@pytest.mark.parametrize("fo,lb", [(None, None), (None, 4), (9, 4), (9, 9)])
def test_sem_certificado_mantem_fo_e_limite_em_colunas_distintas(fo, lb):
    r = _referencia([linha("glpk", fo, lb, "sem_solucao_encontrada" if fo is None
                           else "factivel_sem_prova")])
    assert r["melhor_fo_factivel"] == fo and r["maior_limite_inferior"] == lb
    assert r["fo_otima"] is None and not r["otimo_comprovado"]


def test_aceita_otimo_zero_de_uma_execucao_mesmo_com_outra_pendente():
    otimo = linha("cplex", 0, 0, "otimo_comprovado")
    pendente = {"instancia": "Micro", "grupo": "treino", "status": "pendente"}
    r = _referencia([pendente, otimo])
    assert r["fo_otima"] == 0 and r["otimo_comprovado"] and r["registros_otimos"] == "cplex.json"
    assert r["tarefas_previstas"] == 2 and r["execucoes_completas"] == 1


@pytest.mark.parametrize("outro", [
    linha("glpk", 11, 11, "otimo_comprovado"),
    linha("glpk", 9, 2, "factivel_sem_prova"),
    linha("glpk", None, 11, "sem_solucao_encontrada"),
    linha("glpk", None, None, "inviavel_comprovado"),
    {**linha("glpk", 10, 10, "otimo_comprovado"), "linear_sha256": "outra_matriz"},
])
def test_rejeita_combinacao_inconsistente(outro):
    with pytest.raises(ValueError, match="incompatíveis|distintos"):
        _referencia([linha("cplex", 10, 10, "otimo_comprovado"), outro])


def test_exporta_as_tarefas_ainda_sem_registro(tmp_path: Path):
    tarefas = [dict(instancia="Micro", solver=s, seed_solver=7, grupo="teste_reservado")
               for s in ("cplex", "highs")]
    exportar_referencias(tmp_path, tarefas, falhas={"Micro_cplex_seed7": "falha de execução"})
    with (tmp_path / "analise/execucoes.csv").open(encoding="utf-8-sig", newline="") as f:
        cplex, highs = csv.DictReader(f)
    assert cplex["status"] == "falhou" and cplex["erro"] == "falha de execução"
    assert highs["status"] == "pendente" and highs["registro"] == ""
    with (tmp_path / "analise/referencias.csv").open(encoding="utf-8-sig", newline="") as f:
        r, = csv.DictReader(f)
    assert r["execucoes_completas"] == "0" and r["fo_otima"] == r["maior_limite_inferior"] == ""
