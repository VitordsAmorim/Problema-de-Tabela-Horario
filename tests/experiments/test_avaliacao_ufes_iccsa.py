"""Planos prospectivos a partir das elites de origem e da decisão sobre o piloto."""

import shutil

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao import adaptadores
from timetable.experiments.comparacao.avaliacao_ufes_iccsa import (
    conferir_decisao_ufes,
    plano_final_ufes_iccsa,
)
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.comparacao.execucao_pareada import conferir_comparabilidade
from timetable.experiments.comparacao.protocolo import (
    conferir_origem,
    identidade,
    tarefas,
    validar_plano,
)
from timetable.experiments.perfil_vix_24h import PERFIL, PERFIL_HORIZONTES, carregar_perfil
from timetable.experiments.pilotos_iccsa import pasta_braco, planos_pilotos

pytestmark = pytest.mark.rapido


@pytest.fixture
def piloto(tmp_path, monkeypatch):
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(tmp_path))
    perfil = carregar_perfil(RAIZ)
    planos = planos_pilotos(RAIZ)["ufes"]
    treino = perfil["particoes"]["treino"]
    reservadas = perfil["particoes"]["avaliacao_final"]
    for arquivo in [
        PERFIL, "requirements-lock.txt", "config/ufes/protocolo.toml",
        "config/ufes/pesos_soft.toml",
        *(o["arquivo"] for o in perfil["origens"].values()),
        *(f"data/instances/ufes/{n}.txt" for n in treino + reservadas),
    ]:
        destino = tmp_path / arquivo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAIZ / arquivo, destino)
    planos["brkga_uma_chave"]["compilacao_api"] = {
        "api": {"commit": perfil["origens"]["brkga"]["api_commit"]}, "threads": 1, "populacoes": 1,
    }
    codigo = {"commit": "revisao-do-piloto"}
    base = pasta_braco(tmp_path, "ufes", "alns")
    manifesto = base / "manifesto.json"
    resumo = base / "resumo_pilotos.json"
    gravar(manifesto, {"codigo": codigo, "ambiente": {"maquina": "VIXNBK235659"},
                       "planos": {"ufes": planos}})
    gravar(resumo, {"marcos_ufes": [
        {"instancia": n, "braco": b, "seed": s} for b, p in planos.items()
        for n in p["instancias"] for s in p["sementes"]
    ]})
    decisao = tmp_path / "outputs/decisao.json"
    gravar(decisao, {"manifesto_piloto_sha256": sha256_arquivo(manifesto),
                     "resumo_pilotos_sha256": sha256_arquivo(resumo), "tempo_total_s": 480,
                     "horizonte_resfriamento_iteracoes": perfil["horizonte_resfriamento_iteracoes"],
                     "justificativa": "Prazo avaliado nos seis blocos de treino.",
                     "sementes": list(range(650001, 650011))})
    entradas = {n: {"arquivo": f"data/instances/ufes/{n}.txt", "inicial": "inicial_medida.json",
                    "medicao_construcao": "outputs/refs/medicao_construcao.json",
                    "seed_construcao": 42} for n in reservadas}
    return entradas, decisao, codigo, resumo


@pytest.mark.parametrize("metodo", ["alns", "brkga"])
def test_avaliacao_inclui_alegre_por_hash_no_plano_e_no_registro(tmp_path, piloto, monkeypatch,
                                                                  metodo):
    entradas, decisao, codigo, _ = piloto
    p = plano_final_ufes_iccsa(tmp_path, metodo=metodo, nome="iccsa", entradas=entradas,
                              decisao=decisao)
    fontes = validar_plano(p, tmp_path, preservado=False, conferir_iniciais=False)
    monkeypatch.setattr("timetable.experiments.referencias_vix_24h.entradas_preparadas",
                        lambda *args, **kwargs: entradas)
    conferir_origem(p, codigo)
    cadastro = "config/ufes/protocolo.toml"
    assert fontes[cadastro] == sha256_arquivo(tmp_path / cadastro)
    assert len(tarefas(p)) == 60
    t = next(t for t in tarefas(p) if t["instancia"] == "ALG_20252")
    if metodo == "alns":
        destino = "timetable.experiments.runner.run_instance"
        monkeypatch.setattr(destino, lambda **kwargs: kwargs["config"].protocolo)
    else:
        destino = "timetable.experiments.brkga.executar"
        monkeypatch.setattr(destino, lambda *args, **kwargs: kwargs["protocolo"])
    protocolo = adaptadores.executar(p, t, p["configuracoes"][0], codigo=codigo, destino=tmp_path)
    assert protocolo["avaliacao_ufes"] == "prospectiva"
    assert protocolo["independencia_historica"] is False
    assert protocolo["instancia_aprovada_sha256"] == fontes[entradas["ALG_20252"]["arquivo"]]
    p["configuracoes"][0]["id"] = "substituida"
    with pytest.raises(ValueError, match="diverge das elites"):
        conferir_origem(p, codigo)


def test_decisao_posterior_precisa_corresponder_ao_relatorio_completo(tmp_path, piloto):
    entradas, decisao, codigo, resumo = piloto
    conferir_decisao_ufes(tmp_path, decisao, codigo)
    with pytest.raises(ValueError, match="revisão do piloto"):
        conferir_decisao_ufes(tmp_path, decisao, {})
    dados = ler(resumo)
    dados["marcos_ufes"].pop()
    gravar(resumo, dados)
    kwargs = dict(metodo="alns", nome="iccsa", entradas=entradas, decisao=decisao)
    with pytest.raises(ValueError, match="diverge.*relatório"):
        plano_final_ufes_iccsa(tmp_path, **kwargs)
    gravar(decisao, {**ler(decisao), "resumo_pilotos_sha256": sha256_arquivo(resumo)})
    with pytest.raises(ValueError, match="Faltam resultados"):
        plano_final_ufes_iccsa(tmp_path, **kwargs)


def test_retomada_reconhece_apenas_as_referencias_e_avaliacoes_declaradas(tmp_path, piloto):
    from timetable.experiments.comparacao.exposicao import conferir_teste_ufes

    entradas, decisao, _, _ = piloto
    nome = "ALG_20252"
    inicial = "outputs/referencias/ALG_20252/001/manifesto.json"
    declarada = {"tipo": "iniciais_citaveis", "iniciais": {nome: {"arquivo": "melhor.json"}}}
    gravar(tmp_path / inicial, declarada)
    entradas[nome]["manifesto"] = inicial
    kwargs = dict(nome="avaliacao", entradas=entradas, decisao=decisao)
    alns = plano_final_ufes_iccsa(tmp_path, metodo="alns", **kwargs)
    conferir_teste_ufes(alns, tmp_path)
    for metodo in ("alns", "brkga"):
        p = plano_final_ufes_iccsa(tmp_path, metodo=metodo, **kwargs)
        conferir_teste_ufes(p, tmp_path)
        m = {"plano": p}
        gravar(tmp_path / f"outputs/{metodo}/manifesto.json", {**m, "sha256": identidade(m)})
    conferir_teste_ufes(alns, tmp_path)
    gravar(tmp_path / "outputs/outro/manifesto.json", declarada)
    with pytest.raises(ValueError, match="declarar influência.*outro"):
        conferir_teste_ufes(alns, tmp_path)


def test_pareamento_exige_mesma_decisao_mesmo_com_sementes_iguais(tmp_path, piloto):
    entradas, decisao, codigo, _ = piloto
    manifestos = []
    for metodo in ("alns", "brkga"):
        p = plano_final_ufes_iccsa(tmp_path, metodo=metodo, nome=metodo,
                                  entradas=entradas, decisao=decisao)
        fontes = {e["arquivo"]: "entrada" for e in entradas.values()}
        fontes.update(p["fontes_auxiliares_sha256"])
        fontes["inicial_medida.json"] = "grade"
        manifestos.append({"plano": p, "ambiente": {}, "codigo": codigo, "entradas_sha256": fontes})
    conferir_comparabilidade(manifestos)
    manifestos[1]["entradas_sha256"][decisao.relative_to(tmp_path).as_posix()] = "outro_hash"
    with pytest.raises(ValueError, match="mesma decisão"):
        conferir_comparabilidade(manifestos)


def test_horizonte_escolhido_chega_ao_executor_e_preserva_provas(tmp_path, piloto, monkeypatch):
    from timetable.experiments import horizontes_iccsa

    entradas, decisao, codigo_piloto, _ = piloto
    antes = ler(decisao)
    codigo = {"commit": "revisao-do-estudo"}
    config = ler(RAIZ / PERFIL_HORIZONTES)
    gravar(tmp_path / PERFIL_HORIZONTES, config)
    pasta = horizontes_iccsa.pasta_estudo(tmp_path)
    manifesto, resumo = pasta / "manifesto.json", pasta / "resumo_horizontes.json"
    gravar(manifesto, {"codigo": codigo})
    gravar(resumo, {"horizonte_selecionado": 9514, "sementes": config["sementes"],
                    "codigo": codigo, "manifesto_piloto_sha256": antes["manifesto_piloto_sha256"]})
    prova = {"codigo": codigo, "manifesto_sha256": sha256_arquivo(manifesto),
             "resumo_sha256": sha256_arquivo(resumo)}
    d = {**antes, "horizonte_resfriamento_iteracoes": 9514, "estudo_termico": prova}
    gravar(decisao, d)
    monkeypatch.setattr(horizontes_iccsa, "conferir_resultado", lambda *args: ler(resumo))
    transicoes = []
    monkeypatch.setattr("timetable.experiments.comparacao.avaliacao_ufes_iccsa."
                        "conferir_codigo_piloto", lambda *args: transicoes.append(args))
    conferir_decisao_ufes(tmp_path, decisao, codigo)
    assert transicoes == [(tmp_path, codigo_piloto, codigo)]
    kwargs = dict(metodo="alns", nome="final", entradas=entradas, decisao=decisao)
    plano = plano_final_ufes_iccsa(tmp_path, **kwargs)
    for p in (manifesto, resumo):
        assert plano["fontes_auxiliares_sha256"][p.relative_to(tmp_path).as_posix()] == (
            sha256_arquivo(p))
    assert set(config["sementes"]) <= set(plano["sementes_utilizadas"])
    monkeypatch.setattr("timetable.experiments.runner.run_instance", lambda **kw: kw["config"])
    chamada = adaptadores.executar(plano, tarefas(plano)[0], plano["configuracoes"][0],
                                   codigo=codigo, destino=tmp_path)
    assert chamada.parametros_alns["iters"] == 9514 and chamada.criterio_parada == "tempo"
    assert chamada.tempo_total_s == 480

    with pytest.raises(ValueError, match="revisão da fila"):
        conferir_decisao_ufes(tmp_path, decisao, codigo_piloto)
    gravar(decisao, {**d, "sementes": [config["sementes"][0], *d["sementes"][1:]]})
    with pytest.raises(ValueError, match="inéditas"):
        plano_final_ufes_iccsa(tmp_path, **kwargs)
    gravar(decisao, {**d, "horizonte_resfriamento_iteracoes": 4757})
    with pytest.raises(ValueError, match="horizonte confirmado"):
        plano_final_ufes_iccsa(tmp_path, **kwargs)
    gravar(decisao, d)
    gravar(resumo, {**ler(resumo), "horizonte_selecionado": 4757})
    with pytest.raises(ValueError, match="arquivos do estudo"):
        plano_final_ufes_iccsa(tmp_path, **kwargs)
