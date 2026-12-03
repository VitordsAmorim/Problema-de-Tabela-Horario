"""CLI e coleção BRKGA nos dois problemas e em revisão isolada."""

import sqlite3

import openpyxl
import pytest

from tests.apoio.execucao import cli, preparar_api_brkga
from timetable.experiments.itc import exportar_oficial
from timetable.experiments.registros import _tabela, ler_registro, listar_registros

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize('preservar', [False, True])
@pytest.mark.parametrize('problema', ['ufes', 'itc'])
def test_cli_colecao_sem_inicial_alns_e_sem_json_individual(
        repositorio, problema, preservar, monkeypatch, tmp_path):
    instancia = ('data/instances/ufes/toy_UFES.ctt' if problema == 'ufes' else
                 'data/instances/itc2007/cb_ctt/comp01.ctt')
    ref = repositorio / ('outputs/ufes/solucoes_construtivas/iniciais_producao_20260909'
                         '/construtivos/toy_UFES/melhor.json')
    original = ref.read_bytes()
    if problema == 'itc':
        preparar_api_brkga(repositorio)
    cli(repositorio, '--problema', problema, '--metodo', 'brkga', instancia,
        '--seed', 7, '--populacao', 6, '--geracoes', 1,
        *(['--referencia-fixas', ref, '--seed-referencia', 42] if problema == 'ufes' else []),
        '--excel',
        *(['--preservar', 'brkga_basico'] if preservar else []))
    assert ref.read_bytes() == original
    base = repositorio / (f'outputs/{problema}/brkga/campanhas/brkga_basico'
                          if preservar else f'outputs/{problema}/brkga/testes/atual')
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    paths = listar_registros(base)
    assert len(paths) == 1 and not paths[0].exists()
    r = ler_registro(paths[0], detalhar=True)
    assert r['tipo'] == 'execucao_brkga' and r['depois']['avaliacao']['hard_ok']
    assert r['entrada']['decodificador']['genes_por_aula'] == 1
    if problema == 'itc':
        motor = r['configuracao']['motor_brkga']
        assert motor['nome'] == 'api_cpp'
        assert motor['compilacao'] == r['protocolo']['compilacao_api']
    assert r['orcamento']['geracoes_completas'] == 1
    assert r['orcamento']['avaliacoes'] == 11
    assert 'iters_executadas' not in r['orcamento'] and 'alns' not in r
    assert 'trajetoria' not in r['brkga'] and 'solucao' not in r['antes']
    assert not list(base.rglob('*.zip')) and not list(base.rglob('fontes'))
    assert list((base / 'resultados').iterdir()) == [base / 'resultados/colecao.sqlite3']
    nome_excel = 'BRKGA_toy_UFES.xlsx' if problema == 'ufes' else 'BRKGA_comp01.xlsx'
    excel = base / 'excel' / nome_excel
    assert excel.is_file()
    wb = openpyxl.load_workbook(excel)
    try:
        assert wb.sheetnames == ['Salas', 'Curriculos', 'Professores', 'Análise FO']
        assert 'BRKGA FINAL' in wb['Análise FO']['A1'].value
        total = next(row for row in wb['Análise FO'].values if row[0] == 'TOTAL')
        assert float(str(total[3]).replace(',', '.')) == r['depois']['avaliacao']['objetivo']
    finally:
        wb.close()
    assert b'geracoes_completas' in _tabela([r])
    from timetable.experiments.reexportacao import exportar
    exportar(paths[0], tmp_path / 'derivadas', ['csv'])
    assert (tmp_path / 'derivadas/resultados.csv').is_file()
    if problema == 'itc':
        exportar_oficial(r, tmp_path / 'itc.out')
    else:
        from timetable.visualization.resultado_excel import exportar_resultado_excel
        assert exportar_resultado_excel(r, tmp_path / 'excel').is_file()
        ref.write_bytes(original + b'\n')
        with pytest.raises(ValueError, match='Hash da referência'):
            ler_registro(paths[0])
    with sqlite3.connect(base / 'resultados/colecao.sqlite3') as db:
        db.execute('UPDATE solucoes SET digest=?', ('0' * 64,))
    with pytest.raises(ValueError, match='Hash divergente'):
        ler_registro(paths[0])


def test_cli_ufes_aceita_dois_genes_explicitos(repositorio, monkeypatch):
    ref = repositorio / ('outputs/ufes/solucoes_construtivas/iniciais_producao_20260909'
                         '/construtivos/toy_UFES/melhor.json')
    cli(repositorio, '--problema', 'ufes', '--metodo', 'brkga',
        'data/instances/ufes/toy_UFES.ctt', '--genes-por-aula', '2', '--seed', '7',
        '--populacao', '6', '--geracoes', '1', '--referencia-fixas', ref,
        '--seed-referencia', '42')
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    paths = listar_registros(repositorio / 'outputs/ufes/brkga/testes/atual')
    registro = ler_registro(paths[0])
    assert registro['entrada']['decodificador']['genes_por_aula'] == 2
    assert registro['entrada']['decodificador']['tamanho_cromossomo'] == 32


def test_config_de_outro_problema_nao_e_aceita(repositorio):
    p = cli(repositorio, '--problema', 'itc', '--metodo', 'brkga',
            'data/instances/itc2007/cb_ctt/comp01.ctt',
            '--config', 'config/ufes/brkga.toml', ok=False)
    assert p.returncode != 0 and 'incompatível' in p.stderr


@pytest.mark.parametrize('origem', ['argumento', 'perfil'])
def test_cli_itc_duas_chaves_explicitas_usam_api_e_metadados_efetivos(
        repositorio, tmp_path, origem, monkeypatch):
    preparar_api_brkga(repositorio)
    base = repositorio / 'config/itc2007/cb_ctt/brkga.toml'
    versao = 'itc_duas_chaves_mrv_posicoes_rcl_v2'
    args = ['--genes-por-aula', '2']
    if origem == 'perfil':
        perfil = tmp_path / 'duas.toml'
        texto = base.read_text(encoding='utf-8')
        texto = texto.replace('genes_por_aula = 1', 'genes_por_aula = 2')
        perfil.write_text(texto.replace('itc_chave_compartilhada_mrv_rcl_v2', versao),
                          encoding='utf-8')
        args = ['--config', perfil]
    chamada = ('--problema', 'itc', '--metodo', 'brkga', 'data/instances/itc2007/cb_ctt/toy.ctt',
               '--seed', 7, '--populacao', 6, '--geracoes', 1, *args)
    cli(repositorio, *chamada)
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    path, = listar_registros(repositorio / 'outputs/itc/brkga/testes/atual')
    registro = ler_registro(path, detalhar=True)
    decoder = registro['entrada']['decodificador']
    assert decoder['genes_por_aula'] == registro['protocolo']['genes_por_aula'] == 2
    assert decoder['tamanho_cromossomo'] == 32
    assert decoder['versao'] == registro['protocolo']['decodificador_brkga'] == versao
    assert registro['configuracao']['motor_brkga']['nome'] == 'api_cpp'
    assert registro['depois']['avaliacao']['hard_ok']
    p = cli(repositorio, *chamada, '--motor-brkga', 'python', ok=False)
    assert p.returncode != 0 and 'API C++' in p.stderr


def test_perfil_itc_sem_identidade_do_decodificador_exige_revisao_historica(tmp_path):
    from tests.apoio.caminhos import RAIZ
    from timetable.experiments.brkga_cli import carregar

    atual = RAIZ / 'config/itc2007/cb_ctt/brkga.toml'
    params, rcl = carregar(atual, 'itc2007_cbctt')
    assert params.criterio_parada == 'geracoes' and rcl == 3
    antigo = tmp_path / 'legado.toml'
    linhas = atual.read_text(encoding='utf-8').splitlines()
    sem_versao = [linha for linha in linhas if not linha.startswith(('versao', 'genes_por_aula'))]
    antigo.write_text('\n'.join(sem_versao), encoding='utf-8')
    with pytest.raises(ValueError, match='históricos'):
        carregar(antigo, 'itc2007_cbctt')
    historico = atual.read_text(encoding='utf-8').replace('genes_por_aula = 1',
                                                         'genes_por_aula = 2')
    antigo.write_text(historico.replace('itc_chave_compartilhada_mrv_rcl_v2',
                                        'itc_prioridades_mrv_rcl_v1'), encoding='utf-8')
    with pytest.raises(ValueError, match='históricos'):
        carregar(antigo, 'itc2007_cbctt')


def test_excel_brkga_em_pasta_escolhida_nos_dois_problemas(repositorio, tmp_path):
    preparar_api_brkga(repositorio)
    ref = repositorio / ('outputs/ufes/solucoes_construtivas/iniciais_producao_20260909'
                         '/construtivos/toy_UFES/melhor.json')
    excel = tmp_path / 'excel'
    cli(repositorio, '--problema', 'ufes', '--metodo', 'brkga',
        'data/instances/ufes/toy_UFES.ctt', '--seed', 7,
        '--populacao', 6, '--geracoes', 1, '--referencia-fixas', ref,
        '--seed-referencia', 42, '--dir-excel', excel)
    assert (excel / 'BRKGA_toy_UFES.xlsx').is_file()
    cli(repositorio, '--problema', 'itc', '--metodo', 'brkga',
        'data/instances/itc2007/cb_ctt/comp01.ctt', '--populacao', 6, '--geracoes', 1,
        '--dir-excel', excel)
    assert (excel / 'BRKGA_comp01.xlsx').is_file()


def test_sem_factivel_nao_publica_grade_nem_exporta_e_nao_duplica_config(tmp_path):
    from tests.apoio.itc import TOY
    from timetable.experiments.brkga import executar
    from timetable.experiments.colecao import conectar
    from timetable.solver.brkga.motor import ParametrosBRKGA
    entrada = tmp_path / 'impossivel.ctt'
    texto = TOY.replace('Constraints: 1', 'Constraints: 6').replace(
        'A 1 2\n', ''.join(f'A {d} {p}\n' for d in range(2) for p in range(3)))
    entrada.write_text(texto)
    params = ParametrosBRKGA(populacao=3, geracoes=1, tempo_max_s=None)
    base = tmp_path / 'resultados'
    for n in range(3):
        r = executar('itc2007_cbctt', entrada, seed=n, parametros=params,
                     codigo={'tipo': 'checkout_descartavel'}, destino=base, run_id=f'seed{n}')
        assert r['depois'] is None and r['status'] == 'sem_solucao_admissivel'
        assert r['orcamento']['avaliacoes'] == 5 and r['orcamento']['orcamento_completo']
        with pytest.raises(ValueError, match='factível'):
            exportar_oficial(r, tmp_path / 'oficial.out')
    assert not (tmp_path / 'oficial.out').exists()
    with conectar(base) as db:
        assert db.execute('SELECT COUNT(*) FROM solucoes').fetchone()[0] == 0
        assert db.execute('SELECT COUNT(*) FROM objetos').fetchone()[0] == 4
    assert all(ler_registro(p, detalhar=True)['depois'] is None for p in listar_registros(base))
