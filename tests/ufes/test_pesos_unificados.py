"""Perfil estrito, sem fallback, e preservação da ponderação por campanha."""

import copy

import pytest

from tests.apoio.caminhos import INSTANCIA_TOY, RAIZ
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.evaluation.f_objetivo import combinar_softs
from timetable.problems.ufes.evaluation.pesos import (
    carregar_perfil_pesos,
    congelar_perfil_pesos,
    validar_pesos,
)
from timetable.problems.ufes.parsing.parser_ctt import load_ctt

APROVADOS = {
    "estabilidade_sala": 5,
    "estabilidade_horario": 5,
    "janelas_professor": 50,
    "compactacao_curriculo": 100,
    "optativas_turno": 100,
    "sobrecarga_professor": 1000,
}


pytestmark = pytest.mark.regressao


@pytest.mark.parametrize("path", sorted((RAIZ / "data/instances/ufes").glob("*")))
def test_todas_instancias_registram_e_executam_pesos_aprovados(path):
    if path.suffix not in (".txt", ".ctt"):
        pytest.skip("Não é instância")
    assert load_ctt(path).pesos_soft == APROVADOS
    ctx = montar_contexto(path)
    assert ctx.pesos_soft == ctx.avaliador.pesos_soft == ctx.problema.pesos_soft == APROVADOS
    assert ctx.perfil_pesos["sha256"] == carregar_perfil_pesos()["sha256"]


@pytest.mark.parametrize(
    "alteracao", ["ausente", "extra", -1, float("nan"), float("inf"), True, "5"]
)
def test_rejeita_perfis_invalidos(alteracao):
    p = dict(APROVADOS)
    if alteracao == "ausente":
        p.pop("estabilidade_sala")
    elif alteracao == "extra":
        p["erro"] = 1
    else:
        p["estabilidade_sala"] = alteracao
    with pytest.raises(ValueError):
        validar_pesos(p)
    with pytest.raises(ValueError):
        combinar_softs([], p)


def test_arquivo_obrigatorio_e_duplicatas(tmp_path):
    with pytest.raises(FileNotFoundError):
        carregar_perfil_pesos(tmp_path / "ausente.toml")
    path = tmp_path / "duplicado.toml"
    path.write_text("[pesos_soft]\nestabilidade_sala=5\nestabilidade_sala=6\n")
    with pytest.raises(ValueError):
        carregar_perfil_pesos(path)


def test_zero_explicito_permitido_mas_dicionario_vazio_nao():
    assert validar_pesos(dict.fromkeys(APROVADOS, 0)) == dict.fromkeys(APROVADOS, 0)
    with pytest.raises(ValueError):
        validar_pesos({})


def test_reponderacao_manual_da_grade_vix_20232_e_1060():
    from timetable.problems.ufes.evaluation.components import SoftResult

    # Penalidades brutas da inicial histórica: não é uma nova busca.
    brutas = {
        "estabilidade_sala": 0,
        "estabilidade_horario": 2,
        "janelas_professor": 3,
        "compactacao_curriculo": 9,
        "optativas_turno": 0,
        "sobrecarga_professor": 0,
    }
    total, custos, _, _ = combinar_softs(
        [SoftResult(n, v, {}) for n, v in brutas.items()], APROVADOS
    )
    assert custos == {
        "estabilidade_sala": 0,
        "estabilidade_horario": 10,
        "janelas_professor": 150,
        "compactacao_curriculo": 900,
        "optativas_turno": 0,
        "sobrecarga_professor": 0,
    }
    assert total == 1060


def test_leitor_rejeita_nome_de_peso_repetido(tmp_path):
    path = tmp_path / "duplicada.ctt"
    path.write_text(
        INSTANCIA_TOY.read_text(encoding="utf-8").replace("FIM.", "estabilidade_sala 8\nFIM."),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="repetido"):
        load_ctt(path)


def test_registro_na_instancia_nao_sobrepoe_perfil(tmp_path):
    text = INSTANCIA_TOY.read_text(encoding="utf-8")
    path = tmp_path / "toy.ctt"
    path.write_text(text.replace("estabilidade_sala 5", "estabilidade_sala 999"), encoding="utf-8")
    assert load_ctt(path).pesos_soft["estabilidade_sala"] == 999
    assert montar_contexto(path).pesos_soft == APROVADOS


def test_perfil_congelado_sobrevive_a_atualizacao_e_nao_sobrescreve(tmp_path):
    original = tmp_path / "original.toml"
    original.write_bytes((RAIZ / "config/ufes/pesos_soft.toml").read_bytes())
    destino = tmp_path / "campanha/pesos_soft.toml"
    perfil = congelar_perfil_pesos(destino, original)
    antes = copy.deepcopy(perfil)
    original.write_text(
        original.read_text(encoding="utf-8").replace(
            "estabilidade_sala = 5", "estabilidade_sala = 9"
        ),
        encoding="utf-8",
    )
    assert carregar_perfil_pesos(original)["pesos_soft"]["estabilidade_sala"] == 9
    assert carregar_perfil_pesos(destino) == antes
    assert montar_contexto(INSTANCIA_TOY, perfil_pesos=perfil).pesos_soft == APROVADOS
    with pytest.raises(FileExistsError):
        congelar_perfil_pesos(destino, original)


def test_cc_ec_20262_recursos_e_dados_externos_atualizados():
    p = load_ctt(RAIZ / "data/instances/ufes/VIX_20262.txt")
    assert {c: r.capacidade for c, r in p.salas.items()} == {
        "Sala104": 55,
        "Sala108": 55,
        "Sala201": 55,
        "Sala202": 40,
        "Sala204": 55,
        "Sala207": 55,
        "Sala208": 55,
        "Sala206": 40,
        "CT13_Sala2": 30,
        "CT13_Sala10": 40,
    }
    assert {c: r.capacidade for c, r in p.laboratorios.items()} == {
        "LabGrad1": 44,
        "LabGrad3": 40,
        "LabGrad2": 30,
        "LabGrad4": 45,
    }
    assert p.cursos["ALGLIN_T05"].alunos == 45
    assert p.cursos["ALGLIN_T05"].professores == ["ALANCARDEK_VIEIRA"]
    # Turma regular de 2026/2 (11/11/2026): o 9º período de EC fica fora do 2º semestre.
    assert "ALEG_T061" not in p.cursos
    assert p.cursos["PIC1_T01"].tipo == "L"
    assert p.cursos["PIC1_T01"].aulas == 2
    assert "PIC1_T01_S" not in p.cursos
    assert "PIC1_T01_L" not in p.cursos
    assert len(p.cursos) == 37


def test_mudanca_de_pesos_invalida_inicial(tmp_path):
    from timetable.experiments.artefatos import carregar_inicial
    from timetable.experiments.construcao import preparar_construtivos

    ctx = montar_contexto(INSTANCIA_TOY)
    path = tmp_path / "melhor.json"
    payload = preparar_construtivos(
        ctx, INSTANCIA_TOY, path, seed=42, construtivos=["fo_gulosa_cpp"]
    )
    assert payload["perfil_pesos"] == ctx.perfil_pesos
    carregar_inicial(path, INSTANCIA_TOY, ctx)
    ctx.perfil_pesos = {**ctx.perfil_pesos, "sha256": "outro perfil"}
    with pytest.raises(ValueError, match="Pesos"):
        carregar_inicial(path, INSTANCIA_TOY, ctx)
