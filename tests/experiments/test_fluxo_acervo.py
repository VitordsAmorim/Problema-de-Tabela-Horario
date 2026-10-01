"""Regressão do fluxo público Toy: leitura SQLite e derivados após a busca."""

import json
import os
import shutil
import subprocess
import sys

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments.armazenamento import caminho_teste
from timetable.experiments.registros import ler_registro, listar_registros

pytestmark = pytest.mark.regressao


@pytest.mark.parametrize("finalidade", ["diagnostico", "sanidade"])
def test_fluxo_740_salva_le_e_exporta_sem_alterar_controle(repositorio, finalidade):
    fixture = "tests/fixtures/regressao_toy_740"
    iniciais = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos"
    caminhos = [f"{fixture}/referencia.json", f"{fixture}/toy_UFES.ctt",
                f"{iniciais}/manifesto.json", f"{iniciais}/toy_UFES/melhor.json"]
    originais = {}
    for relativo in caminhos:
        origem, destino = RAIZ / relativo, repositorio / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origem, destino)
        originais[relativo] = origem.read_bytes()
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONUTF8": "1"}
    for nome in ("TIMETABLE_REPOSITORIO", "TIMETABLE_CODIGO_JSON", "TIMETABLE_CHECKOUT_REVISAO"):
        env.pop(nome, None)
    comando = ["scripts/manutencao/validar_fluxo_acervo.py"]
    if finalidade == "sanidade":
        comando = ["-c", "from functools import partial; "
                   "from scripts.manutencao import validar_fluxo_acervo as f; "
                   "f.area_teste=partial(f.area_teste,finalidade='sanidade',interno=True); "
                   "f.main()"]
    proc = subprocess.run([sys.executable, *comando], cwd=repositorio, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    saida = caminho_teste(repositorio, "acervo", finalidade=finalidade) / "atual"
    resumo = json.loads((saida / "validacao.json").read_bytes())
    assert resumo["igual_referencia"] and resumo["hard_ok"]
    assert (resumo["fo_antes"], resumo["fo_depois"]) == (40, 35)
    assert resumo["orcamento"]["iteracoes_executadas"] == 740
    registro, = listar_registros(saida / "resultados")
    assert not registro.exists()
    assert (saida / "resultados/colecao.sqlite3").is_file()
    lido = ler_registro(registro, detalhar=True)
    referencia = json.loads(originais[f"{fixture}/referencia.json"])
    assert lido["depois"] == referencia["depois"]
    assert lido["alns"]["trajetoria"] == referencia["alns"]["trajetoria"]
    assert list((saida / "derivados").glob("*.xlsx"))
    assert (saida / "derivados/operadores.csv").is_file()
    assert not (saida / "outputs").exists()
    for relativo, dados in originais.items():
        assert (repositorio / relativo).read_bytes() == dados
        assert (RAIZ / relativo).read_bytes() == dados
