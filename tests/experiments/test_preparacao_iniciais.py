"""Preparação da segunda máquina: destino científico e reutilização sem sobrescrita."""

import json

import pytest

from scripts.manutencao import verificar_iniciais_preparacao as preparacao
from tests.apoio.caminhos import INSTANCIA_TOY
from timetable import cli
from timetable.experiments.construcao import CONSTRUTIVOS, preparar_construtivos
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.integracao


@pytest.fixture
def inicial_toy(tmp_path):
    arquivo = tmp_path / 'fonte/toy_UFES/melhor.json'
    preparar_construtivos(montar_contexto(INSTANCIA_TOY), INSTANCIA_TOY, arquivo)
    return arquivo


def configurar(tmp_path, diretorio):
    config = tmp_path / 'experimento.toml'
    config.write_text(
        '[execucao]\n'
        f'instancias = ["{INSTANCIA_TOY.as_posix()}"]\n'
        f'dir_construtivos = "{diretorio.as_posix()}"\n'
        '[construtivos]\naleatorio = false\n', encoding='utf-8',
    )
    return config


def sem_subprocesso(*args, **kwargs):
    pytest.fail('Não deveria executar a construção')


def test_construcao_real_no_destino_do_toml(tmp_path, monkeypatch):
    destino = tmp_path / 'iniciais preservadas'
    config = configurar(tmp_path, destino)
    monkeypatch.setattr(cli, 'RAIZ_SAIDAS', tmp_path)
    chamadas = []

    def executar(cmd, **kwargs):
        chamadas.append(cmd)
        assert kwargs['check']
        cli.main(cmd[3:])

    monkeypatch.setattr(preparacao.subprocess, 'run', executar)
    preparacao.preparar_iniciais(config, somente=False)
    arquivo = destino / 'toy_UFES/melhor.json'
    registro = json.loads(arquivo.read_text('utf-8'))
    assert set(registro['resultados_construtivos']) == set(CONSTRUTIVOS)
    assert registro['melhor']['avaliacao']['hard_ok']
    assert registro['melhor']['avaliacao']['objetivo'] == 40
    assert len(chamadas) == 1
    assert not (tmp_path / 'outputs/testes/construtivo/atual/iniciais').exists()
    antes = arquivo.read_bytes(), arquivo.stat().st_mtime_ns
    preparacao.preparar_iniciais(config, somente=True)
    preparacao.preparar_iniciais(config, somente=False)
    assert (arquivo.read_bytes(), arquivo.stat().st_mtime_ns) == antes
    assert len(chamadas) == 1


def test_somente_verificar_nao_cria_pastas(tmp_path, monkeypatch):
    destino = tmp_path / 'ausente'
    config = configurar(tmp_path, destino)
    monkeypatch.setattr(preparacao.subprocess, 'run', sem_subprocesso)
    with pytest.raises(FileNotFoundError, match='Inicial ausente'):
        preparacao.preparar_iniciais(config, somente=True)
    assert not destino.exists()


@pytest.mark.parametrize('somente', [True, False])
def test_caminho_antigo_nao_dispara_reconstrucao(tmp_path, inicial_toy, monkeypatch, somente):
    destino = tmp_path / 'outputs/construtivos/periodos_vagos_20260909'
    antiga = tmp_path / 'outputs/construtivos_periodos_vagos_20260909/toy_UFES/melhor.json'
    antiga.parent.mkdir(parents=True)
    antiga.write_bytes(inicial_toy.read_bytes())
    config = configurar(tmp_path, destino)
    monkeypatch.setattr(preparacao, 'RAIZ', tmp_path)
    monkeypatch.setattr(preparacao.subprocess, 'run', sem_subprocesso)
    with pytest.raises(FileNotFoundError, match='caminho antigo'):
        preparacao.preparar_iniciais(config, somente=somente)
    assert not destino.exists()


def test_copia_compativel_preserva_bytes_e_origem(tmp_path, inicial_toy, monkeypatch):
    destino = tmp_path / 'destino'
    config = configurar(tmp_path, destino)
    monkeypatch.setattr(preparacao.subprocess, 'run', sem_subprocesso)
    antes = inicial_toy.read_bytes(), inicial_toy.stat().st_mtime_ns
    preparacao.preparar_iniciais(config, somente=False, origem=inicial_toy.parents[1])
    arquivo = destino / 'toy_UFES/melhor.json'
    assert arquivo.read_bytes() == antes[0]
    assert (inicial_toy.read_bytes(), inicial_toy.stat().st_mtime_ns) == antes
    mtime = arquivo.stat().st_mtime_ns
    preparacao.preparar_iniciais(config, somente=False, origem=inicial_toy.parents[1])
    assert arquivo.stat().st_mtime_ns == mtime


@pytest.mark.parametrize('existente', [True, False])
def test_inicial_incompativel_nao_e_sobrescrita_nem_copiada(
    tmp_path, inicial_toy, monkeypatch, existente,
):
    destino = inicial_toy.parents[1] if existente else tmp_path / 'destino'
    config = configurar(tmp_path, destino)
    dados = json.loads(inicial_toy.read_text('utf-8'))
    dados['seed_construcao'] = 7
    inicial_toy.write_text(json.dumps(dados), encoding='utf-8')
    antes = inicial_toy.read_bytes()
    monkeypatch.setattr(preparacao.subprocess, 'run', sem_subprocesso)
    with pytest.raises(ValueError, match='semente diferente'):
        preparacao.preparar_iniciais(config, somente=False, origem=inicial_toy.parents[1])
    assert inicial_toy.read_bytes() == antes
    if not existente:
        assert not destino.exists()


def test_argumento_invalido_nao_inicia_preparacao(monkeypatch):
    monkeypatch.setattr(preparacao.subprocess, 'run', sem_subprocesso)
    with pytest.raises(SystemExit) as exc:
        preparacao.main(['falsee'])
    assert exc.value.code == 2
