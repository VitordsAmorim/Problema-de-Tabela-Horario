"""Proteções de validade experimental da reavaliação pareada."""

import csv
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "reavaliar_elites", ROOT / "tuning/irace/bin/reavaliar_elites.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


pytestmark = pytest.mark.integracao


def tabela_elites(**alteracoes):
    params = mod.ler_parametros(ROOT / "tuning/irace/scenarios/alns_reativo_740/parameters.txt")
    ref = mod.piloto.configuracoes(1, 0, mod.piloto.CENARIO)["referencia"]
    saida = io.StringIO()
    saida.write("SEMENTES=42,12345\n")
    saida.write("INSTANCIAS=data/instances/ufes/ALG_20232.txt\t"
                "data/instances/ufes/VIX_20232.txt\n")
    writer = csv.DictWriter(saida, fieldnames=[*ref, ".ID."])
    writer.writeheader()
    writer.writerow({**ref, ".ID.": 24, **alteracoes})
    return saida.getvalue(), params


def test_elites_preservam_valores_e_sementes_do_rdata():
    texto, params = tabela_elites(penalidade_nao_alocada=1806.876058)
    elites, seeds, instancias = mod.interpretar_elites(texto, params)
    assert seeds == {42, 12345}
    assert list(elites) == ["elite_24"]
    assert elites["elite_24"]["penalidade_nao_alocada"] == 1806.876058
    assert isinstance(elites["elite_24"]["selecao_reativa_b"], int)
    assert instancias == ["ALG_20232.txt", "VIX_20232.txt"]


@pytest.mark.parametrize("cenario,iters", [
    ("alns_reativo_740_4inst", 740), ("alns_reativo_1480", 1480),
])
def test_preparacao_usa_cenario_e_quatro_instancias_do_racing(
    tmp_path, monkeypatch, cenario, iters,
):
    monkeypatch.setattr(mod.piloto, "relancar", lambda *a, **kw: None)
    instancias = ["ALG_20232.txt", "ALG_20241.txt", "VIX_20232.txt", "VIX_20241.txt"]
    protocolo = mod.piloto.carregar_protocolo(
        ROOT / "tuning/irace/scenarios" / cenario / "protocolo.toml")
    manifesto = {"cenario": cenario, "protocolo": {
        "iters": protocolo["iters"], "tempo": protocolo["tempo_max_s"],
        "solver": "alns_proposto", "selecao": "selecao_reativa", "temperatura": "auto",
    }, "hashes": {f"data/instances/ufes/{i}": "hash" for i in instancias}}
    monkeypatch.setattr(mod, "conferir_campanha", lambda _: manifesto)
    texto, _ = tabela_elites()
    linhas = texto.splitlines()
    linhas[1] = "INSTANCIAS=" + "\t".join(
        f"data/instances/ufes/{i}" for i in instancias * 6)
    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **kw: SimpleNamespace(
        stdout="\n".join(linhas)))
    monkeypatch.setattr(mod.piloto, "resolver_campanha", lambda *a, **kw: tmp_path / "nova")
    capturado = {}

    def preparar(opcoes, **kwargs):
        capturado.update(opcoes=opcoes, **kwargs)
        return opcoes.saida

    monkeypatch.setattr(mod.piloto, "preparar", preparar)
    monkeypatch.setattr(mod.sys, "argv", ["reavaliar_elites.py", "--preparar",
                       "--rodada", str(tmp_path / "origem/rodada_01"), "--nome", "nova"])
    assert mod.main() == 0
    opcoes = capturado["opcoes"]
    assert opcoes.cenario == cenario and opcoes.iters == iters
    assert opcoes.instancias == instancias and opcoes.sementes == 15
    assert set(capturado["configs"]) == {"referencia", "elite_24"}
    assert "plano_piloto.json" not in capturado["proveniencia"]


def test_plano_congela_15_sementes_para_cada_elite_e_instancia(tmp_path, monkeypatch):
    piloto = mod.piloto
    monkeypatch.setattr(piloto, "codigo_em_execucao",
                        lambda raiz: {"tipo": "checkout_descartavel", "raiz": str(raiz)})
    raiz = tmp_path / "projeto"
    cenario = "alns_reativo_1480"
    pasta = raiz / "tuning/irace/scenarios" / cenario
    pasta.mkdir(parents=True)
    (pasta / "protocolo.toml").write_bytes(
        (ROOT / "tuning/irace/scenarios" / cenario / "protocolo.toml").read_bytes())
    for nome in ("requirements-lock.txt", "pyproject.toml"):
        (raiz / nome).write_text("")
    instancias = ["ALG_20232.txt", "ALG_20241.txt", "VIX_20232.txt", "VIX_20241.txt"]
    entradas = raiz / "data/instances/ufes"
    entradas.mkdir(parents=True)
    for nome in instancias:
        (entradas / nome).write_text("entrada de teste")
    monkeypatch.setattr(piloto, "RAIZ", raiz)
    monkeypatch.setattr(piloto, "conferir_ambiente", lambda _: None)
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    ctx = SimpleNamespace(avaliador=SimpleNamespace(
        avaliar=lambda _: SimpleNamespace(hard_ok=True)))
    monkeypatch.setattr(piloto, "montar_contexto", lambda _: ctx)
    monkeypatch.setattr(piloto, "carregar_inicial", lambda *a, **kw: (
        None, {"seed_construcao": 42}))
    monkeypatch.setattr(piloto, "congelar_iniciais", lambda *a, **kw: {"iniciais": {}})
    args = SimpleNamespace(
        cenario=cenario, iters=1480, tempo_max_s=2400, dir_construtivos=raiz / "iniciais",
        instancias=instancias, saida=tmp_path / "plano", semente_base=20261001,
        sementes=15, semente_configs=None, parallel=4,
    )
    configs = {"referencia": {}, "elite_24": {}, "elite_25": {}}
    destino = piloto.preparar(args, configs=configs)
    plano = mod.ler_json(destino / "plano.json")
    assert len(plano["tarefas"]) == 180
    for config in configs:
        for instancia in instancias:
            seeds = [t["seed"] for t in plano["tarefas"]
                     if t["config"] == config and t["instancia"] == instancia]
            assert seeds == list(range(20261001, 20261016))
    assert set(plano["sementes_construcao"].values()) == {42}
    assert piloto.validar_plano(destino) == plano


@pytest.mark.parametrize("alteracoes", [
    {"selecao_reativa_b": 79}, {"repair_k_regret": 2.5},
    {"razao_declinio": "NaN"}, {"destroy_kappa": "inf"},
])
def test_rejeita_configuracoes_fora_do_contrato(alteracoes):
    texto, params = tabela_elites(**alteracoes)
    with pytest.raises(ValueError, match="domínio|fracionário"):
        mod.interpretar_elites(texto, params)


def test_novas_sementes_nao_repetem_piloto_nem_racing():
    mod.conferir_sementes([101, 102], {42, 100})
    with pytest.raises(ValueError, match="já usadas"):
        mod.conferir_sementes([100, 101], {42, 100})
    with pytest.raises(ValueError, match="repetidas"):
        mod.conferir_sementes([101, 101], set())


def test_hashes_rejeitam_modelo_ou_inicial_alterados(tmp_path):
    path = tmp_path / "modelo.py"
    path.write_bytes(b"original")
    hashes = {"modelo.py": mod.piloto.sha256_arquivo(path)}
    mod.conferir_hashes(tmp_path, hashes)
    path.write_bytes(b"alterado")
    with pytest.raises(ValueError, match="diverge do racing"):
        mod.conferir_hashes(tmp_path, hashes)


def test_comparacao_usa_mesma_semente_e_exclui_execucao_invalida():
    plano = {"configuracoes": {"referencia": {}, "elite_24": {}},
             "sementes_construcao": {"ALG": 42}, "sementes_alns": [1, 2, 3, 4]}

    def linha(config, seed, fo, valida=True):
        return {"config": config, "instancia": "ALG", "seed": seed, "fo": fo,
                "hard_ok": valida, "orcamento_completo": True,
                "execucao_status": "concluida", "tempo_s": 10}

    linhas = [linha("elite_24", 2, 120), linha("referencia", 1, 100),
              linha("elite_24", 1, 90), linha("referencia", 2, 100),
              linha("referencia", 3, 100), linha("elite_24", 3, 0, False),
              linha("elite_24", 4, 70)]
    grupo, = mod.piloto.comparar_pares(linhas, plano)
    assert grupo["n_pares"] == 2 and grupo["pares_previstos"] == 4
    assert grupo["diferenca_media"] == 5
    assert grupo["vitorias"] == 1 and grupo["derrotas"] == 1
    assert [p["seed"] for p in grupo["pares"]] == [1, 2]


def test_arquivo_de_proveniencia_alterado_impede_retomada(tmp_path, monkeypatch):
    piloto = mod.piloto
    monkeypatch.setattr(piloto, "conferir_ambiente", lambda _: None)
    origem = tmp_path / "irace.Rdata"
    origem.write_bytes(b"original")
    plano = {"hashes": {}, "proveniencia": {
        "irace.Rdata": {"sha256": piloto.sha256_arquivo(origem)}}}
    piloto.escrever_json(tmp_path / "plano.json", plano)
    (tmp_path / "plano.sha256").write_text(piloto.sha256_arquivo(tmp_path / "plano.json"))
    piloto.validar_plano(tmp_path)
    origem.write_bytes(b"alterado")
    with pytest.raises(ValueError, match="Proveniência alterada"):
        piloto.validar_plano(tmp_path)
