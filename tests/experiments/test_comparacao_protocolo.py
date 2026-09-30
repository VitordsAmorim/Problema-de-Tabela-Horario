"""Validade experimental: partições, orçamento, pareamento e estatística."""

import pytest

from tests.apoio.itc import DADOS
from timetable.experiments.comparacao.adaptadores import parametros
from timetable.experiments.comparacao.analise import confrontar_referencias, curva
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.estatistica import holm, postos, wilcoxon
from timetable.experiments.comparacao.orcamento import saldo_tempo
from timetable.experiments.comparacao.protocolo import identidade_ud2, validar_particoes
from timetable.experiments.comparacao.sintonia import dominios
from timetable.solver.alns.mecanismos import Orcamento

pytestmark = pytest.mark.rapido


def test_ud2_reconhece_comp03_comp15_sem_alterar_entradas():
    antes = [(DADOS / f"{n}.ctt").read_bytes() for n in ("comp03", "comp15")]
    assert identidade_ud2(DADOS / "comp03.ctt") == identidade_ud2(DADOS / "comp15.ctt")
    assert identidade_ud2(DADOS / "comp01.ctt") != identidade_ud2(DADOS / "comp03.ctt")
    assert antes == [(DADOS / f"{n}.ctt").read_bytes() for n in ("comp03", "comp15")]


def test_particoes_e_modelo_nao_aprovam_dados_automaticamente():
    p = modelo("ufes", "brkga")
    assert not p["dados_aprovados"] and not p["particoes"]["avaliacao_final"]
    p["particoes"]["validacao"] = [p["particoes"]["treino"][0]]
    with pytest.raises(ValueError, match="duas partições"):
        validar_particoes(p["particoes"])
    p = modelo("itc2007_cbctt", "alns")
    validar_particoes(p["particoes"])
    assert "comp15" in p["particoes"]["avaliacao_final"]
    assert p["equivalencias_declaradas"] == [{"treino": "comp03", "avaliacao_final": "comp15"}]


@pytest.mark.parametrize("problema", ["ufes", "itc2007_cbctt"])
@pytest.mark.parametrize("metodo", ["alns", "brkga"])
def test_dominios_e_adaptadores_separam_orcamento(problema, metodo):
    p = modelo(problema, metodo)
    p["tempo_total_s"] = 10
    dom = dominios(p)
    assert dom and "iters" not in dom and "tempo_max_s" not in dom
    cfg, _ = parametros(p, p["configuracoes"][0])
    assert (cfg["criterio_parada"] if isinstance(cfg, dict) else cfg.criterio_parada) == "tempo"
    p["configuracoes"][0]["parametros"]["tempo_max_s"] = 100
    with pytest.raises(ValueError, match="protocolo"):
        parametros(p, p["configuracoes"][0])


def test_tempo_sem_teto_de_iteracoes_e_custo_construcao():
    o = Orcamento(None, 5.0, None, 0.0, lambda: 2.0)
    it = iter(o.iteracoes())
    assert [next(it) for _ in range(1000)][-1] == 1000
    assert o.motivo_parada(0) is None
    assert saldo_tempo(10, 2, 3) == 5
    with pytest.raises(ValueError, match="esgotam"):
        saldo_tempo(5, 2, 3)
    with pytest.raises(ValueError):
        list(Orcamento(None, None, None, 0, lambda: 0).iteracoes())


def test_wilcoxon_exato_zeros_empates_e_holm():
    assert postos([3, 1, 1]) == [3, 1.5, 1.5]
    assert wilcoxon([1, 1, 1, 1, 1, 1])["p"] == 2 / 64
    assert wilcoxon([0, 0])["p"] == 1
    assert wilcoxon([-1, 1])["p"] == 1
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_curva_nao_inventa_factivel_antes_da_construcao_nem_compara_geracao():
    r = {
        "tipo": "execucao_alns",
        "contabilidade": {"deslocamento_curva_s": 2},
        "alns": {
            "historico_fo": [
                {"tempo_s": 0.0, "objetivo": 10, "iteracao": 0},
                {"tempo_s": 1.0, "objetivo": 5, "iteracao": 8},
            ]
        },
    }
    c = curva([r], 4)
    assert c[0]["media_todas_factiveis"] is None
    assert c[50]["media_todas_factiveis"] == 10
    assert c[75]["media_todas_factiveis"] == 5


def test_gap_zero_nao_divide_por_zero_e_exige_contexto():
    g = [
        {
            "instancia": "comp11",
            "configuracao": "a",
            "fo_condicional_factivel": {"media": 2, "melhor": 0},
        }
    ]
    r = {
        "instancia": "comp11",
        "variante": "UD2",
        "valor": 0,
        "tipo": "melhor_conhecido",
        "fonte": "exemplo sintético",
        "url": "https://example.invalid",
        "consultado_em": "2026-09-29",
        "orcamento": None,
        "hardware": None,
        "repeticoes": None,
    }
    resultado = confrontar_referencias(g, [r])
    assert resultado[0]["gap_percentual"] is None and resultado[0]["diferenca"] == 2
    del r["hardware"]
    with pytest.raises(ValueError, match="contexto"):
        confrontar_referencias(g, [r])


def test_configuracao_e_sementes_nao_mudam_apos_irace(tmp_path, monkeypatch):
    from timetable.experiments.comparacao import sintonia
    from timetable.experiments.comparacao.campanha import gravar
    from timetable.experiments.comparacao.protocolo import conferir_origem, identidade

    p = modelo("itc2007_cbctt", "brkga")
    p.update(tempo_total_s=2.0, etapa="sintonia")
    codigo = {"tipo": "teste"}
    m = {"plano": p, "codigo": codigo}
    m["sha256"] = identidade(m)
    gravar(tmp_path / "manifesto.json", m)
    monkeypatch.setattr(sintonia, "coletar_elites", lambda _: (p["configuracoes"], [13, 17]))
    import copy

    selecao = copy.deepcopy(p)
    selecao.update(
        etapa="selecao",
        sementes_utilizadas=[13, 17],
        sintonia_origem={"pasta": str(tmp_path), "manifesto_sha256": m["sha256"]},
    )
    conferir_origem(selecao, codigo)
    selecao["configuracoes"][0]["parametros"]["populacao"] = 40
    with pytest.raises(ValueError, match="Configurações diferem"):
        conferir_origem(selecao, codigo)
    selecao["configuracoes"][0]["parametros"].clear()
    selecao["sementes_utilizadas"] = [13]
    with pytest.raises(ValueError, match="Histórico de sementes"):
        conferir_origem(selecao, codigo)


@pytest.mark.parametrize("limite", [None, 0, -1, float("nan"), float("inf")])
def test_busca_temporal_recusa_limite_que_nao_encerra(limite):
    with pytest.raises(ValueError, match="positivo e finito"):
        Orcamento(None, limite, None, 0.0, lambda: 0.0).iteracoes()


def test_comp15_exige_equivalencia_declarada():
    from tests.apoio.caminhos import RAIZ
    from timetable.experiments.comparacao.protocolo import validar_plano

    p = modelo("itc2007_cbctt", "brkga")
    p["tempo_total_s"] = 2.0
    validar_plano(p, RAIZ, preservado=False)
    p["equivalencias_declaradas"] = []
    with pytest.raises(ValueError, match="equivalentes"):
        validar_plano(p, RAIZ, preservado=False)


@pytest.mark.parametrize("nome", ["comp08", "comp15", "comp21"])
def test_piloto_recusa_instancias_fora_do_treino(nome):
    from timetable.experiments.comparacao.piloto import plano_piloto

    with pytest.raises(ValueError, match="treino"):
        plano_piloto("itc2007_cbctt", 60, [101], [nome])


def test_piloto_matriz_e_sementes():
    from timetable.experiments.comparacao.piloto import plano_piloto

    p = plano_piloto("ufes", 60, [101])
    assert len(p["instancias"]) == 4 and p["parallel"] == 1
    with pytest.raises(ValueError, match="sementes"):
        plano_piloto("ufes", 60, [101, 101])


def test_relatorio_inclui_comp15_e_sensibilidade(tmp_path, monkeypatch):
    from timetable.experiments.comparacao import analise

    nomes = [f"comp{i:02d}" for i in range(15, 22)]
    pastas = [tmp_path / "alns", tmp_path / "brkga"]
    dados = {}
    for i, metodo in enumerate(("alns", "brkga")):
        p = modelo("itc2007_cbctt", metodo)
        p.update(etapa="avaliacao_final", instancias=nomes, tempo_total_s=60)
        m = {
            "plano": p,
            "ambiente": {},
            "codigo": {},
            "sha256": metodo,
            "entradas_sha256": {p["entradas"][n]["arquivo"]: n for n in nomes},
        }
        linhas = [
            {
                "tarefa": {"instancia": n},
                "registro": {},
                "observacao": {"factivel": True, "fo": j + i},
            }
            for j, n in enumerate(nomes)
        ]
        dados[tmp_path / metodo] = (m, linhas)
    monkeypatch.setattr(analise, "resultados", lambda path: dados[path])
    monkeypatch.setattr(analise, "resumir", lambda _: {})
    monkeypatch.setattr(analise, "curva", lambda *_: [])
    monkeypatch.setattr(analise, "grafico_svg", lambda *_: None)
    r = analise.comparar(pastas, tmp_path / "comparacao")
    assert r["instancias"] == nomes
    extra = r["sensibilidade_sem_equivalentes_ao_treino"]
    assert extra["instancias"] == nomes[1:]
    assert "comp15" in r["instancias"]
    assert any("equivalente ao treino" in texto for texto in r["limites"])
