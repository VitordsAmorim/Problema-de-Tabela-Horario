"""Entradas UFES fora das campanhas, localizadas pela identidade dos bytes."""

import re
from collections.abc import Iterable
from pathlib import Path, PureWindowsPath

from timetable.core.caminhos import RAIZ_PROJETO, caminho_projeto
from timetable.experiments.artefatos import sha256_arquivo

# Cópia byte a byte da entrada usada na regressão e na inicial de produção Toy.
# A referência congelada continua sendo a autoridade para o hash esperado.
PRESERVADAS = {
    "c080b09a0cab419a9afff625fdf25314ad7866f83984dee9df1dd6ac66e0999b":
        "tests/fixtures/regressao_toy_740/toy_UFES.ctt",
}


def resolver_instancia_ufes(
    caminho: str | Path,
    sha256_esperado: str,
    *,
    raiz: Path = RAIZ_PROJETO,
    candidatos: Iterable[Path] = (),
) -> Path:
    """Aceita apenas bytes idênticos; não extrai campanhas nem reconstrói entradas."""
    if not isinstance(sha256_esperado, str) or not re.fullmatch(r"[0-9a-f]{64}", sha256_esperado):
        raise ValueError("SHA-256 esperado da instância inválido")
    opcoes = [caminho_projeto(caminho, raiz=raiz), *candidatos]
    if relativo := PRESERVADAS.get(sha256_esperado):
        opcoes.append(raiz / relativo)
    for extensao in (".txt", ".ctt"):
        opcoes.append(raiz / "data/instances_historicas/ufes/objetos"
                      / (sha256_esperado + extensao))
    # Caminhos registrados em outra máquina podem usar separadores Windows.
    nome = PureWindowsPath(str(caminho)).name
    opcoes.append(raiz / "data/instances/ufes" / nome)
    for path in dict.fromkeys(opcoes):
        if path.is_file() and sha256_arquivo(path) == sha256_esperado:
            return path
    raise ValueError(
        f"Instância original ausente ou alterada: SHA-256 esperado {sha256_esperado}; "
        "não substituir pela versão corrente nem reconstruir a inicial."
    )
