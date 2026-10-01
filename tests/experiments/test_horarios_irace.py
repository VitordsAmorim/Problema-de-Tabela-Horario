"""O relatório não mistura campeãs, altera custos ou omite aulas nas grades."""

from copy import deepcopy
from zipfile import ZipFile

import openpyxl
import pytest
from openpyxl.worksheet.table import Table

from timetable.experiments.horarios_irace import selecionar_minimos
from timetable.visualization.horarios_irace import exportar_horarios_irace

pytestmark = pytest.mark.integracao


def observacao(instancia="A.txt", cost=10, rodada=1, config=1, seed=42):
    return dict(instancia=instancia, cost=cost, rodada=rodada, configuration=config,
                seed=seed, instance=1, parametros={})


def test_minimos_sao_por_instancia_com_desempate_estavel():
    itens = [observacao(cost=10, rodada=2), observacao(cost=10, config=2),
             observacao(cost=10, seed=43), observacao(), observacao("B.txt", cost=5)]
    for ordem in (itens, list(reversed(itens))):
        a, b = selecionar_minimos(ordem)
        assert (a["cost"], a["rodada"], a["configuration"], a["seed"], a["empates"]) == (
            10, 1, 1, 42, 4)
        assert b["instancia"] == "B.txt" and b["cost"] == 5


@pytest.mark.parametrize("cost", [float("nan"), float("inf"), -1, 1_000_000, 1e12])
def test_minimo_sem_custo_valido_ou_penalizado_nao_vira_grade(cost):
    with pytest.raises(ValueError):
        selecionar_minimos([observacao(cost=cost)])


@pytest.fixture
def registro():
    avaliacao = dict(objetivo=0, soft_custos={"estabilidade_sala": 0},
                     soft_penalidades={"estabilidade_sala": 0}, soft_detalhes={})
    aloc = dict(id_aula="DISC#1", curso="DISC", professor="Docente", dia=0, horario=1,
                tipo_recurso="SALA", recurso="S1")
    return dict(
        selecao=dict(instancia="ALG_TESTE.txt", rodada=1, configuration=7),
        problema=dict(nome="ALG-Teste", dias=2, horarios_por_dia=2,
                      salas={"S1": {"capacidade": 40}}, laboratorios={}, curriculos={"CC_1": {}}),
        aulas=[dict(id_aula="DISC#1", codigo_curso="DISC", alunos=35,
                    curriculos=["CC_1"], eh_fixa=False)],
        antes=dict(avaliacao=deepcopy(avaliacao)),
        depois=dict(avaliacao=avaliacao, solucao={"alocacoes": [aloc]}),
        pesos_soft={"estabilidade_sala": 5},
    )


@pytest.mark.parametrize("atualizar_no_mesmo_arquivo", [False, True])
def test_layout_tradicional_e_preservacao_de_abas(tmp_path, registro, atualizar_no_mesmo_arquivo):
    base, destino = tmp_path / "base.xlsx", tmp_path / "destino.xlsx"
    exportar_horarios_irace([registro], base)
    wb = openpyxl.load_workbook(base)
    ws = wb["ALG Salas"]
    assert ws["A1"].value == "Sala S1  (cap. 40)"
    assert str(ws.merged_cells) == "A1:C1"
    assert ws["B4"].value == "DISC#1 (35)\nDocente"
    assert ws["B4"].alignment.horizontal == "center"
    assert ws["B4"].border.left.style == "thin"
    assert wb["ALG Professores"]["B4"].value == "DISC#1 (35)\nS1"
    assert wb["ALG Cursos"]["B4"].value == "DISC#1 (35) - S1\nDocente"
    wb["FO soft"]["L1"] = "=SUM(F6:F6)"
    wb["Alocacoes"].add_table(Table(displayName="AulasTeste", ref="A5:J6"))
    wb.save(base)
    wb.close()
    # Exportadores distintos não precisam usar os IDs rId1/rId2 do openpyxl.
    with ZipFile(base) as z:
        membros = [(i, z.read(i.filename)) for i in z.infolist()]
    with ZipFile(base, "w") as z:
        for info, conteudo in membros:
            if info.filename in {"xl/worksheets/sheet3.xml",
                                 "xl/worksheets/_rels/sheet3.xml.rels"}:
                conteudo = conteudo.replace(b"rId1", b"IdentificadorTabelaOriginal")
            z.writestr(info, conteudo)
    with ZipFile(base) as original:
        preservadas = {f"xl/worksheets/sheet{i}.xml": original.read(f"xl/worksheets/sheet{i}.xml")
                       for i in (1, 2, 3)}
    if atualizar_no_mesmo_arquivo:
        destino = base
    exportar_horarios_irace([registro], destino, base=base)
    reaberto = openpyxl.load_workbook(destino)
    assert "AulasTeste" in reaberto["Alocacoes"].tables
    reaberto.close()
    # O XML não alterado conserva fórmulas, células e relações existentes.
    with ZipFile(destino) as atualizado:
        for nome, conteudo in preservadas.items():
            assert atualizado.read(nome) == conteudo


def test_nao_atualiza_layout_com_outra_solucao(tmp_path, registro):
    base = tmp_path / "base.xlsx"
    exportar_horarios_irace([registro], base)
    adulterado = deepcopy(registro)
    adulterado["depois"]["solucao"]["alocacoes"][0]["dia"] = 1
    with pytest.raises(ValueError, match="seleção mudou"):
        exportar_horarios_irace([adulterado], tmp_path / "outro.xlsx", base=base)


def test_colisao_na_grade_nao_sobrescreve_aula(tmp_path, registro):
    duplicada = deepcopy(registro["depois"]["solucao"]["alocacoes"][0])
    registro["depois"]["solucao"]["alocacoes"].append(duplicada)
    with pytest.raises(ValueError, match="Colisão"):
        exportar_horarios_irace([registro], tmp_path / "colisao.xlsx")
