"""Regressão Toy contra a referência de 740 iterações, na área de teste acervo."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from timetable.experiments.artefatos import escrever_json
from timetable.experiments.armazenamento import area_teste
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.experiments.reexportacao import exportar
from timetable.experiments.registros import ler_registro
from scripts.manutencao.controle_toy import entrada_controle

base = json.loads((ROOT / "tests/fixtures/regressao_toy_740/referencia.json").read_bytes())
with area_teste(ROOT, "acervo") as saida:
    atual = run_instance(
        caminho_instancia=entrada_controle(ROOT, base), run_id="comparacao_740",
        args=argparse.Namespace(), raiz=saida, seed_utilizada=42,
        construtivos_a_executar=[], config=ExperimentConfig(
            perfil_armazenamento="diagnostico",
            parametros_alns=base["parametros_alns"],
            solucao_inicial=str(ROOT / "outputs/campanhas/iniciais_producao_20260909/"
                               "construtivos/toy_UFES/melhor.json")))
    path = saida / "outputs/execucoes/toy_UFES/comparacao_740.json"
    # Comparar os dois registros serializados (tuplas em memória viram listas no JSON).
    atual = ler_registro(path, detalhar=True)
    assert atual["depois"] == base["depois"]
    assert atual["alns"]["trajetoria"] == base["alns"]["trajetoria"]
    exportar(path, saida / "derivados", ["excel", "csv"])
    resumo = {"igual_referencia": True, "fo_antes": atual["antes"]["avaliacao"]["objetivo"],
              "fo_depois": atual["depois"]["avaliacao"]["objetivo"],
              "componentes": atual["depois"]["avaliacao"]["soft_custos"],
              "hard_ok": atual["depois"]["avaliacao"]["hard_ok"],
              "aulas_alteradas": atual["comparacao"]["aulas_alteradas"],
              "tempos_s": atual["tempos_s"], "orcamento": atual["orcamento"]}
    escrever_json(saida / "validacao.json", resumo)
    print(json.dumps(resumo, ensure_ascii=False))
