"""Política institucional: fixa preserva período/docente e sala explícita."""

import copy
import random

import pytest

from timetable.problems.ufes.constraints.hard_checks import violacoes_hard
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.evaluation.incremental import InsercaoIncremental
from timetable.experiments.artefatos import estado_solucao, restaurar_solucao
from timetable.problems.ufes.models.problema import AulaFixa, Curso, Indisponibilidade
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Alocacao, Solucao
from timetable.solver.alns.ufes.algoritmo import REPAIR_OPERATOR_STATES, _aplicar_repair
from timetable.solver.alns.ufes.destrutivos import DESTROY_OPS_DISPONIVEIS, _remover_ids, aplicar_destroy
from timetable.solver.alns.ufes.moves import tentar_swap_completo
from tests.ufes.test_corretude import contexto, inserir, conferir_indices
from tests.solver.test_solver_interface import rodar


def cenario(sala_fixa=None, *, fixar_segunda=False):
    ctx = contexto(
        {"A": Curso("A", 2, ["PA", "PB"], 2, 1, 20, "S")},
        fixas=[AulaFixa("A", 0, 0, sala_fixa)]
        + ([AulaFixa("A", 0, 1, "r2")] if fixar_segunda else []),
    )
    sol = Solucao()
    inserir(ctx, sol, prof="PB")
    inserir(ctx, sol, aula=1, h=1, sala="r2", prof="PB")
    vincular_professores_fixos(sol, ctx.aulas)
    return ctx, sol


@pytest.mark.parametrize("explicita", [False, True])
def test_destruicao_libera_somente_sala_nao_especificada(explicita):
    ctx, sol = cenario("r" if explicita else None)
    removidas = _remover_ids(
        sol=sol, problema=ctx.problema, aula_por_id=ctx.avaliador.aula_por_id,
        ids_remover=["A#1"],
    )
    assert removidas == ([] if explicita else ["A#1"])
    assert sol.professores_fixos == {"A#1": "PB"}
    conferir_indices(ctx, sol)


@pytest.mark.parametrize("nome", DESTROY_OPS_DISPONIVEIS)
def test_todos_destrutivos_protegem_sala_explicita_com_docentes_vinculados(nome):
    ctx, sol = cenario(fixar_segunda=True)
    segunda = sol.alocacoes["A#2"]
    removidas = aplicar_destroy(
        nome, sol=sol, problema=ctx.problema, aulas=ctx.aulas,
        aula_por_id=ctx.avaliador.aula_por_id, doms=ctx.doms,
        avaliador=ctx.avaliador, k=2, rng=random.Random(42),
    )
    assert set(removidas) <= {"A#1"}
    assert sol.alocacoes["A#2"] == segunda
    assert sol.professores_fixos == {"A#1": "PB", "A#2": "PB"}
    conferir_indices(ctx, sol)


@pytest.mark.parametrize("regra", ["valida", "capacidade", "tipo", "horario", "docente", "sala"])
def test_relocate_fixa_checa_regra_local_e_completa(regra):
    ctx, sol = cenario("r" if regra == "sala" else None)
    aula = ctx.aulas[0]
    desalocar(sol, ctx.problema, aula)
    periodo = Periodo(0, 1 if regra == "horario" else 0)
    recurso = {"capacidade": Recurso("SALA", "pequena", 5),
               "tipo": Recurso("LAB", "lab", 50)}.get(regra, Recurso("SALA", "r2", 50))
    professor = "PA" if regra == "docente" else "PB"
    erros = violacoes_hard(sol, ctx.problema, aula, periodo, recurso, professor, ctx.cache)
    # O certificado deve rejeitar também corrupção externa à API de alocação.
    sol.alocacoes[aula.id_aula] = Alocacao(periodo, recurso, professor)
    ok, completos = ctx.avaliador.checar_hard(sol)
    assert ok == (regra == "valida")
    assert bool(erros) == bool(completos) == (regra != "valida")


def test_fixa_indisponivel_nao_pode_ser_reparada():
    ctx = contexto(fixas=[AulaFixa("A", 0, 0)], indisps=[Indisponibilidade("A", 0, 0)])
    assert ctx.doms["A#1"] == []
    assert any("Indisp" in e for e in violacoes_hard(
        Solucao(), ctx.problema, ctx.aulas[0], Periodo(0, 0),
        Recurso("SALA", "r2", 50), "PA", ctx.cache,
    ))


@pytest.mark.parametrize("explicita", [False, True])
def test_swap_de_salas_no_mesmo_horario_e_ocupacao(explicita):
    ctx = contexto(
        {c: Curso(c, 1, ["P" + c], 1, 1, 20, "S") for c in "AB"},
        fixas=[AulaFixa("A", 0, 0, "r" if explicita else None), AulaFixa("B", 0, 0)],
    )
    sol = Solucao()
    inserir(ctx, sol)
    inserir(ctx, sol, aula=1, sala="r2")
    vincular_professores_fixos(sol, ctx.aulas)
    original = copy.deepcopy(sol)
    parcial = copy.deepcopy(sol)
    desalocar(parcial, ctx.problema, ctx.aulas[0])
    assert any("Recurso ocupado" in e for e in violacoes_hard(
        parcial, ctx.problema, ctx.aulas[0], Periodo(0, 0),
        Recurso("SALA", "r2", 50), "PA", ctx.cache,
    ))
    assert tentar_swap_completo(sol, ctx.problema, *ctx.aulas, ctx.cache).ok != explicita
    if explicita:
        assert sol == original
    else:
        assert sol.alocacoes["A#1"].recurso.codigo == "r2"
    assert ctx.avaliador.checar_hard(sol) == (True, [])
    conferir_indices(ctx, sol)


@pytest.mark.parametrize("op", REPAIR_OPERATOR_STATES, ids=lambda op: op.nome_operador)
def test_todos_reparos_preservam_docente_e_horario(op):
    ctx, sol = cenario()
    desalocar(sol, ctx.problema, ctx.aulas[0])
    ids, total = _aplicar_repair(
        operador=op, sol=sol, problema=ctx.problema, aulas=ctx.aulas,
        aula_por_id=ctx.avaliador.aula_por_id, doms=ctx.doms, avaliador=ctx.avaliador,
        cache=ctx.cache, ids_removidas=["A#1"], checar_regras_de_dominio=True,
        rng=random.Random(42),
    )
    assert ids == ["A#1"] and total == 1
    assert sol.alocacoes["A#1"].professor == "PB"
    assert sol.alocacoes["A#1"].periodo == Periodo(0, 0)
    assert ctx.avaliador.checar_hard(sol) == (True, [])
    conferir_indices(ctx, sol)


def test_delta_sala_igual_completo_e_alns_melhora_fixa():
    ctx, sol = cenario(fixar_segunda=True)
    inicial = copy.deepcopy(sol)
    aval_antes = ctx.avaliador.avaliar(sol)
    assert aval_antes.soft_penalidades["estabilidade_sala"] == 1
    desalocar(sol, ctx.problema, ctx.aulas[0])
    incremental = InsercaoIncremental(ctx.avaliador)
    for op in ctx.doms["A#1"]:
        antes = copy.deepcopy(sol)
        previstos = incremental.penalidades_insercao(
            sol, ctx.aulas[0], op.periodo, op.recurso, "PB",
        )
        fo = incremental.objetivo_insercao(sol, ctx.aulas[0], op.periodo, op.recurso, "PB")
        assert sol == antes
        alocar(sol, ctx.problema, ctx.aulas[0], op.periodo, op.recurso, "PB")
        completa = ctx.avaliador.avaliar(sol)
        assert previstos == completa.soft_penalidades
        assert fo == completa.objetivo
        desalocar(sol, ctx.problema, ctx.aulas[0])
    finais = []
    for inc in [False, True]:
        s = copy.deepcopy(inicial)
        res = rodar(ctx, s, iters=10, max_iters_sem_melhoria=11,
                    destroy_ops_ativos=["random_destroy"],
                    repair_ops_ativos=["best_insertion_repair"], avaliacao_incremental=inc)
        assert s.alocacoes["A#1"].professor == "PB"
        assert s.alocacoes["A#1"].periodo == Periodo(0, 0)
        assert s.alocacoes["A#1"].recurso.codigo == "r2"
        assert res.avaliacao_final.hard_ok
        assert res.avaliacao_final.soft_penalidades["estabilidade_sala"] == 0
        finais.append((s, res.trajetoria))
    assert finais[0] == finais[1]


def test_referencia_persistida_nao_pode_ser_redefinida_pela_alocacao():
    ctx, sol = cenario()
    payload = estado_solucao(sol, ctx)["solucao"]
    assert restaurar_solucao(payload, ctx) == sol
    payload["alocacoes"][0]["professor"] = "PA"
    with pytest.raises(ValueError, match="Professor fixo"):
        restaurar_solucao(payload, ctx)
    desalocar(sol, ctx.problema, ctx.aulas[0])
    inserir(ctx, sol, prof="PA")
    with pytest.raises(ValueError, match="Professor fixo"):
        vincular_professores_fixos(sol, ctx.aulas)
