"""Execução real do backend opcional em instância pequena, coleção e isolamento Git."""

import subprocess
import sys

import pytest

pytest.importorskip('docplex', reason='Extensão CPLEX opcional não instalada')
pytest.importorskip('cplex', reason='Runtime CPLEX opcional não instalado')

from tests.apoio.execucao import cli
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


@pytest.mark.parametrize('preservar', [False, True])
def test_cli_resolve_e_exporta_colecao(repositorio, preservar, monkeypatch, tmp_path):
    p = repositorio / 'data/instances/ufes/micro_cplex.ctt'
    p.write_text(MICRO)
    if preservar:
        for args in (['add', str(p)], ['-c', 'user.name=Teste', '-c',
                     'user.email=t@example.invalid', 'commit', '-qm', 'micro CPLEX']):
            subprocess.run(['git', *args], cwd=repositorio, check=True, capture_output=True)
    cli(repositorio, '--metodo', 'cplex', p, '--tempo-max-s', 3,
        *(['--preservar', 'cplex_micro'] if preservar else []))
    base = repositorio / ('outputs/ufes/cplex/campanhas/cplex_micro'
                          if preservar else 'outputs/ufes/cplex/testes/atual')
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    paths = listar_registros(base)
    assert len(paths) == 1 and not paths[0].exists()
    r = ler_registro(paths[0], detalhar=True)
    assert r['status'] == 'otimo_comprovado' and r['depois']['avaliacao']['hard_ok']
    assert r['depois']['avaliacao']['objetivo'] == r['cplex']['limite_inferior'] == 0
    assert r['cplex']['gap_relativo'] == 0 and r['orcamento']['orcamento_completo']
    assert 'alns' not in r and 'brkga' not in r
    assert not list(base.rglob('*.zip')) and not list(base.rglob('fontes'))
    assert list((base / 'resultados').iterdir()) == [base / 'resultados/colecao.sqlite3']
    from timetable.experiments.reexportacao import exportar
    exportar(paths[0], tmp_path / 'derivadas', ['excel', 'csv'])
    assert (tmp_path / 'derivadas/CPLEX_micro_cplex.xlsx').is_file()
    assert (tmp_path / 'derivadas/resultados.csv').is_file()
    from timetable.experiments.cplex import carregar_inicio, conferir_inicio
    from timetable.problems.ufes.contexto import montar_contexto
    inicio, referencia = carregar_inicio(paths[0], p, montar_contexto(p))
    assert inicio is not None and referencia['metodo'] == 'cplex'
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
        cli(repositorio, '--metodo', 'cplex', p, '--inicio-mip', warm, '--tempo-max-s', 3)
        r = ler_registro(listar_registros(base)[0], detalhar=True)
        assert r['entrada']['inicio_mip']['metodo'] == 'brkga'
        assert r['entrada']['referencia_fixas'] is None
        assert r['cplex']['inicio_mip'] and r['depois']['avaliacao']['hard_ok']


def test_montagem_toy_e_limite_licenca_sem_falsa_inviabilidade(repositorio, monkeypatch):
    ref = repositorio / ('outputs/ufes/solucoes_construtivas/iniciais_producao_20260909'
                         '/construtivos/toy_UFES/melhor.json')
    entrada = 'data/instances/ufes/toy_UFES.ctt'
    cli(repositorio, '--metodo', 'cplex', entrada, '--referencia-fixas', ref,
        '--montar-apenas', '--inicio-mip', ref, '--diagnostico')
    monkeypatch.setenv('TIMETABLE_REPOSITORIO', str(repositorio))
    base = repositorio / 'outputs/ufes/cplex/testes/atual'
    r = ler_registro(listar_registros(base)[0], detalhar=True)
    assert r['status'] == 'modelo_montado' and r['depois'] is None
    assert r['cplex']['tamanho']['restricoes'] > 1000
    assert r['cplex']['inicio_mip'] and r['entrada']['inicio_mip']['tempos_origem']
    assert (base / 'diagnostico/modelo.lp').is_file()
    assert (base / 'diagnostico/modelo.mps').is_file()
    proc = cli(repositorio, '--metodo', 'cplex', entrada, '--referencia-fixas', ref,
               '--tempo-max-s', 1, ok=False)
    base = repositorio / 'outputs/ufes/cplex/testes'
    if proc.returncode:
        assert ler_registro(listar_registros(base / 'atual')[0])['status'] == 'modelo_montado'
    paths = listar_registros(base / ('falha' if proc.returncode else 'atual'))
    assert len(paths) == 1
    r = ler_registro(paths[0])
    if r['status'] == 'limite_licenca':
        assert proc.returncode != 0 and r['depois'] is None
        assert r['cplex']['limite_inferior'] is None
        assert not r['orcamento']['orcamento_completo']
    else:
        assert r['status'] in {'otimo_comprovado', 'otimo_por_tolerancia',
                               'factivel_sem_prova', 'sem_solucao_encontrada'}


def test_itc_rejeitado_e_importacao_nao_exige_runtime(repositorio):
    proc = cli(repositorio, '--problema', 'itc', '--metodo', 'cplex', ok=False)
    assert proc.returncode != 0 and 'somente para UFES' in proc.stderr
    codigo = '''import sys
sys.modules['cplex'] = None
sys.modules['docplex'] = None
import timetable.cli
from timetable.solver.brkga.motor import ParametrosBRKGA
from timetable.solver.base import SOLVERS
assert 'alns_proposto' in SOLVERS
'''
    p = subprocess.run([sys.executable, '-c', codigo], cwd=repositorio,
                        capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
