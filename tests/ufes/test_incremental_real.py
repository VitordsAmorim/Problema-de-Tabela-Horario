"""Oráculo completo independente, por componente e por trajetória."""

import copy
import random

import pytest

from tests.apoio.alns import rodar
from tests.apoio.caminhos import RAIZ
from tests.apoio.ufes import contexto, inserir
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.evaluation.incremental import InsercaoIncremental
from timetable.problems.ufes.models.problema import Curriculo, Curso, Turno
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Alocacao, Solucao
from timetable.solver.alns.ufes.reparacao import _listar_candidatos_viaveis

pytestmark = pytest.mark.regressao


@pytest.mark.parametrize(
    "nome", ["toy_UFES.ctt", "ALG_20232.txt", "ALG_20241.txt", "VIX_20232.txt", "VIX_20241.txt"]
)
def test_delta_seis_componentes_em_sequencia_de_insercoes_e_remocoes(nome):
    ctx = montar_contexto(RAIZ / "data" / "instances" / "ufes" / nome)
    sol = Solucao()
    incremental = InsercaoIncremental(ctx.avaliador)
    rng = random.Random(178)
    aulas = list(ctx.aulas)
    rng.shuffle(aulas)
    verificadas = 0
    for aula in aulas:
        candidatos = _listar_candidatos_viaveis(
            sol=sol,
            problema=ctx.problema,
            aula=aula,
            doms=ctx.doms,
            cache=ctx.cache,
            checar_regras_de_dominio=True,
        )
        rng.shuffle(candidatos)
        for op, prof in candidatos[:5]:
            original = copy.deepcopy(sol)
            previstas = incremental.penalidades_insercao(sol, aula, op.periodo, op.recurso, prof)
            objetivo = incremental.objetivo_insercao(sol, aula, op.periodo, op.recurso, prof)
            assert sol == original
            alocar(sol, ctx.problema, aula, op.periodo, op.recurso, prof)
            completa = ctx.avaliador.avaliar(sol)
            assert previstas == completa.soft_penalidades
            assert objetivo == completa.objetivo
            desalocar(sol, ctx.problema, aula)
            assert sol == original
            verificadas += 1
        if candidatos:
            op, prof = candidatos[0]
            alocar(sol, ctx.problema, aula, op.periodo, op.recurso, prof)
    assert verificadas >= 20


def test_trajetoria_incremental_igual_completa_740_iteracoes(solucao_construtivo_toy):
    ctx = montar_contexto(RAIZ / "data" / "instances" / "ufes" / "toy_UFES.ctt")
    a = copy.deepcopy(solucao_construtivo_toy.solucao)
    b = copy.deepcopy(a)
    params = dict(iters=740, max_iters_sem_melhoria=741)
    completo = rodar(ctx, a, avaliacao_incremental=False, **params)
    incremental = rodar(ctx, b, avaliacao_incremental=True, **params)
    assert a == b
    assert completo.trajetoria == incremental.trajetoria
    assert completo.avaliacao_final == incremental.avaliacao_final


@pytest.mark.parametrize(
    "turnos", [{}, {"U": Turno("U", 0, 5)}, {"M": Turno("M", 0, 1), "N": Turno("N", 4, 5)}]
)
def test_fronteiras_pesos_fracionarios_e_invalida_snapshot(turnos):
    cursos = {c: Curso(c, 1, ["P"], 3, 1, 20, "S") for c in "AB"}
    currs = {"C": Curriculo("C", list(turnos), [], ["A", "B"])}
    ctx = contexto(cursos, turnos=turnos, curriculos=currs)
    ctx.avaliador.pesos_soft = {
        "estabilidade_sala": 1.0, "optativas_turno": 1.0,
        "janelas_professor": 0.1,
        "estabilidade_horario": 0.3,
        "compactacao_curriculo": 0.0,
        "sobrecarga_professor": 2.7,
    }
    sol = Solucao()
    inserir(ctx, sol, aula=0, dia=0, h=5)
    inserir(ctx, sol, aula=1, dia=1, h=0, sala="r2")
    inc = InsercaoIncremental(ctx.avaliador)
    aula = ctx.aulas[2]
    for d in range(2):
        for h in range(6):
            op = Periodo(d, h)
            recurso = Recurso("SALA", "r", 50)
            previstas = inc.penalidades_insercao(sol, aula, op, recurso, "P")
            fo = inc.objetivo_insercao(sol, aula, op, recurso, "P")
            # Inclui posições conflitantes para testar a aritmética soft.
            # Injeta numa cópia; a API de produção agora recusa tais posições.
            candidata = copy.deepcopy(sol)
            candidata.alocacoes[aula.id_aula] = Alocacao(op, recurso, "P")
            av = ctx.avaliador.avaliar(candidata)
            assert previstas == av.soft_penalidades
            assert fo == av.objetivo
    # Mesma quantidade de aulas, mas substituição direta da alocação.
    sol.alocacoes[ctx.aulas[0].id_aula] = Alocacao(Periodo(1, 2), recurso, "P")
    previstas = inc.penalidades_insercao(sol, aula, Periodo(0, 0), recurso, "P")
    alocar(sol, ctx.problema, aula, Periodo(0, 0), recurso, "P")
    assert previstas == ctx.avaliador.avaliar(sol).soft_penalidades
