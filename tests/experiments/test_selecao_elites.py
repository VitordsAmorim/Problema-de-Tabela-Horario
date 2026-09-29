"""Seleção conjunta: pareamento, revisão isolada, retomada e matriz sem perdas."""

import copy
import json
import subprocess
from pathlib import Path

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import selecao_elites as mod
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.construcao import preparar_construtivos
from timetable.experiments.registros import ler_registro
from timetable.experiments.revisoes import materializar
from timetable.experiments.selecao_resumo import ranks, resumir_linhas
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.integracao


def linha(c, i, s, fo, valido=True):
    return {"config": c, "instancia": i, "seed": s, "fo": fo, "valido": valido,
            "tempo_s": 1.0, "componentes": {"teste": fo}}


def test_ranks_peso_igual_e_empates_independentes_da_escala():
    assert ranks({"a": 5, "b": 5, "c": 9}) == {"a": 1.5, "b": 1.5, "c": 3}
    linhas = [linha(c, i, s, fo) for s in [1, 2]
              for i, fos in [("grande", [1000, 900]), ("pequena", [1, 2])]
              for c, fo in zip(["referencia", "elite"], fos, strict=True)]
    resumo = resumir_linhas(linhas, ["referencia", "elite"], ["grande", "pequena"], [1, 2])
    assert resumo["completo"]
    assert [r["rank_medio"] for r in resumo["ranking"]] == [1.5, 1.5]
    assert [r["frequencia_topo_bootstrap"] for r in resumo["ranking"]] == [0.5, 0.5]
    assert resumo["comparacoes_pareadas"][0]["diferenca_fo"]["media"] == -100


def test_matriz_incompleta_ou_invalida_nao_e_ranqueada():
    dados = [linha("referencia", "i", 1, 20), linha("elite", "i", 1, 1, False)]
    for amostra in [dados, dados[:1]]:
        resumo = resumir_linhas(amostra, ["referencia", "elite"], ["i"], [1])
        assert not resumo["completo"] and resumo["ranking"] == []
    with pytest.raises(ValueError, match="duplicadas"):
        resumir_linhas(dados + dados, ["referencia", "elite"], ["i"], [1])


def test_matriz_960_intercala_configuracoes_e_reserva_outro_bloco():
    plano = {"configuracoes": {f"c{i}": {} for i in range(16)},
             "instancias": ["a", "b", "c", "d"], "sementes_alns": list(range(101, 116))}
    itens = mod.tarefas(plano)
    assert len(itens) == len({mod.tarefa_id(t) for t in itens}) == 960
    assert len({t["config"] for t in itens[:16]}) == 16
    assert len({t["seed"] for t in itens[:16]}) == 1


@pytest.fixture
def plano_real(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    projeto = tmp_path / "projeto"
    subprocess.run(["git", "clone", "--shared", "--no-checkout", str(RAIZ), str(projeto)],
                   check=True, capture_output=True)
    codigo = {"tipo": "revisao_git", "commit": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip(),
        "escopo": ["timetable", "tuning/irace", "config", "data/instances",
                   "requirements-lock.txt", "pyproject.toml"]}
    fontes = materializar(projeto, codigo)
    entrada = RAIZ / "data/instances/ufes/toy_UFES.ctt"
    ini = projeto / "outputs/ufes/solucoes_construtivas/controle/construtivos/toy_UFES/melhor.json"
    preparar_construtivos(montar_contexto(entrada), entrada, ini, seed=42)
    from timetable.experiments.iniciais import registrar_manifesto

    registrar_manifesto(ini.parent.parent)
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(projeto))
    monkeypatch.setattr(mod, "conferir_dependencias", lambda _: None)
    monkeypatch.setattr(mod, "fontes_campanha", lambda *_: fontes)
    monkeypatch.setattr(mod, "codigo_em_execucao", lambda _: codigo)
    plano = {
        "tipo": "selecao_elites_irace", "versao": 1, "bloco": 1, "codigo": codigo,
        "ambiente": {"python": "3.11.9", "pythonhashseed": "0", "dependencias": []},
        "cenario": "alns_reativo_740_4inst", "protocolo": {"iters": 740, "tempo": 2400},
        "configuracoes": {"referencia": {}}, "instancias": ["toy_UFES.ctt"],
        "sementes_alns": [42], "sementes_reserva": [43], "hashes": {},
        "iniciais": {"toy_UFES": {
            "origem": ini.relative_to(projeto).as_posix(), "sha256": sha256_arquivo(ini),
            "instancia": "data/instances/ufes/toy_UFES.ctt",
            "instancia_sha256": sha256_arquivo(entrada), "seed_construcao": 42}},
    }
    plano["parametros_efetivos"] = mod.conferir_worker(plano, fontes)
    destino = mod.preparar(plano, "selecao_toy", parallel=1)
    return destino, plano


def test_worker_isolado_retomada_portabilidade_e_segundo_bloco(plano_real, monkeypatch):
    destino, plano = plano_real
    assert mod.executar(destino) == 0
    tarefa = mod.tarefas(plano)[0]
    r = ler_registro(mod.registro(destino, tarefa))
    assert r["seed_alns"] == 42 and r["construcao"]["seed"] == 42
    assert r["orcamento"]["iteracoes_executadas"] == 740
    assert r["depois"]["avaliacao"]["hard_ok"]
    assert r["parametros_alns"] == plano["parametros_efetivos"]["referencia"]
    assert not (destino / "em_uso.lock").exists()
    assert json.loads((destino / "catalogo.json").read_bytes())["finalidade"] == "sintonia"
    banco = destino / "outputs/execucoes/colecao.sqlite3"
    antes = sha256_arquivo(banco)
    # Repetir o comando concluído não reexecuta nem reescreve resultados.
    assert mod.executar(destino) == 0
    assert sha256_arquivo(banco) == antes
    copia = destino.with_name("selecao_toy_movida")
    destino.rename(copia)
    assert mod.resumir(copia)["completo"]
    segundo = mod.segundo_bloco(copia, "selecao_toy_bloco02")
    p2 = mod.ler_plano(segundo)
    assert p2["sementes_alns"] == [43] and p2["sementes_reserva"] == []
    assert p2["configuracoes"] == plano["configuracoes"]
    assert mod.executar(segundo) == 0
    resumo = mod.resumir(segundo)
    assert resumo["acumulado"]["completo"] and resumo["acumulado"]["validas"] == 2
    assert mod.ler_plano(copia)["sementes_alns"] == [42]


def test_plano_e_inicial_adulterados_recusados(plano_real):
    destino, plano = plano_real
    ini = mod.raiz_dados() / plano["iniciais"]["toy_UFES"]["origem"]
    ini.write_bytes(ini.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Inicial histórica alterada"):
        mod.validar_plano(destino)
    alterado = copy.deepcopy(mod.ler_plano(destino))
    alterado["sementes_alns"] = [999]
    mod.gravar(destino / "plano.json", alterado)
    with pytest.raises(ValueError, match="Plano congelado alterado"):
        mod.ler_plano(destino)
