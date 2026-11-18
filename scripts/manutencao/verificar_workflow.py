"""Confere entradas estáticas citadas no workflow Windows antes de executar a CI."""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
WORKFLOW = Path(".github/workflows/windows.yml")
ENTRADA = re.compile(
    r"(?<![\w/])(?:scripts/[\w./-]+\.(?:py|ps1)|data/instances/[\w./-]+\.ctt|"
    r"(?:config/[\w./-]+/)?requirements[\w-]*\.txt)(?![\w./-])"
)


def verificar(raiz: Path = RAIZ, workflow: Path = WORKFLOW) -> list[str]:
    """Resultados gerados em outputs são verificados após a etapa que os produz."""
    arquivo = raiz / workflow
    if not arquivo.is_file():
        return [f"Workflow ausente: {workflow.as_posix()}"]
    falhas = []
    entradas = set()
    for numero, linha in enumerate(arquivo.read_text(encoding="utf-8").splitlines(), 1):
        for caminho in ENTRADA.findall(linha.split("#", 1)[0]):
            entradas.add(caminho)
            if not (raiz / caminho).is_file():
                falhas.append(f"{workflow.as_posix()}:{numero}: entrada ausente: {caminho}")
    if not entradas:
        falhas.append("Nenhuma entrada estática encontrada no workflow Windows")
    return falhas


def main() -> None:
    """Confere caminhos e entradas referenciados pela integração contínua Windows."""
    falhas = verificar()
    if falhas:
        raise SystemExit("\n".join(falhas))
    print("Caminhos de scripts, instâncias e locks do workflow Windows conferidos.")


if __name__ == "__main__":
    main()
