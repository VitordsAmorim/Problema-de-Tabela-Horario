"""Leitura de tabelas JSONL de rodadas históricas, sem alterar arquivos."""
import gzip
import json
from pathlib import Path
from typing import Iterator


def linhas(path: Path) -> Iterator[dict]:
    comprimido = path.with_suffix(path.suffix + ".gz")
    if path.exists() and comprimido.exists():
        if gzip.decompress(comprimido.read_bytes()) != path.read_bytes():
            raise ValueError("Tabela irace divergente entre versão original e comprimida.")
    if not path.exists() and comprimido.exists():
        with gzip.open(comprimido, "rt", encoding="utf-8") as arquivo:
            for linha in arquivo:
                if linha.strip():
                    yield json.loads(linha)
        return
    if path.exists():
        with path.open(encoding="utf-8") as arquivo:
            for linha in arquivo:
                if linha.strip():
                    yield json.loads(linha)
