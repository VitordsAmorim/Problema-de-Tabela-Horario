"""Integração do coordenador VIX com o motor nativo, as duas coleções e o ZIP."""

from contextlib import nullcontext
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import brkga
from timetable.experiments import comparacao_vix_24h as vix
from timetable.experiments.artefatos import sha256_arquivo

pytestmark = pytest.mark.integracao


def test_ciclo_toy_com_revisao_commitada_e_cache_isolado(repositorio, monkeypatch):
    perfil = vix.carregar_perfil(RAIZ)
    ficha = Path(perfil["origens"]["brkga"]["arquivo"])
    (repositorio / ficha).parent.mkdir(parents=True, exist_ok=True)
    copyfile(RAIZ / ficha, repositorio / ficha)
    entrada = "data/instances/ufes/toy_UFES.ctt"
    base_inicial = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos"
    inicial = f"{base_inicial}/toy_UFES/melhor.json"
    ent = {
        "arquivo": entrada, "instancia_sha256": sha256_arquivo(repositorio / entrada),
        "inicial": inicial, "inicial_sha256": sha256_arquivo(repositorio / inicial),
        "manifesto": f"{base_inicial}/manifesto.json", "seed_construcao": 42,
    }
    perfil.update(instancias_sha256={"toy_UFES": ent["instancia_sha256"]},
                  particoes={"treino": ["toy_UFES"], "avaliacao_final": [], "validacao": []},
                  tempo_total_s=4, sementes=[123456])
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(brkga, "RAIZ", repositorio)
    monkeypatch.setattr(vix.platform, "node", lambda: perfil["maquina"])
    monkeypatch.setattr(vix, "ambiente_vix", lambda raiz, perfil: vix.ambiente())
    monkeypatch.setattr(vix, "impedir_suspensao", nullcontext)
    monkeypatch.setattr(vix, "carregar_perfil", lambda _: perfil)
    monkeypatch.setattr(vix, "preparar_referencias", lambda *_: {"toy_UFES": ent})
    monkeypatch.setattr(vix, "entradas_preparadas", lambda *_: {"toy_UFES": ent})
    pasta = repositorio / "outputs/ufes/alns/campanhas" / perfil["nome"]
    cache = repositorio / ".tmp/brkga_api_vix_24h"
    cache_anterior = vix.compilar_api.DESTINO

    assert vix.realizar_etapa(repositorio, "conferir") == 0
    assert not pasta.exists() and not cache.exists()
    auditoria = pasta / "auditoria_sementes.json"
    prova = vix.auditar_sementes(repositorio, perfil)
    vix.gravar(auditoria, {**prova, "sementes_sha256": "outras sementes"})
    with pytest.raises(ValueError, match="auditoria"):
        vix.realizar_etapa(repositorio, "preparar")
    assert not (pasta / vix.MANIFESTO).exists()
    vix.gravar(auditoria, prova)
    assert vix.realizar_etapa(repositorio, "preparar") == 0
    assert (cache / "compilacao.json").is_file() and not (pasta / "tentativas").exists()
    assert vix.compilar_api.DESTINO == cache_anterior
    assert vix.realizar_etapa(repositorio, "executar") == 0
    manifesto = vix.ler_manifesto(pasta)
    assert vix.ler(pasta / "resumo.json")["concluidas"] == 2
    assert manifesto["codigo"]["tipo"] == "revisao_git"
    assert vix.realizar_etapa(repositorio, "empacotar") == 0
    with ZipFile(pasta.with_suffix(".zip")) as arquivo:
        assert arquivo.testzip() is None
        membros = [Path(nome) for nome in arquivo.namelist()]
        assert len([m for m in membros if m.name == "conclusao.json"]) == 2
        assert any(m.name == "resumo.csv" for m in membros)

    (cache / "compilacao.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="DLL original"):
        vix.realizar_etapa(repositorio, "executar")
