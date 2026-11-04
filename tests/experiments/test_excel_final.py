"""A CLI exporta a mesma solução final do JSON, sem grades construtivas extras."""

import openpyxl
import pytest

from tests.apoio.caminhos import INSTANCIA_TOY
from timetable.cli import main
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.visualization.resultado_excel import exportar_resultado_excel

pytestmark = pytest.mark.integracao


def test_cli_excel_final_unico(tmp_path, monkeypatch):
    from timetable.experiments import runner
    monkeypatch.setattr("timetable.cli.RAIZ_SAIDAS", tmp_path)
    # Redireciona somente os artefatos do teste; a entrada e os pesos são reais.
    original = runner.run_instance

    def local(**kwargs):
        kwargs["raiz"] = tmp_path
        return original(**kwargs)

    monkeypatch.setattr("timetable.cli.run_instance", local)
    iniciais = tmp_path / "iniciais"
    base = [str(INSTANCIA_TOY), "--seed", "42", "--dir-construtivos", str(iniciais)]
    main([*base, "--etapa", "construir"])
    excel = tmp_path / "excel"
    main([*base, "--etapa", "alns", "--criterio-parada", "iteracoes", "--iters", "3",
          "--dir-excel", str(excel)])
    arquivos = list(excel.glob("*.xlsx"))
    assert [p.name for p in arquivos] == ["ALNS_toy_UFES.xlsx"]
    base_resultados = tmp_path / "outputs/ufes/alns/testes/atual/resultados/toy_UFES"
    registros = listar_registros(base_resultados.parent)
    assert len(registros) == 1
    r = ler_registro(registros[0])
    wb = openpyxl.load_workbook(arquivos[0])
    assert wb.sheetnames == ["Salas", "Curriculos", "Professores", "Análise FO"]
    assert "ALNS FINAL" in wb["Análise FO"]["A1"].value
    valores = list(wb["Análise FO"].values)
    total = next(row for row in valores if row[0] == "TOTAL")
    assert float(str(total[3]).replace(",", ".")) == r["depois"]["avaliacao"]["objetivo"]
    textos = "\n".join(str(c.value) for row in wb["Salas"] for c in row if c.value)
    for aula in r["depois"]["solucao"]["alocacoes"]:
        assert aula["id_aula"] in textos
    wb.close()
    with pytest.raises(FileExistsError):
        exportar_resultado_excel(r, excel)
    # FOs podem coincidir entre fórmulas distintas; igualdade numérica não basta.
    r["construcao"]["modelo_sha256"] = "modelo_antigo"
    with pytest.raises(ValueError, match="Modelo diferente"):
        exportar_resultado_excel(r, tmp_path / "outro_excel")


def test_excel_nao_permitido_na_construcao():
    with pytest.raises(SystemExit) as exc:
        main([str(INSTANCIA_TOY), "--etapa", "construir", "--dir-excel", "nao_criar"])
    assert exc.value.code == 2
