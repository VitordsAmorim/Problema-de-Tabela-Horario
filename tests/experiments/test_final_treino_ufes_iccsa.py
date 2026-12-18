"""A decisão comum do treino alimenta as duas matrizes oficiais, inclusive na retomada."""

from pathlib import Path
from shutil import copyfile

import pytest

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao import final_treino_ufes_iccsa as final
from timetable.experiments.comparacao.campanha import gravar
from timetable.experiments.comparacao.protocolo import identidade, tarefas

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize("opcoes", [
    {"alns": None, "brkga": None}, {"alns": "professor", "brkga": "vix"},
    {"alns": "vix"}, {"alns": "desconhecida", "brkga": "desconhecida"},
])
def test_escolha_conjunta_exige_acordo_entre_metodos(opcoes):
    with pytest.raises(ValueError, match="mesma campanha"):
        final._verificar_escolha(opcoes, opcoes)


def test_escolha_recusa_substituir_vencedora_do_treino():
    recomendadas = dict.fromkeys(final.METODOS, "vix")
    with pytest.raises(ValueError, match="mesma campanha"):
        final._verificar_escolha(recomendadas, dict.fromkeys(final.METODOS, "professor"))


def test_decisao_verifica_resumos_fichas_e_reserva_das_duas_maquinas(tmp_path, monkeypatch):
    from timetable.experiments import treino_ufes_iccsa as treino

    codigo = {"commit": "teste"}
    escolhidas = dict.fromkeys(final.METODOS, "vix")
    reserva = list(range(101, 111))
    gravar(tmp_path / final.RESERVA, {"sementes": reserva})
    gravar(tmp_path / final.DERIVADO / "auditoria_sementes_brisingr.json",
           {"colisoes": 0, "sementes": {"ufes_avaliacao": reserva}})
    gravar(tmp_path / final.AUDITORIA_VIX, {"colisoes": 0, "sementes_sha256": identidade(reserva)})
    cfgs = {m: {"id": "elite", "parametros": {"teste": m}} for m in final.METODOS}
    resumos = {
        "origens": {"recomendadas": escolhidas, "buscas": 240, "sementes": list(range(1, 11))},
        "prazo": {
            "configuracoes": cfgs, "origens": {m: {"procedencia": "vix", "configuracao": c,
                    "parametros_sha256": identidade(c["parametros"])} for m, c in cfgs.items()},
            "buscas": 36, "sementes": [11, 12, 13], "tempo_total_s": 960,
            "compilacao_api": {}, "horizonte_resfriamento_iteracoes": 4757,
        },
    }
    for etapa, r in resumos.items():
        base = treino.pasta_estudo(tmp_path, etapa)
        gravar(base / "manifesto.json", {"experimento": etapa})
        r.update(codigo=codigo, manifesto_sha256=sha256_arquivo(base / "manifesto.json"))
        gravar(base / "resumo.json", r)
    monkeypatch.setattr(treino, "conferir_resultado", lambda raiz, e, *args: resumos[e])
    d = final._decisao(tmp_path, codigo, {}, escolhidas)
    assert d["tempo_total_s"] == 960 and d["sementes_utilizadas"] == list(range(1, 14))
    assert len(d["fontes_treino_sha256"]) == 7
    gravar(tmp_path / final.AUDITORIA_VIX, {"colisoes": 1, "sementes_sha256": identidade(reserva)})
    with pytest.raises(ValueError, match="auditadas"):
        final._decisao(tmp_path, codigo, {}, escolhidas)
    gravar(treino.pasta_estudo(tmp_path, "prazo") / "manifesto.json", {"experimento": "outro"})
    with pytest.raises(ValueError, match="integridade"):
        final._decisao(tmp_path, codigo, {}, escolhidas)


def test_planos_pareados_herdam_a_decisao_validada_e_recusam_alteracoes(tmp_path, monkeypatch):
    raiz = tmp_path
    semente = list(range(101, 111))
    escolhidas = dict.fromkeys(final.METODOS, "professor")
    cfgs = {m: {"id": "r02_elite002", "parametros": {"teste": m}} for m in final.METODOS}
    d = {
        "politica": {}, "escolhidas": escolhidas, "tempo_total_s": 720, "configuracoes": cfgs,
        "origens": {m: {"hash": identidade(cfgs[m])} for m in final.METODOS},
        "compilacao_api": {}, "horizonte_resfriamento_iteracoes": 4757,
        "sementes": semente, "sementes_utilizadas": [21, 22, 23], "fontes_treino_sha256": {},
    }
    gravar(raiz / final.DECISAO, d)
    instancias = final.modelo("ufes", "alns")["particoes"]["avaliacao_final"]
    entradas = {n: {"arquivo": f"{n}.txt", "inicial": f"{n}/melhor.json"} for n in instancias}
    gravar(raiz / final.CONTROLE / "referencias/medicao_construcao.json",
           {"custos_s": dict.fromkeys(instancias, 2.0)})
    monkeypatch.setattr(final, "_decisao", lambda *args: d)
    monkeypatch.setattr(final, "entradas_preparadas", lambda *args, **kw: entradas)
    planos = [final._plano(raiz, m, d, entradas) for m in final.METODOS]
    assert [len(tarefas(p)) for p in planos] == [60, 60]
    assert planos[0]["sementes"] == planos[1]["sementes"] == semente
    assert planos[0]["tempo_total_s"] == planos[1]["tempo_total_s"] == 720
    for p in planos:
        assert p["configuracoes"] == [cfgs[p["metodo"]]]
        assert p["selecao_origem"]["elite"] == d["origens"][p["metodo"]]
        final.conferir_origem(p, raiz, {})
        p["configuracoes"][0] = {"id": "outra", "parametros": {}}
        with pytest.raises(ValueError, match="Plano UFES diverge"):
            final.conferir_origem(p, raiz, {})
    gravar(raiz / final.DECISAO, {**d, "tempo_total_s": 960})
    with pytest.raises(ValueError, match="Decisão UFES diverge"):
        final.conferir_origem(planos[0], raiz, {})


def test_preparacao_exposicao_e_worker_ufes_sem_abrir_busca(tmp_path, monkeypatch):
    from tests.apoio.caminhos import RAIZ
    from timetable.experiments import brkga, runner
    from timetable.experiments.comparacao import campanha, iniciais
    from timetable.experiments.comparacao.execucao_pareada import ordem_pareada
    from timetable.solver.brkga import compilar_api

    modelo = final.modelo("ufes", "alns")
    instancias = modelo["particoes"]["avaliacao_final"]
    codigo = {"tipo": "checkout_descartavel"}
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(tmp_path))
    monkeypatch.setattr(iniciais, "codigo_atual", lambda: codigo)
    arquivos = ["config/ufes/protocolo.toml", "config/ufes/pesos_soft.toml"]
    arquivos.extend(e["arquivo"] for e in modelo["entradas"].values())
    for rel in arquivos:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        copyfile(RAIZ / rel, tmp_path / rel)
    ambiente = campanha.ambiente()
    custos = dict.fromkeys(instancias, 2.0)
    referencias = final.CONTROLE / "referencias"
    medicao = (referencias / "medicao_construcao.json").as_posix()
    entradas = {}
    for n in instancias:
        ini = referencias / n / n / "melhor.json"
        manifesto = ini.parent.parent / "manifesto.json"
        gravar(tmp_path / ini, {"resultados_construtivos": {"sintetico": {"tempo_s": custos[n]}}})
        gravar(tmp_path / manifesto, {"tipo": "iniciais_citaveis", "versao": 1, "iniciais": [n]})
        entradas[n] = {"arquivo": modelo["entradas"][n]["arquivo"], "inicial": ini.as_posix(),
                       "manifesto": manifesto.as_posix(), "seed_construcao": 1001,
                       "maquina_construcao": ambiente["maquina"], "medicao_construcao": medicao}
    gravar(tmp_path / medicao, {
        "codigo": codigo, "ambiente": ambiente, "entradas_sha256": {}, "custos_s": custos,
        "iniciais_sha256": {e["inicial"]: sha256_arquivo(tmp_path / e["inicial"])
                            for e in entradas.values()},
        "seeds_construcao": dict.fromkeys(custos, 1001),
    })
    elites = campanha.ler(RAIZ / "config/ufes/iccsa_elites_professor.json")["elites"]
    d = {
        "politica": {}, "escolhidas": dict.fromkeys(final.METODOS, "professor"),
        "tempo_total_s": 720,
        "configuracoes": {m: e["configuracao"] for m, e in elites.items()},
        "origens": elites, "compilacao_api": {}, "horizonte_resfriamento_iteracoes": 4757,
        "sementes": list(range(101, 111)), "sementes_utilizadas": [], "fontes_treino_sha256": {},
    }
    gravar(tmp_path / final.DECISAO, d)
    monkeypatch.setattr(final, "_decisao", lambda *args: d)
    monkeypatch.setattr(final, "entradas_preparadas", lambda *args, **kwargs: entradas)
    monkeypatch.setattr(compilar_api, "conferir_binario", lambda: (None, {}))
    manifestos, pastas = [], []
    for metodo in final.METODOS:
        plano = final._plano(tmp_path, metodo, d, entradas)
        assert plano["dados_aprovados"] and plano["particoes_aprovadas"]
        pasta = tmp_path / "outputs" / "ufes" / metodo / "campanhas" / final.NOME
        manifestos.append(campanha.preparar(plano, pasta, preservado=False))
        pastas.append(pasta)
    assert len(ordem_pareada(manifestos)) == 120

    class FimDoEnsaio(Exception):
        """Interrompe antes de ler ou resolver qualquer instância."""

    def alns(**kwargs):
        config = kwargs["config"]
        assert config.criterio_parada == "tempo" and config.tempo_total_s == 720
        assert config.parametros_alns["iters"] == 4757 and config.manifesto_iniciais_obrigatorio
        assert config.parametros_alns["temperatura_inicial"] == (
            elites["alns"]["configuracao"]["parametros"]["temperatura_inicial"])
        assert config.protocolo["instancia_aprovada_sha256"] == modelo["aprovacoes_ufes"][
            instancias[0]]["sha256"]
        raise FimDoEnsaio

    def uma_chave(problema, instancia: Path, **kwargs):
        assert problema == "ufes" and instancia.stem == instancias[0]
        assert kwargs["tempo_total_s"] == 720 and kwargs["motor"] == "api_cpp"
        assert kwargs["chave_compartilhada"] and kwargs["seed_referencia"] == 1001
        assert kwargs["rcl_tamanho"] == elites["brkga"]["configuracao"]["parametros"]["rcl_tamanho"]
        assert kwargs["referencia"] == tmp_path / entradas[instancias[0]]["inicial"]
        raise FimDoEnsaio

    monkeypatch.setattr(runner, "run_instance", alns)
    monkeypatch.setattr(brkga, "executar", uma_chave)
    for pasta, manifesto in zip(pastas, manifestos, strict=True):
        with pytest.raises(FimDoEnsaio):
            campanha.worker(pasta, manifesto["tarefas"][0]["id"])
