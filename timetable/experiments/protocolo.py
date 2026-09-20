"""Identificação verificável da revisão executada, entradas e ambiente da CLI."""

from __future__ import annotations

import importlib.metadata
import os
from pathlib import Path
import platform
import sys

from timetable.experiments.artefatos import escrever_json, sha256_arquivo


def congelar_protocolo_cli(destino: Path, raiz: Path, instancias: list[Path]) -> None:
    from timetable.experiments.irace_campanha import fontes_projeto
    from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos
    from timetable.experiments.revisoes import codigo_em_execucao

    codigo = codigo_em_execucao(raiz)
    perfil_pesos = carregar_perfil_pesos(raiz / "config/ufes/pesos_soft.toml")
    hashes = fontes_projeto(raiz)
    if hashes.get("config/ufes/pesos_soft.toml") != perfil_pesos["sha256"]:
        raise ValueError("Perfil de pesos mudou durante o congelamento do protocolo.")
    entradas = {}
    for instancia in instancias:
        instancia = instancia if instancia.is_absolute() else raiz / instancia
        relativo = instancia.relative_to(raiz).as_posix()
        entradas[relativo] = sha256_arquivo(instancia)
    escrever_json(destino / "manifesto.json", {
        "versao": 3, "tipo": "campanha_cli", "fontes": hashes, "entradas": entradas,
        "codigo": codigo,
        "python": sys.version, "plataforma": platform.platform(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "perfil_pesos": perfil_pesos,
        "dependencias": sorted(
            f"{d.metadata['Name']}=={d.version}" for d in importlib.metadata.distributions()
        ),
    })
