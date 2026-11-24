"""Contrato do exportador portátil, incluindo resultados de fórmulas sem Excel."""

import copy
import json
from pathlib import Path

import pytest
from openpyxl import load_workbook
from PIL import Image

from scripts.analises.avaliar_referencia_ufes import main
from timetable.experiments.artefatos import assinatura_modelo, estado_solucao, sha256_arquivo
from timetable.experiments.referencia_ufes import montar_relatorio
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.referencia_institucional import construir_solucao_referencia
from timetable.visualization.comparacao_excel import gerar_comparacao_excel
from timetable.visualization.nomes_curriculos import nome_curriculo

RAIZ = Path(__file__).resolve().parents[2]
INSTANCIA = RAIZ / "data/instances/ufes/VIX_20262.txt"
REFERENCIA = RAIZ / "data/pacotes_instancias/ufes/VIX_20262/referencia_ufes.csv"


pytestmark = pytest.mark.integracao


@pytest.fixture
def controle(tmp_path):
    # Autocomparação de controle: não é execução nem resultado científico do ALNS.
    ctx = montar_contexto(INSTANCIA)
    solucao, _ = construir_solucao_referencia(REFERENCIA, ctx)
    registro = tmp_path / "controle_sem_busca.json"
    registro.write_text(
        json.dumps(
            {
                "run_id": "CONTROLE_EXPORTACAO_SEM_BUSCA",
                "seed_alns": 0,
                "pythonhashseed": "0",
                "construcao": {"modelo_sha256": assinatura_modelo()},
                "instancia_sha256": sha256_arquivo(INSTANCIA),
                "configuracao": {"pesos_soft": ctx.pesos_soft},
                "depois": estado_solucao(solucao, ctx),
            }
        ),
        encoding="utf-8",
    )
    relatorio = montar_relatorio(
        instancia=INSTANCIA, referencia=REFERENCIA, resultado_alns=registro, ctx=ctx
    )
    return registro, relatorio


def test_excel_preserva_detalhes_formulas_e_valores_sem_recalculo(tmp_path, controle):
    _, relatorio = controle
    relatorio["comparacao_cursos"][0]["disciplina"] = '=HYPERLINK("https://example.invalid")'
    saida = tmp_path / "controle.xlsx"
    gerar_comparacao_excel(relatorio, saida)
    wb = load_workbook(saida, data_only=True)
    formulas = load_workbook(saida, data_only=False)
    try:
        assert wb.sheetnames == [
            "Resumo",
            "Componentes FO",
            "Penalidades UFES",
            "Penalidades ALNS",
            "Comparação por curso",
            "Alocações",
            "Grade UFES",
            "Grade ALNS",
            "Metodologia",
        ]
        for origem, col in (("ufes", "D"), ("alns", "F")):
            assert wb["Componentes FO"][f"{col}11"].value == relatorio["resumo"][f"fo_{origem}"]
            for row, item in enumerate(relatorio["componentes"], 5):
                assert wb["Componentes FO"][f"{col}{row}"].value == item[f"custo_{origem}"]
            sheet = wb[f"Penalidades {origem.upper()}"]
            assert sheet.max_row == 5 + len(relatorio[f"penalidades_{origem}"])
            assert (
                sum(sheet.cell(r, 7).value for r in range(6, sheet.max_row + 1))
                == relatorio["resumo"][f"fo_{origem}"]
            )
        assert wb["Resumo"]["B6"].value == 1535  # VIX_20262, turma regular (11/11/2026)
        assert wb["Resumo"]["B8"].value == 0
        assert wb["Resumo"]["B9"].value == 0
        assert formulas["Resumo"]["B6"].value == "='Componentes FO'!D11"
        assert formulas["Componentes FO"]["D5"].value == "=B5*C5"
        assert len(formulas["Componentes FO"]._charts) == 1
        assert formulas["Comparação por curso"]["B6"].data_type == "s"
        assert wb["Alocações"].max_row == 5 + len(relatorio["alocacoes"])
        assert wb["Grade UFES"]["A5"].value == nome_curriculo(relatorio["grades_ufes"][0]["curriculo"])
        assert wb["Metodologia"]["B7"].value == sha256_arquivo(INSTANCIA)
    finally:
        wb.close()
        formulas.close()


@pytest.mark.parametrize("multiplicador", [0.5, 2])
def test_diferencas_e_percentuais_com_pesos_fracionarios(tmp_path, controle, multiplicador):
    relatorio = controle[1]
    relatorio["metadados"]["pythonhashseed"] = 0
    for item in relatorio["componentes"]:
        item["peso"] /= 3
        item["penalidade_alns"] *= multiplicador
        for origem in ("ufes", "alns"):
            item[f"custo_{origem}"] = item["peso"] * item[f"penalidade_{origem}"]
        item["delta_custo"] = item["custo_alns"] - item["custo_ufes"]
    resumo = relatorio["resumo"]
    for origem in ("ufes", "alns"):
        resumo[f"fo_{origem}"] = sum(i[f"custo_{origem}"] for i in relatorio["componentes"])
    resumo["reducao"] = resumo["fo_ufes"] - resumo["fo_alns"]
    resumo["reducao_percentual"] = 100 * resumo["reducao"] / resumo["fo_ufes"]
    saida = tmp_path / "fracionario.xlsx"
    gerar_comparacao_excel(relatorio, saida)
    wb = load_workbook(saida, data_only=True)
    try:
        assert wb["Resumo"]["B9"].value == pytest.approx(1 - multiplicador)
        assert wb["Componentes FO"]["G11"].value == pytest.approx(-resumo["reducao"])
        assert wb["Componentes FO"]["H6"].value == ("ALNS" if multiplicador < 1 else "UFES")
        assert wb["Metodologia"]["B14"].value == 0
    finally:
        wb.close()


def _zerado(relatorio):
    relatorio = copy.deepcopy(relatorio)
    for item in relatorio["componentes"]:
        for chave in (
            "penalidade_ufes",
            "custo_ufes",
            "penalidade_alns",
            "custo_alns",
            "delta_custo",
        ):
            item[chave] = 0
    relatorio["resumo"].update(fo_ufes=0, fo_alns=0, reducao=0, reducao_percentual=None)
    for chave in (
        "penalidades_ufes",
        "penalidades_alns",
        "comparacao_cursos",
        "alocacoes",
        "grades_ufes",
        "grades_alns",
    ):
        relatorio[chave] = []
    return relatorio


def test_fo_zero_e_tabelas_vazias_sem_divisao_por_zero(tmp_path, controle):
    relatorio = _zerado(controle[1])
    saida = tmp_path / "zero.xlsx"
    gerar_comparacao_excel(relatorio, saida)
    wb = load_workbook(saida, data_only=True)
    try:
        assert wb["Resumo"]["B6"].value == 0
        assert wb["Resumo"]["B9"].value in (None, "")
        assert wb["Penalidades UFES"]["A5"].value == "Componente"
        assert not any(cell.data_type == "e" for sheet in wb for row in sheet for cell in row)
    finally:
        wb.close()


@pytest.mark.parametrize("defeito", ["peso", "total", "duplicado", "nan", "percentual"])
def test_recusa_relatorio_inconsistente_antes_de_criar_saida(tmp_path, controle, defeito):
    relatorio = controle[1]
    if defeito == "peso":
        relatorio["componentes"][1]["peso"] += 1
    elif defeito == "total":
        relatorio["resumo"]["fo_ufes"] += 1
    elif defeito == "duplicado":
        relatorio["componentes"][0] = relatorio["componentes"][1]
    elif defeito == "nan":
        relatorio["componentes"][0]["peso"] = float("nan")
    else:
        relatorio["resumo"]["reducao_percentual"] += 1
    saida = tmp_path / "erro.xlsx"
    with pytest.raises(ValueError):
        gerar_comparacao_excel(relatorio, saida)
    assert not saida.exists()


def test_recusa_sobrescrita(tmp_path, controle):
    saida = tmp_path / "existente.xlsx"
    saida.write_bytes(b"preservar")
    with pytest.raises(FileExistsError):
        gerar_comparacao_excel(controle[1], saida)
    assert saida.read_bytes() == b"preservar"


def test_cli_completo_com_diagnosticos_sem_node(tmp_path, controle, monkeypatch):
    registro, _ = controle
    monkeypatch.setenv("CODEX_NODE", "inexistente")
    monkeypatch.setenv("CODEX_NODE_MODULES", "inexistente")
    saida = tmp_path / "cli.xlsx"
    monkeypatch.setattr(
        "sys.argv",
        [
            "avaliar_referencia_ufes.py",
            str(INSTANCIA),
            str(REFERENCIA),
            "--resultado-alns",
            str(registro),
            "--saida",
            str(saida),
            "--diagnosticos",
        ],
    )
    original = registro.read_bytes()
    assert main() == 0
    assert registro.read_bytes() == original
    assert saida.with_suffix(".json").is_file()
    previews = tmp_path / "cli_previews"
    assert len(list(previews.glob("*.png"))) == 9
    assert len(json.loads((previews / "inspecao.json").read_text(encoding="utf-8"))) == 9
    for path in previews.glob("*.png"):
        with Image.open(path) as imagem:
            imagem.verify()
    with pytest.raises(FileExistsError):
        main()


def test_cli_informa_percentual_indefinido(tmp_path, controle, monkeypatch, capsys):
    registro, relatorio = controle
    monkeypatch.setattr(
        "scripts.analises.avaliar_referencia_ufes.montar_relatorio", lambda **kw: _zerado(relatorio)
    )
    monkeypatch.setattr(
        "sys.argv",
        [
            "avaliar_referencia_ufes.py",
            str(INSTANCIA),
            str(REFERENCIA),
            "--resultado-alns",
            str(registro),
            "--saida",
            str(tmp_path / "zero.xlsx"),
        ],
    )
    assert main() == 0
    assert "base UFES zero" in capsys.readouterr().out
