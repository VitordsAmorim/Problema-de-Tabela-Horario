"""Separação de dados, parâmetro interno e portfólio próprio no protocolo ITC."""

import json
import sys
import tomllib
from dataclasses import asdict
from pathlib import Path

import pytest

from scripts.experimentos import itc_piloto_sintonia as piloto
from scripts.experimentos.itc_piloto_sintonia import validar_protocolo
from timetable.experiments.comparacao.adaptadores import parametros
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.sintonia import dominios, valores_configuracao
from timetable.solver.alns.itc2007.config import carregar
from tuning.irace.itc2007 import target

RAIZ = Path(__file__).resolve().parents[2]


pytestmark = pytest.mark.rapido


def test_grupos_disjuntos_e_orcamento_reativo():
    protocolo = tomllib.loads((RAIZ / 'config/itc2007/cb_ctt/protocolo.toml').read_text('utf-8'))
    validar_protocolo(protocolo)
    _, params = carregar(RAIZ / 'config/itc2007/cb_ctt/experimento.toml')
    assert protocolo['criterio_parada'] == params.criterio_parada == 'tempo'
    assert protocolo['horizonte_resfriamento_iteracoes'] == params.horizonte_resfriamento_iteracoes
    assert params.horizonte_resfriamento_iteracoes == 740
    assert protocolo['tempo_max_s'] == params.tempo_max_s == 180
    assert (params.temperatura_inicial, params.temperatura_minima) == (50, 0.05)
    assert params.selecao_reativa_b >= 5 * max(len(params.destroy_ops), len(params.repair_ops))
    protocolo['avaliacao_final'][0] = protocolo['treino'][0]
    with pytest.raises(ValueError, match='separar'):
        validar_protocolo(protocolo)


def test_target_recusa_holdout_antes_de_carregar_ou_executar(tmp_path, monkeypatch):
    (tmp_path / 'manifesto.json').write_text(json.dumps({'protocolo': {'treino': ['comp01']}}))
    argumentos = ['target', '--pasta', str(tmp_path), '--instancia', 'comp15.ctt',
                  '--seed', '1', '--run-id', 'teste']
    for nome, valor in {'destroy-fracao-max': .08, 'destroy-kappa': 5, 'regret-k': 5,
                       'ruido': .1, 'selecao-reativa-delta': 2, 'temperatura-inicial': 50,
                       'temperatura-minima': .05, 'penalidade-nao-alocada': 1000}.items():
        argumentos.extend(['--' + nome, str(valor)])
    monkeypatch.setattr(sys, 'argv', argumentos)

    def proibido(*args, **kwargs):
        raise AssertionError('Não executar busca nem carregar inicial do holdout')

    monkeypatch.setattr(target, 'executar', proibido)
    with pytest.raises(ValueError, match='avaliação final'):
        target.main()


def test_planos_absolutos_e_perfil_historico_separados():
    p = modelo('itc2007_cbctt', 'alns')
    cfg = p['configuracoes'][0]
    efetivos, _ = parametros(p, cfg)
    assert efetivos.tempo_max_s == 180
    assert efetivos.cronograma()[3]['parametrizacao'] == 'absoluta'
    assert {'temperatura_inicial', 'temperatura_minima'} <= dominios(p).keys()
    assert {'iters', 'fracao_piora_inicial', 'razao_declinio'}.isdisjoint(dominios(p))
    base = asdict(efetivos)
    referencia = {nome: base[nome] for nome in dominios(p)}
    assert valores_configuracao(p, referencia) == referencia
    for extremo in (100.0, 10000.0):
        valores_configuracao(p, {**referencia, 'penalidade_nao_alocada': extremo})
    for fora in (99.99, 10000.01):
        with pytest.raises(ValueError, match='penalidade_nao_alocada fora do domínio'):
            valores_configuracao(p, {**referencia, 'penalidade_nao_alocada': fora})
    with pytest.raises(ValueError, match='revisão da coleta'):
        carregar(RAIZ / 'config/itc2007/cb_ctt/piloto_sintonizado.toml')
    with pytest.raises(ValueError, match='revisão da coleta'):
        parametros({**p, 'espaco_parametros': 'padrao'}, cfg)


def test_credito_temporal_do_piloto_exige_origem_local_ou_comprovante(tmp_path, monkeypatch):
    from timetable.experiments.comparacao import iniciais
    from timetable.experiments.comparacao.protocolo import ambiente
    from timetable.experiments.persistencia import sha256_bytes

    manifesto = tmp_path / 'iniciais_itc/manifesto.json'
    manifesto.parent.mkdir()
    manifesto.write_text('{}', encoding='utf-8')
    inicial = {'construcao': {'tempo_s': 0.15}}
    monkeypatch.setattr(piloto, 'raiz_dados', lambda: tmp_path)
    with pytest.raises(ValueError, match='nesta máquina'):
        piloto.conferir_credito_local(manifesto, 'toy', inicial, 42)
    inicial['construcao']['maquina'] = piloto.platform.node()
    piloto.conferir_credito_local(manifesto, 'toy', inicial, 42)
    del inicial['construcao']['maquina']
    codigo = {'tipo': 'revisao_git', 'commit': 'teste'}
    monkeypatch.setattr(iniciais, 'codigo_atual', lambda: codigo)
    prova = {'codigo': codigo, 'ambiente': ambiente(), 'entradas_sha256': {},
             'iniciais_sha256': {'iniciais_itc/manifesto.json': sha256_bytes(manifesto.read_bytes())},
             'custos_s': {'toy': 0.15}, 'seeds_construcao': {'toy': 42}}
    (tmp_path / 'medicao_construcao.json').write_text(json.dumps(prova), encoding='utf-8')
    piloto.conferir_credito_local(manifesto, 'toy', inicial, 42)
    inicial['construcao']['tempo_s'] = 0.2
    with pytest.raises(ValueError, match='difere do comprovante'):
        piloto.conferir_credito_local(manifesto, 'toy', inicial, 42)
