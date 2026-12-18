"""Comparação UFES na VIX. Cada um dos 240 pares recebe 180 s por método."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from contextlib import contextmanager
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterator
from zipfile import ZIP_DEFLATED, ZipFile

from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.comparacao.protocolo import ambiente, identidade
from timetable.experiments.execucao_dedicada import impedir_suspensao
from timetable.experiments.execucao_vix_24h import executar_campanha, resumir_campanha
from timetable.experiments.fechamento import arquivos
from timetable.experiments.irace_sequencia import THREADS, conferir_carregamento_api, congelar
from timetable.experiments.perfil_vix_24h import auditar_sementes, carregar_perfil, planos_metodos
from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.referencias_vix_24h import entradas_preparadas, preparar_referencias
from timetable.experiments.revisoes import identificar
from timetable.solver.brkga import compilar_api

MANIFESTO = "manifesto_comparacao.json"


def ambiente_vix(raiz: Path, perfil: dict) -> dict:
    atual = ambiente()
    if sys.platform != "win32" or atual["maquina"].casefold() != perfil["maquina"].casefold():
        raise ValueError(f"A coleta deste plano exige Windows na {perfil['maquina']}.")
    if atual["python"] != "3.11.9" or Path(sys.prefix).resolve() != raiz / ".venv":
        raise ValueError("Use a .venv do repositório com Python 3.11.9.")
    if atual["pythonhashseed"] != "0" or any(os.environ.get(k) != "1" for k in THREADS):
        raise ValueError("Use o BAT da campanha para fixar PYTHONHASHSEED=0 e uma thread.")
    for linha in (raiz / "requirements-lock.txt").read_text(encoding="utf-8").splitlines():
        if not linha.strip() or linha.startswith("#"):
            continue
        nome, esperado = linha.strip().split("==")
        try:
            encontrado = version(nome)
        except PackageNotFoundError:
            encontrado = "ausente"
        if encontrado != esperado:
            raise ValueError(f"Dependência {nome}: esperada {esperado}, encontrada {encontrado}.")
    return atual


@contextmanager
def cache_api_vix(raiz: Path) -> Iterator[None]:
    """O compilador e o decoder deste processo usam a mesma DLL exclusiva da VIX."""
    anterior = compilar_api.DESTINO
    compilar_api.DESTINO = raiz / ".tmp/brkga_api_vix_24h"
    try:
        yield
    finally:
        compilar_api.DESTINO = anterior


def ler_manifesto(pasta: Path) -> dict:
    manifesto = ler(pasta / MANIFESTO)
    dados = {k: v for k, v in manifesto.items() if k != "sha256"}
    if identidade(dados) != manifesto.get("sha256"):
        raise ValueError("A identidade do manifesto da comparação diverge do conteúdo.")
    return manifesto


def verificar_api(*, preparar: bool, congelada: bool) -> dict | None:
    try:
        binario, compilacao = compilar_api.conferir_binario()
        conferir_carregamento_api(binario)
        return compilacao
    except (OSError, RuntimeError, ValueError, KeyError, AttributeError) as erro:
        if congelada:
            raise ValueError(
                "Restaure a DLL original da comparação VIX e sua compilacao.json."
            ) from erro
        compilador = shutil.which("g++")
        if not compilador:
            raise ValueError("Inclua g++ no PATH da VIX para compilar a API do BRKGA.") from erro
        compilar_api.fontes()
        subprocess.run([compilador, "--version"], check=True, capture_output=True, timeout=15)
        if not preparar:
            return None
        print("Compilando a API BRKGA na VIX.", flush=True)
        compilar_api.compilar()
    binario, compilacao = compilar_api.conferir_binario()
    conferir_carregamento_api(binario)
    return compilacao


def preparar(raiz: Path, pasta: Path, perfil: dict, codigo: dict, atual: dict) -> dict:
    arquivo = pasta / MANIFESTO
    origem = pasta / "origem_preparacao.json"
    congelar(origem, {"perfil": identidade(perfil), "codigo": codigo, "ambiente": atual})
    compilacao = verificar_api(preparar=True, congelada=arquivo.exists())
    manifesto = ler_manifesto(pasta) if arquivo.exists() else None
    auditoria = pasta / "auditoria_sementes.json"
    if manifesto is None and not auditoria.exists():
        gravar(auditoria, auditar_sementes(raiz, perfil))
    prova = ler(auditoria)
    if prova.get("sementes_sha256") != identidade(perfil["sementes"]) or prova.get("colisoes") != 0:
        raise ValueError("A auditoria deve identificar as sementes do perfil e zero colisões.")
    if manifesto is not None:
        entradas = entradas_preparadas(raiz, pasta / "preparacao")
    else:
        print("Preparando as 12 iniciais e medindo seu custo na VIX.", flush=True)
        entradas = preparar_referencias(raiz, pasta / "preparacao")
    planos = planos_metodos(raiz, perfil, entradas, compilacao)
    dados = {
        "versao": 1, "perfil_sha256": identidade(perfil), "codigo": codigo, "ambiente": atual,
        "auditoria_sementes_sha256": identidade(prova),
        "planos": planos,
    }
    esperado = {**dados, "sha256": identidade(dados)}
    if manifesto is not None and manifesto != esperado:
        raise ValueError("A retomada exige revisão, máquina, iniciais, sementes e DLL congeladas.")
    congelar(arquivo, esperado)
    return esperado


def empacotar(raiz: Path, pasta: Path, manifesto: dict) -> Path:
    """Preserva os caminhos relativos para o leitor de registros e referências."""
    resumo = resumir_campanha(raiz, pasta, manifesto, consolidar=True)
    if resumo["pendentes"]:
        raise ValueError("Conclua as execuções antes de gerar o pacote da comparação.")
    destino = pasta.with_suffix(".zip")
    with NamedTemporaryFile(dir=pasta.parent, suffix=".zip.tmp", delete=False) as temporario:
        temp = Path(temporario.name)
    try:
        with ZipFile(temp, "w", compression=ZIP_DEFLATED, compresslevel=4) as pacote:
            for metodo, plano in manifesto["planos"].items():
                origem = raiz / "outputs/ufes" / metodo / "campanhas" / plano["nome"]
                for arq in arquivos(origem):
                    if arq.name != ".registros.lock":
                        pacote.write(arq, arq.relative_to(raiz).as_posix())
        with ZipFile(temp) as pacote:
            falha = pacote.testzip()
            if falha is not None:
                raise ValueError(f"Falha de integridade no pacote: {falha}")
        temp.replace(destino)
    finally:
        temp.unlink(missing_ok=True)
    return destino


def realizar_etapa(raiz: Path, etapa: str) -> int:
    perfil = carregar_perfil(raiz)
    pasta = raiz / "outputs/ufes/alns/campanhas" / perfil["nome"]
    arquivo = pasta / MANIFESTO
    if etapa == "status":
        if arquivo.exists():
            mostrar(resumir_campanha(raiz, pasta, ler_manifesto(pasta)))
        else:
            print("Preparação em andamento ou interrompida." if pasta.exists()
                  else "Campanha ainda não preparada.")
        return 0
    if etapa in {"consolidar", "empacotar"}:
        manifesto = ler_manifesto(pasta)
        with travar_diretorio(pasta / "fluxo"):
            if etapa == "consolidar":
                mostrar(resumir_campanha(raiz, pasta, manifesto, consolidar=True))
            else:
                print(empacotar(raiz, pasta, manifesto))
        return 0
    if etapa == "conferir" and platform.node().casefold() != perfil["maquina"].casefold():
        print(f"Plano conferido nesta máquina. Ambiente de execução e histórico local "
              f"serão conferidos na {perfil['maquina']}.")
        return 0
    atual, codigo = ambiente_vix(raiz, perfil), identificar(raiz)
    with cache_api_vix(raiz):
        if etapa == "conferir":
            compilacao = verificar_api(preparar=False, congelada=arquivo.exists())
            if arquivo.exists():
                manifesto = ler_manifesto(pasta)
                entradas = entradas_preparadas(raiz, pasta / "preparacao")
                if (manifesto["codigo"] != codigo or manifesto["ambiente"] != atual
                        or manifesto["planos"] != planos_metodos(raiz, perfil, entradas, compilacao)
                        or manifesto["perfil_sha256"] != identidade(perfil)
                        or manifesto["auditoria_sementes_sha256"]
                        != identidade(ler(pasta / "auditoria_sementes.json"))):
                    raise ValueError("O ambiente ou o plano diferem da campanha preparada.")
            else:
                auditar_sementes(raiz, perfil)
            print(f"VIX conferida no commit {codigo['commit']}. 240 pares, 24 h nominais.")
            return 0
        with travar_diretorio(pasta / "fluxo"), impedir_suspensao():
            manifesto = preparar(raiz, pasta, perfil, codigo, atual)
            if etapa == "executar":
                mostrar(executar_campanha(raiz, pasta, manifesto))
            else:
                print(f"Campanha preparada. Manifesto: {arquivo}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=("conferir", "preparar", "executar", "status",
                                      "consolidar", "empacotar"))
    return realizar_etapa(Path(__file__).resolve().parents[2], ap.parse_args(argv).etapa)


def mostrar(resumo: dict) -> None:
    campos = ("previstas", "concluidas", "pendentes", "factiveis", "por_metodo")
    print(json.dumps({k: resumo[k] for k in campos}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        raise SystemExit(1) from None
