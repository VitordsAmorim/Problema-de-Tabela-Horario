"""Confere a coleta provisória da elite temporal nas doze instâncias reais UFES."""

import json
import platform
import shutil
import sys
from itertools import product
from pathlib import Path

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import alns_pos_irace as fluxo
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao import adaptadores, campanha, iniciais, protocolo
from timetable.experiments.comparacao.dados import modelo

PERFIL = "r02-brisingr"
REFERENCIAS_VIX = {
    "ALG_20232": 1035, "ALG_20241": 1086, "ALG_20251": 1052, "ALG_20252": 1071,
    "VIX_20232": 1010, "VIX_20241": 1035,
}
PORTFOLIO_42 = {"ALG_20261", "ALG_20262", "VIX_20252", "VIX_20261", "VIX_20262"}


@pytest.fixture
def acervo(tmp_path: Path) -> Path:
    """Fornece recibos sintéticos no temporário, inclusive em clones sem outputs VIX."""
    caminho_config = Path("config/ufes/alns_r02_brisingr.json")
    c = campanha.ler(RAIZ / caminho_config)
    origem = c["origem"]
    p = modelo("ufes", "alns")
    p.update(configuracoes=[c["configuracao"]], tempo_total_s=180,
             horizonte_resfriamento_iteracoes=4757, sementes=list(range(1511301, 1511306)))
    p["particoes"]["treino"] = list(REFERENCIAS_VIX)
    p["particoes"]["avaliacao_final"] = sorted(PORTFOLIO_42 | {"VIX_20251"})
    for nome, seed in REFERENCIAS_VIX.items():
        p["entradas"][nome].update(seed_construcao=seed, inicial_sha256="a" * 64,
                                  inicial=f"outputs/sintonia/{nome}/melhor.json")
    arquivos = [p["entradas"][n]["arquivo"] for n in c["instancias_sha256"]]
    arquivos.extend(["config/ufes/pesos_soft.toml", "config/ufes/protocolo.toml"])
    for relativo in arquivos:
        destino = tmp_path / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAIZ / relativo, destino)
    m = {
        "plano": p, "codigo": {"commit": origem["commit"]},
        "entradas_sha256": {nome: sha256_arquivo(tmp_path / nome) for nome in arquivos},
    }
    m["sha256"] = protocolo.identidade(m)
    vencedor = {"vencedor_sem_empate": "r02_elite004"}
    recibos = {
        "manifesto": m, "resumo": {**vencedor, "manifesto_sha256": m["sha256"]},
        "concluido": {**vencedor, "configuracao": c["configuracao"], "decisao_pendente": False},
    }
    for nome, conteudo in recibos.items():
        arquivo = tmp_path / origem[nome]
        campanha.gravar(arquivo, conteudo)
        origem[nome + "_arquivo_sha256"] = sha256_arquivo(arquivo)
    campanha.gravar(tmp_path / caminho_config, c)
    return tmp_path


@pytest.mark.rapido
def test_matriz_conserva_elite_relogio_e_papeis_das_doze(acervo: Path) -> None:
    c = fluxo.carregar(acervo, PERFIL)
    p = fluxo.plano_base(acervo, c)
    cfg, = p["configuracoes"]
    assert cfg["id"] == "r02_elite004"
    efetivos, _ = adaptadores.parametros(p, cfg)
    assert efetivos["criterio_parada"] == "tempo" and efetivos["tempo_max_s"] == 180
    assert efetivos["iters"] == 4757 and efetivos["max_iters_sem_melhoria"] is None
    assert efetivos["temperatura_inicial"] == 30.362505
    assert efetivos["temperatura_minima"] == 1.895995
    assert efetivos["selecao_reativa_b"] == 93
    assert c["maquina"] == "Brisingr" and p["parallel"] == 1
    assert p["etapa"] == "execucao_congelada" and p["independencia_teste"] == "nao_declarada"
    assert set(p["instancias_sintonia"]) == set(REFERENCIAS_VIX)
    assert set(p["particoes"]["avaliacao_final"]) == PORTFOLIO_42 | {"ALG_20252"}
    treino = set(REFERENCIAS_VIX) - {"ALG_20252"} | {"VIX_20251"}
    assert set(p["particoes"]["treino"]) == treino
    assert set(p["instancias"]) == set(REFERENCIAS_VIX) | PORTFOLIO_42 | {"VIX_20251"}
    assert len(set(p["sementes"])) == 20
    tarefas = protocolo.tarefas(p)
    assert len(tarefas) == len({t["id"] for t in tarefas}) == 240
    pares = {(t["instancia"], t["seed"]) for t in tarefas}
    assert pares == set(product(p["instancias"], p["sementes"]))
    for nome, seed in REFERENCIAS_VIX.items():
        assert p["entradas"][nome]["seed_construcao"] == seed
    assert all(p["entradas"][nome]["seed_construcao"] == 42 for nome in PORTFOLIO_42)
    assert p["entradas"]["VIX_20251"]["seed_construcao"] is None


@pytest.mark.rapido
def test_origem_integra_e_horizonte_congelado(acervo: Path) -> None:
    c = fluxo.carregar(acervo, PERFIL)
    p = fluxo.plano_base(acervo, c)
    p["horizonte_resfriamento_iteracoes"] = 4943
    with pytest.raises(ValueError, match="congelado"):
        fluxo.conferir_plano_congelado(p, acervo)
    arquivo = acervo / c["origem"]["concluido"]
    arquivo.write_bytes(arquivo.read_bytes() + b" ")
    with pytest.raises(ValueError, match="seleção"):
        fluxo.carregar(acervo, PERFIL)


@pytest.mark.rapido
def test_conferencia_le_seis_referencias_sem_criar_campanha(
    acervo: Path, monkeypatch, capsys,
) -> None:
    c = fluxo.carregar(acervo, PERFIL)
    pasta = fluxo.pastas(acervo, c)
    lidas = {}

    def carregar_inicial(inicial, arquivo, contexto, **opcoes):
        assert opcoes["manifesto_obrigatorio"] and opcoes["sha256_esperado"] == "a" * 64
        lidas[arquivo.stem] = opcoes["seed_esperada"]

    monkeypatch.setattr(fluxo, "carregar_inicial", carregar_inicial)
    monkeypatch.setattr(fluxo, "montar_contexto", lambda arquivo: None)
    monkeypatch.setattr(fluxo, "ambiente_execucao", lambda c: None)
    monkeypatch.setattr(fluxo, "identificar", lambda raiz: {"commit": "teste"})
    monkeypatch.setattr(fluxo, "raiz_dados", lambda: acervo)
    monkeypatch.setattr(fluxo, "preparar", lambda *a: pytest.fail("preparação indevida"))
    monkeypatch.setattr(campanha, "executar_plano", lambda *a: pytest.fail("busca indevida"))
    monkeypatch.setattr(sys, "argv", ["alns_pos_irace", "conferir", "--perfil", PERFIL])
    fluxo.main()
    relatorio = json.loads(capsys.readouterr().out)
    assert lidas == REFERENCIAS_VIX
    assert relatorio["pendencias"] == [] and relatorio["buscas_executadas"] == 0
    assert relatorio["execucoes"] == 240 and relatorio["horas_nominais"] == 12
    assert not pasta.exists()


@pytest.mark.integracao
def test_preparacao_entrega_doze_iniciais_e_credita_somente_custos_locais(
    acervo: Path, monkeypatch,
) -> None:
    from timetable.experiments import referencias_alns_r02 as referencias

    c = fluxo.carregar(acervo, PERFIL)
    pasta = fluxo.pastas(acervo, c)
    codigo = {"commit": "teste"}
    construidas = set()
    seed_vix = 1077

    def inicial(entrada, destino, seed, tempos):
        nome = Path(entrada["arquivo"]).stem
        melhor = destino / nome / "melhor.json"
        campanha.gravar(melhor, {"resultados_construtivos": {
            metodo: {"tempo_s": tempo} for metodo, tempo in tempos.items()}})
        return {**entrada, "inicial": melhor.relative_to(acervo).as_posix(),
                "inicial_sha256": sha256_arquivo(melhor), "seed_construcao": seed,
                "maquina_construcao": platform.node()}

    def medir_sintonia(plano, destino, **kwargs):
        assert set(plano["instancias"]) == set(REFERENCIAS_VIX)
        for nome in plano["instancias"]:
            plano["entradas"][nome] = inicial(plano["entradas"][nome], destino,
                                               REFERENCIAS_VIX[nome], {"fo_gulosa_cpp": 0.25})
        return plano

    def portfolio(raiz, entrada, destino, perfil):
        construidas.add(Path(entrada["arquivo"]).stem)
        return inicial(entrada, destino, 42, dict.fromkeys(perfil["construtivos_novas"], 0.5))

    def estudo(pasta, raiz, nomes, sementes, referencia, codigo, ambiente):
        assert nomes == ["VIX_20251"] and sementes == list(range(1001, 1101))
        assert referencia is None
        metodos = list(referencias.estudo_construtivos.CONSTRUTIVOS)
        campanha.gravar(pasta / "manifesto_estudo.json", {
            "instancias": {"VIX_20251": {"particao": "treino"}}, "sementes": sementes,
            "semente_referencia": referencia, "construtivos": metodos,
        })
        linhas = (f"{seed},{metodo}\n" for seed, metodo in product(sementes, metodos))
        (pasta / "execucoes.csv").write_text("semente,construtivo\n" + "".join(linhas), "utf-8")

    def exportar(estudo, destino, *, raiz):
        entrada = {"arquivo": "data/instances/ufes/VIX_20251.txt"}
        inicial(entrada, destino, seed_vix, {"fo_gulosa_cpp": 0.125})
        return {"selecao": {"VIX_20251": {
            "arquivo": "VIX_20251/melhor.json", "seed_construcao": seed_vix,
        }}}

    monkeypatch.setattr(referencias.selecao_iniciais, "_remedir_grades", medir_sintonia)
    monkeypatch.setattr(referencias.estudo_construtivos, "executar", estudo)
    monkeypatch.setattr(referencias.selecao_iniciais, "exportar", exportar)
    monkeypatch.setattr(fluxo, "inicial_nova", portfolio)
    monkeypatch.setattr(fluxo, "identificar", lambda raiz: codigo)
    monkeypatch.setattr(iniciais, "codigo_atual", lambda: codigo)
    monkeypatch.setattr(campanha, "raiz_dados", lambda: acervo)
    preparar = campanha.preparar
    monkeypatch.setattr(campanha, "preparar", lambda p, d: preparar(p, d, preservado=False))
    m = fluxo.preparar(acervo, c, pasta)
    p = m["plano"]
    recibo = campanha.ler(pasta / "preparacao/medicao_construcao.json")
    assert construidas == PORTFOLIO_42
    assert recibo["custos_s"] == {
        **dict.fromkeys(REFERENCIAS_VIX, 0.25), **dict.fromkeys(PORTFOLIO_42, 2),
        "VIX_20251": 0.125,
    }
    assert all(e["maquina_construcao"] == platform.node() for e in p["entradas"].values())
    assert len(m["tarefas"]) == 240 and not (pasta / "tentativas").exists()
    assert recibo["seeds_construcao"]["ALG_20252"] == 1071
    assert recibo["seeds_construcao"]["VIX_20251"] == seed_vix
    p["entradas"]["VIX_20251"]["seed_construcao"] = seed_vix + 1
    with pytest.raises(ValueError, match="seed_construcao"):
        fluxo.conferir_plano_congelado(p, acervo)
