"""Parâmetros fixos compartilhados pelo piloto e pelo target do irace."""

from __future__ import annotations

import os
import platform
import re
import tomllib
from pathlib import Path

from timetable.solver.alns.ufes.config import PARAMETROS_ALNS_LEGADOS as PARAMETROS_ALNS


def instancias_treino(cenario: Path, raiz: Path) -> list[Path]:
    """Lê a lista explícita UFES; repetições não duplicam as iniciais congeladas."""
    texto = cenario.read_text(encoding="utf-8-sig")
    match = re.search(r'^\s*trainInstancesFile\s*=\s*"([^"]+)"\s*(?:#.*)?$',
                      texto, re.MULTILINE)
    if not match:
        raise ValueError(f"Cenário sem lista explícita de treino: {cenario}")
    caminhos = []
    for linha in (raiz / match[1]).read_text(encoding="utf-8-sig").splitlines():
        relativo = linha.split("#", 1)[0].strip()
        if not relativo:
            continue
        caminho = (raiz / relativo).resolve()
        if not caminho.is_relative_to((raiz / "data/instances/ufes").resolve()):
            raise ValueError(f"Instância fora das entradas UFES: {relativo}")
        if not caminho.is_file():
            raise FileNotFoundError(caminho)
        if caminho not in caminhos:
            caminhos.append(caminho)
    if not caminhos:
        raise ValueError("Lista de treino vazia.")
    return caminhos


def carregar_protocolo(caminho: Path | str) -> dict:
    with Path(caminho).open("rb") as arquivo:
        protocolo = tomllib.load(arquivo)
    if protocolo["versao"] != 1:
        raise ValueError("Versão de protocolo irace não suportada.")
    return protocolo


def conferir_ambiente(protocolo: dict) -> None:
    if platform.python_version() != protocolo["python"]:
        raise ValueError(f"A campanha exige Python {protocolo['python']}.")
    if os.environ.get("PYTHONHASHSEED") != protocolo["pythonhashseed"]:
        raise ValueError("Defina PYTHONHASHSEED=0 antes de iniciar o Python.")


def parametros_protocolo(
    protocolo: dict, valores: dict, *, iters: int | None = None,
    tempo_max_s: float | None = None,
) -> dict:
    """Rejeita conflitos em vez de sortear um valor e executar outro."""
    desconhecidos = (set(valores) | set(protocolo["fixos"])) - set(PARAMETROS_ALNS)
    if desconhecidos:
        raise ValueError(f"Parâmetros desconhecidos: {sorted(desconhecidos)}")
    for nome, valor in protocolo["fixos"].items():
        if nome in valores and valores[nome] != valor:
            raise ValueError(f"{nome} está fixado em {valor!r} pelo protocolo.")
    params = {**PARAMETROS_ALNS, **valores, **protocolo["fixos"]}
    params["iters"] = protocolo["iters"] if iters is None else iters
    params["tempo_max_s"] = protocolo["tempo_max_s"] if tempo_max_s is None else tempo_max_s
    if params["iters"] < 1 or params["tempo_max_s"] <= 0:
        raise ValueError("Orçamento e teto devem ser positivos.")
    params["max_iters_sem_melhoria"] = params["iters"] + 1
    return params
