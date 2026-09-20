"""Interrupções determinísticas: candidata parcial nunca substitui a incumbente."""

import copy
import json

import pytest

from tests.ufes.test_corretude import contexto, inserir
from tests.solver.test_solver_interface import rodar
from tests.experiments.test_pipeline_e2e import preparada
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.experiments.registros import ler_registro, listar_registros


def interromper(**kwargs):
    raise KeyboardInterrupt


def test_interrupcao_dentro_do_reparo_restaura_inicial(monkeypatch):
    import timetable.solver.alns.ufes.algoritmo as modulo

    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    inicial = copy.deepcopy(sol)
    monkeypatch.setattr(modulo, "_aplicar_repair", interromper)
    resultado = rodar(ctx, sol)
    assert resultado.interrompido and resultado.iteracoes == 0
    assert resultado.avaliacao_final.hard_ok
    assert sol == inicial
    assert resultado.trajetoria.iteracoes == []


def test_interrupcao_apos_iteracao_conta_apenas_iteracoes_completas():
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    resultado = rodar(ctx, sol, progresso=lambda info: interromper())
    assert resultado.interrompido and resultado.iteracoes == 1
    assert resultado.trajetoria.iteracoes == [1]
    assert resultado.avaliacao_final == ctx.avaliador.avaliar(sol)


def test_interrupcao_ao_copiar_nova_incumbente_nao_publica_avaliacao_de_outra_grade(monkeypatch):
    import timetable.solver.alns.ufes.algoritmo as modulo

    ctx, sol = contexto(), Solucao()
    deepcopy = copy.deepcopy

    def copiar(obj, *args, **kwargs):
        if isinstance(obj, Solucao) and obj.total_alocadas() > 0:
            raise KeyboardInterrupt
        return deepcopy(obj, *args, **kwargs)

    monkeypatch.setattr(modulo.copy, "deepcopy", copiar)
    resultado = rodar(ctx, sol)
    assert resultado.interrompido
    assert resultado.avaliacao_best_global == resultado.avaliacao_final
    assert resultado.avaliacao_final == ctx.avaliador.avaliar(sol)
    assert sol.total_alocadas() == 0


def test_runner_salva_registro_interrompido(preparada, monkeypatch):
    import timetable.solver.alns.ufes.algoritmo as modulo

    raiz, base, _ = preparada
    monkeypatch.setattr(modulo, "_aplicar_repair", interromper)
    resultado = run_instance(**base, config=ExperimentConfig())
    (arquivo,) = listar_registros(raiz / "outputs" / "execucoes")
    salvo = ler_registro(arquivo, detalhar=True)
    esperado = json.loads(json.dumps(resultado))
    for campo in ("antes", "depois", "comparacao", "construcao", "configuracao",
                  "parametros_alns", "orcamento", "tempos_s", "seed_alns"):
        assert salvo[campo] == esperado[campo]
    assert salvo["alns"]["metricas_trajetoria"]["checkpoints"] == 0
    assert salvo["execucao_status"] == "interrompida"
    assert salvo["orcamento"]["motivo_parada"] == "interrupcao"
    assert salvo["status"] == "admissivel"
    assert salvo["antes"] == salvo["depois"]
