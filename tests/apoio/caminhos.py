"""Entradas compartilhadas dos testes, independentes do carregamento do pytest."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DIR_INSTANCIAS = RAIZ / "data/instances/ufes"
INSTANCIA_TOY = DIR_INSTANCIAS / "toy_UFES.ctt"
