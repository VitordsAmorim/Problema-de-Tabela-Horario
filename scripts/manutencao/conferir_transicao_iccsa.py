"""Run in the original VIX checkout before updating development (see campaign guide)."""

import json
import platform
import subprocess
from pathlib import Path

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.irace_sequencia import congelar
from timetable.experiments.revisoes import CAMINHOS, identificar


def main() -> None:
    raiz = Path.cwd()
    manifesto = raiz / "outputs/ufes/alns/campanhas/pilotos_iccsa_vix/manifesto.json"
    if (platform.node().casefold() != "vixnbk235659" or sha256_arquivo(manifesto) !=
            "35c5a214f14be8b29d8c74f56b930305f3747ef6f814cc87e576fe0885b82ba2"):
        raise ValueError("Execute na VIX com o manifesto original do piloto")
    codigo = identificar(raiz)
    if codigo != json.loads(manifesto.read_bytes())["codigo"]:
        raise ValueError("Checkout divergente da revisao e dos bytes coletados no piloto")
    # Only digests are transferred. Nothing is copied into the solver or pilot folders.
    antigos = subprocess.check_output(
        ["git", "ls-tree", "-rz", "--name-only", codigo["commit"], "--", *CAMINHOS], cwd=raiz,
    )
    hashes = {p.decode(): sha256_arquivo(raiz / p.decode()) for p in antigos.split(b"\0") if p}
    destino = raiz / "outputs/ufes/alns/campanhas/horizontes_iccsa_vix/transicao_piloto.json"
    congelar(destino, {"codigo": codigo, "arquivos": hashes})
    print(f"Revisao do piloto e {len(hashes)} arquivos conferidos. Recibo: {destino}")


if __name__ == "__main__":
    main()
