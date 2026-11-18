"""Diagnóstico distingue entrada inválida, busca sem testemunha e grade factível."""

import pytest

from scripts.dados.verificar_factibilidade_ufes import verificar
from tests.apoio.ufes import ENTRADA_MINIMA
from timetable.experiments.artefatos import restaurar_solucao
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.rapido


def test_testemunha_completa_e_revalidada_sem_modificar_entrada(tmp_path):
    arquivo = tmp_path / "valida.ctt"
    arquivo.write_text(ENTRADA_MINIMA, encoding="utf-8")
    antes = arquivo.read_bytes()
    r = verificar(arquivo, [42])
    assert r["factibilidade_comprovada"]
    ctx = montar_contexto(arquivo)
    sol = restaurar_solucao(r["testemunha"]["solucao"], ctx)
    assert ctx.avaliador.checar_hard(sol) == (True, [])
    assert sol.total_alocadas() == len(ctx.aulas)
    assert arquivo.read_bytes() == antes


def test_entrada_invalida_nao_e_declarada_inviavel(tmp_path):
    arquivo = tmp_path / "invalida.ctt"
    arquivo.write_text(ENTRADA_MINIMA.replace("Dias: 1", "Dias: 0"), encoding="utf-8")
    r = verificar(arquivo, [42])
    assert r["status"] == "entrada_invalida"
    assert r["erro_entrada"] and not r["tentativas"]
    assert not r["factibilidade_comprovada"] and "testemunha" not in r


def test_construcao_parcial_nao_certifica_factibilidade_ou_inviabilidade(tmp_path):
    arquivo = tmp_path / "sem_recurso_suficiente.ctt"
    arquivo.write_text(ENTRADA_MINIMA.replace("r 20", "r 5"), encoding="utf-8")
    r = verificar(arquivo, [42])
    assert r["status"] == "factibilidade_nao_comprovada"
    assert not r["factibilidade_comprovada"] and "testemunha" not in r
    assert r["tentativas"][0]["faltantes"] > 0
