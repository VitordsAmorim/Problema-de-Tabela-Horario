"""Construção ITC: domínio, deltas e orçamento conferidos independentemente."""

import random
from dataclasses import replace

import pytest

from tests.apoio.itc import DADOS, TOY, conferir_oficial
from timetable.problems.itc2007.cb_ctt import (
    Alocacao,
    Solucao,
    avaliar,
    escrever_solucao,
    ler_instancia,
)
from timetable.solver.construtivos.itc2007.cb_ctt import Estado, ParametrosConstrucao, construir

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize("numero", range(1, 22))
def test_inicial_factivel_validada_oficialmente_nas_21_instancias(numero, oficial, tmp_path):
    path = DADOS / f"comp{numero:02}.ctt"
    inst = ler_instancia(path)
    resultado = construir(inst, seed=42, parametros=ParametrosConstrucao(tempo_max_s=None))
    assert resultado.avaliacao.hard_ok
    assert len(resultado.solucao.alocacoes) == inst.total_aulas
    saida = tmp_path / "inicial.out"
    escrever_solucao(saida, inst, resultado.solucao)
    conferir_oficial(oficial, path, saida, resultado.avaliacao)


def test_deltas_de_insercao_e_remocao_batem_com_avaliacao_completa(tmp_path):
    path = tmp_path / "toy.ctt"
    path.write_text(TOY)
    inst = ler_instancia(path)
    rng = random.Random(61)
    estado = Estado(inst)
    ids = [(c.codigo, i) for c in inst.disciplinas.values() for i in range(c.aulas)]
    for _ in range(100):
        aula = rng.choice(ids)
        if aula in estado.alocacoes:
            estado.remover(aula)
        else:
            for d, p, salas in estado.periodos_livres(aula[0]):
                antes = avaliar(inst, estado.solucao()).objetivo
                for r in salas:
                    a = Alocacao(aula[0], r, d, p)
                    delta = estado.delta(aula[0], r, d, p)
                    estado.inserir(aula, a)
                    depois = avaliar(inst, estado.solucao()).objetivo
                    assert depois - antes == delta
                    estado.remover(aula)
            livres = estado.periodos_livres(aula[0])
            if livres:
                d, p, salas = rng.choice(livres)
                estado.inserir(aula, Alocacao(aula[0], rng.choice(salas), d, p))


def test_capacidade_e_soft_mesmo_quando_nenhuma_sala_e_grande(tmp_path):
    path = tmp_path / "toy.ctt"
    path.write_text(TOY.replace("A t1 2 2 30", "A t1 2 2 100"))
    inst = ler_instancia(path)
    res = construir(inst, seed=42)
    assert res.avaliacao.hard_ok
    assert res.avaliacao.custos["room_capacity"] >= 120


def test_orcamento_limitado_reprodutivel_e_sem_falsa_factibilidade():
    inst = ler_instancia(DADOS / "comp01.ctt")
    params = ParametrosConstrucao(reinicios=2, max_passos=2, tempo_max_s=None)
    a = construir(inst, seed=1, parametros=params)
    b = construir(inst, seed=1, parametros=params)
    assert a.solucao == b.solucao and a.tentativas == b.tentativas
    assert not a.avaliacao.hard_ok and a.avaliacao.aulas_faltantes > 0
    assert len(a.tentativas) == 3
    assert all(t["passos"] <= 2 for t in a.tentativas)
    assert a.motivo_parada == "reinicios"


def test_instancia_impossivel_encerra_sem_reconstrucao_implicita(tmp_path):
    path = tmp_path / "toy.ctt"
    path.write_text(TOY)
    inst = ler_instancia(path)
    inst = replace(inst, indisponibilidades=frozenset(
        (c, d, p) for c in inst.disciplinas for d in range(inst.dias)
        for p in range(inst.periodos_por_dia)))
    resultado = construir(inst, seed=42, parametros=ParametrosConstrucao(reinicios=1))
    assert resultado.solucao == Solucao()
    assert not resultado.avaliacao.hard_ok
    assert len(resultado.tentativas) == 2


@pytest.mark.parametrize("kwargs", [{"max_passos": 0}, {"reinicios": -1},
                                    {"max_ejecoes": -1}, {"tempo_max_s": float("nan")}])
def test_orcamento_invalido(kwargs):
    with pytest.raises(ValueError):
        construir(ler_instancia(DADOS / "comp01.ctt"), seed=0,
                  parametros=ParametrosConstrucao(**kwargs))
