"""Entradas UFES fora das campanhas, localizadas pela identidade dos bytes."""

import re
from collections.abc import Iterable
from pathlib import Path, PureWindowsPath

from timetable.core.caminhos import RAIZ_PROJETO, caminho_projeto
from timetable.experiments.artefatos import sha256_arquivo

# Cópias byte a byte das entradas das iniciais de produção e da regressão Toy.
# A referência congelada continua sendo a autoridade para o hash esperado;
# estes caminhos não substituem as versões atuais em novas campanhas.
PRESERVADAS = {
    "c080b09a0cab419a9afff625fdf25314ad7866f83984dee9df1dd6ac66e0999b":
        "tests/fixtures/regressao_toy_740/toy_UFES.ctt",
    "91a5fd640d51d3ea1c3227dfcf88b195461e721121844e31ab1e66cf658e9e9b":
        "data/instances_historicas/ufes/v20261111_alegre_labs/ALG_20232.txt",
    "ba9474d58b5f0ba0947fb5d9a12c63fd99056e7ee5362f7846a89e18779c596d":
        "data/instances_historicas/ufes/v20261111_alegre_labs/ALG_20241.txt",
    "1d76852b9f91b8d48222a74c46bc2787042663518dac848549ca9693c20be834":
        "data/instances_historicas/ufes/v20261111_lab2_20/VIX_20232.txt",
    "fbb27b6a5917d75477717789eb9a42927931c427b9dca598e1bb68b1c815bd22":
        "data/instances_historicas/ufes/v20261111_lab2_20/VIX_20241.txt",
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
