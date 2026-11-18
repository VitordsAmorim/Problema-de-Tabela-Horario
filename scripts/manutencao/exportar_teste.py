"""Exporta explicitamente um slot temporário para um ZIP novo, verificável por hash."""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.armazenamento import _sem_links, caminho_teste  # noqa: E402


def exportar(base: Path, destino: Path, *, estado: str = "atual") -> Path:
    if estado not in {"atual", "falha"}:
        raise ValueError("Escolha atual ou falha")
    base, destino = base.resolve(), destino.resolve()
    origem = base / estado
    if (base / "em_uso.lock").exists() or destino.is_relative_to(base):
        raise ValueError("Slot em uso ou destino dentro da origem")
    if not origem.is_dir() or not (base / "politica.json").is_file():
        raise ValueError("Slot gerenciado ausente")
    _sem_links(base)
    arquivos = {p.relative_to(origem).as_posix(): p.read_bytes()
                for p in sorted(origem.rglob("*")) if p.is_file()}
    hashes = {nome: hashlib.sha256(dados).hexdigest() for nome, dados in arquivos.items()}
    destino.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destino, "x", compression=ZIP_DEFLATED) as pacote:
        for nome, dados in arquivos.items():
            pacote.writestr("slot/" + nome, dados)
        pacote.writestr("manifesto.json", json.dumps({
            "tipo": "exportacao_teste", "origem": str(origem), "arquivos": hashes,
        }, ensure_ascii=False, indent=2))
    with ZipFile(destino) as pacote:
        if any(hashlib.sha256(pacote.read("slot/" + n)).hexdigest() != h
               for n, h in hashes.items()):
            raise ValueError("Falha ao verificar a exportação")
    return destino


def main() -> None:
    """Exporta o slot solicitado para um pacote novo com conferência de integridade."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destino", type=Path)
    p.add_argument("--problema", default="ufes")
    p.add_argument("--algoritmo", default="alns")
    p.add_argument("--categoria", default="diagnostico")
    p.add_argument("--finalidade", default="diagnostico")
    p.add_argument("--estado", choices=["atual", "falha"], default="atual")
    args = p.parse_args()
    base = caminho_teste(RAIZ, args.categoria, problema=args.problema, algoritmo=args.algoritmo,
                         finalidade=args.finalidade)
    print(exportar(base, args.destino, estado=args.estado))


if __name__ == "__main__":
    main()
