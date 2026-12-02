"""Perfil direto, matrizes completas, prazo persistente e entrega após interrupção."""

import copy
import csv
import os
import platform
import runpy
import signal
import subprocess
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import irace_professor as professor
from timetable.experiments.comparacao import campanha, iniciais, sintonia
from timetable.experiments.comparacao.adaptadores import parametros
from timetable.experiments.comparacao.prazo import PrazoAtingido, conferir_prazo, janela
from timetable.experiments.comparacao.protocolo import conferir_origem, identidade, validar_plano

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize("argumentos,etapa", [
    ([], "executar"), (["conferir"], "conferir"), (["status"], "status"),
    (["empacotar"], "empacotar"),
])
def test_comando_python_escolhe_etapa_no_terminal(monkeypatch, tmp_path, argumentos, etapa):
    script = RAIZ / "scripts/experimentos/rodar_irace.py"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(professor.sys, "platform", "linux")
    monkeypatch.setattr(professor.sys, "argv", [str(script), *argumentos])

    def substituir(executavel, comando):
        assert executavel == "/bin/bash"
        assert Path(comando[1]) == script.with_name("irace_professor_ufes.sh")
        assert list(comando[2:]) == [etapa, "--terminal"]
        raise SystemExit(17)

    monkeypatch.setattr(os, "execv", substituir)
    with pytest.raises(SystemExit) as fim:
        runpy.run_path(str(script), run_name="__main__")
    assert fim.value.code == 17


@pytest.mark.parametrize("rscript", [None, "/opt/R do professor/bin/Rscript"])
def test_python_docker_encaminha_etapa_e_r_ao_lancador(monkeypatch, rscript):
    argumentos = ["irace_professor", "executar", "--docker"]
    if rscript:
        argumentos.extend(["--rscript", rscript])
    monkeypatch.setattr(professor.sys, "argv", argumentos)
    monkeypatch.setattr(professor.sys, "platform", "linux")
    monkeypatch.setattr(professor, "raiz_dados", lambda: RAIZ)
    monkeypatch.setenv("TT_RSCRIPT", "/opt/R-instalado/Rscript")

    def substituir(executavel, comando, ambiente):
        assert Path(executavel).name == "bash"
        assert Path(comando[1]) == RAIZ / "scripts/experimentos/irace_professor_ufes.sh"
        assert list(comando[2:]) == ["executar", "--docker"]
        assert ambiente["TT_RSCRIPT"] == (rscript or "/opt/R-instalado/Rscript")
        raise SystemExit(17)

    monkeypatch.setattr(professor.os, "execve", substituir)
    with pytest.raises(SystemExit) as encerramento:
        professor.main()
    assert encerramento.value.code == 17


@pytest.mark.parametrize("grupo_proprio", [False, True])
def test_conferencia_tini_exige_grupo_isolado(monkeypatch, tmp_path, grupo_proprio):
    monkeypatch.setattr(professor.sys, "platform", "linux")
    monkeypatch.setattr(professor.sys, "argv", ["irace_professor", "conferir"])
    monkeypatch.setenv("TIMETABLE_PROFESSOR_TINI", "1")
    monkeypatch.delenv("TIMETABLE_PROFESSOR_SYSTEMD", raising=False)
    grupo = professor.os.getpid() if grupo_proprio else -1
    monkeypatch.setattr(professor.os, "getpgrp", lambda: grupo, raising=False)
    manipuladores = {}
    monkeypatch.setattr(signal, "signal", manipuladores.__setitem__)
    monkeypatch.setattr(professor, "raiz_dados", lambda: tmp_path)
    monkeypatch.setattr(professor, "carregar_perfil", lambda _: ({}, {}))
    monkeypatch.setattr(professor, "conferir_referencias", lambda *_: {})
    monkeypatch.setattr(professor, "ambiente_local", lambda *_: {})
    monkeypatch.setattr(campanha, "codigo_atual", lambda: {"commit": "teste"})
    if not grupo_proprio:
        with pytest.raises(ValueError, match="rodar_irace.py"):
            professor.main()
        assert not manipuladores
        return
    assert professor.main() == 0
    assert manipuladores == {s: professor.interromper_grupo_tini
                             for s in (signal.SIGINT, signal.SIGTERM)}


@pytest.mark.parametrize("sinal", [signal.SIGINT, signal.SIGTERM])
def test_interrupcao_do_coordenador_envia_term_ao_grupo(monkeypatch, sinal):
    eventos = []
    monkeypatch.setattr(signal, "signal", lambda *args: eventos.append(args))
    monkeypatch.setattr(professor.os, "killpg", lambda *args: eventos.append(args), raising=False)
    with pytest.raises(SystemExit) as encerramento:
        professor.interromper_grupo_tini(sinal, None)
    assert eventos == [(signal.SIGTERM, signal.SIG_IGN), (professor.os.getpid(), signal.SIGTERM)]
    assert encerramento.value.code == 128 + sinal


@pytest.mark.parametrize("metodo,n,controle", [("alns", 11, 5), ("brkga", 5, 4)])
def test_plano_de_treino_congela_referencia_e_recusa_desvios(metodo, n, controle,
                                                              monkeypatch, tmp_path):
    perfil, base = professor.carregar_perfil(RAIZ)
    fontes = professor.conferir_referencias(base, RAIZ)
    periodo = janela(datetime.now(timezone.utc))
    campanha.gravar(tmp_path / "janela.json", periodo)
    campanha.gravar(tmp_path / "fluxo.json", {"config": perfil, "compilacao_api": {},
                                               "janela": periodo})
    campanha.gravar(tmp_path / "preparacao/iniciais.json", {"resultado": base})
    monkeypatch.setattr(professor, "pastas", lambda raiz: (tmp_path, {}, tmp_path / "zip"))
    base["fontes_auxiliares_sha256"] = fontes
    plano = professor.montar_plano(base, perfil, metodo, {}, periodo, fontes[professor.PERFIL])
    validar_plano(plano, RAIZ, preservado=False, conferir_iniciais=False)
    assert plano["configuracoes"][0]["parametros"] == perfil[metodo]["referencia"]
    assert len(sintonia.dominios(plano)) == n
    assert plano["racing"]["nbIterations"] == plano["racing"]["minNbSurvival"] == controle
    assert plano["tempo_total_s"] == 180 and plano["max_experiments"] == 1350
    assert len(plano["seeds_irace"]) == 2 and plano["sementes"] == []
    assert parametros(plano, plano["configuracoes"][0])
    dominio = ", ".join(map(str, perfil[metodo]["dominio"]))
    assert f"({dominio})" in sintonia.texto_parametros(plano)
    if metodo == "brkga":
        assert plano["genes_por_aula"] == 1 and plano["motor_brkga"] == "api_cpp"
    for campo, valor in (("max_experiments", 99), ("nome", "outra"), ("calibracao_temporal", {}),
                         ("instancias", ["ALG_20252"]), ("entradas", {})):
        with pytest.raises(ValueError):
            professor.conferir_plano_direto({**plano, campo: valor}, RAIZ)


def test_janela_tem_reserva_e_recusa_nova_busca():
    agora = datetime.now(timezone.utc)
    periodo = janela(agora)
    assert datetime.fromisoformat(periodo["fim_utc"]) == agora + timedelta(days=14)
    assert datetime.fromisoformat(periodo["limite_buscas_utc"]) == agora + timedelta(hours=330)
    conferir_prazo(periodo)
    with pytest.raises(PrazoAtingido):
        conferir_prazo(janela(agora - timedelta(days=14)))


@pytest.mark.parametrize("metodo", professor.METODOS)
def test_default_do_r_e_selecao_com_origem_e_medicao(monkeypatch, tmp_path, metodo):
    perfil, base = professor.carregar_perfil(RAIZ)
    fontes = professor.conferir_referencias(base, RAIZ)
    periodo = janela(datetime.now(timezone.utc))
    for nome in base["instancias"]:
        entrada = base["entradas"][nome]
        entrada.update(maquina_construcao=platform.node(), medicao_construcao=entrada["inicial"])
    codigo = {"commit": "teste"}
    campanha.gravar(tmp_path / "janela.json", periodo)
    campanha.gravar(tmp_path / "fluxo.json",
                    {"config": perfil, "compilacao_api": {}, "janela": periodo})
    campanha.gravar(tmp_path / "preparacao/iniciais.json", {"resultado": base})
    monkeypatch.setattr(professor, "pastas", lambda raiz: (tmp_path, {}, tmp_path / "zip"))
    medicoes = []
    monkeypatch.setattr(iniciais, "conferir_medicao", lambda p, n, r: medicoes.append(n))
    base["fontes_auxiliares_sha256"] = fontes
    plano = professor.montar_plano(base, perfil, metodo, {}, periodo, fontes[professor.PERFIL])
    validar_plano(plano, RAIZ, preservado=False)
    m = {"plano": plano, "codigo": codigo}
    m["sha256"] = identidade(m)
    corrida = tmp_path / "sintonia"
    campanha.gravar(corrida / "manifesto.json", m)
    monkeypatch.setattr(sintonia, "conferir", lambda p: m)
    monkeypatch.setattr("timetable.experiments.catalogo.registrar_tarefa", lambda *a, **kw: None)

    def simular_rodada(comando, **kw):
        pasta = Path(comando[4])
        cabecalho, valores = (pasta / "default.txt").read_text().splitlines()
        referencia = dict(zip(cabecalho.split(), valores.split(), strict=True))
        tipada = sintonia.valores_configuracao(plano, referencia)
        assert tipada == {k: perfil[metodo]["referencia"][k] for k in sintonia.dominios(plano)}
        elite = {**referencia, **({"worst_sample_size": "40"} if metodo == "alns"
                                   else {"populacao": "58"})}
        with (pasta / "elites.csv").open("w", newline="", encoding="utf-8") as saida:
            escritor = csv.DictWriter(saida, fieldnames=cabecalho.split())
            escritor.writeheader()
            escritor.writerow(elite)
        (pasta / "sementes.csv").write_text("seed\n123\n", encoding="utf-8")
        (pasta / "irace.Rdata").write_bytes(b"checkpoint simulado")
        (pasta / "versao_irace.txt").write_text("4.4.3")
        return subprocess.CompletedProcess(comando, 0)

    monkeypatch.setattr(sintonia.subprocess, "run", simular_rodada)
    sintonia.rodar_irace(corrida, "Rscript")
    selecao = sintonia.plano_selecao(corrida, nome=plano["nome"] + "_selecao",
                                    sementes=perfil[metodo]["sementes_selecao"])
    validar_plano(selecao, RAIZ, preservado=False)
    conferir_origem(selecao, codigo)
    assert len(selecao["configuracoes"]) == 2
    assert selecao["configuracoes"][0] == plano["configuracoes"][0]
    assert medicoes == (plano["instancias"] * 2 if metodo == "alns" else [])


@pytest.mark.parametrize("encerrado", [False, True])
def test_execucao_sequencial_e_zip_sem_reiniciar_janela(monkeypatch, tmp_path, encerrado):
    perfil, base = professor.carregar_perfil(RAIZ)
    controle, _, _ = professor.pastas(tmp_path)
    passos = []
    monkeypatch.setattr(professor, "conferir_binario", lambda: (tmp_path / "dll", {"sha256": "h"}))
    monkeypatch.setattr(professor.irace_sequencia, "conferir_carregamento_api", lambda p: None)
    monkeypatch.setattr(professor.irace_sequencia, "auditar_sementes", lambda *a: {})
    monkeypatch.setattr(professor, "impedir_suspensao", nullcontext)
    monkeypatch.setattr(professor.selecao_iniciais, "remedir",
                        lambda *a, **kw: passos.append("medir") or copy.deepcopy(base))
    monkeypatch.setattr(professor.iniciais, "preparar_iniciais", lambda b, *a: b)
    monkeypatch.setattr(professor, "concluir_metodo",
                        lambda p, *a: passos.append(p["metodo"]) or {})
    monkeypatch.setattr(professor, "montar_entrega", lambda *a: passos.append("zip") or a[-1])
    if encerrado:
        campanha.gravar(controle / "janela.json",
                        janela(datetime.now(timezone.utc) - timedelta(days=14)))
    args = (tmp_path, "R", perfil, base, {}, {"commit": "teste"}, {professor.PERFIL: "teste"})
    professor.executar(*args)
    registrada = campanha.ler(controle / "janela.json")
    if encerrado:
        assert passos == ["zip"] and not (controle / "concluido.json").exists()
        assert campanha.ler(controle / "estado.json")["status"] == "prazo_atingido"
    else:
        assert passos == ["medir", "alns", "brkga", "zip"]
        assert (controle / "concluido.json").is_file()
    passos.clear()
    professor.executar(*args)
    assert passos == ["zip"] and campanha.ler(controle / "janela.json") == registrada


def test_selecao_incompleta_nao_congela_vencedora(monkeypatch, tmp_path):
    plano = {"nome": "teste", "decisoes_experimentais": {"sementes_selecao": [5, 6]}}
    monkeypatch.setattr(campanha, "preparar", lambda *args: None)
    monkeypatch.setattr(sintonia, "rodar_irace", lambda *args: None)
    monkeypatch.setattr(sintonia, "plano_selecao", lambda *a, **kw: {})

    def interromper(_):
        raise PrazoAtingido("fim da janela")

    monkeypatch.setattr(campanha, "executar_plano", interromper)
    with pytest.raises(PrazoAtingido):
        professor.concluir_metodo(plano, tmp_path, "R")
    assert not (tmp_path / "concluido.json").exists()


def test_prazo_do_target_r_chega_ao_coordenador(monkeypatch, tmp_path):
    perfil, base = professor.carregar_perfil(RAIZ)
    periodo = janela(datetime.now(timezone.utc) - timedelta(days=14))
    plano = professor.montar_plano(base, perfil, "brkga", {}, periodo, "simulado")
    monkeypatch.setattr(sintonia, "conferir", lambda _: {"plano": plano, "sha256": "teste"})

    def atingir_limite(comando, **kw):
        (Path(comando[4]) / "target_exemplo.log").write_text("PrazoAtingido: fim")
        return subprocess.CompletedProcess(comando, 1)

    monkeypatch.setattr(sintonia.subprocess, "run", atingir_limite)
    with pytest.raises(PrazoAtingido):
        sintonia.rodar_irace(tmp_path, "R")
    assert not (tmp_path / "rodadas/r01/concluida.json").exists()


def test_cache_antigo_so_e_recompilado_apos_preservar(monkeypatch, tmp_path):
    cache = tmp_path / ".tmp/brkga_api"
    cache.mkdir(parents=True)
    (cache / "brkga_api.dll").write_bytes(b"antiga")

    def desatualizado():
        raise ValueError("cache desatualizado")

    monkeypatch.setattr(professor, "conferir_binario", desatualizado)
    monkeypatch.setattr(professor, "compilar",
                        lambda: (cache / "brkga_api.dll").write_bytes(b"nova"))
    professor.preparar_api(tmp_path)
    assert (cache / "brkga_api.dll").read_bytes() == b"nova"
    anterior, = cache.parent.glob("brkga_api_anterior_*/brkga_api.dll")
    assert anterior.read_bytes() == b"antiga"
