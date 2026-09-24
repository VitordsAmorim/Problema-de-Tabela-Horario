"""Separação de dados, parâmetro interno e portfólio próprio no protocolo ITC."""

import json
import sys
import tomllib
from pathlib import Path

import pytest

from scripts.experimentos.itc_piloto_sintonia import validar_protocolo
from timetable.solver.alns.itc2007.config import carregar
from tuning.irace.itc2007 import target

RAIZ = Path(__file__).resolve().parents[2]


pytestmark = pytest.mark.rapido


def test_grupos_disjuntos_e_orcamento_reativo():
    protocolo = tomllib.loads((RAIZ / 'config/itc2007/cb_ctt/protocolo.toml').read_text('utf-8'))
    validar_protocolo(protocolo)
    _, params = carregar(RAIZ / 'config/itc2007/cb_ctt/experimento.toml')
    assert protocolo['iters'] == params.iters
    assert params.iters // params.selecao_reativa_b >= 5
    assert params.selecao_reativa_b >= 5 * max(len(params.destroy_ops), len(params.repair_ops))
    protocolo['avaliacao_final'][0] = protocolo['treino'][0]
    with pytest.raises(ValueError, match='separar'):
        validar_protocolo(protocolo)


def test_target_recusa_holdout_antes_de_carregar_ou_executar(tmp_path, monkeypatch):
    (tmp_path / 'manifesto.json').write_text(json.dumps({'protocolo': {'treino': ['comp01']}}))
    argumentos = ['target', '--pasta', str(tmp_path), '--instancia', 'comp15.ctt',
                  '--seed', '1', '--run-id', 'teste']
    for nome, valor in {'destroy-fracao-max': .08, 'destroy-kappa': 5, 'regret-k': 5,
                       'ruido': .1, 'selecao-reativa-delta': 2, 'fracao-piora-inicial': .05,
                       'razao-declinio': .05, 'penalidade-nao-alocada': 1000}.items():
        argumentos.extend(['--' + nome, str(valor)])
    monkeypatch.setattr(sys, 'argv', argumentos)

    def proibido(*args, **kwargs):
        raise AssertionError('Não executar busca nem carregar inicial do holdout')

    monkeypatch.setattr(target, 'executar', proibido)
    with pytest.raises(ValueError, match='avaliação final'):
        target.main()
