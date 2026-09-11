"""Interrupções determinísticas: candidata parcial nunca substitui a incumbente."""

import copy
import json

import pytest

from tests.test_corretude import contexto, inserir
from tests.test_solver_interface import rodar
from tests.test_pipeline_e2e import preparada
from timetable.solution.solucao import Solucao
from timetable.experiments.runner import ExperimentConfig, run_instance


def interromper(**kwargs):
    raise KeyboardInterrupt


def test_interrupcao_dentro_do_reparo_restaura_inicial(monkeypatch):
    import timetable.solver.alns as modulo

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


def test_runner_salva_registro_interrompido(preparada, monkeypatch):
    import timetable.solver.alns as modulo

    raiz, base, _ = preparada
    monkeypatch.setattr(modulo, "_aplicar_repair", interromper)
    resultado = run_instance(**base, config=ExperimentConfig())
    arquivo, = (raiz / "outputs" / "execucoes").rglob("*.json")
    salvo = json.loads(arquivo.read_text(encoding="utf-8"))
    assert salvo == json.loads(json.dumps(resultado))
    assert salvo["execucao_status"] == "interrompida"
    assert salvo["orcamento"]["motivo_parada"] == "interrupcao"
    assert salvo["status"] == "admissivel"
    assert salvo["antes"] == salvo["depois"]
