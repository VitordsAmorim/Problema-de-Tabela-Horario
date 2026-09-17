"""Mesmas escolhas e estados com avaliação completa e incremental."""
import copy
import random

import pytest

from timetable.problems.ufes.evaluation.incremental import InsercaoIncremental
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.solution.operacoes import desalocar
from timetable.solver.alns.ufes.algoritmo import _repair_2stage, _listar_candidatos_viaveis
from timetable.solver.alns.ufes.algoritmo import _ordenar_aulas_para_reparo
from timetable.solver.alns.ufes.reparos.soft import _repair_por_soft
from tests.conftest import RAIZ


@pytest.mark.parametrize("nome", ["sobrecarga_professor", "compactacao_curriculo",
                                 "janelas_professor", "optativas_turno"])
@pytest.mark.parametrize("fracionarios", [False, True])
def test_reparo_especifico_preserva_escolhas(nome, fracionarios, solucao_construtivo_toy):
    ctx = montar_contexto(RAIZ / "data/instances/ufes/toy_UFES.ctt")
    if fracionarios:
        ctx.avaliador.pesos_soft = {k: 0.1 * (i + 1)
                                  for i, k in enumerate(ctx.avaliador.pesos_soft)}
    finais = []
    for inc in (False, True):
        sol = copy.deepcopy(solucao_construtivo_toy.solucao)
        ids = [a.id_aula for a in ctx.aulas if not a.eh_fixa][:5]
        for aid in ids:
            desalocar(sol, ctx.problema, ctx.avaliador.aula_por_id[aid])
        ctx.avaliador.insercao_incremental = InsercaoIncremental(ctx.avaliador) if inc else None
        inseridas = _repair_por_soft(
            sol=sol, problema=ctx.problema, ids_aulas_a_reinserir=ids,
            aula_por_id=ctx.avaliador.aula_por_id, doms=ctx.doms, avaliador=ctx.avaliador,
            cache=ctx.cache, checar_regras_de_dominio=True, nome_soft=nome,
            listar_candidatos=_listar_candidatos_viaveis,
            ordenar_aulas=_ordenar_aulas_para_reparo)
        finais.append((sol, inseridas, ctx.avaliador.avaliar(sol)))
    assert finais[0] == finais[1]


def test_reparo_soft_desfaz_insercao_quando_avaliacao_falha(
    solucao_construtivo_toy, monkeypatch
):
    ctx = montar_contexto(RAIZ / "data/instances/ufes/toy_UFES.ctt")
    sol = copy.deepcopy(solucao_construtivo_toy.solucao)
    aula = next(a for a in ctx.aulas if not a.eh_fixa)
    desalocar(sol, ctx.problema, aula)
    antes = copy.deepcopy(sol)
    def falhar(sol):
        raise KeyboardInterrupt
    monkeypatch.setattr(ctx.avaliador, "avaliar_soft", falhar)
    with pytest.raises(KeyboardInterrupt):
        _repair_por_soft(
            sol=sol, problema=ctx.problema, ids_aulas_a_reinserir=[aula.id_aula],
            aula_por_id=ctx.avaliador.aula_por_id, doms=ctx.doms, avaliador=ctx.avaliador,
            cache=ctx.cache, checar_regras_de_dominio=True, nome_soft="janelas_professor",
            listar_candidatos=_listar_candidatos_viaveis,
            ordenar_aulas=_ordenar_aulas_para_reparo)
    assert sol == antes


@pytest.mark.parametrize("explicita", [False, True])
def test_dois_estagios_refina_aula_nao_reinserida_e_respeita_sala_fixa(explicita):
    from tests.ufes.test_fixas_mobilidade_sala import cenario
    ctx, inicial = cenario("r" if explicita else None, fixar_segunda=True)
    finais = []
    for inc in (False, True):
        sol = copy.deepcopy(inicial)
        ctx.avaliador.insercao_incremental = InsercaoIncremental(ctx.avaliador) if inc else None
        assert _repair_2stage(
            sol=sol, problema=ctx.problema, ids_aulas_a_reinserir=[],
            aula_por_id=ctx.avaliador.aula_por_id, doms=ctx.doms, avaliador=ctx.avaliador,
            cache=ctx.cache, checar_regras_de_dominio=True, rng=random.Random(42)) == []
        av = ctx.avaliador.avaliar(sol)
        assert av.hard_ok
        for aid in inicial.alocacoes:
            assert sol.alocacoes[aid].periodo == inicial.alocacoes[aid].periodo
            assert sol.alocacoes[aid].professor == inicial.alocacoes[aid].professor
        if explicita:
            assert sol.alocacoes["A#1"].recurso == inicial.alocacoes["A#1"].recurso
        else:
            assert sol.alocacoes["A#1"].recurso.codigo == "r2"
        finais.append((sol, av))
    assert finais[0] == finais[1]


def test_avaliacao_componentes_nao_certifica_factibilidade(solucao_construtivo_toy, monkeypatch):
    ctx = montar_contexto(RAIZ / "data/instances/ufes/toy_UFES.ctt")
    sol = solucao_construtivo_toy.solucao
    completa = ctx.avaliador.avaliar(sol)
    def proibida(sol):
        raise AssertionError("Verificação dura desnecessária")
    monkeypatch.setattr(ctx.avaliador, "checar_hard", proibida)
    suave = ctx.avaliador.avaliar_componentes(sol)
    for campo in ("objetivo", "soft_custos", "soft_penalidades", "soft_detalhes"):
        assert getattr(suave, campo) == getattr(completa, campo)
    assert not hasattr(suave, "hard_ok") and not hasattr(suave, "violacoes_hard")
