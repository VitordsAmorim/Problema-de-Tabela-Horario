"""Configurações novas e explícitas de reprodução usam bases térmicas próprias."""

from pathlib import Path

import pytest

from timetable.experiments.config_io import carregar_config_experimento
from timetable.solver.alns.ufes.config import PARAMETROS_ALNS, PARAMETROS_ALNS_LEGADOS
from timetable.solver.alns.ufes.parametros import CAMPOS_TEMPERATURA_LEGADA

pytestmark = pytest.mark.rapido


def test_configuracao_nova_expoe_apenas_temperaturas_absolutas(tmp_path: Path):
    arquivo = tmp_path / "absoluta.toml"
    arquivo.write_text(
        "[parametros.alns]\ntemperatura_inicial = 100.0\ntemperatura_minima = 0.1\n",
        encoding="utf-8",
    )
    parametros = carregar_config_experimento(arquivo)["parametros"]["alns"]
    assert set(parametros) == set(PARAMETROS_ALNS)
    assert not CAMPOS_TEMPERATURA_LEGADA.intersection(parametros)
    assert parametros["temperatura_inicial"] == 100.0
    assert parametros["temperatura_minima"] == 0.1


def test_override_legado_preserva_base_auto_e_temperatura_historicas(tmp_path: Path):
    arquivo = tmp_path / "reproducao.toml"
    arquivo.write_text("[parametros.alns]\nrazao_declinio = 0.0476\n", encoding="utf-8")
    parametros = carregar_config_experimento(arquivo)["parametros"]["alns"]
    assert parametros == {**PARAMETROS_ALNS_LEGADOS, "razao_declinio": 0.0476}
    assert parametros["temperatura_inicial_modo"] == "auto"
    assert parametros["temperatura_inicial"] == 5.0


def test_configuracao_rejeita_erro_no_nome_da_temperatura(tmp_path: Path):
    arquivo = tmp_path / "erro.toml"
    arquivo.write_text("[parametros.alns]\ntemperatura_final = 0.05\n", encoding="utf-8")
    with pytest.raises(ValueError, match="temperatura_final"):
        carregar_config_experimento(arquivo)
