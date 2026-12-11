"""Fluxo pós-piloto com recibos temporários e sem buscas reais."""

from contextlib import nullcontext

import pytest

from timetable.experiments import fila_iccsa as fila
from timetable.experiments.comparacao import sintonia
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.comparacao.protocolo import identidade

pytestmark = pytest.mark.rapido


@pytest.fixture
def decisoes(tmp_path):
    pasta = tmp_path / "decisoes"
    gravar(pasta / "itc.json", {
        "nome": "teste_fila", "max_experiments": 200,
        "seeds_irace": {b: [23, 29] for b in fila.BRACOS},
        "sementes_selecao": [101, 107], "sementes_final": list(range(201, 211)),
        "decisao_treino": "Homologação com dados fictícios.",
        "justificativa_orcamento": "Teto de teste no diretório temporário.",
    })
    gravar(pasta / "ufes.json", {
        "sementes": list(range(301, 311)), "manifesto_piloto_sha256": "piloto",
        "resumo_pilotos_sha256": "resumo", "tempo_total_s": 480,
        "horizonte_resfriamento_iteracoes": 4757, "justificativa": "Decisão fictícia para o teste.",
    })
    return pasta


def test_conferir_nao_cria_campanha_e_recusa_sobreposicao(tmp_path, decisoes):
    assert fila.main(["conferir", str(decisoes)]) == 0
    assert not (tmp_path / "outputs").exists()
    itc = ler(decisoes / "itc.json")
    itc["sementes_selecao"] = [101, 201]
    gravar(decisoes / "itc.json", itc)
    with pytest.raises(ValueError, match="distintas"):
        fila.main(["conferir", str(decisoes)])


def test_janelas_explicitas_separam_racing_selecao_e_teste(tmp_path, decisoes, monkeypatch):
    itc = ler(decisoes / "itc.json")
    planos = [{"nome": nome, "decisoes_experimentais": itc} for nome in fila.BRACOS]
    monkeypatch.setattr(fila, "congelar_plano", lambda raiz, p: raiz / p["nome"])
    rodadas, selecoes = [], []
    monkeypatch.setattr(fila, "rodar_irace", lambda p, _: rodadas.append(p.name))
    monkeypatch.setattr(fila, "executar_plano", lambda p: selecoes.append(p.name))
    monkeypatch.setattr(sintonia, "coletar_elites", lambda _: ([{}], [123]))
    monkeypatch.setattr(fila, "plano_selecao", lambda _, *, nome, sementes: {
        "nome": nome, "sementes_utilizadas": [123]})
    monkeypatch.setattr(sintonia, "plano_final", lambda _, *, nome, sementes: {"nome": nome})
    fila.selecionar_itc(tmp_path, planos, "", "racing", None)
    assert rodadas == list(fila.BRACOS) and selecoes == []
    fila.selecionar_itc(tmp_path, planos, "", "selecao", "brkga_duas_chaves")
    assert selecoes == ["brkga_duas_chaves_selecao"]
    finais = fila.selecionar_itc(tmp_path, planos, "", "avaliacao", None)
    assert [p["nome"] for p in finais] == [f"{b}_final" for b in fila.BRACOS]
    assert rodadas == list(fila.BRACOS) and len(selecoes) == 1
    monkeypatch.setattr(sintonia, "coletar_elites", lambda _: ([{}], itc["sementes_final"]))
    with pytest.raises(ValueError, match="Semente futura"):
        fila.selecionar_itc(tmp_path, planos, "", "selecao", "alns")


def test_fila_respeita_selecao_e_retoma_com_os_mesmos_planos(decisoes, tmp_path, monkeypatch):
    from timetable.experiments import certificacao_iccsa
    from timetable.experiments.comparacao import avaliacao_ufes_iccsa

    itc = ler(decisoes / "itc.json")
    chamadas = []
    monkeypatch.setattr(fila, "conferir_ambiente", lambda *a: {"maquina": "teste"})
    monkeypatch.setattr(fila, "codigo_atual", lambda: {"commit": "abc"})
    monkeypatch.setattr(avaliacao_ufes_iccsa, "conferir_decisao_ufes", lambda *_: None)
    monkeypatch.setattr(fila, "impedir_suspensao", nullcontext)
    monkeypatch.setattr(fila, "proteger_processos", lambda: None)
    monkeypatch.setattr(fila, "protocolo_ufes", lambda _: {"avaliacao_final": ["ALG_20252"]})
    monkeypatch.setattr(fila, "planos_itc", lambda *_: [
        {"nome": b, "decisoes_experimentais": itc} for b in fila.BRACOS
    ])

    def auditar(_, perfil, *, problema, excluir_propria):
        assert not excluir_propria
        chamadas.append(("auditar", problema))
        return {"colisoes": 0, "sementes_sha256": identidade(perfil["sementes"])}

    def registrar(pasta, *_, **__):
        recibo = pasta / "rodada.json"
        if not recibo.exists():
            chamadas.append(("rodada", pasta.name))
            gravar(recibo, {"concluida": True})

    monkeypatch.setattr(fila, "auditar_sementes", auditar)
    monkeypatch.setattr(fila, "congelar_plano", lambda raiz, p: raiz / p["nome"])
    monkeypatch.setattr(fila, "rodar_irace", registrar)
    monkeypatch.setattr(fila, "plano_selecao", lambda _, *, nome, sementes: {
        "nome": nome, "sementes": sementes, "sementes_utilizadas": [3]})
    monkeypatch.setattr(fila, "executar_plano", lambda pasta: None)
    falhar = True

    def decidir(pasta, *, nome, sementes):
        if falhar and pasta.name == "brkga_uma_chave_selecao":
            raise ValueError("Seleção inconclusiva")
        return {"nome": nome, "entradas": {}, "sementes": sementes}

    monkeypatch.setattr(sintonia, "plano_final", decidir)
    monkeypatch.setattr(fila, "preparar_itc", lambda *_: {"comp15": {}})
    monkeypatch.setattr(fila, "preparar_referencias", lambda *a, **kw: {"ALG_20252": {}})
    monkeypatch.setattr(avaliacao_ufes_iccsa, "plano_final_ufes_iccsa",
                        lambda _, *, nome, **kw: {"nome": nome})
    monkeypatch.setattr(fila, "executar_comparacao",
                        lambda pastas: chamadas.append(("matriz", [p.name for p in pastas])))
    monkeypatch.setattr(certificacao_iccsa, "certificar_avaliacao",
                        lambda _, pastas: chamadas.append(("certificar", len(pastas))))

    with pytest.raises(ValueError, match="inconclusiva"):
        fila.executar_fila(tmp_path, decisoes, "Rscript")
    assert chamadas == [("auditar", "ufes"), ("auditar", "itc"), ("rodada", "alns"),
                        ("rodada", "brkga_uma_chave")]
    falhar = False
    fila.executar_fila(tmp_path, decisoes, "Rscript")
    assert chamadas[4:] == [
        ("rodada", "brkga_duas_chaves"),
        ("matriz", ["teste_fila_alns_final", "teste_fila_brkga_final"]), ("certificar", 2),
        ("matriz", [f"{b}_final" for b in fila.BRACOS]), ("certificar", 3),
    ]
    gravar(decisoes / "itc.json", {**itc, "max_experiments": 300})
    with pytest.raises(ValueError, match="Retomada"):
        fila.executar_fila(tmp_path, decisoes, "Rscript")
