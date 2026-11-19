"""Identidade da construção separada da semente ALNS e retenção citável."""

import json
import subprocess

import pytest

from tests.apoio.caminhos import INSTANCIA_TOY, RAIZ
from timetable import cli
from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo
from timetable.experiments.iniciais import (
    congelar_iniciais,
    preparar_conjunto,
    registrar_manifesto,
    resolver_inicial,
)
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.integracao


@pytest.fixture(scope="module")
def entradas_treino_preservadas():
    from timetable.experiments.artefatos import diretorio_iniciais_padrao
    from timetable.experiments.entradas import resolver_instancia_ufes
    from timetable.experiments.protocolo_irace import instancias_treino

    cenario = RAIZ / "tuning/irace/scenarios/alns_reativo_1480/scenario.txt"
    manifesto = json.loads((diretorio_iniciais_padrao() / "manifesto.json").read_bytes())
    return [
        resolver_instancia_ufes(p, manifesto["iniciais"][p.stem]["instancia_sha256"], raiz=RAIZ)
        for p in instancias_treino(cenario, RAIZ)
    ]


def test_conjunto_explicito_carrega_so_as_quatro_iniciais_de_treino(
    tmp_path, entradas_treino_preservadas,
):
    entradas = entradas_treino_preservadas
    destino = tmp_path / "construtivos"
    manifesto = preparar_conjunto(destino, instancias=entradas)
    assert set(manifesto["iniciais"]) == {p.stem for p in entradas}
    assert "toy_UFES" not in manifesto["iniciais"]
    hashes = {p: sha256_arquivo(p) for p in destino.rglob("*.json")}
    assert preparar_conjunto(destino, instancias=entradas) == manifesto
    assert hashes == {p: sha256_arquivo(p) for p in destino.rglob("*.json")}


@pytest.fixture
def citavel(tmp_path, monkeypatch):
    from timetable.experiments import revisoes
    # Teste unitário do armazenamento; a execução Git real é coberta em outputs_enxutos.
    monkeypatch.setattr(cli, 'relancar', lambda *a, **kw: None)
    monkeypatch.setattr(revisoes, 'codigo_em_execucao',
                        lambda raiz: {'tipo': 'checkout_descartavel', 'raiz': str(raiz)})
    monkeypatch.setattr(revisoes, 'raiz_dados', lambda: tmp_path)
    monkeypatch.setattr(cli, 'RAIZ_SAIDAS', tmp_path)
    cli.main([str(INSTANCIA_TOY), '--etapa', 'construir', '--seed', '7',
              '--preservar', 'construcao_7'])
    base = tmp_path / 'outputs/ufes/solucoes_construtivas/campanhas/construcao_7'
    return base / 'construtivos/toy_UFES/melhor.json'


def test_cli_constroi_citavel_e_separa_sementes(citavel, tmp_path):
    manifesto = json.loads((citavel.parents[1] / 'manifesto.json').read_text('utf-8'))
    assert manifesto['iniciais']['toy_UFES']['seed_construcao'] == 7
    assert manifesto['iniciais']['toy_UFES']['sha256'] == sha256_arquivo(citavel)
    cli.main([str(INSTANCIA_TOY), '--etapa', 'alns', '--seed', '99', '--iters', '3',
              '--criterio-parada', 'iteracoes',
              '--seed-construcao', '7', '--solucao-inicial', str(citavel),
              '--preservar', 'alns_99'])
    base = tmp_path / 'outputs/ufes/alns/campanhas/alns_99'
    (registro,) = listar_registros(base / 'resultados')
    r = ler_registro(registro)
    assert r['seed_alns'] == 99 and r['construcao']['seed'] == 7
    virtual = base / 'construtivos/toy_UFES/melhor.json'
    assert not virtual.exists()
    assert resolver_inicial(virtual).read_bytes() == citavel.read_bytes()
    with pytest.raises(FileExistsError):
        cli.main([str(INSTANCIA_TOY), '--etapa', 'construir', '--preservar', 'construcao_7'])


def test_semente_e_hash_esperados_sao_exigidos(citavel):
    ctx = montar_contexto(INSTANCIA_TOY)
    with pytest.raises(ValueError, match='Semente da construção'):
        carregar_inicial(citavel, INSTANCIA_TOY, ctx, seed_esperada=42)
    with pytest.raises(ValueError, match='Hash da inicial'):
        carregar_inicial(citavel, INSTANCIA_TOY, ctx, sha256_esperado='0' * 64)
    carregar_inicial(citavel, INSTANCIA_TOY, ctx, seed_esperada=7,
                     sha256_esperado=sha256_arquivo(citavel))


def test_troca_por_outra_inicial_e_detectada(citavel):
    dados = json.loads(citavel.read_text('utf-8'))
    dados['seed_construcao'] = 42
    citavel.write_text(json.dumps(dados), encoding='utf-8')
    with pytest.raises(ValueError, match='manifesto citável'):
        carregar_inicial(citavel, INSTANCIA_TOY, montar_contexto(INSTANCIA_TOY))
    with pytest.raises(ValueError, match='não será sobrescrito'):
        registrar_manifesto(citavel.parents[1])


def test_manifesto_obrigatorio_nao_pode_sumir(citavel):
    (citavel.parents[1] / 'manifesto.json').unlink()
    with pytest.raises(FileNotFoundError, match='Manifesto citável ausente'):
        carregar_inicial(citavel, INSTANCIA_TOY, montar_contexto(INSTANCIA_TOY),
                         manifesto_obrigatorio=True)


def test_falha_na_origem_nao_cria_conjunto(citavel, tmp_path):
    destino = tmp_path / 'nao_criar'
    with pytest.raises(ValueError, match='Semente da construção'):
        congelar_iniciais({INSTANCIA_TOY: citavel}, destino, seed_esperada=42)
    assert not destino.exists()


def test_rodadas_irace_reutilizam_conjunto_sem_regravar(tmp_path, entradas_treino_preservadas):
    destino = tmp_path / 'campanha/construtivos'
    entradas = entradas_treino_preservadas
    primeiro = preparar_conjunto(destino, instancias=entradas)
    antes = {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in destino.rglob('*.json')}
    assert preparar_conjunto(destino, instancias=entradas) == primeiro
    assert all((p.stat().st_mtime_ns, p.read_bytes()) == valor for p, valor in antes.items())
    path = destino / 'manifesto.json'
    m = json.loads(path.read_bytes())
    m['iniciais'][entradas[0].stem]['sha256'] = '0' * 64
    path.write_text(json.dumps(m), encoding='utf-8')
    with pytest.raises(ValueError, match='outro conjunto'):
        preparar_conjunto(destino, instancias=entradas)


@pytest.mark.parametrize('path,ignorado', [
    ('outputs/acervo/ufes/irace_final_vix_01.zip', False),
    ('outputs/acervo/ufes/apoio_tmp.zip', False),
    ('outputs/acervo/ufes/outra.zip', True),
    ('tmp/backup_instancias_20260918/toy_UFES.ctt', True),
    ('to_delete/temporarios/tmp/exemplo.txt', True),
    ('outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/manifesto.json', False),
    ('outputs/ufes/solucoes_construtivas/outro_conjunto/construtivos/manifesto.json', True),
    ('outputs/ufes/alns/irace/irace_final_vix_01/rodada_10/irace.Rdata', True),
    ('outputs/ufes/alns/irace/irace_final_vix_01/rodada_10/irace.stdout.log', True),
    ('outputs/ufes/alns/irace/irace_final_vix_01/derivadas/relatorio.xlsx', True),
    ('outputs/ufes/alns/irace/piloto_740_4inst_20260919_000406/manifesto.json', True),
    ('outputs/ufes/alns/irace/outra_campanha/manifesto.json', True),
    ('outputs/ufes/alns/irace/irace_oficial_2400/manifesto.json', True),
    ('outputs/campanhas/exemplo/construtivos/toy_UFES/melhor.json', True),
    ('outputs/campanhas/exemplo/construtivos/manifesto.json', True),
    ('outputs/pilotos/exemplo/construtivos/toy_UFES/melhor.json', True),
    ('outputs/pilotos/exemplo/construtivos/manifesto.json', True),
    ('outputs/campanhas/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json', True),
    ('outputs/campanhas/iniciais_producao_20260909/construtivos/manifesto.json', True),
    ('outputs/campanhas/exemplo/fontes/timetable/cli.py', True),
    ('outputs/campanhas/exemplo/logs/execucao.log', True),
    ('outputs/campanhas/exemplo/rodada_01/irace.Rdata', True),
    ('outputs/campanhas/irace_final_vix_01/manifesto.json', True),
    ('outputs/campanhas/irace_final_vix_01/fontes.zip', True),
    ('outputs/campanhas/irace_final_vix_01/fontes/timetable/cli.py', True),
    ('outputs/campanhas/irace_final_vix_01/construtivos/manifesto.json', True),
    ('outputs/campanhas/irace_final_vix_01/rodada_10/irace.Rdata', True),
    ('outputs/campanhas/irace_final_vix_01/rodada_10/irace.stdout.log', True),
    ('outputs/campanhas/irace_final_vix_01/fontes/timetable/__pycache__/cli.pyc', True),
    ('outputs/campanhas/irace_final_vix_02/rodada_01/irace.Rdata', True),
    ('outputs/pilotos/exemplo/outputs/execucoes/toy_UFES/r.json', True),
    ('outputs/testes/construtivo/atual/iniciais/toy_UFES/melhor.json', True),
])
def test_git_inclui_apenas_iniciais_e_campanha_autorizada(path, ignorado):
    # Apenas os pacotes e as iniciais nominais são publicáveis.
    res = subprocess.run(['git', 'check-ignore', '-q', '--no-index', path], cwd=RAIZ)
    assert res.returncode == (0 if ignorado else 1)
