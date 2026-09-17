"""Validar a referencia projetada da instancia VIX_20251."""

from pathlib import Path

import validar_instancia_cc_20262 as base

ROOT = Path(__file__).resolve().parents[1]
base.INSTANCIA = ROOT / "data/instances/VIX_20251.txt"
base.REFERENCIA = ROOT / "data/pacotes_instancias/VIX_20251/referencia_ufes.csv"


if __name__ == "__main__":
    raise SystemExit(base.main())
