from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class SoftResult:
    nome: str
    penalidade: float
    breakdown: Dict[str, Any]  # detalhado (por curso/currículo/professor etc.)
