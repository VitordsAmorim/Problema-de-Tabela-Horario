"""Contratos de produção, incumbente admissível e cronograma."""

import copy
import importlib.util
import random

import pytest

from tests.apoio.alns import params, rodar
from tests.apoio.caminhos import INSTANCIA_TOY
from tests.apoio.ufes import contexto, inserir
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.solution.operacoes import desalocar
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.base import SOLVERS

pytestmark = pytest.mark.integracao


def test_apenas_alns_proposto_exposto():
    assert set(SOLVERS) == {"alns_proposto"}
    for nome in ("tabu_search", "busca_local", "ruin_recriate", "alns_sbpo"):
        assert importlib.util.find_spec("timetable.solver." + nome) is None


def test_parametro_desconhecido_nao_e_ignorado(solucao_construtivo_toy):
    ctx = montar_contexto(INSTANCIA_TOY)
    with pytest.raises(ValueError, match="desconhecidos"):
        SOLVERS["alns_proposto"](
            solucao_construtivo_toy.solucao, ctx, params={"itres": 3}, rng=random.Random(1)
        )


@pytest.mark.parametrize("modo", ["roleta_pesos", "desconhecido"])
def test_producao_recusa_selecao_desconhecida(modo):
    ctx = contexto()
    with pytest.raises(ValueError, match="selecao_reativa"):
        rodar(ctx, Solucao(), selecao_operador=modo)


def test_controle_uniforme_mantem_grade_completa_e_probabilidades(solucao_construtivo_toy):
    ctx = montar_contexto(INSTANCIA_TOY)
    sol = copy.deepcopy(solucao_construtivo_toy.solucao)
    res = rodar(ctx, sol, iters=740, max_iters_sem_melhoria=741, selecao_operador="uniforme")
    assert res.avaliacao_final.hard_ok and sol.total_alocadas() == len(ctx.aulas)
    for tipo in ("destroy", "repair"):
        stats = [s for s in res.estatisticas_operadores if s.tipo_operador == tipo]
        assert sum(s.vezes_usado for s in stats) == 740
        assert all(s.prob_selecao == 1 / len(stats) and s.ultima_atualizacao is None for s in stats)


def test_incumbente_admissivel_sobrevive_a_candidata_parcial_barata(monkeypatch):
    import timetable.solver.alns.ufes.algoritmo as modulo

    ctx = contexto()
    sol = Solucao()
    inserir(ctx, sol)
    inicial = copy.deepcopy(sol)

    def destruir(**kwargs):
        desalocar(kwargs["sol"], ctx.problema, ctx.aulas[0])
        return [ctx.aulas[0].id_aula]

    monkeypatch.setattr(modulo, "_aplicar_destroy", destruir)
    monkeypatch.setattr(modulo, "_aplicar_repair", lambda **kwargs: ([], 1))
    # Penalidade zero torna a solução parcial tão barata quanto a admissível.
    res = rodar(ctx, sol, penalidade_nao_alocada=0.0, iters=3)
    assert res.n_inviaveis_aceitas > 0
    assert sol == inicial
    assert res.avaliacao_final.hard_ok
    assert all(res.trajetoria.best_hard_ok)


def test_candidata_com_conflito_duro_e_rejeitada(monkeypatch):
    import timetable.solver.alns.ufes.algoritmo as modulo

    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    inicial = copy.deepcopy(sol)

    def corromper(**kwargs):
        from timetable.problems.ufes.domain.slots import Periodo
        from timetable.problems.ufes.solution.solucao import Alocacao

        atual = kwargs["sol"].alocacoes["A#1"]
        kwargs["sol"].alocacoes["A#1"] = Alocacao(Periodo(99, 99), atual.recurso, atual.professor)
        return [], 0

    monkeypatch.setattr(modulo, "_aplicar_destroy", lambda **kwargs: [])
    monkeypatch.setattr(modulo, "_aplicar_repair", corromper)
    res = rodar(ctx, sol, iters=2)
    assert sol == inicial
    assert not any(res.trajetoria.aceito)


def test_alns_pode_recuperar_solucao_vazia():
    ctx, sol = contexto(), Solucao()
    res = rodar(ctx, sol, iters=2)
    assert res.avaliacao_final.hard_ok
    assert sol.total_alocadas() == 1


def test_adaptador_equivale_a_chamada_direta(solucao_construtivo_toy):
    ctx = montar_contexto(INSTANCIA_TOY)
    a = copy.deepcopy(solucao_construtivo_toy.solucao)
    b = copy.deepcopy(a)
    direto = rodar(ctx, a)
    adaptado = SOLVERS["alns_proposto"](b, ctx, params=params(), rng=random.Random(42))
    assert a == b
    assert direto.trajetoria == adaptado.resultado_bruto.trajetoria
    assert direto.avaliacao_final == adaptado.avaliacao_final


def test_cronograma_derivado_e_orcamento_real(solucao_construtivo_toy):
    ctx = montar_contexto(INSTANCIA_TOY)
    res = rodar(ctx, solucao_construtivo_toy.solucao, razao_declinio=0.01)
    c = res.cronograma_efetivo
    assert c["taxa_resfriamento"] ** 10 == pytest.approx(0.01)
    assert c["temperatura_minima"] == pytest.approx(c["temperatura_inicial"] * 0.01)
    assert res.iteracoes == 10


@pytest.mark.parametrize("rho", [0, -1, 1.1])
def test_cronograma_rejeita_razao_invalida(rho):
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    with pytest.raises(ValueError):
        rodar(ctx, sol, razao_declinio=rho)
