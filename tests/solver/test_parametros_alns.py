"""Compatibilidade entre configurações tipadas, TOMLs e registros existentes."""

import json
import random
from dataclasses import FrozenInstanceError, replace

import pytest

from tests.apoio.caminhos import RAIZ
from tests.apoio.ufes import contexto, inserir
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.alns.ufes.algoritmo import alns_search
from timetable.solver.alns.ufes.config import PARAMETROS_ALNS, PARAMETROS_ALNS_LEGADOS
from timetable.solver.alns.ufes.parametros import (
    CAMPOS_TEMPERATURA_LEGADA,
    ParametrosALNS,
    ParametrosDestruicao,
    ParametrosTemperatura,
    ParametrosTemperaturaLegada,
)
from timetable.solver.base import SOLVERS

pytestmark = pytest.mark.rapido


def test_mapeamento_explicito_preserva_defaults_da_api_historica():
    ref = json.loads(
        (RAIZ / "tests/fixtures/regressao_toy_740" / "refatoracao_alns_20260923.json").read_bytes()
    )
    valores = ref["parametros_padrao"]
    parametros = ParametrosALNS.de_mapeamento(valores)
    assert isinstance(parametros.temperatura, ParametrosTemperaturaLegada)
    assert parametros.para_mapeamento() == valores


def test_defaults_da_api_usam_somente_extremos_absolutos():
    parametros = ParametrosALNS()
    assert isinstance(parametros.temperatura, ParametrosTemperatura)
    assert parametros.temperatura.temperatura_inicial == 50.0
    assert parametros.temperatura.temperatura_minima == 0.05
    assert not CAMPOS_TEMPERATURA_LEGADA.intersection(parametros.para_mapeamento())


def test_configuracao_de_producao_round_trip_sem_mudar_valores():
    assert ParametrosALNS.nomes() == set(PARAMETROS_ALNS)
    assert ParametrosALNS.de_mapeamento(PARAMETROS_ALNS).para_mapeamento() == PARAMETROS_ALNS


def test_base_legada_e_aceita_sem_reintroduzir_campos_na_configuracao_ativa():
    assert len(ParametrosALNS.nomes()) == 46
    assert ParametrosALNS.nomes_aceitos() == set(PARAMETROS_ALNS_LEGADOS)
    parametros = ParametrosALNS.de_mapeamento(PARAMETROS_ALNS_LEGADOS)
    assert parametros.para_mapeamento() == PARAMETROS_ALNS_LEGADOS
    assert isinstance(parametros.temperatura, ParametrosTemperaturaLegada)


def test_parametro_desconhecido_e_rejeitado_na_conversao():
    with pytest.raises(ValueError, match="itres"):
        ParametrosALNS.de_mapeamento({"itres": 3})


def test_configuracao_nao_compartilha_listas_mutaveis_com_chamador():
    ativos = ["random_destroy"]
    parametros = ParametrosALNS.de_mapeamento({"destroy_ops_ativos": ativos})
    ativos.append("worst_destroy")
    assert parametros.destruicao.destroy_ops_ativos == ("random_destroy",)
    exportado = parametros.para_mapeamento()
    exportado["destroy_ops_ativos"].clear()
    assert parametros.destruicao.destroy_ops_ativos == ("random_destroy",)
    with pytest.raises(FrozenInstanceError):
        parametros.orcamento.iters = 1


def test_variacao_tipificada_nao_modifica_configuracao_original():
    original = ParametrosALNS()
    variante = replace(original, destruicao=ParametrosDestruicao(fracao_destroy=0.3))
    assert original.destruicao.fracao_destroy == 0.18
    assert variante.destruicao.fracao_destroy == 0.3


def test_configuracao_pode_ser_reutilizada_sem_compartilhar_estado_de_busca():
    parametros = ParametrosALNS.de_mapeamento({"iters": 3, "selecao_reativa_b": 1})
    resultados = []
    for chamada in ("direta", "adaptada", "direta"):
        ctx, sol = contexto(), Solucao()
        inserir(ctx, sol)
        if chamada == "direta":
            resultado = alns_search(sol, ctx, parametros=parametros, rng=random.Random(42))
        else:
            resultado = SOLVERS["alns_proposto"](
                sol,
                ctx,
                params=parametros,
                rng=random.Random(42),
            ).resultado_bruto
        resultados.append((sol, resultado))
    assert resultados[0] == resultados[1] == resultados[2]
