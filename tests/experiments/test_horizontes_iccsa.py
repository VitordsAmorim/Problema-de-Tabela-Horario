"""Matriz, regra prospectiva e integridade dos recibos do estudo térmico UFES."""

from contextlib import nullcontext

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import horizontes_iccsa as estudo
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.perfil_vix_24h import PERFIL_HORIZONTES, carregar_perfil
from timetable.experiments.pilotos_iccsa import fila, planos_pilotos

pytestmark = pytest.mark.rapido


@pytest.fixture
def matriz():
    piloto = {"planos": planos_pilotos(RAIZ), "ambiente": {"maquina": "VIXNBK235659"},
              "codigo": {"commit": "piloto"}, "validador": "validador.exe"}
    config = ler(RAIZ / PERFIL_HORIZONTES)
    planos = estudo.planos_estudo(config, piloto, carregar_perfil(RAIZ))
    return config, piloto, planos


def _medicao(t: dict, p: dict, fo: int | None) -> dict:
    cfg = t["cfg"]["parametros"]
    return {**t, "configuracao": t["cfg"]["id"], "factivel": fo is not None, "fo": fo,
            "eventos_melhoria": [] if fo is None else [{"tempo_total_s": 170, "fo": fo}],
            "primeiro_piso": None, "passos": 3000,
            "registro": "registro.json", "registro_sha256": "hash",
            "cronograma_efetivo": {
                "horizonte_iteracoes": p["horizonte_resfriamento_iteracoes"],
                "parametrizacao": "absoluta", "temperatura_inicial": cfg["temperatura_inicial"],
                "temperatura_minima": cfg["temperatura_minima"]}}


def test_matriz_balanceada_restringe_treino_e_varia_apenas_h(matriz):
    config, piloto, planos = matriz
    tarefas = fila({"ufes": planos})
    assert len(tarefas) == 36
    assert sum(t["braco"] == "h4757" for t in tarefas[::2]) == 9
    assert set(t["instancia"] for t in tarefas) == set(planos["h4757"]["particoes"]["treino"])
    for a, b in zip(tarefas[::2], tarefas[1::2], strict=True):
        assert (a["instancia"], a["seed"]) == (b["instancia"], b["seed"])
        assert {a["braco"], b["braco"]} == {"h4757", "h9514"}
    assert [k for k in planos["h4757"] if planos["h4757"][k] != planos["h9514"][k]] == [
        "horizonte_resfriamento_iteracoes"]
    piloto["planos"]["ufes"]["alns"]["instancias"][0] = "ALG_20252"
    with pytest.raises(ValueError, match="treino"):
        estudo.planos_estudo(config, piloto, carregar_perfil(RAIZ))


@pytest.mark.parametrize(("fos", "vencedor"), [
    ([95, 95, 99, 99, 110, 110], 9514),   # duas instâncias atingem o limiar inclusive
    ([95, 95, 100, 100, 110, 110], 4757),  # mediana das seis medianas igual a zero
    ([90, 99, 99, 99, 99, 99], 4757),      # somente uma chega a 5%
    ([90, 90, 90, 90, 90, None], 4757),    # ausência de FO de uma instância
])
def test_regra_descritiva_pondera_instancias_e_preserva_cobertura(matriz, fos, vencedor):
    config, _, planos = matriz
    custos = dict(zip(planos["h9514"]["instancias"], fos, strict=True))
    medicoes = [
        _medicao(t, planos[t["braco"]], 100 if t["braco"] == "h4757" else custos[t["instancia"]])
        for t in fila({"ufes": planos})
    ]
    resumo = estudo.resumir(config, planos, medicoes)
    assert resumo["horizonte_selecionado"] == vencedor
    assert len(resumo["marcos"]) == 36 and len(resumo["pares"]) == 18
    with pytest.raises(ValueError, match="incompleta"):
        estudo.resumir(config, planos, medicoes[:-1])
    medicoes[0]["cronograma_efetivo"]["horizonte_iteracoes"] += 1
    with pytest.raises(ValueError, match="horizonte"):
        estudo.resumir(config, planos, medicoes)


def test_retomada_de_tentativa_preserva_codigo_e_certificados(tmp_path, monkeypatch, matriz):
    from timetable.experiments import compatibilidade_pilotos_iccsa as compat
    from timetable.experiments import referencias_vix_24h as referencias

    config, piloto, planos = matriz
    pasta = estudo.pasta_estudo(tmp_path)
    codigo = {"commit": "atual"}
    entradas = {n: {k: "referencia.json" for k in ("arquivo", "inicial",
                                                    "manifesto", "medicao_construcao")}
                for n in planos["h4757"]["instancias"]}
    prova = {"colisoes": 0, "sementes_sha256": estudo.identidade(config["sementes"])}
    config = {**config, "auditoria_brisingr": prova}
    gravar(tmp_path / PERFIL_HORIZONTES, config)
    gravar(tmp_path / "config/ufes/pesos_soft.toml", {})
    gravar(tmp_path / "referencia.json", {})
    gravar(pasta / "referencias/medicao_construcao.json", {"custos_s": dict.fromkeys(entradas, 1)})
    monkeypatch.setattr(estudo, "_origem", lambda raiz: (config, piloto, planos))
    monkeypatch.setattr(estudo, "identificar", lambda raiz: codigo)
    monkeypatch.setattr(compat, "conferir_codigo_piloto", lambda *args: None)
    monkeypatch.setattr(estudo, "ambiente_vix", lambda *args: piloto["ambiente"])
    monkeypatch.setattr(estudo, "impedir_suspensao", nullcontext)
    monkeypatch.setattr(estudo, "proteger_processos", lambda: None)
    monkeypatch.setattr(estudo, "auditar_sementes", lambda *args: prova)
    monkeypatch.setattr(estudo, "preparar_referencias", lambda *args, **kwargs: entradas)
    monkeypatch.setattr(referencias, "entradas_preparadas", lambda *args, **kwargs: entradas)
    monkeypatch.setenv(estudo.VARIAVEL_JOB, "simulada")
    monkeypatch.setattr(estudo, "vincular_worker", lambda: None)
    executadas = []

    def medir(raiz, pedido, tentativa):
        t = pedido["tarefa"]
        executadas.append(t["id"])
        if executadas == ["p001", "p002"]:
            raise RuntimeError("interrupção")
        m = {**_medicao(t, pedido["plano"], 10), "componentes": {"simulado": 10}}
        gravar(tentativa / "validacao.json", {"registro": "registro.json",
                                              "registro_sha256": "hash",
                                              "status_validacao": "certificada"})
        return m

    monkeypatch.setattr(estudo, "_medir", medir)
    monkeypatch.setattr(estudo.subprocess, "run",
                        lambda args, **kwargs: estudo._medir_worker(tmp_path, tmp_path / args[-1]))
    with pytest.raises(RuntimeError, match="interrupção"):
        estudo.executar(tmp_path)
    resumo = estudo.executar(tmp_path)
    assert resumo["horizonte_selecionado"] == 4757
    assert len(executadas) == 37 and executadas.count("p001") == 1
    assert (pasta / "tarefas/p002/001").is_dir() and (pasta / "tarefas/p002/002").is_dir()
    assert estudo.executar(tmp_path) == resumo and len(executadas) == 37
    assert estudo.conferir_resultado(tmp_path, codigo) == resumo
    (pasta / "tarefas/p002/002/medicao.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Artefatos alterados"):
        estudo.executar(tmp_path)
