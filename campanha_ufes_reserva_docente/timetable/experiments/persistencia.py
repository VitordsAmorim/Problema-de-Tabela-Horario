"""Operações de bytes e arquivos, sem dependência de formatos de experimentos.

O JSON canônico e o SHA-256 preservam a identidade dos objetos históricos.
Escrita atômica publica um arquivo; a trava coordena coleções legadas em arquivos.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


def serializar_json(valor: Any) -> bytes:
    """JSON UTF-8 determinístico, sem NaN/Infinity e sem quebra de linha final."""
    return json.dumps(
        valor, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def desserializar_json(dados: bytes) -> Any:
    """Lê JSON estrito; a validação do envelope cabe ao consumidor."""

    def invalido(valor: str) -> None:
        raise ValueError(f"Número não finito no registro: {valor}")

    return json.loads(dados, parse_constant=invalido)


def sha256_bytes(dados: bytes) -> str:
    """Identidade hexadecimal dos bytes exatos recebidos."""
    return hashlib.sha256(dados).hexdigest()


def caminho_interno(base: Path, relativo: str) -> Path:
    """Resolve um membro da coleção e recusa escapes ou links simbólicos."""
    path = base / relativo
    if not path.resolve().is_relative_to(base.resolve()) or path.is_symlink():
        raise ValueError(f"Caminho fora da coleção de resultados: {relativo}")
    return path


def escrever_atomico(path: Path, dados: bytes) -> None:
    """Publica bytes com replace atômico, limpando o temporário também em falhas."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, nome = tempfile.mkstemp(prefix=".registro-", suffix=".tmp", dir=path.parent)
    temporario = Path(nome)
    try:
        with os.fdopen(fd, "wb") as arquivo:
            arquivo.write(dados)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        os.replace(temporario, path)
    finally:
        temporario.unlink(missing_ok=True)


@contextmanager
def travar_diretorio(base: Path) -> Iterator[None]:
    """Serializa acessos entre processos; o arquivo da trava permanece no diretório."""
    base.mkdir(parents=True, exist_ok=True)
    trava = caminho_interno(base, ".registros.lock")
    # O sistema libera a trava ao encerrar o processo, inclusive após interrupção.
    # O arquivo permanece: removê-lo permitiria travas concorrentes em inodes distintos.
    with trava.open("a+b") as arquivo:
        if arquivo.tell() == 0:
            arquivo.write(b"0")
            arquivo.flush()
        limite = time.monotonic() + 30
        while True:
            arquivo.seek(0)
            try:
                if sys.platform == "win32":
                    import msvcrt

                    msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(arquivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= limite:
                    raise TimeoutError(f"Coleção em uso: {base}") from None
                time.sleep(0.02)
        try:
            yield
        finally:
            arquivo.seek(0)
            if sys.platform == "win32":
                msvcrt.locking(arquivo.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(arquivo.fileno(), fcntl.LOCK_UN)
