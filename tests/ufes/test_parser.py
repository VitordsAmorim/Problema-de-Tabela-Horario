"""
Testes do parser e do modelo de domínio.

Garantem que todas as instâncias do repositório continuam parseáveis e que
o contrato entre parsing e o restante do pipeline (objeto Problema) se
mantém estável após refatorações.
"""
from __future__ import annotations

import pytest

from tests.apoio.caminhos import DIR_INSTANCIAS

INSTANCIAS = sorted(
    p for p in DIR_INSTANCIAS.iterdir() if p.suffix in {".ctt", ".txt"}
)

# 2026-09-08: CC recebeu recursos; validação estrutural já não exige xfail.


pytestmark = pytest.mark.rapido


def test_ha_instancias_no_repositorio():
    assert INSTANCIAS, f"nenhuma instância encontrada em {DIR_INSTANCIAS}"


@pytest.mark.parametrize(
    "caminho", INSTANCIAS, ids=lambda p: p.name
)
def test_parse_instancia(caminho):
    from timetable.problems.ufes.parsing.parser_ctt import load_ctt

    problema = load_ctt(str(caminho))

    assert problema.nome
    assert problema.dias > 0
    assert problema.horarios_por_dia > 0
    assert problema.total_periodos == problema.dias * problema.horarios_por_dia
    assert problema.cursos, "instância sem cursos"
    assert problema.salas or problema.laboratorios, "instância sem recursos"
    assert problema.curriculos, "instância sem currículos"

    # Consistência interna: currículos só referenciam cursos existentes.
    for curriculo in problema.curriculos.values():
        for codigo in curriculo.codigos_cursos:
            assert codigo in problema.cursos, (
                f"currículo {curriculo.codigo} referencia curso inexistente {codigo}"
            )

    # Fixações e indisponibilidades dentro do intervalo válido.
    for af in problema.aulas_fixas:
        assert 0 <= af.dia < problema.dias
        assert 0 <= af.horario < problema.horarios_por_dia
    for ind in problema.indisponibilidades:
        assert 0 <= ind.dia < problema.dias
        assert 0 <= ind.horario < problema.horarios_por_dia


def test_dominio_extraido_do_parser_e_reexportado():
    """O re-export de compatibilidade deve apontar para a MESMA classe."""
    from timetable.problems.ufes.models.problema import Problema as ProblemaModels
    from timetable.problems.ufes.parsing.parser_ctt import Problema as ProblemaParser

    assert ProblemaModels is ProblemaParser


def test_expansao_de_aulas(ctx_toy):
    problema, aulas = ctx_toy["problema"], ctx_toy["aulas"]
    esperado = sum(c.aulas for c in problema.cursos.values())
    assert len(aulas) == esperado
    assert len({a.id_aula for a in aulas}) == len(aulas), "ids de aula duplicados"


def test_dominios_nao_vazios(ctx_toy):
    doms = ctx_toy["doms"]
    aulas = ctx_toy["aulas"]
    assert set(doms.keys()) == {a.id_aula for a in aulas}
    for id_aula, dominio in doms.items():
        assert dominio, f"aula {id_aula} com domínio vazio na toy_UFES"
