"""Uma cópia verificável de código, entradas e ambiente por campanha da CLI."""

from __future__ import annotations

import importlib.metadata
import os
from pathlib import Path
import platform
import sys
from zipfile import ZIP_DEFLATED, ZipFile

from timetable.experiments.artefatos import escrever_json, sha256_arquivo


def congelar_protocolo_cli(destino: Path, raiz: Path, instancias: list[Path]) -> None:
    from timetable.experiments.irace_campanha import fontes_projeto
    from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos

    perfil_pesos = carregar_perfil_pesos(raiz / "config/ufes/pesos_soft.toml")
    hashes = fontes_projeto(raiz)
    if hashes.get("config/ufes/pesos_soft.toml") != perfil_pesos["sha256"]:
        raise ValueError("Perfil de pesos mudou durante o congelamento do protocolo.")
    with ZipFile(destino / "fontes.zip", "x", compression=ZIP_DEFLATED) as pacote:
        for relativo, esperado in hashes.items():
            fonte = raiz / relativo
            if sha256_arquivo(fonte) != esperado:
                raise ValueError(f"Fonte alterada durante congelamento: {fonte}")
            pacote.write(fonte, relativo)
        entradas = {}
        for instancia in instancias:
            instancia = instancia if instancia.is_absolute() else raiz / instancia
            relativo = "entradas/" + instancia.name
            entradas[relativo] = sha256_arquivo(instancia)
            pacote.write(instancia, relativo)
    escrever_json(destino / "manifesto.json", {
        "versao": 2, "tipo": "campanha_cli", "fontes": hashes, "entradas": entradas,
        "fontes_zip_sha256": sha256_arquivo(destino / "fontes.zip"),
        "python": sys.version, "plataforma": platform.platform(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "perfil_pesos": {**perfil_pesos, "arquivo": "fontes.zip!config/ufes/pesos_soft.toml"},
        "dependencias": sorted(
            f"{d.metadata['Name']}=={d.version}" for d in importlib.metadata.distributions()
        ),
    })
