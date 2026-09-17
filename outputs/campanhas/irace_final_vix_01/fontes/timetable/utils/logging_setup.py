"""
timetable.utils.logging_setup
=============================

Configuração centralizada do `logging` padrão da stdlib para o projeto.

Uso típico no entry-point (cli.py):

    from timetable.utils.logging_setup import setup_logging
    setup_logging(level="INFO")  # ou DEBUG durante depuração

Cada módulo deve então usar:

    import logging
    logger = logging.getLogger(__name__)
    logger.info("mensagem")

Vantagens em relação a print():
    - níveis (DEBUG/INFO/WARNING/ERROR) permitem silenciar batch experiments
    - fácil redirecionar para arquivo .log por execução
    - timestamp automático
    - formato consistente entre módulos
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional, Union

DEFAULT_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
DEFAULT_DATEFMT = "%Y-%m-%d %H:%M:%S"


def setup_logging(
    level: Union[int, str] = logging.INFO,
    logfile: Optional[Path] = None,
    fmt: str = DEFAULT_FORMAT,
    datefmt: str = DEFAULT_DATEFMT,
) -> None:
    """Configura o logger raiz do projeto.

    Parameters
    ----------
    level
        Nível mínimo a ser emitido. Aceita int (logging.DEBUG) ou string
        ("INFO", "DEBUG", ...).
    logfile
        Caminho opcional para arquivo de log. Se informado, registra em
        arquivo em paralelo ao stdout.
    fmt, datefmt
        Formato da linha e do timestamp.
    """
    if isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)

    # Evita acúmulo de handlers em múltiplas chamadas (ex.: notebooks).
    root = logging.getLogger()
    for h in list(root.handlers):
        root.removeHandler(h)

    formatter = logging.Formatter(fmt=fmt, datefmt=datefmt)

    stream_handler = logging.StreamHandler(stream=sys.stdout)
    stream_handler.setFormatter(formatter)
    root.addHandler(stream_handler)

    if logfile is not None:
        logfile = Path(logfile)
        logfile.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(logfile, encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)

    root.setLevel(level)
