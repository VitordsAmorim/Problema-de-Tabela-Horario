"""Localiza a entrada pelos bytes da referência, sem adaptar o controle congelado."""

from pathlib import Path

from timetable.experiments.entradas import resolver_instancia_ufes


def entrada_controle(raiz: Path, referencia: dict) -> Path:
    return resolver_instancia_ufes(
        "data/instances/ufes/toy_UFES.ctt", referencia["instancia_sha256"], raiz=raiz,
    )
