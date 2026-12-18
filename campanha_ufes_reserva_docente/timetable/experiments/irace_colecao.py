"""Coleção SQLite por tentativa irace, com transações e hashes por item."""

from __future__ import annotations

import gzip
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .colecao import NOME, conectar
from .persistencia import desserializar_json, serializar_json, sha256_bytes

METADADOS = {"rodada.json", "execucao.json", "resultado_irace.json"}


@contextmanager
def transacao(pasta: Path, *, escrita: bool = False) -> Iterator[sqlite3.Connection]:
    with conectar(pasta, escrita=escrita) as db:
        if escrita:
            db.execute("CREATE TABLE IF NOT EXISTS irace_itens ("
                       "tipo TEXT NOT NULL, chave TEXT NOT NULL, digest TEXT NOT NULL, "
                       "dados BLOB NOT NULL, PRIMARY KEY (tipo, chave))")
        else:
            db.execute("BEGIN")
        yield db


def gravar(db: sqlite3.Connection, tipo: str, chave: str, valor: Any,
           *, exclusivo: bool = False) -> None:
    dados = serializar_json(valor)
    verbo = "INSERT" if exclusivo else "INSERT OR REPLACE"
    try:
        db.execute(f"{verbo} INTO irace_itens VALUES (?, ?, ?, ?)",
                   (tipo, chave, sha256_bytes(dados), gzip.compress(dados, mtime=0)))
    except sqlite3.IntegrityError as exc:
        raise FileExistsError(f"Item irace já existe: {tipo}/{chave}") from exc


def ler_item(db: sqlite3.Connection, tipo: str, chave: str) -> Any:
    row = db.execute("SELECT digest, dados FROM irace_itens WHERE tipo=? AND chave=?",
                     (tipo, chave)).fetchone()
    if row is None:
        raise FileNotFoundError(f"Item irace ausente: {tipo}/{chave}")
    dados = gzip.decompress(row[1])
    if sha256_bytes(dados) != row[0]:
        raise ValueError(f"Hash divergente na coleção irace: {tipo}/{chave}")
    return desserializar_json(dados)


def itens(db: sqlite3.Connection, tipo: str) -> Iterator[tuple[str, Any]]:
    for (chave,) in db.execute("SELECT chave FROM irace_itens WHERE tipo=? ORDER BY rowid",
                               (tipo,)).fetchall():
        yield chave, ler_item(db, tipo, chave)


def tem_colecao(pasta: Path) -> bool:
    if not (Path(pasta) / NOME).is_file():
        return False
    with conectar(pasta) as db:
        return db.execute("SELECT 1 FROM sqlite_master WHERE name='irace_itens'").fetchone() is not None


def ler_metadado(path: Path) -> dict:
    if path.is_file():
        return desserializar_json(path.read_bytes())
    with transacao(path.parent) as db:
        return ler_item(db, "metadados", path.name)


def metadado_existe(path: Path) -> bool:
    if path.is_file():
        return True
    if not tem_colecao(path.parent):
        return False
    with transacao(path.parent) as db:
        return db.execute("SELECT 1 FROM irace_itens WHERE tipo='metadados' AND chave=?",
                          (path.name,)).fetchone() is not None


def gravar_metadado(path: Path, dados: dict, *, exclusivo: bool = False) -> None:
    if path.name not in METADADOS:
        raise ValueError(f"Metadado irace desconhecido: {path.name}")
    if path.is_file():
        # Apenas atualização operacional explícita de uma tentativa legada.
        from .artefatos import escrever_json

        escrever_json(path, dados, exclusivo=exclusivo)
        return
    with transacao(path.parent, escrita=True) as db:
        gravar(db, "metadados", path.name, dados, exclusivo=exclusivo)


def carregar_melhor(pasta: Path, chave: str, digest: str | None = None) -> dict:
    with transacao(pasta) as db:
        valor = ler_item(db, "melhores", chave)
    if digest is not None and sha256_bytes(serializar_json(valor)) != digest:
        raise ValueError("Hash da grade original divergente")
    return valor


def resumir(db: sqlite3.Connection) -> dict:
    resumo: dict = {"avaliacoes": 0, "elegiveis": 0, "inelegiveis": 0,
                    "por_instancia": {}, "melhores": {}, "avaliacoes_teste": 0}
    for _, r in itens(db, "avaliacoes"):
        if r.get("fase") == "teste":
            resumo["avaliacoes_teste"] += 1
            continue
        resumo["avaliacoes"] += 1
        resumo["elegiveis" if r["elegivel"] else "inelegiveis"] += 1
        grupo = resumo["por_instancia"].setdefault(r["instancia_sha256"],
            {"instancia": r["instancia"], "avaliacoes": 0, "elegiveis": 0})
        grupo["avaliacoes"] += 1
        grupo["elegiveis"] += int(r["elegivel"])
    for chave, original in itens(db, "melhores"):
        r = original["registro"]
        if r["instancia_sha256"] != chave:
            raise ValueError("Identidade da grade original divergente")
        resumo["melhores"][chave] = {
            **{k: r[k] for k in ("instancia", "fo", "seed_alns", "config_id", "instance_id")},
            "arquivo": NOME, "chave": chave, "formato": "sqlite",
            "sha256": sha256_bytes(serializar_json(original)),
        }
    return resumo


def registrar_aviso(pasta: Path, nome: str, texto: str, *, acumular: bool = False) -> None:
    with transacao(pasta, escrita=True) as db:
        chave = nome + ("/" + uuid.uuid4().hex if acumular else "")
        if not acumular and db.execute(
            "SELECT 1 FROM irace_itens WHERE tipo='avisos' AND chave=?", (chave,)
        ).fetchone():
            return
        gravar(db, "avisos", chave, {"nome": nome, "texto": texto}, exclusivo=True)


def contar_avisos(pasta: Path, nome: str) -> int:
    if tem_colecao(pasta):
        with transacao(pasta) as db:
            return sum(len(r["texto"].splitlines()) for _, r in itens(db, "avisos")
                       if r["nome"] == nome)
    path = pasta / nome
    return len(path.read_text(encoding="utf-8").splitlines()) if path.exists() else 0
