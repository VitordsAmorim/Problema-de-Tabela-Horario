"""Verificações locais antes de abrir o treino oficial."""
import importlib.metadata
import os
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from comum import (METODOS, PLANO, RAIZ, TEMP, codigo, conferir_pasta, hash_arq, instancia)


def conferir_latex():
    from comum import gravar, ler
    from relatorio import documentos

    recibo = TEMP / "preparo_latex.json"
    motor = subprocess.check_output(["pdflatex", "--version"], text=True).splitlines()[0]
    identidade = {"codigo": codigo(), "motor": motor, "latexmk": shutil.which("latexmk")}
    if recibo.exists() and ler(recibo) == identidade:
        return
    with tempfile.TemporaryDirectory(dir=TEMP, prefix="conferir_latex_") as tmp:
        documentos(Path(tmp), r"\section*{UFES com reserva docente}" + "\n")
    gravar(recibo, identidade)


def conferir() -> None:
    from selecao import cenario
    from timetable.solver.brkga.compilar_api import DESTINO, compilar, conferir_binario

    codigo()
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Use CPython 3.11.9 com PYTHONHASHSEED=0.")
    requisitos = (RAIZ / "requirements-lock.txt").read_text(encoding="utf-8")
    for pacote, versao in re.findall(r"^([a-zA-Z0-9_.-]+)==([^\s#]+)", requisitos, re.M):
        if importlib.metadata.version(pacote) != versao:
            raise ValueError(f"Instale {pacote}=={versao} na .venv da campanha.")
    sementes = [1946280001, *PLANO["seeds_selecao"], *PLANO["seeds_confirmacao"],
                *PLANO["seeds_finais"], *(s for v in PLANO["seeds_irace"].values() for s in v)]
    if len(sementes) != len(set(sementes)) or set(PLANO["treino"]) & set(PLANO["reservadas"]):
        raise ValueError("Partição ou sementes sobrepostas.")
    for nome in PLANO["reservadas"]:
        if hash_arq(instancia(nome)) != PLANO["metadados_reservadas"][nome]["sha256"]:
            raise ValueError("Hash reservado diferente do aprovado: " + nome)
    for programa in ("Rscript", "latexmk", "pdflatex", "bibtex", "g++"):
        if not shutil.which(programa):
            raise FileNotFoundError(f"Programa necessário na máquina: {programa}")
    r = ["Rscript", "--vanilla", "-e",
         'stopifnot(getRversion() == "4.6.1", packageVersion("irace") == "4.4.3")']
    subprocess.run(r, check=True)
    if not (conferir_pasta(DESTINO) / "compilacao.json").is_file():
        compilar()
    conferir_binario()
    conferir_pasta(TEMP).mkdir(exist_ok=True)
    conferir_latex()
    with tempfile.TemporaryDirectory(dir=TEMP, prefix="conferencia_") as tmp:
        for m in METODOS:
            subprocess.run([*cenario(Path(tmp), m, 0), "--conferir-orcamento"], check=True)
