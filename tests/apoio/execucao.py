"""Subprocesso da CLI com o mesmo Python e ambiente experimental explícito."""
import os
import subprocess
import sys


def cli(repo, *args, ok=True):
    env = {**os.environ, 'PYTHONHASHSEED': '0', 'PYTHONUTF8': '1'}
    env.pop('TIMETABLE_CODIGO_JSON', None)
    env.pop('TIMETABLE_REPOSITORIO', None)
    proc = subprocess.run([sys.executable, '-m', 'timetable.cli', *map(str, args)], cwd=repo,
                          env=env, capture_output=True, text=True, encoding='utf-8', timeout=90)
    if ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    return proc
