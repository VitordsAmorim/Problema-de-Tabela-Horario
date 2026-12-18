"""Seleções de revisões distintas, preservação das origens e elegibilidade do treino."""

from copy import deepcopy

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments.comparacao import analise
from timetable.experiments.comparacao import avaliacao_itc_iccsa as avaliacao
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.protocolo import PROTOCOLO_ITC_ICCSA, identidade, tarefas
from timetable.solver.brkga.itc2007 import decodificador_itc

pytestmark = pytest.mark.rapido


@pytest.fixture
def selecoes(tmp_path, monkeypatch):
    for nome in (avaliacao.DECISAO, avaliacao.CONFIG, PROTOCOLO_ITC_ICCSA):
        destino = tmp_path / nome
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes((RAIZ / nome).read_bytes())
    itc = ler(tmp_path / avaliacao.DECISAO)
    revisao = ler(tmp_path / avaliacao.CONFIG)
    codigo = {"tipo": "revisao_git", "estado_working_tree": "limpo", "commit": "a" * 40}
    monkeypatch.setattr(avaliacao, "codigo_atual", lambda: codigo)
    monkeypatch.setattr(avaliacao.subprocess, "check_output", lambda *a, **k: b"")
    monkeypatch.setattr(analise, "intervalo_media", lambda valores: [min(valores), max(valores)])
    planos, lotes = {}, {}
    for braco in avaliacao.BRACOS:
        metodo = "alns" if braco == "alns" else "brkga"
        unica = braco == "brkga_uma_chave"
        nome = revisao["nome"] if unica else f"{itc['nome']}_{braco}"
        pasta = tmp_path / "outputs" / "itc" / metodo / "irace" / nome
        selecao = pasta.with_name(nome + "_selecao")
        p = modelo("itc2007_cbctt", metodo, iccsa=True)
        if metodo == "brkga":
            genes = 1 if unica else 2
            p.update(genes_por_aula=genes, decodificador_brkga=decodificador_itc(genes).versao)
        fontes = {}
        for entrada in p["entradas"].values():
            arquivo = tmp_path / entrada["arquivo"]
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            arquivo.write_text(arquivo.stem, encoding="utf-8")
            fontes[entrada["arquivo"]] = avaliacao.sha256_arquivo(arquivo)
        codigo_origem = {**codigo, "commit": avaliacao.REVISAO_RCL3 if unica else "c" * 40}
        m = {"preservado": True, "codigo": codigo_origem, "ambiente": {"maquina": "VIXNBK235659"}}
        racing = {**m, "plano": {"nome": nome}}
        racing["sha256"] = identidade(racing)
        gravar(pasta / "manifesto.json", racing)
        if unica:
            monkeypatch.setattr(avaliacao, "plano_revisado", lambda _: {"nome": revisao["nome"]})
        else:
            monkeypatch.setitem(avaliacao.RACINGS_ORIGINAIS, braco, racing["sha256"])
        p.update(
            nome=selecao.name, etapa="selecao", sementes_utilizadas=[101, 211],
            seeds_irace=revisao["seeds_irace"] if unica else itc["seeds_irace"][braco],
            sementes=(revisao if unica else itc)["sementes_selecao"],
            decisoes_experimentais={"sementes_final": itc["sementes_final"]},
            sintonia_origem={"pasta": str(pasta), "manifesto_sha256": racing["sha256"]},
        )
        parametros = {"temperatura_inicial": 30} if metodo == "alns" else {"rcl_tamanho": 4}
        p["configuracoes"].append({"id": "elite", "parametros": parametros})
        m.update(plano=p, tarefas=tarefas(p), entradas_sha256=fontes)
        m["sha256"] = identidade(m)
        linhas = [{"tarefa": t, "observacao": {
            "fo": 1 if t["configuracao"] == "elite" else 2, "tempo": 78, "factivel": True,
        }} for t in m["tarefas"]]
        gravar(selecao / "resumo.json", analise.resumo_resultados(m, linhas))
        planos[pasta], lotes[selecao] = p, (m, linhas)
    monkeypatch.setattr(avaliacao, "plano_selecao", lambda pasta, **kw: deepcopy(planos[pasta]))
    monkeypatch.setattr(avaliacao, "resultados", lambda pasta: deepcopy(lotes[pasta]))
    return tmp_path, lotes, codigo


def test_tres_procedencias_matriz_pareada_e_hashes_preservados(selecoes):
    raiz, lotes, codigo = selecoes
    fontes = {p: (p / "resumo.json").read_bytes() for p in lotes}
    planos = avaliacao.planos_finais_itc_iccsa(raiz)
    assert [p["selecao_origem"]["braco"] for p in planos] == list(avaliacao.BRACOS)
    assert all(p["configuracoes"][0]["id"] == "elite" and len(tarefas(p)) == 70 for p in planos)
    assert [p["instancias"] for p in planos] == [[f"comp{i:02d}" for i in range(15, 22)]] * 3
    assert planos[0]["sementes"] == planos[1]["sementes"] == planos[2]["sementes"]
    assert planos[1]["genes_por_aula"] == 1 and planos[2]["genes_por_aula"] == 2
    assert planos[0]["selecao_origem"]["codigo"] != planos[1]["selecao_origem"]["codigo"]
    assert "rcl3" in planos[1]["nome"]
    planos[0]["entradas"]["comp15"]["manifesto"] = "inicial_oficial.json"
    avaliacao.conferir_origem_itc_iccsa(planos[0], raiz, codigo)
    planos[1]["configuracoes"][0]["parametros"]["rcl_tamanho"] = 6
    with pytest.raises(ValueError, match="Plano final ITC diverge"):
        avaliacao.conferir_origem_itc_iccsa(planos[1], raiz, codigo)
    assert all((p / "resumo.json").read_bytes() == dados for p, dados in fontes.items())


@pytest.mark.parametrize("falha", ["empate", "sem_grade", "resumo", "colisao", "matriz"])
def test_bloqueia_final_se_origem_inelegivel(selecoes, falha):
    raiz, lotes, _ = selecoes
    pasta = next(p for p in lotes if "rcl3" in p.name)
    m, linhas = lotes[pasta]
    if falha == "matriz":
        m["tarefas"].pop()
    elif falha == "colisao":
        semente_final = m["plano"]["decisoes_experimentais"]["sementes_final"][0]
        m["plano"]["sementes_utilizadas"].append(semente_final)
    elif falha == "resumo":
        gravar(pasta / "resumo.json", {"vencedor_sem_empate": "outra"})
    else:
        if falha == "empate":
            for linha in linhas:
                linha["observacao"]["fo"] = 1
        else:
            elite = next(r for r in linhas if r["tarefa"]["configuracao"] == "elite")
            elite["observacao"].update(factivel=False, fo=None)
        gravar(pasta / "resumo.json", analise.resumo_resultados(m, linhas))
    with pytest.raises(ValueError, match="Seleção|Resumo|sementes"):
        avaliacao.planos_finais_itc_iccsa(raiz)


def test_divergencia_do_motor_entre_revisoes_impede_abrir_o_teste(selecoes, monkeypatch):
    raiz, _, _ = selecoes
    monkeypatch.setattr(avaliacao.subprocess, "check_output",
                        lambda *a, **k: b"timetable/solver/brkga/motor.py")
    with pytest.raises(ValueError, match="Fontes de busca ITC alteradas"):
        avaliacao.planos_finais_itc_iccsa(raiz)
