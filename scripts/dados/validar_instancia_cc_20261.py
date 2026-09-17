"""Validar a referência projetada da instância VIX_20261."""

from __future__ import annotations

from pathlib import Path

import validar_instancia_cc_20262 as base

ROOT = Path(__file__).resolve().parents[2]
base.INSTANCIA = ROOT / "data/instances/ufes/VIX_20261.txt"
base.REFERENCIA = ROOT / "data/pacotes_instancias/ufes/VIX_20261/referencia_ufes.csv"


if __name__ == "__main__":
    raise SystemExit(base.main())
