"""Interrupções determinísticas: candidata parcial nunca substitui a incumbente."""

import copy
import json

import pytest

from tests.apoio.alns import rodar
from tests.apoio.ufes import contexto, inserir
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.problems.ufes.models.problema import Curso
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.alns.ufes import algoritmo, preparacao

pytestmark = pytest.mark.integracao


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


@pytest.mark.parametrize("etapa", ["geracao", "avaliacao"])
def test_prazo_interrompe_tentativa_sem_credito(monkeypatch, etapa):
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    inicial = copy.deepcopy(sol)
    relogio = [0.0]
    monkeypatch.setattr(algoritmo.time, "perf_counter", lambda: relogio[0])
    reparar = algoritmo._aplicar_repair
    avaliar = ctx.avaliador.avaliar
    candidatas_avaliadas = []

    def reparo(*args, **kwargs):
        resultado = reparar(*args, **kwargs)
        if etapa == "geracao":
            relogio[0] = 180.01
        return resultado

    def avaliacao(grade):
        resultado = avaliar(grade)
        if grade is not sol:
            candidatas_avaliadas.append(resultado)
            if etapa == "avaliacao":
                relogio[0] = 180.01
        return resultado

    monkeypatch.setattr(algoritmo, "_aplicar_repair", reparo)
    monkeypatch.setattr(ctx.avaliador, "avaliar", avaliacao)
    r = rodar(ctx, sol, criterio_parada="tempo", tempo_max_s=180, max_iters_sem_melhoria=None,
              destroy_ops_ativos=["random_destroy"], repair_ops_ativos=["greedy_repair"])
    assert r.iteracoes == 0 and r.trajetoria.iteracoes == []
    assert len(candidatas_avaliadas) == (1 if etapa == "avaliacao" else 0)
    assert r.tentativa_interrompida == {
        "iteracao": 1, "operador_destroy": "random_destroy", "operador_repair": "greedy_repair",
        "etapa": etapa, "tempo_s": pytest.approx(180.01), "credito_registrado": False,
    }
    assert all(op.vezes_usado == 1 and op.n_usos_pendentes == 0
               for op in r.estatisticas_operadores)
    assert sol == inicial and r.avaliacao_final.hard_ok


@pytest.mark.parametrize("fim_copia", [179.99, 180.0, 180.01])
def test_disponibilidade_da_melhoria_e_medida_depois_de_copiar(monkeypatch, fim_copia):
    ctx = contexto(cursos={"A": Curso("A", 1, ["PA"], 2, 1, 20, "S")})
    sol = Solucao()
    inserir(ctx, sol)
    inserir(ctx, sol, aula=1, h=3, sala="r2")
    inicial = copy.deepcopy(sol)
    fo_inicial = ctx.avaliador.avaliar(inicial).objetivo
    relogio = [0.0]
    monkeypatch.setattr(algoritmo.time, "perf_counter", lambda: relogio[0])
    copiar = algoritmo.capturar_incumbente

    def copia_da_melhoria(*args, **kwargs):
        incumbente = copiar(*args, **kwargs)
        relogio[0] = fim_copia
        return incumbente

    def progresso(_):
        relogio[0] = 181.0

    monkeypatch.setattr(algoritmo, "capturar_incumbente", copia_da_melhoria)
    r = rodar(ctx, sol, criterio_parada="tempo", tempo_max_s=180, max_iters_sem_melhoria=None,
              destroy_ops_ativos=["random_destroy"], repair_ops_ativos=["greedy_repair"],
              progresso=progresso)
    melhorias = [e for e in r.historico_fo if e["tipo"] == "melhoria"]
    assert r.avaliacao_final == ctx.avaliador.avaliar(sol) and r.avaliacao_final.hard_ok
    if fim_copia < 180:
        assert r.iteracoes == 1 and r.trajetoria.iteracoes == [1]
        assert r.tentativa_interrompida is None
        evento, = melhorias
        assert evento["tempo_s"] == pytest.approx(fim_copia)
        assert evento["objetivo"] == r.avaliacao_final.objetivo < fo_inicial
        assert r.historico_fo[-1]["tempo_s"] == 181
    else:
        assert r.iteracoes == 0 and r.trajetoria.iteracoes == []
        assert r.tentativa_interrompida == {
            "iteracao": 1, "operador_destroy": "random_destroy",
            "operador_repair": "greedy_repair",
            "etapa": "copia_incumbente", "tempo_s": pytest.approx(fim_copia),
            "credito_registrado": True,
        }
        assert all(op.n_usos_pendentes == 1 for op in r.estatisticas_operadores)
        assert not melhorias and sol == inicial


def test_copia_inicial_tardia_no_solver_nao_cria_tentativa_nem_fo_no_prazo(monkeypatch):
    from timetable.experiments.comparacao.analise import eventos

    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    relogio = [0.0]
    monkeypatch.setattr(algoritmo.time, "perf_counter", lambda: relogio[0])
    capturar = preparacao.capturar_incumbente

    def copia_tardia(*args, **kwargs):
        copia = capturar(*args, **kwargs)
        relogio[0] = 180.0
        return copia

    monkeypatch.setattr(preparacao, "capturar_incumbente", copia_tardia)
    r = rodar(ctx, sol, criterio_parada="tempo", tempo_max_s=180, max_iters_sem_melhoria=None)
    assert r.iteracoes == 0 and r.tentativa_interrompida is None and r.avaliacao_final.hard_ok
    assert not any(op.vezes_usado for op in r.estatisticas_operadores)
    assert eventos({"tipo": "execucao_alns", "alns": {"historico_fo": r.historico_fo},
                    "contabilidade": {"deslocamento_curva_s": 0}}) == []
