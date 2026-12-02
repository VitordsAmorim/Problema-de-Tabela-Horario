"""Subprocesso da CLI com o mesmo Python e ambiente experimental explícito."""
import os
import shutil
import subprocess
import sys
from pathlib import Path


def preparar_api_brkga(repo: Path) -> None:
    """Disponibiliza no checkout de teste a mesma compilação nativa verificada."""
    from timetable.solver.brkga.compilar_api import conferir_binario

    binario, _ = conferir_binario()
    destino = repo / ".tmp/brkga_api"
    destino.mkdir(parents=True, exist_ok=True)
    for arquivo in (binario, binario.parent / "compilacao.json"):
        shutil.copy2(arquivo, destino / arquivo.name)


def cli(repo, *args, ok=True):
    env = {**os.environ, 'PYTHONHASHSEED': '0', 'PYTHONUTF8': '1'}
    env.pop('TIMETABLE_CODIGO_JSON', None)
    env.pop('TIMETABLE_REPOSITORIO', None)
    proc = subprocess.run([sys.executable, '-m', 'timetable.cli', *map(str, args)], cwd=repo,
                          env=env, capture_output=True, text=True, encoding='utf-8', timeout=90)
    if ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    return proc
