"""Coleção transacional: resultados, grades e configurações em um único arquivo.

Os caminhos ``instancia/run_id.json`` são identificadores lógicos, não arquivos.
SQLite usa apenas a biblioteca padrão e remove o journal ao concluir a transação.
"""

from __future__ import annotations

import gzip
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .persistencia import desserializar_json, serializar_json, sha256_bytes

NOME = "colecao.sqlite3"


@contextmanager
def conectar(base: Path, *, escrita: bool = False) -> Iterator[sqlite3.Connection]:
    """Abre a coleção; escrita confirma ao sair e reverte toda a transação em falhas."""
    path = Path(base).absolute() / NOME
    if escrita:
        path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(
        path.as_uri() + ("?mode=rwc" if escrita else "?mode=ro"), uri=True, timeout=60
    )
    try:
        if escrita:
            db.execute("PRAGMA synchronous=FULL")
            for tabela, chave in (
                ("registros", "chave"),
                ("objetos", "sha256"),
                ("solucoes", "sha256"),
                ("melhores", "grupo"),
            ):
                db.execute(
                    f"CREATE TABLE IF NOT EXISTS {tabela} "
                    f"({chave} TEXT PRIMARY KEY, digest TEXT NOT NULL, dados BLOB NOT NULL)"
                )
            # Uma falha na primeira execução deixa uma coleção vazia legível.
            db.commit()
            db.execute("BEGIN IMMEDIATE")
        yield db
        if escrita:
            db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def gravar_item(
    db: sqlite3.Connection, tabela: str, chave: str, valor: Any, *, substituir: bool = False
) -> None:
    """Grava um membro na transação aberta; a confirmação cabe a conectar."""
    dados = serializar_json(valor)
    digest = sha256_bytes(dados)
    verbo = "INSERT OR REPLACE" if substituir else "INSERT"
    db.execute(
        f"{verbo} INTO {tabela} VALUES (?, ?, ?)", (chave, digest, gzip.compress(dados, mtime=0))
    )


def ler_item_transacao(db: sqlite3.Connection, tabela: str, chave: str) -> Any:
    """Lê um membro e confere sua integridade dentro de uma transação aberta."""
    coluna = {"registros": "chave", "objetos": "sha256", "solucoes": "sha256", "melhores": "grupo"}[
        tabela
    ]
    row = db.execute(f"SELECT digest, dados FROM {tabela} WHERE {coluna}=?", (chave,)).fetchone()
    if row is None:
        raise FileNotFoundError(f"Item ausente na coleção: {tabela}/{chave}")
    dados = gzip.decompress(row[1])
    if sha256_bytes(dados) != row[0] or (tabela in {"objetos", "solucoes"} and row[0] != chave):
        raise ValueError(f"Hash divergente na coleção: {tabela}/{chave}")
    return desserializar_json(dados)


def ler_item(base: Path, tabela: str, chave: str) -> Any:
    """Abre a coleção somente para leitura e devolve um item com integridade verificada."""
    with conectar(Path(base).absolute()) as db:
        return ler_item_transacao(db, tabela, chave)


def chaves(base: Path) -> list[str]:
    """Lista, em ordem, os identificadores lógicos das execuções armazenadas."""
    with conectar(Path(base).absolute()) as db:
        return [r[0] for r in db.execute("SELECT chave FROM registros ORDER BY chave")]
