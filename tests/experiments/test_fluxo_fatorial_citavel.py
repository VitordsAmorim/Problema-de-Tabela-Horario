"""Duas rodadas reais, com uma única inicial congelada fora de fontes/."""

import os
import subprocess
import sys
from argparse import Namespace

import pytest

from scripts.experimentos import sensibilidade_operadores as estudo
from tests.apoio.caminhos import RAIZ
from timetable.experiments.config_io import carregar_config_experimento
from timetable.experiments.fechamento import validar
from timetable.experiments.registros import ler_registro, listar_registros

pytestmark = pytest.mark.integracao


def test_fatorial_congelado_executa_e_fecha_com_construtivos_unificados(tmp_path, monkeypatch):
    monkeypatch.setenv('PYTHONHASHSEED', '0')
    path_config = RAIZ / 'config/ufes/experimento.toml'
    config = carregar_config_experimento(path_config)
    config['parametros']['alns']['destroy_ops_ativos'] = estudo.NOMES_DESTROY[:1]
    config['parametros']['alns']['repair_ops_ativos'] = estudo.NOMES_REPAIR[:1]
    from timetable.experiments.construcao import preparar_construtivos
    from timetable.experiments.iniciais import resolver_inicial
    from timetable.problems.ufes.contexto import montar_contexto
    instancia = RAIZ / 'data/instances/ufes/toy_UFES.ctt'
    iniciais = tmp_path / 'iniciais'
    preparar_construtivos(montar_contexto(instancia), instancia,
                          iniciais / 'toy_UFES/melhor.json', seed=42)
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(tmp_path))
    args = Namespace(saida=tmp_path / 'campanha', dir_construtivos=iniciais, config=path_config,
                     exportar_csv=False, modo='verificacao', processos=1, descartavel=True)
    destino = estudo.preparar_campanha(
        args, config, ['data/instances/ufes/toy_UFES.ctt'], [99], 3, 60,
    )
    assert resolver_inicial(destino / 'construtivos/toy_UFES/melhor.json').is_file()
    assert not (destino / 'fontes').exists()
    assert not (destino / 'fontes/iniciais').exists()
    retorno = subprocess.run(
        [sys.executable, str(RAIZ / 'scripts/experimentos/sensibilidade_operadores.py'),
         '--executar-manifesto', str(destino / 'manifesto.json')],
        env={**os.environ, 'PYTHONHASHSEED': '0', 'PYTHONUTF8': '1'},
        capture_output=True, text=True, encoding='utf-8', timeout=60,
    )
    assert retorno.returncode == 0, retorno.stdout + retorno.stderr
    registros = listar_registros(destino / 'outputs/execucoes')
    assert len(registros) == 2
    for path in registros:
        r = ler_registro(path)
        assert r['seed_alns'] == 99 and r['construcao']['seed'] == 42
    assert len(validar(destino)) == 2
