"""Fluxo explícito, coleção comum e iniciais ITC referenciadas sem duplicação."""

import json

import pytest

from tests.apoio.execucao import cli
from tests.apoio.itc import conferir_oficial
from timetable.experiments.colecao import chaves, conectar, ler_item_transacao
from timetable.experiments.itc import exportar_oficial
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia, ler_solucao

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize('preservar', [False, True])
def test_cli_itc_revisao_colecao_referencia_e_exportacao(repositorio, preservar,
                                                       monkeypatch, oficial, tmp_path):
    entrada = 'data/instances/itc2007/cb_ctt/comp01.ctt'
    cli(repositorio, '--problema', 'itc', entrada, '--etapa', 'construir', '--seed', 42,
        *(['--preservar', 'iniciais_itc'] if preservar else []))
    pasta = repositorio / ('outputs/itc/iniciais' if preservar else '.tmp/testes/itc/iniciais')
    manifesto = pasta / ('completas/construcao/iniciais_itc/manifesto.json' if preservar
                         else 'sanidade/atual/manifesto.json')
    bytes_antes = manifesto.read_bytes()
    sem_inicial = cli(repositorio, '--problema', 'itc', entrada, '--etapa', 'alns', ok=False)
    assert sem_inicial.returncode != 0 and 'não é implícita' in sem_inicial.stderr
    cli(repositorio, '--problema', 'itc', entrada, '--etapa', 'alns', '--seed', 7,
        '--manifesto-iniciais', manifesto, '--seed-construcao', 42, '--iters', 12,
        *(['--preservar', 'alns_itc'] if preservar else []))
    assert manifesto.read_bytes() == bytes_antes
    resultado = repositorio / ('outputs/itc/alns/completas/avaliacao_final/alns_itc'
                              if preservar else '.tmp/testes/itc/alns/sanidade/atual')
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    registros = listar_registros(resultado)
    assert len(registros) == 1 and not registros[0].exists()
    r = ler_registro(registros[0], detalhar=True)
    assert r['seed_alns'] == 7 and r['construcao']['seed'] == 42
    assert r['depois']['avaliacao']['hard_ok'] and r['orcamento']['orcamento_completo']
    assert 'trajetoria' not in r['alns']
    base = resultado / 'resultados'
    with conectar(base) as db:
        bruto = ler_item_transacao(db, 'registros', chaves(base)[0])
        antes = ler_item_transacao(
            db, 'objetos', bruto['_armazenamento']['compartilhados']['antes'])
        assert 'solucao' not in antes
        assert 'inicial' in bruto['_armazenamento']
    assert not list(resultado.rglob('*.zip')) and not list(resultado.rglob('fontes'))
    saida = tmp_path / 'oficial.out'
    exportar_oficial(r, saida)
    inst = ler_instancia(repositorio / entrada)
    conferir_oficial(oficial, repositorio / entrada, saida, avaliar(inst, ler_solucao(saida, inst)))
    m = json.loads(manifesto.read_bytes())
    ref = m['iniciais']['comp01']
    deposito = (repositorio if preservar else manifesto.parent) / ref['deposito']
    objeto = deposito / 'objetos' / f"{ref['sha256']}.json"
    objeto.write_bytes(objeto.read_bytes() + b'\n')
    with pytest.raises(ValueError, match='Hash da inicial'):
        ler_registro(registros[0])


def test_cli_nao_aceita_config_ufes_com_problema_itc(repositorio):
    proc = cli(repositorio, '--problema', 'itc', '--config',
               'config/ufes/experimento.toml', ok=False)
    assert proc.returncode != 0 and 'não é ITC' in proc.stderr
