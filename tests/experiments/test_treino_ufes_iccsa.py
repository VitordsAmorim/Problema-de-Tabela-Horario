"""Matrizes de treino ICCSA, procedência das elites e decisões por instância."""

from contextlib import nullcontext
from pathlib import Path
from shutil import copyfile

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import treino_ufes_iccsa as treino
from timetable.experiments.analise_treino_ufes_iccsa import comparar_origens, decidir_prazo
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.pilotos_iccsa import fila, planos_pilotos

pytestmark = pytest.mark.rapido


@pytest.fixture
def piloto():
    return {"planos": planos_pilotos(RAIZ)}


def test_matrizes_preservam_instancias_origem_e_limites(piloto):
    iniciais = piloto["planos"]["ufes"]["alns"]["entradas"]
    politica = treino.POLITICA_PADRAO
    planos = treino.montar_planos(RAIZ, "origens", politica, piloto, iniciais)
    ordem = fila({"ufes": planos})
    assert len(ordem) == 240
    assert {t["braco"] for t in ordem[:4]} == set(planos)
    assert ordem[0]["braco"] != ordem[4]["braco"]
    assert planos["brkga_vix"]["origem"]["parametros_sha256"] != (
        planos["brkga_professor"]["origem"]["parametros_sha256"]
    )
    assert planos["alns_vix"]["origem"]["campanha"] == "alns_ufes_11_vix_5dias"
    assert {p["tempo_total_s"] for p in planos.values()} == {480}
    escolhidas = {"alns": "vix", "brkga": "vix"}
    longo = treino.montar_planos(RAIZ, "prazo", politica, piloto, iniciais, escolhidas)
    assert len(fila({"ufes": longo})) == 36
    assert not set(politica["sementes_origens"]) & set(politica["sementes_prazo"])
    assert {p["tempo_total_s"] for p in longo.values()} == {960}
    with pytest.raises(ValueError, match="acordo"):
        treino.montar_planos(RAIZ, "prazo", politica, piloto, iniciais, {**escolhidas, "alns": "x"})
    with pytest.raises(ValueError, match="treino"):
        treino.montar_planos(RAIZ, "origens", politica, piloto, {**iniciais, "ALG_20252": {}})


def medida(metodo, braco, nome, seed, pontos):
    return {"metodo": metodo, "braco": braco, "instancia": nome, "seed": seed,
            "factivel": bool(pontos), "fo": min((fo for _, fo in pontos), default=None),
            "eventos_melhoria": [{"tempo_total_s": t, "fo": fo} for t, fo in pontos]}


def test_consenso_empate_divergencia_e_cobertura():
    medidas = [medida(m, f"{m}_{o}", str(n), s, [(20, 50 if o == "professor" else 100)])
               for m in ("alns", "brkga") for o in ("professor", "vix")
               for n in range(6) for s in range(10)]
    assert comparar_origens(medidas)["escolhidas"] == {"alns": "professor", "brkga": "professor"}
    # Sem grade em apenas uma semente, a cobertura tem precedência sobre a FO.
    medidas[0].update(factivel=False, fo=None, eventos_melhoria=[])
    resumo = comparar_origens(medidas)
    assert resumo["recomendadas"] == {"alns": "vix", "brkga": "professor"}
    assert resumo["escolhidas"] is None
    for m in medidas:
        m.update(fo=100, factivel=True, eventos_melhoria=[{"tempo_total_s": 20, "fo": 100}])
    assert comparar_origens(medidas)["recomendadas"] == {"alns": None, "brkga": None}


def test_auditoria_dos_dois_lotes_antecede_manifesto_de_origens(tmp_path):
    p = treino.POLITICA_PADRAO
    arquivo = treino._auditoria(tmp_path, "origens", p, preparar=True)
    pasta = treino.pasta_estudo(tmp_path, "origens")
    gravar(pasta / "manifesto.json", {"politica": p})
    assert treino._auditoria(tmp_path, "prazo", p, preparar=True) == arquivo
    assert ler(arquivo)["sementes_sha256"] == treino.identidade(
        p["sementes_origens"] + p["sementes_prazo"]
    )
    arquivo.unlink()
    with pytest.raises(ValueError, match="auditoria original"):
        treino._auditoria(tmp_path, "origens", p, preparar=True)


def test_preparacao_dos_lotes_no_checkout_da_coleta(tmp_path, monkeypatch, piloto):
    politica = treino.POLITICA_PADRAO
    perfil = treino.carregar_perfil(RAIZ)
    nomes = perfil["particoes"]["treino"]
    env = {"maquina": "VIXNBK235659"}
    api = {"api": {"commit": perfil["origens"]["brkga"]["api_commit"]}, "threads": 1}
    piloto["planos"]["ufes"]["brkga_uma_chave"]["compilacao_api"] = api
    piloto.update(ambiente=env, validador="validador.exe")
    original = treino.pasta_braco(tmp_path, "ufes", "alns") / "manifesto.json"
    gravar(original, piloto)
    gravar(tmp_path / "config/ufes/iccsa_avaliacao.json",
           {"manifesto_piloto_sha256": treino.sha256_arquivo(original)})
    for rel in (treino.FICHA, treino.PERFIL, "config/ufes/pesos_soft.toml",
                *(o["arquivo"] for o in perfil["origens"].values())):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        copyfile(RAIZ / rel, tmp_path / rel)
    base = treino.pasta_estudo(tmp_path, "origens") / "referencias"
    medicao = base / "medicao_construcao.json"
    gravar(medicao, {"custos_s": dict.fromkeys(nomes, 1.5)})
    path = medicao.relative_to(tmp_path).as_posix()
    entradas = {n: dict.fromkeys(("arquivo", "inicial", "manifesto", "medicao_construcao"), path)
                for n in nomes}
    monkeypatch.setattr(treino, "identificar", lambda _: {"commit": "atual"})
    monkeypatch.setattr(treino, "ambiente_vix", lambda *_: env)
    monkeypatch.setattr(treino, "verificar_api", lambda **_: api)
    monkeypatch.setattr(treino, "carregar_perfil", lambda _: perfil)
    monkeypatch.setattr(treino, "preparar_referencias", lambda *a, **kw: entradas)
    monkeypatch.setattr(treino, "entradas_preparadas", lambda *a, **kw: entradas)
    # Auditar com o auditor canônico sobre as entradas sintéticas (inclusive o manifesto).
    m = treino._manifesto(tmp_path, "origens", politica, None, preparar=True)
    assert m == treino._manifesto(tmp_path, "origens", politica, None, preparar=False)
    escolhidas = {"alns": "professor", "brkga": "professor"}
    resumo = {"escolhidas": escolhidas}
    gravar(base.parent / "manifesto.json", m)
    gravar(base.parent / "resumo.json", resumo)
    monkeypatch.setattr(treino, "conferir_resultado", lambda *a: resumo)
    longo = treino._manifesto(tmp_path, "prazo", politica, escolhidas, preparar=True)
    assert len(longo["ordem"]) == 36 and longo["escolhidas"] == escolhidas
    artefatos = {Path(f).name for f in longo["fontes_sha256"]}
    assert {"resumo.json", "medicao_construcao.json", "auditoria_vix.json"} <= artefatos
    with pytest.raises(ValueError, match="mesma origem"):
        treino._manifesto(tmp_path, "prazo", politica, dict.fromkeys(escolhidas, "vix"),
                          preparar=True)


def test_prazo_conta_cobertura_e_percentual_sem_divisao_por_zero():
    medidas = [medida(m, f"{m}_vix", str(n), s, [(480, 100), (720, 95)])
               for m in ("alns", "brkga") for n in range(6) for s in range(3)]
    assert decidir_prazo(medidas, treino.POLITICA_PADRAO)["tempo_total_s"] == 720
    for pos in (0, 3):
        medidas[pos].update(fo=0, eventos_melhoria=[{"tempo_total_s": 960, "fo": 0}])
    resumo = decidir_prazo(medidas, treino.POLITICA_PADRAO)
    assert resumo["tempo_total_s"] == 960
    for m in medidas:
        m.update(fo=0, eventos_melhoria=[{"tempo_total_s": 480, "fo": 0}])
    assert decidir_prazo(medidas, treino.POLITICA_PADRAO)["tempo_total_s"] == 480


def test_retomada_e_reconferencia_de_recibos(tmp_path, monkeypatch, piloto):
    politica = treino.POLITICA_PADRAO
    entradas = piloto["planos"]["ufes"]["alns"]["entradas"]
    planos = treino.montar_planos(RAIZ, "origens", politica, piloto, entradas)
    planos = {k: {**p, "compilacao_api": {}, "instancias": [next(iter(entradas))],
                  "sementes": [5]} for k, p in planos.items()}
    manifesto = {"codigo": {}, "ordem": fila({"ufes": planos}), "validador": "", "etapa": "origens",
                 "planos": planos, "fontes_sha256": {}, "politica": politica}
    monkeypatch.setattr(treino, "_manifesto", lambda *args, **kwargs: manifesto)
    monkeypatch.setattr(treino, "proteger_processos", lambda: None)
    monkeypatch.setattr(treino, "impedir_suspensao", nullcontext)
    monkeypatch.setattr(treino, "identificar", lambda _: {})
    visitas = []

    def buscar(raiz, etapa, pedido, tentativa):
        t = pedido["tarefa"]
        visitas.append(t["id"])
        if visitas == ["p001", "p002"]:
            raise RuntimeError("Interrupção")
        m = {**t, **medida(t["metodo"], t["braco"], t["instancia"], t["seed"], [(480, 0)]),
             "configuracao": t["cfg"]["id"], "registro": "registro", "registro_sha256": "sha"}
        gravar(tentativa / "pedido.json", pedido)
        gravar(tentativa / "medicao.json", m)
        gravar(tentativa / "validacao.json", {"registro": "registro", "registro_sha256": "sha",
                                             "status_validacao": "certificada"})
        return m

    monkeypatch.setattr(treino, "_buscar", buscar)
    with pytest.raises(RuntimeError, match="Interrupção"):
        treino.executar(tmp_path, "origens", politica)
    esperado = treino.executar(tmp_path, "origens", politica)
    assert visitas == ["p001", "p002", "p002", "p003", "p004"]
    assert treino.conferir_resultado(tmp_path, "origens", politica) == esperado
    arquivo = treino.pasta_estudo(tmp_path, "origens") / "tarefas/p002/002/medicao.json"
    gravar(arquivo, {**ler(arquivo), "fo": 42})
    with pytest.raises(ValueError, match="Artefatos"):
        treino.conferir_resultado(tmp_path, "origens", politica)
