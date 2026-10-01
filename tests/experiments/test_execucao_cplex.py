"""MILP em instância pequena: três solvers, coleção, Excel e isolamento Git."""

import os
import subprocess
import sys

import pytest

pytest.importorskip('docplex', reason='Extensão MILP opcional (DOcplex) não instalada')

from tests.apoio.execucao import cli
from tests.apoio.milp import exigir
from timetable.experiments.registros import ler_registro, listar_registros

MICRO = '''Nome: Micro_CPLEX
Disciplinas: 1
Salas: 1
Labs: 0
Dias: 1
Horarios_por_dia: 2
Turnos: 0
Curriculos: 0
Aulas_Fixas: 0
Indisponibilidades: 0
Pesos: 0
CURSOS:
A 1 P 1 99 10 S
SALAS:
R 20
LABS:
TURNOS:
CURRICULA:
AULAS_FIXAS:
INDISPONIBILIDADES:
FIM.
'''


pytestmark = pytest.mark.integracao


def abas(path):
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True)
    try:
        return list(wb.sheetnames)
    finally:
        wb.close()


@pytest.mark.parametrize('preservar', [False, True])
def test_cli_resolve_e_exporta_colecao(repositorio, preservar, monkeypatch, tmp_path):
    exigir('cplex')
    p = repositorio / 'data/instances/ufes/micro_cplex.ctt'
    p.write_text(MICRO)
    if preservar:
        for args in (['add', str(p)], ['-c', 'user.name=Teste', '-c',
                     'user.email=t@example.invalid', 'commit', '-qm', 'micro CPLEX']):
            subprocess.run(['git', *args], cwd=repositorio, check=True, capture_output=True)
    # Nome anterior do método: equivale a --metodo milp --solver cplex.
    cli(repositorio, '--metodo', 'cplex', p, '--tempo-max-s', 3,
        *(['--preservar', 'cplex_micro'] if preservar else []))
    base = repositorio / ('outputs/ufes/milp/campanhas/cplex_micro'
                          if preservar else 'outputs/ufes/milp/testes/atual')
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    paths = listar_registros(base)
    assert len(paths) == 1 and not paths[0].exists()
    r = ler_registro(paths[0], detalhar=True)
    assert (r['tipo'], r['metodo'], r['solver']) == ('execucao_milp', 'milp', 'cplex')
    assert r['status'] == 'otimo_comprovado' and r['depois']['avaliacao']['hard_ok']
    assert r['depois']['avaliacao']['objetivo'] == r['milp']['limite_inferior'] == 0
    assert r['milp']['gap_relativo'] == 0 and r['orcamento']['orcamento_completo']
    assert r['milp']['tempo_solver_s'] is not None
    assert 'alns' not in r and 'brkga' not in r and 'cplex' not in r
    assert not list(base.rglob('*.zip')) and not list(base.rglob('fontes'))
    assert list((base / 'resultados').iterdir()) == [base / 'resultados/colecao.sqlite3']
    from timetable.experiments.reexportacao import exportar
    exportar(paths[0], tmp_path / 'derivadas', ['excel', 'csv'])
    excel = tmp_path / 'derivadas/MILP_CPLEX_micro_cplex.xlsx'
    assert excel.is_file() and 'Resumo MILP' in abas(excel)
    assert (tmp_path / 'derivadas/resultados.csv').is_file()
    from timetable.experiments.cplex import carregar_inicio, conferir_inicio
    from timetable.problems.ufes.contexto import montar_contexto
    inicio, referencia = carregar_inicio(paths[0], p, montar_contexto(p))
    assert inicio is not None and referencia['metodo'] == 'milp'
    assert referencia['solver'] == 'cplex'
    assert referencia['tempos_origem']['total_sem_persistencia'] > 0
    conferir_inicio(referencia)
    with pytest.raises(ValueError, match='Hash'):
        conferir_inicio({**referencia, 'sha256': '0' * 64})
    if not preservar:
        colecao = base / 'resultados/colecao.sqlite3'
        original = colecao.read_bytes()
        rejeitado = cli(repositorio, '--metodo', 'cplex', p, '--inicio-mip', paths[0],
                         ok=False)
        assert rejeitado.returncode != 0 and 'próprio slot' in rejeitado.stderr
        assert colecao.read_bytes() == original
        cli(repositorio, '--metodo', 'brkga', p, '--populacao', 3, '--geracoes', 0)
        warm = listar_registros(repositorio / 'outputs/ufes/brkga/testes/atual')[0]
        cli(repositorio, '--metodo', 'milp', '--solver', 'cplex', p, '--inicio-mip', warm,
            '--tempo-max-s', 3)
        r = ler_registro(listar_registros(base)[0], detalhar=True)
        assert r['entrada']['inicio_mip']['metodo'] == 'brkga'
        assert r['entrada']['referencia_fixas'] is None
        assert r['milp']['inicio_mip'] and r['depois']['avaliacao']['hard_ok']


@pytest.mark.parametrize('solver', ['highs', 'glpk'])
def test_cli_livre_resolve_e_exporta_excel_com_resumo(repositorio, monkeypatch, solver):
    exigir(solver)
    p = repositorio / 'data/instances/ufes/micro_milp.ctt'
    p.write_text(MICRO)
    rejeitado = cli(repositorio, '--metodo', 'cplex', '--solver', solver, p, ok=False)
    assert rejeitado.returncode != 0 and '--metodo milp' in rejeitado.stderr
    proc = cli(repositorio, '--metodo', 'milp', '--solver', solver, p, '--tempo-max-s', 5,
               '--excel')
    assert 'Excel final:' in proc.stdout
    base = repositorio / 'outputs/ufes/milp/testes/atual'
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    r = ler_registro(listar_registros(base)[0], detalhar=True)
    assert r['solver'] == solver and r['status'] == 'otimo_comprovado'
    assert r['milp']['ambiente'][f'{solver}_runtime'] and r['milp']['gap_relativo'] == 0
    assert r['configuracao']['ambiente']['licenca'] == (
        'MIT' if solver == 'highs' else 'GPL-3.0-or-later')
    excel = base / f'excel/MILP_{solver.upper()}_micro_milp.xlsx'
    assert excel.is_file()
    assert abas(excel) == ['Salas', 'Curriculos', 'Professores', 'Análise FO', 'Resumo MILP']


@pytest.mark.parametrize('excel', [False, True])
@pytest.mark.parametrize('solver', ['highs', 'glpk'])
def test_lote_livre_gera_comparacao_e_referencia_construida(
        repositorio, excel, solver, monkeypatch):
    exigir(solver)
    (repositorio / 'data/instances/ufes/micro_lote.txt').write_text(MICRO)
    env = {**os.environ, 'PYTHONHASHSEED': '0', 'PYTHONUTF8': '1'}
    env.pop('TIMETABLE_CODIGO_JSON', None)
    env.pop('TIMETABLE_REPOSITORIO', None)
    proc = subprocess.run(
        [sys.executable, 'scripts/experimentos/milp_lote.py', '--solvers', solver,
         '--instancias', 'micro_lote', '--tempo-max-s', '5', *(['--excel'] if excel else [])],
        cwd=repositorio, env=env, capture_output=True, text=True, encoding='utf-8',
        timeout=240)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    base = repositorio / '.tmp/testes/ufes/milp/desempenho/atual'
    comparacao = base / 'comparacao_solvers.xlsx'
    assert comparacao.is_file() == excel
    assert (base / f'excel/MILP_{solver.upper()}_micro_lote.xlsx').is_file() == excel
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    registro = ler_registro(base / f'resultados/micro_lote/{solver}_seed7.json')
    assert registro['depois']['avaliacao']['hard_ok']
    assert registro['protocolo']['papel'] == 'comparacao_solvers'
    assert registro['parametros_solver']['tempo_max_s'] == 5
    if excel:
        assert abas(comparacao) == ['Execuções', 'Pareamento', 'Resumo por instância', 'Protocolo']
    referencia = repositorio / '.tmp/testes/ufes/milp/referencias_lote/micro_lote'
    assert (referencia / 'manifesto.json').is_file()
    assert (referencia / 'micro_lote/melhor.json').is_file()


def test_pareamento_inclui_os_tres_pares_e_alerta_certificado_divergente():
    from scripts.experimentos.milp_lote import pareamento
    linhas = [{'instancia': 'micro', 'seed': 7, 'solver': s, 'fo': fo,
               'limite_inferior': fo, 'otimo_comprovado': True}
              for s, fo in [('cplex', 5), ('highs', 5), ('glpk', 6)]]
    pares = pareamento(linhas)
    assert len(pares) == 3
    assert sum(bool(p['alerta']) for p in pares) == 2


def test_montagem_toy_e_limite_licenca_sem_falsa_inviabilidade(repositorio, monkeypatch):
    exigir('cplex')
    ref = repositorio / ('outputs/ufes/solucoes_construtivas/iniciais_producao_20260909'
                         '/construtivos/toy_UFES/melhor.json')
    entrada = 'data/instances/ufes/toy_UFES.ctt'
    cli(repositorio, '--metodo', 'cplex', entrada, '--referencia-fixas', ref,
        '--montar-apenas', '--inicio-mip', ref, '--diagnostico')
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    base = repositorio / 'outputs/ufes/milp/testes/atual'
    r = ler_registro(listar_registros(base)[0], detalhar=True)
    assert r['status'] == 'modelo_montado' and r['depois'] is None
    assert r['milp']['tamanho']['restricoes'] > 1000
    assert r['milp']['inicio_mip'] and r['entrada']['inicio_mip']['tempos_origem']
    assert (base / 'diagnostico/modelo.lp').is_file()
    assert (base / 'diagnostico/modelo.mps').is_file()
    proc = cli(repositorio, '--metodo', 'cplex', entrada, '--referencia-fixas', ref,
               '--tempo-max-s', 1, ok=False)
    base = repositorio / 'outputs/ufes/milp/testes'
    if proc.returncode:
        assert ler_registro(listar_registros(base / 'atual')[0])['status'] == 'modelo_montado'
    paths = listar_registros(base / ('falha' if proc.returncode else 'atual'))
    assert len(paths) == 1
    r = ler_registro(paths[0])
    if r['status'] == 'limite_licenca':
        assert proc.returncode != 0 and r['depois'] is None
        assert r['milp']['limite_inferior'] is None
        assert not r['orcamento']['orcamento_completo']
    else:
        assert r['status'] in {'otimo_comprovado', 'otimo_por_tolerancia',
                               'factivel_sem_prova', 'sem_solucao_encontrada'}


@pytest.mark.parametrize('metodo', ['cplex', 'milp'])
def test_itc_rejeitado_e_importacao_nao_exige_runtime(repositorio, metodo):
    proc = cli(repositorio, '--problema', 'itc', '--metodo', metodo, ok=False)
    assert proc.returncode != 0 and 'somente para UFES' in proc.stderr
    codigo = '''import sys
sys.modules['cplex'] = None
sys.modules['docplex'] = None
sys.modules['highspy'] = None
sys.modules['swiglpk'] = None
import timetable.cli
import timetable.experiments.cplex_cli
from timetable.solver.brkga.motor import ParametrosBRKGA
from timetable.solver.base import SOLVERS
assert 'alns_proposto' in SOLVERS
'''
    p = subprocess.run([sys.executable, '-c', codigo], cwd=repositorio,
                        capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
