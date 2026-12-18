"""Sintonia direta no treino UFES com janela comum para ALNS e BRKGA de uma chave."""

import argparse
import copy
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path
from types import FrameType

from timetable.experiments import irace_brkga_api, irace_sequencia, selecao_iniciais
from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo
from timetable.experiments.comparacao import analise, campanha, iniciais, sintonia
from timetable.experiments.comparacao.exposicao import TREINO_UFES
from timetable.experiments.comparacao.prazo import PrazoAtingido, conferir_prazo, janela
from timetable.experiments.comparacao.protocolo import caminho, validar_racing
from timetable.experiments.execucao_dedicada import impedir_suspensao, proteger_processos
from timetable.experiments.irace_vix import etapa_preservada
from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.revisoes import raiz_dados
from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.brkga.compilar_api import compilar, conferir_binario

PERFIL = "config/ufes/irace_professor_14dias.json"
BASE = "config/ufes/alns_irace_11.json"
METODOS = ("alns", "brkga")
ESPACOS = {"alns": "alns_ufes_11", "brkga": "brkga_api_ufes_uma_chave"}


def pastas(raiz: Path) -> tuple[Path, dict[str, Path], Path]:
    base = raiz / "outputs/ufes/alns/irace"
    metodos = {m: raiz / f"outputs/ufes/{m}/irace/professor_14dias_{m}" for m in METODOS}
    return base / "professor_14dias_controle", metodos, base / "professor_14dias_entrega.zip"


def carregar_perfil(raiz: Path) -> tuple[dict, dict]:
    perfil = campanha.ler(raiz / PERFIL)
    base = campanha.ler(raiz / BASE)
    nomes = perfil["instancias"]
    if (perfil["versao"] != 1 or perfil["tempo_total_s"] != 180 or perfil["parallel"] != 1
            or perfil["max_experiments"] != 1350 or perfil["brkga"]["genes_por_aula"] != 1
            or nomes != base["instancias"] or nomes != base["particoes"]["treino"]
            or len(nomes) != len(TREINO_UFES) or set(nomes) != set(TREINO_UFES)
            or set(nomes) != set(perfil["referencias"]) or not base["iniciais_fixas"]):
        raise ValueError("Perfil incompatível com a campanha conjunta de 14 dias no treino UFES")
    sementes = []
    for metodo in METODOS:
        parametros = perfil[metodo]
        validar_racing({"racing": parametros["racing"], "instancias": nomes})
        minimo, maximo = parametros["dominio"]
        nome = "selecao_reativa_b" if metodo == "alns" else "populacao"
        if (type(minimo) is not int or type(maximo) is not int or not 1 <= minimo < maximo
                or not minimo <= parametros["referencia"][nome] <= maximo
                or len(parametros["seeds_irace"]) != 2 or len(parametros["sementes_selecao"]) != 5):
            raise ValueError(f"Domínio, referência ou sementes inválidas no perfil de {metodo}")
        sementes.extend(parametros["seeds_irace"] + parametros["sementes_selecao"])
    if (len(set(sementes)) != len(sementes)
            or any(type(s) is not int or not 1100 < s < 2**31 - 1 for s in sementes)):
        raise ValueError("O perfil exige sementes distintas para as rodadas e a seleção")
    for nome, referencia in perfil["referencias"].items():
        base["entradas"][nome].update(referencia)
    base["notas"] = ["Referências congeladas do treino, com remedição local das seis grades."]
    return perfil, base


def montar_plano(base: dict, perfil: dict, metodo: str, compilacao: dict,
                 periodo: dict, perfil_sha256: str) -> dict:
    p = copy.deepcopy(base)
    opcoes = perfil[metodo]
    p.pop("calibracao_temporal", None)
    p.update(
        nome=f"professor_14dias_{metodo}", etapa="sintonia", problema="ufes", metodo=metodo,
        tempo_total_s=perfil["tempo_total_s"], parallel=perfil["parallel"],
        max_experiments=perfil["max_experiments"], seeds_irace=opcoes["seeds_irace"],
        sementes=[], sementes_utilizadas=[], racing=opcoes["racing"],
        instancias_sintonia=perfil["instancias"], escopo_selecao="treino",
        espaco_parametros=ESPACOS[metodo],
        configuracoes=[{"id": "referencia", "referencia": True,
                        "parametros": opcoes["referencia"]}],
        perfil_direto={"arquivo": PERFIL, "sha256": perfil_sha256, "dominio": opcoes["dominio"],
                       "janela": periodo, "origem_referencia": opcoes["origem_referencia"]},
        decisoes_experimentais={
            "sementes_selecao": opcoes["sementes_selecao"], "sementes_final": [],
            "criterio_selecao": "Menor posto médio por instância e semente, com factibilidade.",
            "empate": "Registrar sem vencedora.", "decisao_treino": "Seis instâncias de treino.",
            "justificativa_orcamento": "Orçamento conjunto de 14 dias com reserva para entrega.",
        },
        notas=["Sintonia direta no treino. Domínios predefinidos e construção medida localmente."],
    )
    if metodo == "alns":
        p["horizonte_resfriamento_iteracoes"] = opcoes["horizonte_resfriamento_iteracoes"]
    else:
        for campo in ("iniciais_fixas", "horizonte_resfriamento_iteracoes"):
            p.pop(campo, None)
        p.update(motor_brkga="api_cpp", genes_por_aula=1, compilacao_api=compilacao)
    return p


def conferir_plano_direto(plano: dict, raiz: Path) -> None:
    perfil, base = carregar_perfil(raiz)
    direto = plano["perfil_direto"]
    metodo = plano["metodo"]
    controle, _, _ = pastas(raiz)
    periodo = campanha.ler(controle / "janela.json")
    fluxo = campanha.ler(controle / "fluxo.json")
    entradas = campanha.ler(controle / "preparacao/iniciais.json")["resultado"]["entradas"]
    sha = sha256_arquivo(raiz / PERFIL)
    esperado = montar_plano(base, perfil, metodo, fluxo["compilacao_api"], periodo, sha)
    campos = ("problema", "metodo", "tempo_total_s", "parallel", "max_experiments", "seeds_irace",
              "racing", "instancias", "instancias_sintonia", "escopo_selecao", "espaco_parametros",
              "motor_brkga", "genes_por_aula", "compilacao_api", "horizonte_resfriamento_iteracoes",
              "iniciais_fixas", "decisoes_experimentais", "perfil_direto")
    etapa = plano["etapa"]
    if (etapa not in {"sintonia", "selecao"} or plano.get("calibracao_temporal") is not None
            or any(plano.get(k) != esperado.get(k) for k in campos)
            or direto["janela"] != fluxo["janela"] or fluxo["config"] != perfil
            or plano["entradas"] != entradas
            or plano["nome"] != esperado["nome"] + ("_selecao" if etapa == "selecao" else "")
            or plano["fontes_auxiliares_sha256"].get(PERFIL) != sha
            or [c for c in plano["configuracoes"] if c.get("referencia")]
            != esperado["configuracoes"]):
        raise ValueError("Plano difere do protocolo direto registrado para o professor")


def conferir_referencias(base: dict, raiz: Path) -> dict[str, str]:
    fontes = {nome: sha256_arquivo(raiz / nome) for nome in (PERFIL, BASE)}
    for nome in base["instancias"]:
        e = base["entradas"][nome]
        origem = caminho(raiz, e["inicial"])
        arquivo = caminho(raiz, e["arquivo"])
        carregar_inicial(origem, arquivo, montar_contexto(arquivo),
                         seed_esperada=e["seed_construcao"], sha256_esperado=e["inicial_sha256"],
                         manifesto_obrigatorio=True)
        fontes[e["inicial"]] = e["inicial_sha256"]
        manifesto = origem.parent.parent / "manifesto.json"
        fontes[manifesto.relative_to(raiz).as_posix()] = sha256_arquivo(manifesto)
    return fontes


def ambiente_local(raiz: Path, rscript: str) -> dict:
    rscript = shutil.which(rscript) or rscript
    try:
        ambiente = irace_sequencia.conferir_ambiente(raiz, {"maquina": platform.node()}, rscript)
    except (OSError, subprocess.SubprocessError) as exc:
        erro = getattr(exc, "stderr", None) or str(exc)
        raise ValueError(f"Confira Rscript, R 4.6.1 e irace 4.4.3. {erro}") from exc
    compilador = shutil.which("g++")
    if compilador is None:
        raise ValueError("Inclua g++ no PATH para compilar a API C++ do BRKGA")
    try:
        versao = subprocess.check_output([compilador, "--version"], text=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"Falha ao chamar g++ --version em {compilador}: {exc}") from exc
    ambiente.update(gpp=compilador, gpp_versao=versao.splitlines()[0])
    return ambiente


def preparar_api(raiz: Path) -> None:
    try:
        binario, _ = conferir_binario()
        irace_sequencia.conferir_carregamento_api(binario)
    except (OSError, RuntimeError, ValueError, KeyError, AttributeError):
        cache = raiz / ".tmp/brkga_api"
        if cache.exists():
            data = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            shutil.copytree(cache, cache.with_name("brkga_api_anterior_" + data))
        compilar()


def concluir_metodo(plano: dict, pasta: Path, rscript: str) -> dict:
    corrida, destino = pasta / "sintonia", pasta / "selecao"
    campanha.preparar(plano, corrida)
    sintonia.rodar_irace(corrida, rscript)
    sementes = plano["decisoes_experimentais"]["sementes_selecao"]
    selecao = sintonia.plano_selecao(corrida, nome=plano["nome"] + "_selecao", sementes=sementes)
    campanha.preparar(selecao, destino)
    campanha.executar_plano(destino)
    resumo = analise.resumir(destino)
    vencedor = resumo["vencedor_sem_empate"]
    resultado = {"resumo": "selecao/resumo.json", "vencedor_sem_empate": vencedor,
                 "configuracao": next((c for c in selecao["configuracoes"]
                                       if c["id"] == vencedor), None),
                 "decisao_pendente": vencedor is None, "avaliacao_final": False,
                 "origem_referencia": plano["perfil_direto"]["origem_referencia"],
                 "sementes_selecao": sementes}
    irace_sequencia.congelar(pasta / "concluido.json", resultado)
    return resultado


def montar_entrega(raiz: Path, controle: Path, metodos: dict, destino: Path) -> Path:
    from timetable.experiments.entrega_irace_ufes import empacotar

    fluxo = campanha.ler(controle / "fluxo.json")
    origens = {caminho(raiz, r["inicial"]).parent.parent
               for r in fluxo["config"]["referencias"].values()}
    empacotar(raiz, controle, metodos, destino, extras=sorted(origens))
    return destino


def executar(raiz: Path, rscript: str, perfil: dict, base: dict,
             ambiente: dict, codigo: dict, fontes: dict) -> Path:
    controle, metodos, destino = pastas(raiz)
    relogio = controle / "janela.json"
    if not relogio.exists():
        campanha.gravar(relogio, janela(datetime.now(timezone.utc)))
    periodo = campanha.ler(relogio)
    if periodo != janela(datetime.fromisoformat(periodo["inicio_utc"])):
        raise ValueError("A janela registrada diverge do período de 14 dias")
    manifesto = controle / "fluxo.json"
    if not manifesto.exists():
        preparar_api(raiz)
        auditoria = irace_sequencia.auditar_sementes(raiz, perfil, metodos)
        irace_sequencia.congelar(controle / "auditoria_sementes.json", auditoria)
    binario, compilacao = conferir_binario()
    irace_sequencia.conferir_carregamento_api(binario)
    irace_sequencia.congelar(manifesto, {
        "config": perfil, "ambiente": ambiente, "codigo": codigo, "fontes": fontes,
        "compilacao_api": compilacao, "janela": periodo,
    })
    if (controle / "concluido.json").exists():
        return montar_entrega(raiz, controle, metodos, destino)
    etapa = "remedicao"
    try:
        # No Linux, a suspensão é administrada pelo host.
        with (nullcontext() if sys.platform == "linux" else impedir_suspensao()):
            conferir_prazo(periodo)
            irace_sequencia.registrar_estado(controle, etapa, "executando")
            area = controle / "preparacao"
            medido = etapa_preservada(area, "remedicao", lambda d: selecao_iniciais.remedir(
                base, d / "construtivos", raiz=raiz, codigo=codigo))
            pronto = etapa_preservada(area, "iniciais", lambda d: iniciais.preparar_iniciais(
                medido, d / "conjunto", d / "plano.json"))
            pronto["fontes_auxiliares_sha256"] = {
                **pronto.get("fontes_auxiliares_sha256", {}), **fontes,
                binario.relative_to(raiz).as_posix(): compilacao["sha256"],
            }
            resultados = {}
            for etapa in METODOS:
                conferir_prazo(periodo)
                irace_sequencia.registrar_estado(controle, etapa, "executando")
                plano = montar_plano(pronto, perfil, etapa, compilacao, periodo, fontes[PERFIL])
                resultados[etapa] = concluir_metodo(plano, metodos[etapa], rscript)
            irace_sequencia.congelar(controle / "concluido.json", resultados)
            irace_sequencia.registrar_estado(controle, "sequencia", "concluido")
    except PrazoAtingido as exc:
        irace_sequencia.registrar_estado(controle, etapa, "prazo_atingido", motivo=str(exc))
    except BaseException as exc:
        irace_sequencia.registrar_estado(controle, etapa, "interrompido",
                                         erro=f"{type(exc).__name__}: {exc}")
        raise
    return montar_entrega(raiz, controle, metodos, destino)


def interromper_grupo_tini(sinal: int, quadro: FrameType | None) -> None:
    # O Tini isolou este grupo. Alvos iniciados por R podem ignorar o SIGINT do terminal.
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    os.killpg(os.getpid(), signal.SIGTERM)
    raise SystemExit(128 + sinal)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=["conferir", "executar", "status", "empacotar", "compactar"])
    ap.add_argument("--rscript", help="Executável Rscript")
    ap.add_argument("--docker", action="store_true",
                    help="Iniciar em primeiro plano no container Ubuntu com Tini")
    args = ap.parse_args()
    if args.docker:
        if sys.platform != "linux":
            ap.error("Use --docker no terminal do container Ubuntu.")
        # O lançador volta ao módulo sem --docker, com a .venv e o ambiente do experimento.
        scripts = Path(__file__).resolve().parents[2] / "scripts/experimentos"
        lancador = scripts / "irace_professor_ufes.sh"
        etapa = "empacotar" if args.etapa == "compactar" else args.etapa
        ambiente = os.environ.copy()
        if args.rscript:
            ambiente["TT_RSCRIPT"] = args.rscript
        os.execve("/bin/bash", ["bash", str(lancador), etapa, "--docker"], ambiente)
    args.rscript = args.rscript or shutil.which("Rscript") or (
        "C:/Program Files/R/R-4.6.1/bin/Rscript.exe" if os.name == "nt" else "Rscript"
    )
    raiz = raiz_dados().resolve()
    controle, metodos, destino = pastas(raiz)
    trava = controle.parent / "controle_professor_14dias"
    if args.etapa == "status":
        estado = controle / "estado.json"
        info = campanha.ler(estado) if estado.exists() else {"status": "não iniciada"}
        for metodo, pasta in metodos.items():
            if (pasta / "sintonia/manifesto.json").exists():
                info[metodo] = irace_brkga_api.status(pasta / "sintonia")
            selecao = pasta / "selecao"
            if (selecao / "manifesto.json").is_file():
                recibos = {p.parent.parent.name for p in selecao.glob(
                    "tentativas/*/*/conclusao.json")}
                info[metodo]["selecao"] = {
                    "tarefas_previstas": len(campanha.ler(selecao / "manifesto.json")["tarefas"]),
                    "tarefas_com_recibo": len(recibos),
                }
        if (controle / "janela.json").exists():
            info["janela"] = campanha.ler(controle / "janela.json")
            if not estado.exists():
                info["status"] = "preparação iniciada"
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0
    if args.etapa in {"compactar", "empacotar"}:
        if not (controle / "fluxo.json").is_file():
            raise ValueError("A campanha ainda não possui fluxo registrado para empacotar")
        with travar_diretorio(trava):
            print(montar_entrega(raiz, controle, metodos, destino))
        return 0
    if sys.platform == "linux":
        if os.environ.get("TIMETABLE_PROFESSOR_TINI") == "1" and os.getpgrp() == os.getpid():
            signal.signal(signal.SIGTERM, interromper_grupo_tini)
            signal.signal(signal.SIGINT, interromper_grupo_tini)
        elif not (os.environ.get("TIMETABLE_PROFESSOR_SYSTEMD") == "1"
                  and os.environ.get("INVOCATION_ID")):
            raise ValueError("No Ubuntu, use python3 scripts/experimentos/rodar_irace.py "
                             + args.etapa)
    perfil, base = carregar_perfil(raiz)
    fontes = conferir_referencias(base, raiz)
    ambiente = ambiente_local(raiz, args.rscript)
    codigo = campanha.codigo_atual()
    if args.etapa == "conferir":
        print(f"Seis grades conferidas em {platform.node()}. Revisão {codigo['commit']}. "
              "Python, dependências, R, irace e g++ disponíveis.")
        return 0
    with travar_diretorio(trava):
        if sys.platform != "linux":
            proteger_processos()
        print(executar(raiz, args.rscript, perfil, base, ambiente, codigo, fontes))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        raise SystemExit(1) from None
