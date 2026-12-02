"""Operadores, incremental e preservação da melhor factível CB-CTT."""

import random
from dataclasses import replace

import pytest

from tests.apoio.itc import DADOS, TOY, conferir_oficial, simular_segundo_por_iteracao
from timetable.problems.itc2007.cb_ctt import (
    Alocacao,
    Solucao,
    avaliar,
    escrever_solucao,
    ler_instancia,
)
from timetable.problems.itc2007.cb_ctt.modelo import Disciplina, Instancia, Sala
from timetable.solver.alns.itc2007 import algoritmo
from timetable.solver.alns.itc2007.config import ParametrosALNS
from timetable.solver.alns.itc2007.estado import Estado
from timetable.solver.alns.itc2007.operadores import DESTRUTIVOS, REPAROS, destruir, reparar
from timetable.solver.alns.mecanismos import Orcamento
from timetable.solver.construtivos.itc2007.cb_ctt import construir

pytestmark = pytest.mark.integracao


@pytest.fixture
def toy(tmp_path):
    path = tmp_path / 'toy.ctt'
    path.write_text(TOY, encoding='utf-8')
    inst = ler_instancia(path)
    return inst, construir(inst, seed=42).solucao


def test_incremental_apos_insercoes_remocoes_copias_e_reparos(toy):
    inst, sol = toy
    estado = Estado(inst, sol)
    rng = random.Random(931)
    for _ in range(300):
        copia = estado.copiar()
        antes = copia.solucao()
        if estado.alocacoes and rng.random() < .6:
            estado.remover(rng.choice(sorted(estado.alocacoes)))
        else:
            reparar(estado, rng.choice(REPAROS), rng)
        av = estado.conferir()
        assert estado.objetivo == av.objetivo
        assert copia.solucao() == antes
        copia.conferir()


@pytest.mark.parametrize('destroy', DESTRUTIVOS)
@pytest.mark.parametrize('repair', REPAROS)
def test_cada_par_de_operadores_preserva_modelo_e_inicial(toy, destroy, repair, monkeypatch):
    inst, sol = toy
    simular_segundo_por_iteracao(monkeypatch)
    params = ParametrosALNS(tempo_max_s=4, verificar_cada=1,
                            destroy_ops=(destroy,), repair_ops=(repair,))
    resultado = algoritmo.buscar(inst, sol, seed=7, parametros=params)
    assert resultado.avaliacao.hard_ok
    assert resultado.avaliacao.objetivo <= avaliar(inst, sol).objetivo
    assert resultado.iteracoes == 4
    assert all(resultado.trajetoria['best_hard_ok'])
    assert set(resultado.trajetoria['destroy']) == {destroy}
    assert set(resultado.trajetoria['repair']) == {repair}


def test_capacidade_e_minimo_de_dias_guiam_destrutivos_itc():
    inst = Instancia('isolada', 2, 3,
                     {'A': Disciplina('A', 't1', 2, 2, 30),
                      'B': Disciplina('B', 't2', 2, 1, 10)},
                     {'R1': Sala('R1', 20), 'R2': Sala('R2', 40)}, {}, frozenset())
    sol = Solucao((Alocacao('A', 'R1', 0, 0), Alocacao('A', 'R2', 0, 1),
                   Alocacao('B', 'R1', 0, 2), Alocacao('B', 'R2', 1, 1)))
    estado = Estado(inst, sol)
    removidas = destruir(estado, 'isolation_capacity_destroy', 1, random.Random(42), 1000)
    assert removidas == [('A', 0)]  # Não há currículos: somente a capacidade explica o alvo.
    estado = Estado(inst, sol)
    assert estado.dispersao_salas('A') == 6 and estado.dispersao_salas('B') == 1
    removidas = destruir(estado, 'spread_stability_destroy', 1, random.Random(42), 1000)
    assert removidas == [('A', 0), ('A', 1)]  # Remoção em bloco, mesmo acima de k.


def test_busca_reprodutivel_e_pontuacao_interna_separada(toy, monkeypatch):
    inst, sol = toy
    simular_segundo_por_iteracao(monkeypatch)
    params = ParametrosALNS(tempo_max_s=361, horizonte_resfriamento_iteracoes=3, verificar_cada=1)
    a = algoritmo.buscar(inst, sol, seed=42, parametros=params)
    b = algoritmo.buscar(inst, sol, seed=42, parametros=params)
    assert a.solucao == b.solucao and a.trajetoria == b.trajetoria
    assert a.iteracoes == 361 and a.motivo_parada == 'tempo'
    assert a.trajetoria['temperatura'][0] == params.temperatura_inicial
    assert a.trajetoria['temperatura'][4:] == [params.temperatura_minima] * 357
    assert a.operadores == b.operadores
    assert a.avaliacao.objetivo == sum(a.avaliacao.custos.values())
    assert all(v['n_usos_execucao'] > 0 for v in a.operadores['destroy'].values())


def test_tempo_interrupcao_e_reparo_incompleto_preservam_a_melhor(toy, monkeypatch):
    inst, sol = toy
    params = ParametrosALNS(tempo_max_s=1e-12)
    res = algoritmo.buscar(inst, sol, seed=42, parametros=params)
    assert res.motivo_parada == 'tempo' and res.iteracoes == 0
    assert set(res.solucao.alocacoes) == set(sol.alocacoes)

    def interromper(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(algoritmo, 'reparar', interromper)
    simular_segundo_por_iteracao(monkeypatch)
    params = replace(params, tempo_max_s=10)
    res = algoritmo.buscar(inst, sol, seed=42, parametros=params)
    assert res.motivo_parada == 'interrompida' and res.avaliacao.hard_ok
    monkeypatch.setattr(algoritmo, 'reparar', lambda *a, **kw: 0)
    res = algoritmo.buscar(inst, sol, seed=42, parametros=params)
    assert res.avaliacao.hard_ok and res.avaliacao == avaliar(inst, sol)
    assert any(x > res.avaliacao.objetivo for x in res.trajetoria['pontuacao_candidata'])


def test_inicial_parcial_e_parametros_ufes_sao_recusados(toy):
    inst, _ = toy
    with pytest.raises(ValueError, match='inicial salva'):
        algoritmo.buscar(inst, Solucao(), seed=1)
    with pytest.raises(ValueError, match='outro problema'):
        ParametrosALNS(destroy_ops=('janelas_professor_destroy',)).validar()


@pytest.mark.parametrize(('fim_copia', 'fo'), [(6.99, 0), (7.0, 20), (7.01, 20)])
def test_incumbente_so_publicada_antes_do_prazo_absoluto(monkeypatch, fim_copia, fo):
    inst = Instancia('prazo', 1, 1, {'A': Disciplina('A', 't', 1, 1, 30)},
                     {'p': Sala('p', 10), 'g': Sala('g', 30)}, {}, frozenset())
    sol = Solucao((Alocacao('A', 'p', 0, 0),))
    agora = [5.0]
    orcamento = Orcamento(None, 10.0, None, 5.0, lambda: agora[0], prazo_monotonico=7.0)
    params = ParametrosALNS(tempo_max_s=10, destroy_ops=('random_destroy',),
                            repair_ops=('greedy_repair',))
    capturar = algoritmo.capturar_incumbente

    def copiar(estado, avaliacao, chave, copia):
        resultado = capturar(estado, avaliacao, chave, copia)
        if avaliacao.objetivo == 0:
            agora[0] = fim_copia
        return resultado

    def resfriar(t, piso, taxa):
        agora[0] = 8.0
        return max(piso, t * taxa)

    monkeypatch.setattr(algoritmo, 'capturar_incumbente', copiar)
    monkeypatch.setattr(algoritmo, 'resfriar', resfriar)
    res = algoritmo.buscar(inst, sol, seed=42, parametros=params, orcamento_temporal=orcamento)
    assert res.motivo_parada == 'tempo' and res.avaliacao.objetivo == fo
    assert res.iteracoes == (1 if fim_copia < 7.0 else 0)
    assert all(p['tempo_s'] < 2.0 for p in res.historico_fo)


def test_divergencia_incremental_nao_e_aceita(toy, monkeypatch):
    inst, sol = toy

    def corromper(estado, *args, **kwargs):
        estado.custos['room_capacity'] -= 1000
        return 0

    monkeypatch.setattr(algoritmo, 'reparar', corromper)
    with pytest.raises(ValueError, match='diverge'):
        algoritmo.buscar(inst, sol, seed=1,
                         parametros=ParametrosALNS(tempo_max_s=5, verificar_cada=1))


@pytest.mark.parametrize('numero', range(1, 22))
def test_alns_curto_nas_21_instancias_concorda_com_oficial(numero, oficial, tmp_path, monkeypatch):
    simular_segundo_por_iteracao(monkeypatch)
    path = DADOS / f'comp{numero:02}.ctt'
    inst = ler_instancia(path)
    sol = construir(inst, seed=42).solucao
    res = algoritmo.buscar(inst, sol, seed=11,
                            parametros=ParametrosALNS(tempo_max_s=12, verificar_cada=1))
    assert res.avaliacao.hard_ok and res.avaliacao.objetivo <= avaliar(inst, sol).objetivo
    saida = tmp_path / 'final.out'
    escrever_solucao(saida, inst, res.solucao)
    conferir_oficial(oficial, path, saida, res.avaliacao)
