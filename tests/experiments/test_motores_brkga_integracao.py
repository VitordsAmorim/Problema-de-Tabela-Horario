"""Um par Toy real atravessa os dois motores, persistência e análise temporal."""

from pathlib import Path

import pytest

from timetable.experiments.brkga import detalhar, executar
from timetable.experiments.motores_brkga import MOTORES, TIPO
from timetable.experiments.motores_brkga_analise import resumir_registros
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.solver.brkga.motor import ParametrosBRKGA

pytestmark = pytest.mark.integracao
RAIZ = Path(__file__).resolve().parents[2]


def test_par_toy_real_orcamento_total_e_validacao_canonica(tmp_path):
    instancia = RAIZ / "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
    referencia = (RAIZ / "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909"
                  / "construtivos/toy_UFES/melhor.json")
    parametros = ParametrosBRKGA(populacao=6, criterio_parada="tempo", tempo_max_s=1)
    tarefas = []
    for motor in MOTORES:
        tid = f"toy_UFES_s7_{motor}"
        tarefas.append({"id": tid, "grupo": motor, "instancia": "toy_UFES", "seed": 7,
                        "par_id": "toy_UFES_s7"})
        r = executar(
            "ufes", instancia, seed=7, parametros=parametros, codigo={"tipo": "teste"},
            destino=tmp_path, run_id=motor, referencia=referencia, seed_referencia=42,
            tempo_total_s=1, motor=motor, chave_compartilhada=False,
            protocolo={"tipo": TIPO, "variante": motor, "tarefa_id": tid,
                       "par_id": "toy_UFES_s7", "tentativa_par": 1, "maquina": "teste"},
        )
        assert r["orcamento"]["orcamento_completo"]
        assert r["orcamento"]["motivo_parada"] == "tempo"
        conta = r["contabilidade"]
        assert conta["limite_busca_s"] + conta["preparacao_s"] == pytest.approx(1)
        assert 0 < conta["limite_busca_s"] < 1
        assert r["depois"]["avaliacao"]["hard_ok"]
        assert r["entrada"]["decodificador"]["tamanho_cromossomo"] == 32
        assert all(e["tempo_s"] + conta["deslocamento_curva_s"] <= 1
                   for e in r["brkga"]["eventos_melhoria"])
    registros = [ler_registro(p) for p in listar_registros(tmp_path)]
    for r in registros:
        detalhar(r)
    api = next(r for r in registros if r["protocolo"]["variante"] == "api_cpp")
    plano = {"tarefas": tarefas, "instancias": {"toy_UFES": {"fo_referencia": 40}},
             "codigo": {"tipo": "teste"}, "ambiente": {"maquina": "teste"},
             "compilacao_api": api["configuracao"]["motor_brkga"]["compilacao"],
             "limite_total_s": 1, "marcos_s": [0.5, 1], "alvos_relativos": [1],
             "estatistica": {"bootstrap_replicas": 20, "seed_bootstrap": 3}}
    resumo = resumir_registros(registros, plano)
    assert resumo["completo"] and resumo["pares_completos"] == 1
    assert resumo["pares"][0]["ambos_factiveis"]
    assert all(e["eventos_apos_teto"] == 0 for e in resumo["execucoes"])
