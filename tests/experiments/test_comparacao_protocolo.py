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


def test_modelo_usa_aprovacoes_nominais_e_particoes_disjuntas():
    p = modelo("ufes", "brkga")
    assert p["dados_aprovados"] and len(p["particoes"]["avaliacao_final"]) == 6
    assert set(p["aprovacoes_ufes"]) == set(p["particoes"]["avaliacao_final"])
    p["particoes"]["validacao"] = [p["particoes"]["treino"][0]]
    with pytest.raises(ValueError, match="duas partições"):
        validar_particoes(p["particoes"])
    p = modelo("itc2007_cbctt", "alns")
    validar_particoes(p["particoes"])
    assert "comp15" in p["particoes"]["avaliacao_final"]
    assert p["equivalencias_declaradas"] == [{"treino": "comp03", "avaliacao_final": "comp15"}]


@pytest.mark.parametrize("metodo", ["alns", "brkga"])
def test_divisao_ufes_tem_tres_instancias_de_cada_campus_por_bloco(metodo):
    p = modelo("ufes", metodo)
    treino = {"ALG_20232", "ALG_20241", "ALG_20251", "VIX_20232", "VIX_20241", "VIX_20251"}
    teste = {"ALG_20252", "ALG_20261", "ALG_20262", "VIX_20252", "VIX_20261", "VIX_20262"}
    assert set(p["particoes"]["treino"]) == treino
    assert set(p["particoes"]["avaliacao_final"]) == teste
    assert treino.isdisjoint(teste) and len(treino | teste) == 12
    for grupo in (treino, teste):
        assert sum(n.startswith("ALG_") for n in grupo) == 3
        assert sum(n.startswith("VIX_") for n in grupo) == 3
    assert set(p["instancias"]) == set(p["instancias_sintonia"]) == treino
    assert set(p["aprovacoes_ufes"]) == teste
    assert p["aprovacoes_ufes"]["ALG_20252"]["independencia_historica"] is False
    assert "não é teste historicamente independente" in (
        p["aprovacoes_ufes"]["ALG_20252"]["auditoria_outras_maquinas"])
    assert all(p["entradas"][n]["inicial"] ==
               "PREENCHER_INICIAL_MEDIDA_NESTA_MAQUINA.json"
               for n in ("ALG_20251", "VIX_20251"))
    validar_particoes(p["particoes"])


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


def test_curva_preserva_instante_real_e_exclui_melhoria_apos_prazo():
    registro = {
        "tipo": "execucao_alns",
        "contabilidade": {"deslocamento_curva_s": 0},
        "alns": {
            "historico_fo": [
                {"tempo_s": 0, "objetivo": 20, "iteracao": 0},
                {"tempo_s": 0.013, "objetivo": 10, "iteracao": 1},
                {"tempo_s": 1.001, "objetivo": 5, "iteracao": 2},
            ]
        },
    }
    pontos = curva([registro], 1)
    melhoria = next(p for p in pontos if p["tempo_s"] == 0.013)
    assert melhoria["media_todas_factiveis"] == 10
    assert next(p for p in pontos if p["tempo_s"] == 0.01)["media_todas_factiveis"] == 20
    assert pontos[-1]["tempo_s"] == 1
    assert pontos[-1]["media_todas_factiveis"] == 10


def test_hash_lock_independe_de_crlf_e_detecta_dependencia_alterada(tmp_path):
    from timetable.experiments.comparacao.protocolo import assinatura_lock

    lf = tmp_path / 'lf.txt'
    crlf = tmp_path / 'crlf.txt'
    lf.write_bytes(b'pacote==1.0\noutro==2.0\n')
    crlf.write_bytes(b'pacote==1.0\r\noutro==2.0\r\n')
    original = crlf.read_bytes()
    assert assinatura_lock(lf) == assinatura_lock(crlf)
    assert crlf.read_bytes() == original
    crlf.write_bytes(b'pacote==1.1\r\noutro==2.0\r\n')
    assert assinatura_lock(lf) != assinatura_lock(crlf)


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
    assert len(p["instancias"]) == 6 and p["parallel"] == 1
    with pytest.raises(ValueError, match="sementes"):
        plano_piloto("ufes", 60, [101, 101])


@pytest.mark.parametrize("problema,quantidade", [("ufes", 72), ("itc2007_cbctt", 84)])
@pytest.mark.parametrize("metodo", ["alns", "brkga"])
def test_piloto_filtra_metodo_na_matriz_e_nas_recomendacoes(problema, quantidade, metodo):
    from timetable.experiments.comparacao.piloto import (
        matriz_piloto,
        plano_piloto,
        recomendacoes,
    )

    p = plano_piloto(
        problema, 60, [101, 211], limites=[60, 120], parallel=[1, 2],
        representativas=True, metodos=[metodo],
    )
    tarefas = matriz_piloto(p, 1)
    assert len(tarefas) == quantidade
    assert {t["metodo"] for t in tarefas} == {metodo}
    assert {r["metodo"] for r in recomendacoes(p, [])} == {metodo}
    assert {t["instancia"] for t in tarefas} == set(p["particoes"]["treino"])


@pytest.mark.parametrize("metodos", [[], ["alns", "alns"], ["milp"]])
def test_piloto_recusa_metodos_invalidos(metodos):
    from timetable.experiments.comparacao.piloto import plano_piloto

    with pytest.raises(ValueError, match="métodos únicos"):
        plano_piloto("ufes", 60, [101], metodos=metodos)


def test_piloto_matriz_representativa_e_recomendacao_conservadora():
    from timetable.experiments.comparacao.piloto import (
        matriz_piloto,
        plano_piloto,
        recomendacoes,
    )

    p = plano_piloto("ufes", 60, [101, 211], limites=[60, 120], parallel=[1, 2],
                      representativas=True)
    assert len(matriz_piloto(p, 1)) == 144
    linhas = [{"metodo": "alns", "limite_s": 60, "parallel": 1, "passos": n}
              for n in (500, 1100)]
    linhas += [{"metodo": "brkga", "limite_s": 60, "parallel": 1,
                "limite_busca_s": 54, "parametros": {"populacao": 100},
                "desempenho_brkga": {"populacao_inicial_completa": False,
                                     "fases": {"avaliacao": {"n": 5, "max_s": 1}}}}]
    r = recomendacoes(p, linhas)
    alns = next(x for x in r if x["metodo"] == "alns" and x["limite_s"] == 60
                and x["parallel"] == 1)
    brkga = next(x for x in r if x["metodo"] == "brkga" and x["limite_s"] == 60
                 and x["parallel"] == 1)
    assert alns["dominio"] == [80, 100]
    assert alns["horizonte_resfriamento_iteracoes"] == 800
    assert brkga["dominio"] == [3, 8]
    linhas[0]["passos"] = 200
    assert recomendacoes(p, linhas)[0]["dominio"] is None


@pytest.mark.parametrize("problema,passos", [("ufes", 400), ("itc2007_cbctt", 300)])
def test_piloto_recusa_dominio_b_com_um_unico_inteiro(problema, passos):
    from timetable.experiments.comparacao.piloto import plano_piloto, recomendacoes

    p = plano_piloto(problema, 60, [101, 211], metodos=["alns"], representativas=True)
    linha = {"metodo": "alns", "limite_s": 60, "parallel": 1, "passos": passos}
    assert recomendacoes(p, [linha])[0]["dominio"] is None
    linha["passos"] += 5
    assert recomendacoes(p, [linha])[0]["dominio"] == [passos // 5, passos // 5 + 1]


def test_piloto_recusa_dominio_populacao_com_um_unico_inteiro():
    from timetable.experiments.comparacao.piloto import plano_piloto, recomendacoes

    p = plano_piloto("ufes", 60, [101, 211], metodos=["brkga"], representativas=True)
    linha = {
        "metodo": "brkga", "limite_s": 60, "parallel": 1,
        "limite_busca_s": 20, "parametros": {"populacao": 100},
        "desempenho_brkga": {"fases": {"avaliacao": {"n": 5, "max_s": 1}}},
    }
    assert recomendacoes(p, [linha])[0]["dominio"] is None
    linha["limite_busca_s"] = 30
    assert recomendacoes(p, [linha])[0]["dominio"] == [3, 4]


def test_calibracao_brkga_itc_exige_medicoes_do_motor_e_decoder_do_plano(monkeypatch):
    from timetable.experiments.comparacao import piloto
    from timetable.experiments.comparacao.protocolo import identidade
    from timetable.solver.brkga import compilar_api

    p = modelo("itc2007_cbctt", "brkga")
    p["tempo_total_s"] = 60
    binario = {"sha256": "binario_do_teste"}
    monkeypatch.setattr(compilar_api, "conferir_binario", lambda: (None, binario))
    monkeypatch.setattr(piloto, "assinatura_execucao", lambda: "fonte")
    perfil = {k: p[k] for k in ("motor_brkga", "genes_por_aula", "decodificador_brkga",
                                "espaco_parametros")}
    perfil["compilacao_api"] = binario
    grupo = {"metodo": "brkga", "limite_s": 60, "parallel": 1}
    resumo = {
        "problema": p["problema"], "completo": True, "sem_carga_externa": True,
        "representativas": True, "sementes": [101, 211], "plano": {"perfil_brkga": perfil},
        "instancias_treino": p["particoes"]["treino"], "ambiente": piloto.ambiente(),
        "codigo": {"fontes_sha256": "fonte"}, "entradas_sha256": {},
        "medicoes": [{**grupo, **perfil}], "recomendacoes": [{**grupo, "dominio": [5, 29]}],
    }
    resumo["sha256"] = identidade(resumo)
    novo = piloto.calibrar(p, resumo)
    assert novo["compilacao_api"] == binario
    assert novo["configuracoes"][0]["parametros"]["populacao"] == 29
    assert novo["calibracao_temporal"]["decodificador_brkga"] == p["decodificador_brkga"]
    resumo["medicoes"][0]["genes_por_aula"] = 2
    resumo["sha256"] = identidade({k: v for k, v in resumo.items() if k != "sha256"})
    with pytest.raises(ValueError, match="Medições"):
        piloto.calibrar(p, resumo)


def test_calibracao_congela_maquina_orcamento_codigo_e_dominios(monkeypatch, tmp_path):
    import copy

    from timetable.experiments.comparacao import piloto
    from timetable.experiments.comparacao.protocolo import identidade
    from timetable.experiments.comparacao.sintonia import texto_parametros
    from timetable.experiments.persistencia import sha256_bytes

    p = modelo("ufes", "alns")
    p["tempo_total_s"] = 60
    fontes = {}
    for relativo in piloto.FONTES_ESPACO_UFES_11:
        destino = tmp_path / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes((piloto.RAIZ / relativo).read_bytes())
        fontes[relativo] = sha256_bytes(destino.read_bytes())
    monkeypatch.setattr(piloto, "RAIZ", tmp_path)
    monkeypatch.setattr(piloto, "assinatura_execucao", lambda: "fonte")
    resumo = {
        "problema": "ufes", "completo": True, "sem_carga_externa": True,
        "representativas": True, "sementes": [101, 211],
        "instancias_treino": p["particoes"]["treino"], "ambiente": piloto.ambiente(),
        "codigo": {"fontes_sha256": "fonte"}, "entradas_sha256": fontes,
        "espaco_parametros": "alns_ufes_11",
        "medicoes": [{"metodo": "alns", "limite_s": 60, "parallel": 1,
                      "parametros": {"temperatura_inicial": 50, "temperatura_minima": 0.05},
                      "cronograma_efetivo": {"parametrizacao": "absoluta",
                                            "temperatura_inicial": 50,
                                            "temperatura_minima": 0.05}}],
        "recomendacoes": [{"metodo": "alns", "limite_s": 60, "parallel": 1,
                           "dominio": [80, 100], "horizonte_resfriamento_iteracoes": 800}],
    }
    resumo["sha256"] = identidade(resumo)
    novo = piloto.calibrar(p, resumo)
    assert novo["horizonte_resfriamento_iteracoes"] == 800
    assert '(80, 100)' in texto_parametros(novo)
    assert '(80, 140)' in texto_parametros(p)
    assert novo["calibracao_temporal"]["espaco_parametros"] == "alns_ufes_11"
    legado = copy.deepcopy(resumo)
    legado["espaco_parametros"] = "padrao"
    legado["sha256"] = identidade({k: v for k, v in legado.items() if k != "sha256"})
    with pytest.raises(ValueError, match="outro espaço"):
        piloto.calibrar(p, legado)
    relativo = copy.deepcopy(resumo)
    relativo["medicoes"][0]["cronograma_efetivo"]["parametrizacao"] = "relativa"
    relativo["sha256"] = identidade({k: v for k, v in relativo.items() if k != "sha256"})
    with pytest.raises(ValueError, match="temperaturas absolutas"):
        piloto.calibrar(p, relativo)
    incompleto = copy.deepcopy(resumo)
    del incompleto["entradas_sha256"][piloto.FONTES_ESPACO_UFES_11[0]]
    incompleto["sha256"] = identidade({k: v for k, v in incompleto.items() if k != "sha256"})
    with pytest.raises(ValueError, match="referência e domínio"):
        piloto.calibrar(p, incompleto)
    arquivo = tmp_path / piloto.FONTES_ESPACO_UFES_11[0]
    original = arquivo.read_bytes()
    arquivo.write_bytes(original + b"\n")
    with pytest.raises(ValueError, match="Entradas mudaram"):
        piloto.conferir_calibracao(novo)
    arquivo.write_bytes(original)
    outro = copy.deepcopy(novo)
    outro["tempo_total_s"] = 120
    with pytest.raises(ValueError, match="orçamento"):
        piloto.conferir_calibracao(outro)
    monkeypatch.setattr(piloto, "ambiente", lambda: {**resumo["ambiente"], "maquina": "VIX"})
    with pytest.raises(ValueError, match="maquina"):
        piloto.conferir_calibracao(novo)


def test_racing_tem_valores_efetivos_e_calendario_valido():
    from timetable.experiments.comparacao.protocolo import validar_racing

    p = modelo("ufes", "alns")
    validar_racing(p)
    assert p["racing"]["postselection"] is False and p["racing"]["testType"] == "friedman"
    p["racing"]["eachTest"] = 2
    with pytest.raises(ValueError, match="múltiplo"):
        validar_racing(p)
    del p["racing"]["blockSize"]
    with pytest.raises(ValueError, match="oito"):
        validar_racing(p)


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
