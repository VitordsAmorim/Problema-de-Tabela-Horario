"""Fluxo explícito, TXT oficial e iniciais ITC referenciadas sem duplicação."""

import json
import subprocess

import openpyxl
import pytest

from tests.apoio.execucao import cli
from tests.apoio.itc import conferir_oficial
from timetable.experiments import revisoes
from timetable.experiments.itc import exportar_oficial
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia, ler_solucao

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize('preservar', [False, True])
def test_cli_itc_revisao_txt_referencia_e_exportacao(
        repositorio, preservar, monkeypatch, oficial, tmp_path):
    entrada = 'data/instances/itc2007/cb_ctt/comp01.ctt'
    cli(repositorio, '--problema', 'itc', entrada, '--etapa', 'construir', '--seed', 42,
        *(['--preservar', 'iniciais_itc'] if preservar else []))
    pasta = repositorio / 'outputs/itc/solucoes_construtivas'
    manifesto = pasta / ('campanhas/iniciais_itc/manifesto.json' if preservar
                         else 'testes/atual/manifesto.json')
    bytes_antes = manifesto.read_bytes()
    sem_inicial = cli(repositorio, '--problema', 'itc', entrada, '--etapa', 'alns', ok=False)
    assert sem_inicial.returncode != 0 and 'não é implícita' in sem_inicial.stderr
    proc = cli(repositorio, '--problema', 'itc', entrada, '--etapa', 'alns', '--seed', 7,
        '--manifesto-iniciais', manifesto, '--seed-construcao', 42, '--tempo-max-s', 0.1,
        '--horizonte-resfriamento-iteracoes', 5, '--excel',
        *(['--preservar', 'alns_itc'] if preservar else []))
    assert manifesto.read_bytes() == bytes_antes
    resultado = repositorio / ('outputs/itc/alns/campanhas/alns_itc'
                              if preservar else 'outputs/itc/alns/testes/atual')
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    if preservar:
        antigo = json.loads((resultado / 'manifesto.json').read_bytes())['codigo']['commit']
        fonte = repositorio / 'timetable/cli.py'
        fonte.write_bytes(fonte.read_bytes() + b'\n# Revisao posterior de teste.\n')
        for comando in (['add', 'timetable/cli.py'],
                        ['-c', 'user.name=Teste', '-c', 'user.email=teste@example.invalid',
                         'commit', '-qm', 'revisao posterior']):
            subprocess.run(['git', *comando], cwd=repositorio, check=True, capture_output=True)
        assert revisoes.identificar(repositorio)['commit'] != antigo
        monkeypatch.delenv('TIMETABLE_CHECKOUT_REVISAO', raising=False)
    registros = listar_registros(resultado)
    assert len(registros) == 1 and registros[0].is_file()
    r = ler_registro(registros[0], detalhar=True)
    assert r['seed_alns'] == 7 and r['construcao']['seed'] == 42
    assert r['depois']['avaliacao']['hard_ok'] and r['orcamento']['orcamento_completo']
    assert 'trajetoria' not in r['alns']
    wb = openpyxl.load_workbook(resultado / 'excel/ALNS_comp01.xlsx')
    try:
        assert wb.sheetnames == ['Salas', 'Curriculos', 'Professores', 'Análise FO']
        assert wb['Análise FO']['D16'].value == r['depois']['avaliacao']['objetivo']
    finally:
        wb.close()
    bruto = json.loads(registros[0].read_bytes())
    assert bruto['_armazenamento']['formato'] == 'itc_txt_v1'
    assert 'solucao' not in bruto['antes'] and 'solucao' not in bruto['depois']
    assert 'inicial' in bruto['_armazenamento']
    assert not list(resultado.rglob('*.sqlite3'))
    automatico = registros[0].with_suffix('.txt')
    assert f'TXT oficial: {automatico.resolve()}' in proc.stdout
    inst = ler_instancia(repositorio / entrada)
    conferir_oficial(oficial, repositorio / entrada, automatico,
                     avaliar(inst, ler_solucao(automatico, inst)))
    assert not list(resultado.rglob('*.zip')) and not list(resultado.rglob('fontes'))
    saida = tmp_path / 'oficial.out'
    exportar_oficial(r, saida)
    assert saida.read_bytes() == automatico.read_bytes()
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


@pytest.mark.parametrize('local', ['original', 'canonico', 'divergente'])
def test_leitura_itc_historica_resolve_bytes_antes_do_checkout(tmp_path, monkeypatch, local):
    from timetable.experiments.itc import instancia_do_registro
    from timetable.experiments.persistencia import sha256_bytes

    entrada = tmp_path / 'data/instances/itc2007/cb_ctt/comp01.ctt'
    entrada.parent.mkdir(parents=True)
    entrada.write_bytes(b'entrada original\r\n')
    comandos = (['init', '-q'], ['add', '.'],
                ['-c', 'user.name=Teste', '-c', 'user.email=teste@example.invalid',
                 'commit', '-qm', 'entrada original'])
    for comando in comandos:
        subprocess.run(['git', *comando], cwd=tmp_path, check=True, capture_output=True)
    antigo = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=tmp_path,
                                     text=True).strip()
    registro = {
        'instancia': str(entrada if local == 'original' else tmp_path / 'ausente/comp01.ctt'),
        'instancia_sha256': sha256_bytes(entrada.read_bytes()),
        'configuracao': {'codigo': {'tipo': 'revisao_git', 'commit': antigo}},
    }
    (tmp_path / 'marcador.txt').write_bytes(b'revisao posterior\n')
    for comando in (['add', '.'],
                    ['-c', 'user.name=Teste', '-c', 'user.email=teste@example.invalid',
                     'commit', '-qm', 'revisao posterior']):
        subprocess.run(['git', *comando], cwd=tmp_path, check=True, capture_output=True)
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(tmp_path))
    monkeypatch.delenv('TIMETABLE_CHECKOUT_REVISAO', raising=False)
    if local == 'divergente':
        entrada.write_bytes(b'outra entrada\n')
        with pytest.raises(ValueError, match='checkout preparado'):
            instancia_do_registro(registro)
        assert entrada.read_bytes() == b'outra entrada\n'
    else:
        assert instancia_do_registro(registro) == entrada
