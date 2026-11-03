"""Excel ITC preserva a grade salva, os quatro custos oficiais e a procedência."""

import copy
import json
from collections import Counter
from pathlib import Path

import openpyxl
import pytest

from tests.apoio.itc import TOY
from timetable.experiments.itc import envelope_avaliacao, grade, solucao_da_grade
from timetable.experiments.itc_iniciais import identidade_modelo
from timetable.experiments.persistencia import sha256_bytes
from timetable.experiments.reexportacao import exportar
from timetable.problems.itc2007.cb_ctt import Alocacao, Solucao, avaliar, ler_instancia
from timetable.problems.itc2007.cb_ctt.avaliacao import PESOS
from timetable.visualization.resultado_excel import exportar_resultado_excel

pytestmark = pytest.mark.integracao


@pytest.fixture(params=["alns", "brkga"])
def registro_itc(tmp_path: Path, request: pytest.FixtureRequest) -> dict:
    """Envelope sintético com grade real, validada pelo avaliador canônico ITC."""
    entrada = tmp_path / "teste_excel_itc.ctt"
    entrada.write_text(TOY, encoding="utf-8")
    solucao = Solucao((Alocacao("A", "R1", 0, 0), Alocacao("A", "R2", 0, 1),
                       Alocacao("B", "R1", 1, 0), Alocacao("C", "R2", 1, 2)))
    av = avaliar(ler_instancia(entrada), solucao)
    # Todos os componentes são positivos; capacidade insuficiente continua sendo soft.
    assert av.hard_ok and av.objetivo == 20
    assert av.penalidades == {
        "room_capacity": 10, "minimum_working_days": 1,
        "curriculum_compactness": 2, "room_stability": 1,
    }
    estado = {"solucao": grade(solucao), "avaliacao": envelope_avaliacao(av)}
    metodo = request.param
    registro = {
        "tipo": f"execucao_{metodo}", "versao": 1, "problema": "itc2007_cbctt",
        "metodo": metodo, "variante": "UD2", "instancia": str(entrada),
        "instancia_sha256": sha256_bytes(entrada.read_bytes()), "run_id": "excel_teste",
        "execucao_status": "concluida", "status": "admissivel",
        "antes": copy.deepcopy(estado), "depois": estado,
        "configuracao": {"codigo": {"tipo": "checkout_descartavel"},
                         "pesos_soft": dict(PESOS)},
    }
    if metodo == "alns":
        registro["construcao"] = {"modelo_sha256": identidade_modelo()}
        registro["alns"] = {"operadores": []}
    else:
        registro["entrada"] = {"modelo_sha256": identidade_modelo(),
                               "referencia_fixas": None, "pesos_soft": dict(PESOS)}
        registro["antes"] = {"tipo": "melhor_da_populacao_inicial",
                             "avaliacao": {"objetivo": 20, "hard_ok": True}}
    return registro


def test_itc_quatro_abas_grade_e_fo_oficial(registro_itc: dict, tmp_path: Path) -> None:
    original = copy.deepcopy(registro_itc)
    destino = exportar_resultado_excel(registro_itc, tmp_path / "excel")
    metodo = registro_itc["metodo"].upper()
    assert destino.name == f"{metodo}_teste_excel_itc.xlsx"
    assert registro_itc == original
    wb = openpyxl.load_workbook(destino)
    try:
        assert wb.sheetnames == ["Salas", "Curriculos", "Professores", "Análise FO"]
        cores = {disciplina: set() for disciplina in "ABC"}
        for nome, quantidades in (
            ("Salas", {"A": 2, "B": 1, "C": 1}),
            ("Curriculos", {"A": 4, "B": 1, "C": 1}),
            ("Professores", {"A": 2, "B": 1, "C": 1}),
        ):
            aulas = []
            for linha in wb[nome]:
                for celula in linha:
                    texto = str(celula.value or "")
                    disciplina = texto.split()[0] if texto else ""
                    if disciplina in cores and "alunos" in texto:
                        aulas.append(disciplina)
                        assert "Prof." in texto and "Sala" in texto
                        cores[disciplina].add(celula.fill.fgColor.rgb)
            assert Counter(aulas) == quantidades
        assert all(len(valores) == 1 for valores in cores.values())
        assert len({next(iter(valores)) for valores in cores.values()}) == 3
        salas = wb["Salas"]
        assert [salas[endereco].value for endereco in ("B5", "C5", "A6", "A7", "A8")] == [
            "D0", "D1", "P0", "P1", "P2",
        ]
        # Confere também os horários e as salas; contar aulas não detectaria transposição.
        assert salas["B6"].value == "A (30 alunos)\nProf. t1\nSala R1"
        assert salas["C6"].value == "B (10 alunos)\nProf. t1\nSala R1"
        assert salas["B13"].value == "A (30 alunos)\nProf. t1\nSala R2"
        assert salas["C14"].value == "C (10 alunos)\nProf. t2\nSala R2"
        assert salas["C8"].value in (None, "")
        fo = wb["Análise FO"]
        assert f"{metodo} FINAL" in fo["A1"].value
        linhas = list(fo.values)
        total = next(linha for linha in linhas if linha[0] == "TOTAL")
        assert total[3] == 20
        # Peso, quantidade e custo: impede usar os seis componentes ou pesos UFES.
        componentes = {(linha[1], linha[2], linha[3]) for linha in linhas
                       if len(linha) >= 4 and isinstance(linha[1], (int, float))
                       and isinstance(linha[2], (int, float))
                       and isinstance(linha[3], (int, float))}
        assert componentes == {(1, 10, 10), (5, 1, 5), (2, 2, 4), (1, 1, 1)}
        assert [fo.cell(linha, 3).value for linha in range(22, 26)] == [0, 0, 0, 0]
    finally:
        wb.close()
    bytes_antes = destino.read_bytes()
    with pytest.raises(FileExistsError):
        exportar_resultado_excel(registro_itc, destino.parent)
    assert destino.read_bytes() == bytes_antes


@pytest.mark.parametrize("divergencia", ["hash", "modelo", "objetivo", "penalidades"])
def test_itc_recusa_dados_divergentes_sem_publicar_excel(
        registro_itc: dict, tmp_path: Path, divergencia: str) -> None:
    if divergencia == "hash":
        registro_itc["instancia_sha256"] = "0" * 64
    elif divergencia == "modelo":
        chave = "construcao" if registro_itc["metodo"] == "alns" else "entrada"
        registro_itc[chave]["modelo_sha256"] = "0" * 64
    elif divergencia == "objetivo":
        registro_itc["depois"]["avaliacao"]["objetivo"] = 19
    else:
        # Mesmo total registrado não torna outra decomposição compatível com a grade.
        registro_itc["depois"]["avaliacao"]["soft_penalidades"]["room_capacity"] = 9
    diretorio = tmp_path / "recusado"
    with pytest.raises(ValueError):
        exportar_resultado_excel(registro_itc, diretorio)
    assert not list(diretorio.rglob("*.xlsx"))


def test_itc_recusa_grade_parcial_mesmo_com_avaliacao_correspondente(
        registro_itc: dict, tmp_path: Path) -> None:
    final = registro_itc["depois"]
    final["solucao"]["alocacoes"].pop()
    final["solucao"]["nao_alocadas"] = 1
    inst = ler_instancia(Path(registro_itc["instancia"]))
    final["avaliacao"] = envelope_avaliacao(avaliar(inst, solucao_da_grade(final["solucao"])))
    assert not final["avaliacao"]["hard_ok"]
    diretorio = tmp_path / "parcial"
    with pytest.raises(ValueError):
        exportar_resultado_excel(registro_itc, diretorio)
    assert not list(diretorio.rglob("*.xlsx"))


def test_itc_recusa_execucao_sem_solucao_final(registro_itc: dict, tmp_path: Path) -> None:
    registro_itc["depois"] = None
    registro_itc["status"] = "sem_solucao_admissivel"
    diretorio = tmp_path / "sem_solucao"
    with pytest.raises(ValueError):
        exportar_resultado_excel(registro_itc, diretorio)
    assert not list(diretorio.rglob("*.xlsx"))


def test_itc_reexporta_registro_sem_busca_e_preserva_bytes(
        registro_itc: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def busca_proibida(*args: object, **kwargs: object) -> None:
        pytest.fail("Reexportação não pode construir uma inicial nem executar busca")

    for alvo in (
        "timetable.experiments.itc.buscar", "timetable.experiments.brkga.buscar",
        "timetable.solver.alns.itc2007.algoritmo.buscar",
        "timetable.solver.brkga.motor.buscar",
        "timetable.solver.construtivos.itc2007.cb_ctt.construir",
        "timetable.experiments.itc_iniciais.construir",
    ):
        monkeypatch.setattr(alvo, busca_proibida)
    registro_itc["execucao_status"] = "interrompida"
    path = tmp_path / "registro.json"
    path.write_text(json.dumps(registro_itc, ensure_ascii=False), encoding="utf-8")
    original = path.read_bytes()
    destino = tmp_path / "derivadas"
    meta = exportar(path, destino, ["excel"])
    nome = f"{registro_itc['metodo'].upper()}_teste_excel_itc.xlsx"
    assert path.read_bytes() == original
    assert meta["registro_sha256"] == sha256_bytes(original)
    assert meta["arquivos"][nome] == sha256_bytes((destino / nome).read_bytes())
    wb = openpyxl.load_workbook(destino / nome)
    try:
        assert "INTERROMPIDO" in wb["Análise FO"]["A1"].value.upper()
        total = next(linha for linha in wb["Análise FO"].values if linha[0] == "TOTAL")
        assert total[3] == 20
    finally:
        wb.close()
