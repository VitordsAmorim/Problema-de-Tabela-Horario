"""Recibos, retomada e séries das duas representações do BRKGA."""

import copy
import csv

import pytest

from timetable.experiments.comparacao import analise
from timetable.experiments.comparacao import execucao_pareada as pareada
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.protocolo import identidade
from timetable.solver.brkga.itc2007 import decodificador_itc

pytestmark = pytest.mark.rapido


def test_resumo_de_selecao_conserva_hash_de_origem(tmp_path, monkeypatch):
    plano = {
        "metodo": "brkga",
        "etapa": "selecao",
        "configuracoes": [{"id": "elite"}],
        "instancias": ["comp01"],
        "sementes": [1],
        "entradas": {"comp01": {"arquivo": "comp01.ctt"}},
    }
    manifesto = {"sha256": "origem", "plano": plano, "entradas_sha256": {"comp01.ctt": "entrada"}}
    linha = {
        "tarefa": {"instancia": "comp01", "configuracao": "elite", "seed": 1},
        "observacao": {"factivel": True, "tempo": 78, "fo": 42},
        "registro": {
            "tipo": "execucao_brkga",
            "contabilidade": {"deslocamento_curva_s": 0},
            "brkga": {"eventos_melhoria": []},
        },
    }
    monkeypatch.setattr(analise, "resultados", lambda _: (manifesto, [linha]))
    resumo = analise.resumir(tmp_path)
    # resumo_sha256 calculado pela revisão anterior (09b64724) para este manifesto.
    esperado = "36ad2d3e5f3789ba2c009ccab0ed439aba67380934e0951b4d5207c9710e9f59"
    assert identidade(resumo) == identidade(ler(tmp_path / "resumo.json")) == esperado


@pytest.fixture
def manifestos():
    ms = []
    for metodo, genes in (("alns", None), ("brkga", 1), ("brkga", 2)):
        p = modelo("itc2007_cbctt", metodo)
        p.update(instancias=["comp01", "comp02"], sementes=[41, 43, 47], tempo_total_s=78)
        if genes:
            p.update(
                genes_por_aula=genes,
                decodificador_brkga=decodificador_itc(genes).versao,
                compilacao_api={"binario_sha256": "igual"},
            )
        cfg = p["configuracoes"][0]["id"]
        ms.append(
            {
                "plano": p,
                "ambiente": {},
                "codigo": {},
                "sha256": f"manifesto-{len(ms)}",
                "entradas_sha256": {p["entradas"][n]["arquivo"]: n for n in p["instancias"]},
                "tarefas": [
                    {"id": f"{n}_{s}", "instancia": n, "seed": s, "configuracao": cfg}
                    for s in p["sementes"]
                    for n in p["instancias"]
                ],
            }
        )
    return ms


def test_recibo_distingue_bracos_e_retoma_no_bloco_interrompido(manifestos, tmp_path, monkeypatch):
    pastas = [tmp_path / str(i) for i in range(3)]
    monkeypatch.setattr(pareada, "conferir", dict(zip(pastas, manifestos, strict=True)).__getitem__)
    concluidas = set()
    obs = {"observacao": {"factivel": True, "fo": 0}}
    monkeypatch.setattr(
        pareada, "resultado_tarefa", lambda p, t, sha: obs if (p, t["id"]) in concluidas else None
    )
    monkeypatch.setattr(pareada, "registrar_tarefa", lambda *a, **kw: None)
    interromper = True

    def worker(pasta, tid):
        assert (pasta, tid) not in concluidas
        if interromper and len(concluidas) == 4:
            raise KeyboardInterrupt
        concluidas.add((pasta, tid))

    monkeypatch.setattr(pareada, "worker", worker)
    with pytest.raises(KeyboardInterrupt):
        pareada.executar_comparacao(pastas)
    arquivo = pastas[0] / "execucao_pareada.json"
    recibo = arquivo.read_bytes()
    ordem = ler(arquivo)["ordem"]
    bracos = {"alns", "brkga_uma_chave", "brkga_duas_chaves"}
    for nome in ("comp01", "comp02"):
        blocos = [
            [t["braco"] for t in ordem if (t["instancia"], t["seed"]) == (nome, s)]
            for s in (41, 43, 47)
        ]
        assert all(set(b) == bracos for b in blocos)
        assert all(set(posicao) == bracos for posicao in zip(*blocos, strict=True))
    interromper = False
    pareada.executar_comparacao(pastas)
    assert len(concluidas) == 18 and arquivo.read_bytes() == recibo
    adulterado = ler(arquivo)
    adulterado["ordem"][0]["braco"] = "outro"
    gravar(arquivo, adulterado)
    with pytest.raises(ValueError, match="Ordem ou planos"):
        pareada.executar_comparacao(pastas)


def test_recibo_anterior_conserva_ordem_e_bytes(manifestos, tmp_path, monkeypatch):
    ms = manifestos[:2]
    pastas = [tmp_path / str(i) for i in range(2)]
    recibo = {
        "manifestos": [m["sha256"] for m in ms],
        "regra": "rotação dos métodos por bloco instância/semente; sem concorrência",
        "ordem": [],
    }
    for b, t in enumerate(ms[0]["tarefas"]):
        for i in (b % 2, (b + 1) % 2):
            recibo["ordem"].append({"metodo": ms[i]["plano"]["metodo"], **t})
    arquivo = pastas[0] / "execucao_pareada.json"
    gravar(arquivo, recibo)
    original = arquivo.read_bytes()
    monkeypatch.setattr(pareada, "conferir", dict(zip(pastas, ms, strict=True)).__getitem__)
    monkeypatch.setattr(
        pareada, "resultado_tarefa", lambda *a: {"observacao": {"factivel": True, "fo": 0}}
    )
    monkeypatch.setattr(pareada, "worker", lambda *a: pytest.fail("Tarefa já concluída"))
    monkeypatch.setattr(pareada, "registrar_tarefa", lambda *a, **kw: None)
    pareada.executar_comparacao(pastas)
    assert arquivo.read_bytes() == original


def test_representacoes_exigem_identidade_explicita_e_condicoes_comuns(manifestos):
    um, dois = manifestos[1:]
    with pytest.raises(ValueError, match="Braço repetido"):
        pareada.conferir_comparabilidade([um, copy.deepcopy(um)])
    dois["plano"]["compilacao_api"]["binario_sha256"] = "outra"
    with pytest.raises(ValueError, match="compilacao_api"):
        pareada.conferir_comparabilidade([um, dois])
    del um["plano"]["genes_por_aula"]
    assert pareada.identificar_braco(um["plano"]) == "brkga"
    with pytest.raises(ValueError, match="genes_por_aula"):
        pareada.conferir_comparabilidade([um, dois])


def test_curvas_resumos_e_comparacoes_preservam_cada_braco(manifestos, tmp_path, monkeypatch):
    pastas = [tmp_path / str(i) for i in range(3)]
    resultados = {}
    for i, (pasta, m) in enumerate(zip(pastas, manifestos, strict=True)):
        pasta.mkdir()
        fo = 10 * (i + 1)
        r = {
            "tipo": "execucao_brkga" if i else "execucao_alns",
            "contabilidade": {"deslocamento_curva_s": 0},
        }
        if i:
            r["brkga"] = {"eventos_melhoria": [{"tempo_s": 1, "objetivo": fo, "geracao": 1}]}
        else:
            r["alns"] = {"historico_fo": [{"tempo_s": 1, "objetivo": fo, "iteracao": 1}]}
        resultados[pasta] = (
            m,
            [
                {
                    "tarefa": t,
                    "observacao": {"factivel": True, "fo": fo, "tempo": 78},
                    "registro": r,
                }
                for t in m["tarefas"]
            ],
        )
    monkeypatch.setattr(analise, "resultados", resultados.__getitem__)
    graficos = []
    monkeypatch.setattr(analise, "grafico_svg", lambda p, series, n: graficos.append(set(series)))
    out = tmp_path / "comparacao"
    resumo = analise.comparar(pastas, out)
    bracos = ["alns", "brkga_uma_chave", "brkga_duas_chaves"]
    assert [r["braco"] for r in resumo["resumos"]] == bracos
    pares = resumo["inferencia"]["wilcoxon_pares"]
    assert any((p["a"], p["b"]) == tuple(bracos[1:]) for p in pares)
    assert graficos == [set(bracos)] * 2
    with (out / "comp01_tempo.csv").open(encoding="utf-8-sig") as f:
        finais = [r for r in csv.DictReader(f) if float(r["tempo_s"]) == 78]
    assert [(r["metodo"], r["braco"], float(r["media_todas_factiveis"])) for r in finais] == [
        ("alns", bracos[0], 10),
        ("brkga", bracos[1], 20),
        ("brkga", bracos[2], 30),
    ]
