import csv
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


def test_reproduz_as_seis_grades_publicadas_de_vitoria():
    with (MANUAL / "resultados/fo_ufes.csv").open(encoding="utf-8", newline="") as arquivo:
        referencias = list(csv.DictReader(arquivo))
    assert len(referencias) == 6
    for linha in referencias:
        nome = linha["instancia"]
        ctx = montar_contexto(INSTANCIAS / f"{nome}.txt")
        resultado = avaliar_manual_txt(MANUAL / "solucoes" / f"{nome}.txt", ctx)
        [grade] = resultado["atribuicoes"]
        assert grade["factivel"] and grade["violacoes_hard"] == []
        assert resultado["aulas_no_txt"] == int(linha["aulas"])
        assert resultado["fo_manual"] == float(linha["fo"])
        assert grade["custos_ponderados"] == {c: float(linha[c]) for c in COMPONENTES}


def test_alegre_docentes_por_encontro_e_confirmacao(tmp_path):
    nome = "ALG_20232"
    ctx = montar_contexto(INSTANCIAS / f"{nome}.txt")
    fonte = PACOTES / nome / "fontes_originais" / f"{nome}_SolManual.txt"
    resultado = avaliar_manual_txt(fonte, ctx)
    assert resultado["fo_manual"] is None
    assert resultado["aulas_no_txt"] == resultado["aulas_esperadas"] == 94
    assert len(resultado["atribuicoes"]) == resultado["atribuicoes_factiveis"] == 16
    valores = {a["fo"] for a in resultado["atribuicoes"]}
    assert (len(valores), min(valores), max(valores)) == (10, 11535, 12885)

    # Uma cópia de teste com os quatro docentes explícitos reproduz aquele cenário.
    cenario = resultado["atribuicoes"][3]
    linhas = fonte.read_text(encoding="utf-8").splitlines()
    for aula, docente in cenario["docentes"].items():
        numero = resultado["docencia_a_confirmar"][aula]["linha"]
        linhas[numero - 1] += f" {docente}"
    explicita = tmp_path / "grade.txt"
    explicita.write_text("\n".join(reversed(linhas)), encoding="utf-8")
    completa = avaliar_manual_txt(explicita, ctx)
    assert completa["fo_manual"] == cenario["fo"]
    assert completa["docencia_a_confirmar"] == {}
    assert completa["atribuicoes"][0]["custos_ponderados"] == cenario["custos_ponderados"]


def test_alegre_preserva_conflitos_e_fixacao():
    nome = "ALG_20241"
    ctx = montar_contexto(INSTANCIAS / f"{nome}.txt")
    fonte = PACOTES / nome / "fontes_originais" / f"{nome}_SolManual.txt"
    resultado = avaliar_manual_txt(fonte, ctx)
    assert resultado["aulas_no_txt"] == resultado["aulas_esperadas"] == 79
    assert resultado["fo_manual"] is None and resultado["atribuicoes_factiveis"] == 0
    assert len(resultado["atribuicoes"]) == 4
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
