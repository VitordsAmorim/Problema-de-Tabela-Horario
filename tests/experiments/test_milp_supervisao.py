"""O prazo externo cobre a resolução e libera o processo ao terminar ou exceder."""

import csv
import json
import multiprocessing
import time
from multiprocessing.connection import Connection
from pathlib import Path

import pytest

from tests.apoio.milp import MICRO, exigir
from timetable.experiments import milp_supervisao as supervisao
from timetable.experiments.cplex import executar
from timetable.experiments.milp_campanha import rodar
from timetable.experiments.registros import ler_registro
from timetable.solver.cplex.ufes.busca import ParametrosCPLEX

pytestmark = pytest.mark.integracao


def _resolver(saida: Path, duracao: float, emissor: Connection) -> None:
    time.sleep(0.6)  # montagem
    relogio = supervisao.RelogioResolucao(emissor, limite_s=0.3)
    with relogio.medir():
        time.sleep(duracao)
    time.sleep(0.6)  # validação
    saida.write_text(json.dumps(relogio.medicoes))


def test_relogio_exclui_preparo_e_persistencia(tmp_path, monkeypatch):
    monkeypatch.setattr(supervisao, "MARGEM_RETORNO_S", 0.05)
    saida = tmp_path / "medicoes.json"
    assert supervisao.supervisionar(_resolver, (saida, 0.02), 0.3) == 0
    medicoes = json.loads(saida.read_text())
    assert 0.0 < medicoes["tempo_parede_supervisionado_s"] < 0.6
    assert medicoes["inicio_resolucao_utc"] <= medicoes["fim_resolucao_utc"]
    assert medicoes["tempo_cpu_processo_s"] >= 0


def test_interrompe_chamada_nativa_que_ultrapassa_limite(tmp_path, monkeypatch):
    monkeypatch.setattr(supervisao, "MARGEM_RETORNO_S", 0.05)
    saida = tmp_path / "medicoes.json"
    with pytest.raises(supervisao.PrazoExcedido) as erro:
        supervisao.supervisionar(_resolver, (saida, 60), 0.1)
    assert erro.value.limite_s == 0.1
    assert erro.value.decorrido_s > 0.15
    assert not saida.exists()


def _devolver_apos_margem(emissor: Connection) -> None:
    inicio = time.perf_counter()
    emissor.send(("inicio", inicio))
    emissor.send(("fim", inicio + 10807))


def test_supervisor_confere_duracao_mesmo_se_worker_ja_devolveu():
    with pytest.raises(supervisao.PrazoExcedido) as erro:
        supervisao.supervisionar(_devolver_apos_margem, (), 10800)
    assert erro.value.decorrido_s == pytest.approx(10807)


def test_worker_recusa_publicacao_se_voltar_tarde(monkeypatch):
    leitor, emissor = multiprocessing.Pipe(duplex=False)
    with leitor, emissor:
        relogio = supervisao.RelogioResolucao(emissor, limite_s=10800)
        instantes = iter([0.0, 10807.0])
        monkeypatch.setattr(supervisao.time, "perf_counter", lambda: next(instantes))
        with pytest.raises(supervisao.PrazoExcedido):
            with relogio.medir():
                pass
        assert leitor.recv() == ("inicio", 0.0)
        assert leitor.recv() == ("fim", 10807.0)


def _resolver_micro(instancia: Path, solver: str, emissor: Connection) -> None:
    executar(instancia, parametros=ParametrosCPLEX(tempo_max_s=3.0), codigo={"tipo": "teste"},
             destino=instancia.parent / "resultados", run_id=solver, solver=solver,
             relogio=supervisao.RelogioResolucao(emissor, limite_s=3.0))


@pytest.mark.parametrize("solver", ["cplex", "highs", "glpk"])
def test_solver_real_grava_relogio_e_grade_no_registro(tmp_path, solver):
    exigir(solver)
    instancia = tmp_path / "Micro.txt"
    instancia.write_text(MICRO, encoding="utf-8")
    assert supervisao.supervisionar(_resolver_micro, (instancia, solver), 3.0) == 0
    registro = ler_registro(tmp_path / "resultados/Micro" / f"{solver}.json", detalhar=True)
    assert registro["depois"]["avaliacao"]["objetivo"] == 0
    assert registro["status"] == "otimo_comprovado"
    assert registro["milp"]["tempo_parede_supervisionado_s"] > 0


def test_campanha_preserva_falha_de_prazo_sem_atribuir_fo(tmp_path):
    tarefa = {"id": "Micro_highs_seed7", "instancia": "Micro", "solver": "highs",
              "seed_solver": 7, "fo_alvo": 0, "grupo": "toy"}
    pasta = tmp_path / "outputs/ufes/milp/campanhas/prazo"

    def exceder(*args):
        raise supervisao.PrazoExcedido(10800, 10806)

    assert rodar(tmp_path, pasta, {"tarefas": [tarefa]}, exceder) == 1
    with (pasta / "analise/execucoes.csv").open(encoding="utf-8-sig", newline="") as arquivo:
        linha, = csv.DictReader(arquivo)
    assert linha["situacao_alvo"] == "interrompido_pelo_supervisor"
    assert float(linha["tempo_parede_supervisionado_s"]) == 10806
    assert not any(linha[k] for k in ("fo", "tempo_ate_alvo_s", "censurado_ao_limite"))
    ocorrido, = (pasta / "supervisao").glob("*.json")
    assert json.loads(ocorrido.read_bytes())["tarefa_id"] == tarefa["id"]
