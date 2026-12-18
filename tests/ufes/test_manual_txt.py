import csv
from collections import Counter
from pathlib import Path

import pytest

from timetable.experiments.referencia_ufes.manual_txt import avaliar_manual_txt
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.referencia_institucional import COMPONENTES

pytestmark = pytest.mark.rapido
RAIZ = Path(__file__).resolve().parents[2]
INSTANCIAS = RAIZ / "data/instances/ufes"
PACOTES = RAIZ / "data/pacotes_instancias/ufes"
MANUAL = RAIZ / "outputs/ufes/referencia_ufes"


def test_reproduz_as_referencias_manuais_dos_dois_campi():
    with (MANUAL / "resultados/fo_ufes.csv").open(encoding="utf-8", newline="") as arquivo:
        referencias = list(csv.DictReader(arquivo))
    assert len(referencias) == 8
    assert {r["instancia"] for r in referencias} == {
        "VIX_20232", "VIX_20241", "VIX_20251", "VIX_20252", "VIX_20261", "VIX_20262",
        "ALG_20232", "ALG_20241",
    }
    for linha in referencias:
        nome = linha["instancia"]
        ctx = montar_contexto(INSTANCIAS / f"{nome}.txt")
        resultado = avaliar_manual_txt(MANUAL / "solucoes" / f"{nome}.txt", ctx)
        [grade] = resultado["atribuicoes"]
        assert grade["factivel"] and grade["violacoes_hard"] == []
        assert resultado["aulas_no_txt"] == int(linha["aulas"])
        assert resultado["fo_manual"] == float(linha["fo"])
        assert grade["custos_ponderados"] == {c: float(linha[c]) for c in COMPONENTES}


@pytest.mark.parametrize(("nome", "base", "docentes", "fo"), [
    ("ALG_20232", PACOTES / "ALG_20232/fontes_originais/ALG_20232_SolManual.txt", {
        ("INTROINFO", "2", "5"): "Larice", ("INTROINFO", "4", "4"): "Larice",
        ("PROG1SI", "0", "5"): "Dayan", ("PROG1SI", "3", "5"): "Dayan",
    }, 12835),
    ("ALG_20241", MANUAL / "conferencia/proposta_ALG_20241.txt", {
        ("FPW", "0", "4"): "Gio", ("FPW", "2", "4"): "Gio",
    }, 9175),
])
def test_referencia_alegre_reproduz_encontros_e_docentes_adotados(nome, base, docentes, fo):
    ctx = montar_contexto(INSTANCIAS / f"{nome}.txt")
    adotada = MANUAL / "solucoes" / f"{nome}.txt"
    recebidas = Counter(tuple(s.split()) for s in base.read_text(encoding="utf-8").splitlines()
                        if s.strip())
    linhas = [s.split() for s in adotada.read_text(encoding="utf-8").splitlines()
              if s.strip() and not s.startswith("#")]
    assert Counter(tuple(l[:4]) for l in linhas) == recebidas
    assert all(prof == ctx.problema.cursos[curso].professores[0]
               for curso, _, _, _, prof in linhas)
    assert {(curso, dia, h): prof for curso, _, dia, h, prof in linhas
            if len(ctx.problema.cursos[curso].professores) > 1} == docentes
    resultado = avaliar_manual_txt(adotada, ctx)
    assert resultado["fo_manual"] == fo
    assert resultado["atribuicoes"][0]["violacoes_hard"] == []


def test_alegre_docente_por_disciplina_no_txt_original_e_com_nome_informado(tmp_path):
    nome = "ALG_20232"
    ctx = montar_contexto(INSTANCIAS / f"{nome}.txt")
    fonte = PACOTES / nome / "fontes_originais" / f"{nome}_SolManual.txt"
    resultado = avaliar_manual_txt(fonte, ctx)
    assert resultado["fo_manual"] == 12835
    assert resultado["docentes_por_disciplina"] == {"INTROINFO": "Larice", "PROG1SI": "Dayan"}
    assert resultado["aulas_no_txt"] == resultado["aulas_esperadas"] == 94
    assert len(resultado["atribuicoes"]) == resultado["atribuicoes_factiveis"] == 1
    # Um docente explícito em um encontro identifica a disciplina inteira.
    texto = fonte.read_text(encoding="utf-8").replace(
        "INTROINFO lab1 4 4", "INTROINFO lab1 4 4 Alex"
    )
    explicita = tmp_path / "grade.txt"
    explicita.write_text("\n".join(reversed(texto.splitlines())), encoding="utf-8")
    completa = avaliar_manual_txt(explicita, ctx)
    assert completa["docentes_por_disciplina"] == {"INTROINFO": "Alex", "PROG1SI": "Dayan"}
    assert completa["atribuicoes_factiveis"] == 1
    explicita.write_text(texto.replace("INTROINFO lab1 2 5", "INTROINFO lab1 2 5 Alex"),
                        encoding="utf-8")
    assert avaliar_manual_txt(explicita, ctx)["fo_manual"] == completa["fo_manual"]
    assert completa["docencia_a_confirmar"] == {}
    explicita.write_text(texto.replace("INTROINFO lab1 2 5", "INTROINFO lab1 2 5 Larice"),
                        encoding="utf-8")
    with pytest.raises(ValueError, match="INTROINFO: docentes distintos"):
        avaliar_manual_txt(explicita, ctx)


def test_alegre_preserva_conflitos_e_fixacao():
    nome = "ALG_20241"
    ctx = montar_contexto(INSTANCIAS / f"{nome}.txt")
    fonte = PACOTES / nome / "fontes_originais" / f"{nome}_SolManual.txt"
    resultado = avaliar_manual_txt(fonte, ctx)
    assert resultado["aulas_no_txt"] == resultado["aulas_esperadas"] == 79
    assert resultado["fo_manual"] is None and resultado["atribuicoes_factiveis"] == 0
    assert resultado["docentes_por_disciplina"] == {"FPW": "Gio"}
    assert len(resultado["atribuicoes"]) == 1
    for grade in resultado["atribuicoes"]:
        assert grade["fo"] is None and grade["custos_ponderados"] is None
        violacoes = grade["violacoes_hard"]
        assert len(violacoes) == 5
        assert sum("Recurso duplo | S4" in v for v in violacoes) == 4
        assert any("Fixa | EMPRENDCC#1" in v for v in violacoes)


def test_recusa_grade_com_contagem_divergente_mesmo_com_total_correto(tmp_path):
    nome = "ALG_20232"
    ctx = montar_contexto(INSTANCIAS / f"{nome}.txt")
    fonte = PACOTES / nome / "fontes_originais" / f"{nome}_SolManual.txt"
    linhas = fonte.read_text(encoding="utf-8").splitlines()
    linhas[0] = linhas[-1]
    incompleta = tmp_path / "incompleta.txt"
    incompleta.write_text("\n".join(linhas), encoding="utf-8")
    with pytest.raises(ValueError, match="CALCA: 2 encontros no TXT, esperados 3"):
        avaliar_manual_txt(incompleta, ctx)
