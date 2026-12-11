"""Certificação da matriz pareada com grades gravadas, sem rodar buscas."""

import shutil

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import certificacao_iccsa as cert
from timetable.experiments.artefatos import carregar_inicial, estado_solucao
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.comparacao.protocolo import identidade
from timetable.experiments.itc import envelope_avaliacao, grade
from timetable.experiments.itc_iniciais import identidade_modelo
from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia, ler_solucao
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.integracao


def test_recalcula_grade_ufes_com_inicial_congelada_e_recusa_fo_divergente(tmp_path):
    nome = "ALG_20232"
    relativo = f"data/pacotes_instancias/ufes/referencias_irace_treino_3x3/{nome}/melhor.json"
    inicial = ler(RAIZ / relativo)
    sha = cert.sha256_arquivo(RAIZ / relativo)
    entrada = {"arquivo": f"data/instances/ufes/{nome}.txt", "inicial": relativo,
               "seed_construcao": inicial["seed_construcao"], "inicial_sha256": sha}
    plano = {"problema": "ufes", "metodo": "alns", "tempo_total_s": 1, "entradas": {nome: entrada}}
    tarefa = {"id": "controle", "instancia": nome, "seed": 42}
    instancia = RAIZ / entrada["arquivo"]
    ctx = montar_contexto(instancia)
    solucao, _ = carregar_inicial(RAIZ / relativo, instancia, ctx, manifesto_obrigatorio=True)
    r = {"tipo": "execucao_alns", "run_id": "controle", "seed_alns": 42,
         "instancia_sha256": inicial["instancia_sha256"], "execucao_status": "concluida",
         "contabilidade": {"limite_s": 1}, "orcamento": {"orcamento_completo": True},
         "construcao": {"arquivo_sha256": sha}, "depois": estado_solucao(solucao, ctx)}
    path = RAIZ / "outputs/controle.json"
    prova = cert.certificar_registro(RAIZ, plano, tarefa, tmp_path, None, path, r)
    assert prova["status_validacao"] == "certificada" and prova["registro_sha256"] == identidade(r)
    r["depois"]["avaliacao"]["objetivo"] += 1
    with pytest.raises(ValueError, match="avaliação canônica"):
        cert.certificar_registro(RAIZ, plano, tarefa, tmp_path, None, path, r)


def test_certifica_txt_sem_solucao_e_retomada_com_recibos(tmp_path, monkeypatch):
    for relativo in ("tests/fixtures/itc2007/validator.cc", cert.REFERENCIAS_ITC):
        dst = tmp_path / relativo
        dst.parent.mkdir(parents=True)
        shutil.copyfile(RAIZ / relativo, dst)
    entrada = tmp_path / "micro.ctt"
    entrada.write_text(
        "Name: micro\nCourses: 1\nRooms: 1\nDays: 1\nPeriods_per_day: 1\nCurricula: 0\n"
        "Constraints: 0\nCOURSES:\nA P 1 1 1\nROOMS:\nR 2\nCURRICULA:\n"
        "UNAVAILABILITY_CONSTRAINTS:\nEND.\n", encoding="ascii",
    )
    caminho_grade = tmp_path / "micro.txt"
    caminho_grade.write_text("A R 0 0\n", encoding="ascii")
    modelo = ler_instancia(entrada)
    solucao = ler_solucao(caminho_grade, modelo)
    final = {"solucao": grade(solucao), "avaliacao": envelope_avaliacao(avaliar(modelo, solucao))}
    raiz = tmp_path / "outputs/itc/brkga/campanhas/teste"
    plano = {"metodo": "brkga", "problema": "itc2007_cbctt", "tempo_total_s": 1,
             "entradas": {"micro": {"arquivo": "micro.ctt"}}}
    tarefas = [{"id": f"s{seed}", "seed": seed, "instancia": "micro"} for seed in (42, 43)]
    manifesto = {"plano": plano, "tarefas": tarefas}
    manifesto["sha256"] = identidade(manifesto)
    gravar(raiz / "manifesto.json", manifesto)
    monkeypatch.setattr(cert, "conferir", lambda pasta: ler(pasta / "manifesto.json"))

    for t in tarefas:
        tem_grade = t["seed"] == 42
        eventos = [{"tempo_s": 0.5, "objetivo": 0, "geracao": 1}] if tem_grade else []
        r = {"tipo": "execucao_brkga", "versao": 1, "run_id": t["id"], "seed_brkga": t["seed"],
             "execucao_status": "concluida", "problema": plano["problema"],
             "instancia": str(entrada), "instancia_sha256": cert.sha256_arquivo(entrada),
             "entrada": {"referencia_fixas": None, "modelo_sha256": identidade_modelo()},
             "contabilidade": {"limite_s": 1, "preparacao_s": 0, "construcao_creditada_s": 0,
                               "deslocamento_curva_s": 0},
             "tempos_s": {"total_contabilizado": 1, "brkga": 1},
             "orcamento": {"orcamento_completo": True},
             "brkga": {"eventos_melhoria": eventos, "avaliacoes_factiveis": int(tem_grade)},
             "depois": final if tem_grade else None}
        tentativa = raiz / "tentativas" / t["id"] / "0001"
        gravar(tentativa / "resultados/micro" / f"{t['id']}.json", r)
        gravar(tentativa / "conclusao.json", {"tarefa": t, "registro_sha256": identidade(r),
                                               "manifesto_sha256": manifesto["sha256"]})

    cert.certificar_avaliacao(tmp_path, [raiz])
    base = raiz / "certificacao"
    assert ler(base / "s42/001/validacao.json")["validador_fo"] == 0
    assert ler(base / "s43/001/validacao.json")["status_validacao"] == "sem_solucao"
    assert not (base / "s43/001/grade.txt").exists()
    grade_txt = base / "s42/001/grade.txt"
    assert grade_txt.read_text().split() == ["A", "R", "0", "0"]
    cert.certificar_avaliacao(tmp_path, [raiz])
    assert not (base / "s42/002").exists()
    grade_txt.write_text("adulterado")
    with pytest.raises(ValueError, match="Artefatos alterados"):
        cert.certificar_avaliacao(tmp_path, [raiz])
