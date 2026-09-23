"""Localiza a entrada pelos bytes da referência, sem adaptar o controle congelado."""

from pathlib import Path

from timetable.experiments.artefatos import sha256_arquivo


def entrada_controle(raiz: Path, referencia: dict) -> Path:
    candidatos = [raiz / "data/instances/ufes/toy_UFES.ctt",
                  raiz / "outputs/ufes/alns/completas/sintonia/irace_final_vix_01"
                  / "fontes/data/instances/toy_UFES.ctt"]
    for path in candidatos:
        if path.is_file() and sha256_arquivo(path) == referencia["instancia_sha256"]:
            return path
    raise ValueError("A entrada exata da referência Toy não está disponível; "
                     "não substituir pela versão corrente nem reconstruir a inicial.")
