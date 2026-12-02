"""Certificação real com o validador oficial e contabilidade de alvos UD2."""

import json
from pathlib import Path

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import itc_lote_validacao as lote
from timetable.experiments.itc import envelope_avaliacao, grade
from timetable.experiments.persistencia import sha256_bytes
from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia, ler_solucao

pytestmark = pytest.mark.integracao

_ENTRADA = """Name: toy
Courses: 1
Rooms: 2
Days: 2
Periods_per_day: 2
Curricula: 0
Constraints: 0
COURSES:
A t1 2 1 10
ROOMS:
R1 10
R2 10
CURRICULA:
UNAVAILABILITY_CONSTRAINTS:
END.
"""


@pytest.fixture(scope="module")
def oficial(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return lote.compilar_validador(RAIZ, tmp_path_factory.mktemp("validador"))


@pytest.fixture
def entrada(tmp_path: Path) -> Path:
    path = tmp_path / "toy.ctt"
    path.write_text(_ENTRADA, encoding="ascii")
    return path


def _referencias(entrada: Path, valores: tuple = ()) -> dict:
    sha = sha256_bytes(entrada.read_bytes())
    refs = [
        {
            "instancia": entrada.stem,
            "instancia_sha256": sha,
            "tipo": tipo,
            "variante": "UD2",
            "valor": valor,
        }
        for tipo, valor in valores
    ]
    path = entrada.with_suffix(".json")
    path.write_text(json.dumps({"problema": "itc2007_cbctt", "referencias": refs}))
    return lote.ler_referencias(path, {"alns/toy": entrada, "brkga/toy": entrada})


def _execucao(entrada: Path, metodo: str, fo: int) -> tuple[dict, Path]:
    modelo = ler_instancia(entrada)
    txt = entrada.with_suffix(".txt")
    txt.write_text(f"A R1 0 0\nA {'R2' if fo else 'R1'} 1 0\n", encoding="ascii")
    solucao = ler_solucao(txt, modelo)
    pontos = [(0, 5), (2, fo), (3, fo)]
    if metodo == "brkga":
        historico = {
            "eventos_melhoria": [
                {"tempo_s": t, "geracao": i, "objetivo": f} for i, (t, f) in enumerate(pontos)
            ]
        }
        orcamento = {"geracoes_completas": 3, "avaliacoes": 24, "avaliacoes_iniciadas": 25}
    else:
        historico = {
            "historico_fo": [
                {"tempo_s": t, "iteracao": i, "objetivo": f} for i, (t, f) in enumerate(pontos)
            ]
        }
        historico["historico_fo"].insert(
            0, {"tempo_s": 0, "iteracao": 0, "objetivo": 0, "disponivel_no_prazo": False}
        )
        orcamento = {"iters_executadas": 50}
    registro = {
        "tipo": f"execucao_{metodo}",
        "problema": "itc2007_cbctt",
        "execucao_status": "concluida",
        "instancia_sha256": sha256_bytes(entrada.read_bytes()),
        "variante": "UD2",
        "depois": {
            "solucao": grade(solucao),
            "avaliacao": envelope_avaliacao(avaliar(modelo, solucao)),
        },
        "orcamento": {**orcamento, "orcamento_completo": True},
        "tempos_s": {"total_contabilizado": 10.2, metodo: 7.1},
        "contabilidade": {
            "limite_s": 10,
            "deslocamento_curva_s": 3,
            "preparacao_s": 1,
            "construcao_creditada_s": 2,
        },
        metodo: historico,
    }
    return registro, txt


@pytest.mark.parametrize("metodo", ["brkga", "alns"])
def test_certifica_primeira_ocorrencia_com_custos_totais(entrada, oficial, metodo):
    registro, txt = _execucao(entrada, metodo, 1)
    refs = _referencias(
        entrada,
        (
            ("limite_inferior", 0),
            ("limite_inferior", 1),
            ("melhor_conhecido", 6),
            ("melhor_conhecido", 5),
        ),
    )
    log = entrada.with_suffix(".log")
    linha = lote.avaliar_execucao(registro, entrada, txt, oficial, refs, log)
    assert linha["status_validacao"] == "certificada", log.read_text(encoding="utf-8")
    assert linha["grade_certificada"] and linha["hard_ok"] and linha["atingiu_otimo"]
    assert linha["prova_otimo"] == "limite_inferior"
    assert linha["faltantes"] == linha["validador_warnings"] == linha["validador_violacoes"] == 0
    assert linha["fo"] == linha["soft_room_stability"] == linha["validador_fo"] == 1
    assert linha["grade_sha256"] == sha256_bytes(txt.read_bytes())
    assert linha["tempo_primeira_melhor_s"] == linha["tempo_primeiro_otimo_s"] == 5
    assert linha["tempo_primeiro_melhor_conhecido_s"] == 3 and linha["superou_melhor_conhecido"]
    assert linha["tempo_total_s"] == 10.2 and linha["tempo_busca_s"] == 7.1
    assert linha["iteracoes"] == (50 if metodo == "alns" else None)
    assert linha["avaliacoes"] == (24 if metodo == "brkga" else None)
    assert linha["geracoes"] == (3 if metodo == "brkga" else None)
    assert "Summary: Total Cost = 1" in log.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("fo", "valores", "otimo", "bks"),
    [
        (0, (), True, None),
        (1, (), None, None),
        (1, (("limite_inferior", 0), ("melhor_conhecido", 2)), None, True),
        (1, (("limite_inferior", 0), ("melhor_conhecido", 1)), None, True),
        (1, (("melhor_conhecido", 0),), False, False),
        (1, (("otimo_provado", 1),), True, True),
    ],
)
def test_bks_e_prova_independentes(entrada, oficial, fo, valores, otimo, bks):
    registro, txt = _execucao(entrada, "brkga", fo)
    linha = lote.avaliar_execucao(
        registro, entrada, txt, oficial, _referencias(entrada, valores), entrada.with_suffix(".log")
    )
    assert linha["grade_certificada"], linha["erro_validacao"]
    assert linha["atingiu_otimo"] is otimo and linha["atingiu_melhor_conhecido"] is bks
    assert linha["tempo_primeiro_otimo_s"] == (5 if otimo else None)


def test_bounds_incoerentes_e_hash(entrada, oficial):
    registro, txt = _execucao(entrada, "alns", 1)
    refs = _referencias(entrada, (("otimo_provado", 6), ("melhor_conhecido", 5)))
    log = entrada.with_suffix(".log")
    linha = lote.avaliar_execucao(registro, entrada, txt, oficial, refs, log)
    assert linha["grade_certificada"] and linha["atingiu_otimo"] is None
    assert not linha["referencias_coerentes"] and "Limite inferior" in linha["alertas_referencia"]
    path = entrada.with_suffix(".json")
    catalogo = json.loads(path.read_text())
    catalogo["referencias"][0]["instancia_sha256"] = "0" * 64
    catalogo["referencias"][1]["variante"] = "UD1"
    path.write_text(json.dumps(catalogo))
    ref = lote.ler_referencias(path, {"toy": entrada})["toy"]
    assert ref["otimo_referencia"] is ref["melhor_conhecido"] is ref["limite_inferior"] is None
    assert "desconsiderada" in ref["alertas_referencia"]
    registro["instancia_sha256"] = "0" * 64
    linha = lote.avaliar_execucao(registro, entrada, txt, oficial, refs, log)
    assert linha["status_validacao"] == "invalida" and "hash" in linha["erro_validacao"]


@pytest.mark.parametrize("defeito", ["outra_grade", "registro", "warning", "prazo", "hard"])
def test_nao_publica_fo_ou_tempo_sem_certificacao(entrada, oficial, defeito):
    registro, txt = _execucao(entrada, "alns", 1)
    refs = _referencias(entrada, (("melhor_conhecido", 1),))
    if defeito == "outra_grade":
        txt.write_text("A R2 0 0\nA R1 1 0\n")
    elif defeito == "registro":
        registro["depois"]["avaliacao"]["soft_penalidades"]["room_stability"] += 1
    elif defeito == "warning":
        with txt.open("a") as saida:
            saida.write("A R1 0 0\n")
    elif defeito == "prazo":
        registro["contabilidade"]["limite_s"] = 4
    elif defeito == "hard":
        txt.write_text("A R1 0 0\n")
    log = entrada.with_suffix(".log")
    linha = lote.avaliar_execucao(registro, entrada, txt, oficial, refs, log)
    assert linha["status_validacao"] == "invalida" and not linha["grade_certificada"]
    assert linha["fo"] is linha["tempo_primeira_melhor_s"] is linha["atingiu_otimo"] is None
    assert linha["erro_validacao"] in log.read_text(encoding="utf-8")
    if defeito == "warning":
        assert linha["validador_warnings"] == 1 and "WARNING:" in log.read_text(encoding="utf-8")
    if defeito == "hard":
        assert linha["validador_hard_lectures"] == linha["hard_lectures"] == linha["faltantes"] == 1


def test_sem_grade_exige_ausencia_de_incumbente_e_orcamento_completo(entrada):
    registro, _ = _execucao(entrada, "brkga", 1)
    log = entrada.with_suffix(".log")
    refs = _referencias(entrada)
    registro["depois"] = None
    registro["brkga"]["eventos_melhoria"] = []
    linha = lote.avaliar_execucao(registro, entrada, None, Path("inexistente"), refs, log)
    assert linha["status_validacao"] == "sem_solucao" and linha["erro_validacao"] is None
    assert linha["fo"] is linha["tempo_primeiro_otimo_s"] is linha["atingiu_otimo"] is None
    registro["orcamento"]["orcamento_completo"] = False
    linha = lote.avaliar_execucao(registro, entrada, None, Path("inexistente"), refs, log)
    assert linha["status_validacao"] == "invalida"


def test_compilacao_recusa_fonte_divergente(tmp_path):
    fonte = tmp_path / "tests/fixtures/itc2007/validator.cc"
    fonte.parent.mkdir(parents=True)
    fonte.write_text("// arquivo substituido")
    with pytest.raises(ValueError, match="SHA-256"):
        lote.compilar_validador(tmp_path, tmp_path / "bin")


@pytest.mark.parametrize(
    ("de", "para"),
    [
        ("Lectures (hard) : 0", "Lectures (hard) : 1"),
        ("Conflicts (hard) : 0", "Conflicts (hard) : 1"),
        ("Availability (hard) : 0", "Availability (hard) : 1"),
        ("RoomOccupation (hard) : 0", "RoomOccupation (hard) : 1"),
        ("RoomCapacity (soft) : 0", "RoomCapacity (soft) : 1"),
        ("MinWorkingDays (soft) : 0", "MinWorkingDays (soft) : 1"),
        ("CurriculumCompactness (soft) : 0", "CurriculumCompactness (soft) : 1"),
        ("RoomStability (soft) : 1", "RoomStability (soft) : 0"),
        ("Summary: Total Cost = 1", "Summary: Total Cost = 0"),
        ("Summary: Total Cost = 1", "Summary: Violations = 1, Total Cost = 1"),
    ],
)
def test_rejeita_divergencia_em_cada_parcela_e_total(entrada, oficial, monkeypatch, de, para):
    registro, txt = _execucao(entrada, "brkga", 1)
    real = lote.subprocess.run

    def alterar(*args, **kwargs):
        processo = real(*args, **kwargs)
        assert de in processo.stdout
        processo.stdout = processo.stdout.replace(de, para)
        return processo

    monkeypatch.setattr(lote.subprocess, "run", alterar)
    linha = lote.avaliar_execucao(
        registro, entrada, txt, oficial, _referencias(entrada), entrada.with_suffix(".log")
    )
    assert linha["status_validacao"] == "invalida" and "divergente" in linha["erro_validacao"]
    assert linha["fo"] is linha["tempo_primeira_melhor_s"] is None


def test_sem_veredito_tecnico_preserva_log_e_permite_retomada(entrada, oficial, monkeypatch):
    registro, txt = _execucao(entrada, "brkga", 1)
    log = entrada.with_suffix(".log")

    def expirar(*args, **kwargs):
        raise lote.subprocess.TimeoutExpired("validator", 60, output=b"inicio")

    monkeypatch.setattr(lote.subprocess, "run", expirar)
    with pytest.raises(lote.subprocess.TimeoutExpired):
        lote.avaliar_execucao(registro, entrada, txt, oficial, _referencias(entrada), log)
    conteudo = log.read_text(encoding="utf-8")
    assert "erro_tecnico" in conteudo and "TimeoutExpired" in conteudo and "inicio" in conteudo
