"""CLI temporal: duração por execução, sem limite de passos, com persistência real."""

import pytest

from tests.apoio.caminhos import INSTANCIA_TOY
from timetable import cli
from timetable.experiments import runner
from timetable.experiments.comparacao.adaptadores import custo_irace
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.solver.alns.ufes import algoritmo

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


@pytest.mark.parametrize("iniciar_antes_do_prazo", [True, False])
def test_atraso_entre_executor_e_solver_consumido_no_mesmo_prazo(
    preparada, monkeypatch, iniciar_antes_do_prazo
):
    raiz, base, inicial = preparada
    custo = sum(i["tempo_s"] for i in inicial["resultados_construtivos"].values())
    inicio = 1000.0
    prazo = inicio + (180.0 - custo)
    relogio = [inicio]
    monkeypatch.setattr(runner.time, "perf_counter", lambda: relogio[0])
    montar_contexto = runner.montar_contexto
    solver = runner.SOLVERS["alns_proposto"]
    reparar = algoritmo._aplicar_repair
    tentativas = []

    def preparar(*args, **kwargs):
        ctx = montar_contexto(*args, **kwargs)
        relogio[0] += 5.0
        return ctx

    def iniciar_solver(*args, **kwargs):
        relogio[0] = prazo - 0.02 if iniciar_antes_do_prazo else prazo
        return solver(*args, **kwargs)

    def terminar_reparo(*args, **kwargs):
        assert not tentativas, "O atraso antes de iniciar o solver concedeu tempo extra de busca"
        tentativas.append(kwargs["operador"].nome_operador)
        candidata = reparar(*args, **kwargs)
        relogio[0] = prazo + 0.05
        return candidata

    monkeypatch.setattr(runner, "montar_contexto", preparar)
    monkeypatch.setitem(runner.SOLVERS, "alns_proposto", iniciar_solver)
    monkeypatch.setattr(algoritmo, "_aplicar_repair", terminar_reparo)
    runner.run_instance(**base, config=runner.ExperimentConfig(
        criterio_parada="tempo", tempo_total_s=180,
        parametros_alns={"max_iters_sem_melhoria": None},
    ))
    arquivo, = listar_registros(raiz / "outputs" / "execucoes")
    r = ler_registro(arquivo)
    assert r["contabilidade"]["preparacao_s"] == 5.0
    assert r["contabilidade"]["construcao_creditada_s"] == custo
    assert custo_irace(r) == r["antes"]["avaliacao"]["objetivo"]
    assert r["depois"]["avaliacao"]["hard_ok"] and r["orcamento"]["iteracoes_executadas"] == 0
    tentativa = r["alns"]["tentativa_interrompida"]
    if iniciar_antes_do_prazo:
        assert tentativa["iteracao"] == 1 and tentativa["etapa"] == "geracao"
        assert tentativa["operador_repair"] == tentativas[0] and not tentativa["credito_registrado"]
        total = r["contabilidade"]["deslocamento_curva_s"] + tentativa["tempo_s"]
        assert total == pytest.approx(180.05)
    else:
        assert tentativa is None and not tentativas
