from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class RelocateResult:
    """
    Resultado de uma tentativa de relocate (mover uma aula para outro periodo/recurso).

    Centralizado aqui para evitar definições duplicadas em relocate.py e busca_local.py.
    """

    ok: bool
    motivo: Optional[str] = None
