"""CLI temporal: duração por execução, sem limite de passos, com persistência real."""

import pytest

from tests.apoio.caminhos import INSTANCIA_TOY
from timetable import cli
from timetable.experiments import runner
from timetable.experiments.registros import ler_registro, listar_registros

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize("interromper", [False, True])
def test_cli_tempo_padrao_180_sem_limite_iteracoes(tmp_path, monkeypatch, interromper):
    monkeypatch.setattr(cli, "RAIZ_SAIDAS", tmp_path)
    inicial = tmp_path / "iniciais"
    base = [str(INSTANCIA_TOY), "--seed", "42", "--dir-construtivos", str(inicial)]
    cli.main([*base, "--etapa", "construir"])
    solver = runner.SOLVERS["alns_proposto"]
    relogio = [0.0]
    monkeypatch.setattr(runner.time, "perf_counter", lambda: relogio[0])

    def temporal(*args, **kwargs):
        assert kwargs["criterio_parada"] == "tempo"
        assert kwargs["params"]["tempo_max_s"] == 180
        assert kwargs["params"]["max_iters_sem_melhoria"] is None

        def progresso(info):
            relogio[0] += 60
            if interromper:
                raise KeyboardInterrupt

        kwargs["progresso"] = progresso
        return solver(*args, **kwargs)

    monkeypatch.setitem(runner.SOLVERS, "alns_proposto", temporal)
    comando = [*base, "--etapa", "alns", "--iters", "1"]
    if interromper:
        with pytest.raises(SystemExit) as exc:
            cli.main(comando)
        assert exc.value.code == 130
    else:
        cli.main(comando)
    area = "falha" if interromper else "atual"
    registro, = listar_registros(tmp_path / f"outputs/ufes/alns/testes/{area}/resultados")
    r = ler_registro(registro)
    assert r["orcamento"]["criterio"] == "tempo"
    assert r["orcamento"]["horizonte_resfriamento_iteracoes"] == 1
    assert r["orcamento"]["orcamento_completo"] is (not interromper)
    assert r["depois"]["avaliacao"]["hard_ok"]
    assert r["depois"]["solucao"]["nao_alocadas"] == 0
    if not interromper:
        assert r["orcamento"]["iteracoes_executadas"] == 3  # ultrapassa o horizonte de 1
        assert r["orcamento"]["motivo_parada"] == "tempo"
        assert r["alns"]["historico_fo"][-1]["tempo_s"] == 180
    else:
        assert r["orcamento"]["motivo_parada"] == "interrupcao"


@pytest.mark.parametrize("valor", ["0", "-1", "nan", "inf"])
def test_cli_recusa_tempo_invalido_sem_criar_saida(tmp_path, monkeypatch, valor):
    monkeypatch.setattr(cli, "RAIZ_SAIDAS", tmp_path)
    with pytest.raises(SystemExit) as exc:
        cli.main([str(INSTANCIA_TOY), "--etapa", "alns", f"--tempo-max-s={valor}"])
    assert exc.value.code == 2
    assert not (tmp_path / "outputs").exists()
