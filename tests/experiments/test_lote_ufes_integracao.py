"""Persistência real na Toy e retomada, sem executar a matriz científica."""

import copy
import json

import pytest

from tests.apoio.alns import rodar
from timetable.experiments import lote_ufes as lote
from timetable.experiments.construcao import preparar_construtivos
from timetable.experiments.iniciais import registrar_manifesto
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.integracao
INSTANCIA_TOY = lote.RAIZ / "tests/fixtures/regressao_toy_740/toy_UFES.ctt"


def test_extensao_preserva_trajetoria_do_prefixo():
    base = json.loads((lote.RAIZ / lote.CONFIGURACAO).read_bytes())["parametros"]
    ctx = montar_contexto(INSTANCIA_TOY)
    sol, _ = lote.carregar_inicial(
        lote.RAIZ / lote.PRODUCAO / "toy_UFES/melhor.json", INSTANCIA_TOY, ctx,
        seed_esperada=42, manifesto_obrigatorio=True,
    )
    ampliados, _ = lote.preparar_parametros(base, ctx.avaliador.avaliar(sol).objetivo)
    # Controle histórico explícito por iterações, independente do novo padrão temporal.
    ampliados.update(iters=1480, tempo_max_s=None, max_iters_sem_melhoria=1481)
    original = {**base, "tempo_max_s": None}
    a = rodar(ctx, copy.deepcopy(sol), **original)
    b = rodar(ctx, copy.deepcopy(sol), **ampliados)
    assert a.iteracoes == 740 and b.iteracoes == 1480
    assert vars(a.trajetoria) == {k: v[:740] for k, v in vars(b.trajetoria).items()}


@pytest.mark.parametrize("criterio", ["iteracoes", "tempo"])
def test_persistencia_interrupcao_retomada_e_nenhuma_reexecucao(tmp_path, monkeypatch, criterio):
    ctx = montar_contexto(INSTANCIA_TOY)
    ini = tmp_path / "iniciais/toy_UFES/melhor.json"
    inicial = preparar_construtivos(ctx, INSTANCIA_TOY, ini, seed=42)
    registrar_manifesto(ini.parent.parent)
    base = json.loads((lote.RAIZ / lote.CONFIGURACAO).read_bytes())["parametros"]
    params, termico = lote.preparar_parametros(base, inicial["melhor"]["avaliacao"]["objetivo"])
    if criterio == "iteracoes":
        params.update(iters=2, max_iters_sem_melhoria=3, tempo_max_s=None)
    plano = {
        "versao": 1, "tipo": "lote_alns_ufes", "iteracoes": 2, "sementes": [101, 211],
        "limites": lote.LIMITES, "entradas_sha256": {}, "instancias": {"toy_UFES": {
            "particao": "treino", "arquivo": str(INSTANCIA_TOY), "inicial": str(ini),
            "instancia_sha256": lote.sha256_arquivo(INSTANCIA_TOY),
            "inicial_sha256": lote.sha256_arquivo(ini), "seed_construcao": 42,
            "fo_inicial": inicial["melhor"]["avaliacao"]["objetivo"], "parametros": params,
            "cronograma_original": termico,
        }},
    }
    if criterio == "tempo":
        plano.update(versao=2, criterio_parada="tempo", tempo_busca_s=180,
                     iteracoes=None, horizonte_termico=740)
    pasta = tmp_path / "campanha"
    lote.preparar(pasta, plano)
    monkeypatch.setattr(lote, "conferir_execucao", lambda *args: None)
    original = lote.run_instance
    chamadas = []

    def executar_com_relogio(**kw):
        if criterio == "iteracoes":
            return original(**kw)
        from timetable.experiments import runner
        solver = runner.SOLVERS["alns_proposto"]
        relogio = [0.0]

        def temporal(*args, **kwargs):
            progresso = kwargs.get("progresso")

            def avancar(info):
                if progresso:
                    progresso(info)
                relogio[0] += 60.0

            kwargs["progresso"] = avancar
            return solver(*args, **kwargs)

        with monkeypatch.context() as m:
            m.setattr(runner.time, "perf_counter", lambda: relogio[0])
            m.setitem(runner.SOLVERS, "alns_proposto", temporal)
            return original(**kw)

    def interromper(**kw):
        chamadas.append(kw["seed_utilizada"])
        if kw["seed_utilizada"] == 211:
            # O runner real persiste o resultado parcial, como em Ctrl+C.
            from timetable.experiments import runner
            solver = runner.SOLVERS["alns_proposto"]

            def parcial(*args, **kwargs):
                def parar(_):
                    raise KeyboardInterrupt
                kwargs["progresso"] = parar
                return solver(*args, **kwargs)

            with monkeypatch.context() as m:
                m.setitem(runner.SOLVERS, "alns_proposto", parcial)
                return executar_com_relogio(**kw)
        return executar_com_relogio(**kw)

    monkeypatch.setattr(lote, "run_instance", interromper)
    with pytest.raises(InterruptedError):
        lote.executar(pasta, plano, tmp_path)
    assert chamadas == [101, 211]
    assert not lote.ler(pasta / "resumo.json")["completo"]
    parcial = lote.ler(pasta / "estado.json")["tarefas"]["toy_UFES:s211"]
    assert parcial["estado"] == parcial["tentativas"][-1]["estado"] == "interrompida"
    assert not parcial["valido"]
    assert len(listar_registros(pasta / "resultados")) == 2
    monkeypatch.setattr(lote, "run_instance", executar_com_relogio)
    resumo = lote.executar(pasta, plano, tmp_path)
    assert resumo["completo"] and resumo["concluidas"] == 2
    paths = listar_registros(pasta / "resultados")
    assert len(paths) == 3
    for path in paths:
        r = ler_registro(path)
        assert "trajetoria" not in r["alns"]
        assert r["alns"]["historico_fo"][0]["tempo_s"] == 0
        assert r["alns"]["historico_fo"][-1]["tipo"] == "final"
        assert r["construcao"]["seed"] == 42
        if criterio == "tempo" and r["execucao_status"] == "concluida":
            assert r["orcamento"]["criterio"] == "tempo"
            assert r["orcamento"]["orcamento_completo"]
            assert r["orcamento"]["motivo_parada"] == "tempo"
            assert r["orcamento"]["iteracoes_executadas"] == 3
            assert r["tempos_s"]["alns"] == 180
            assert r["alns"]["historico_fo"][-1]["tempo_s"] == 180
    tentativas = lote.ler(pasta / "estado.json")["tarefas"]["toy_UFES:s211"]["tentativas"]
    assert len(tentativas) == 2
    monkeypatch.setattr(lote, "run_instance", lambda **kw: pytest.fail("Reexecutou concluída"))
    assert lote.executar(pasta, plano, tmp_path) == resumo
    assert lote.ler(pasta / "estado.json")["tarefas"]["toy_UFES:s211"]["tentativas"] == tentativas
    # Divergências nas curvas ou no termômetro não são aceitas na leitura.
    r = ler_registro(paths[0])
    if criterio == "tempo":
        misturado = copy.deepcopy(r)
        misturado["orcamento"].pop("criterio")
        with pytest.raises(ValueError, match="orçamento temporal"):
            lote.observacao(misturado, plano)
        misturado = copy.deepcopy(r)
        misturado["orcamento"]["teto_tempo_s"] = 179
        with pytest.raises(ValueError, match="orçamento temporal"):
            lote.observacao(misturado, plano)
    r["orcamento"]["cronograma_efetivo"]["taxa_resfriamento"] = 0.9
    with pytest.raises(ValueError, match="Resfriamento"):
        lote.observacao(r, plano)
