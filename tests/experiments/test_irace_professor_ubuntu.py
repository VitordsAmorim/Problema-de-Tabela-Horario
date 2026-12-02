"""Contrato Bash do professor com coordenador e supervisor simulados, sem buscas."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.apoio.caminhos import RAIZ

pytestmark = pytest.mark.integracao
LANCADOR = Path("scripts/experimentos/irace_professor_ufes.sh")


def escrever_comando(path: Path, corpo: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/usr/bin/env bash\nset -eu\n" + corpo, encoding="utf-8", newline="\n")
    path.chmod(0o755)


@pytest.mark.parametrize("etapa", ["conferir", "executar", "status", "empacotar"])
def test_lancador_ubuntu_preserva_ambiente_e_propaga_retorno(tmp_path, etapa):
    bash = shutil.which("bash")
    if os.name == "nt" and (git := shutil.which("git")):
        candidato = Path(git).parents[1] / "bin/bash.exe"
        if candidato.is_file():
            bash = str(candidato)
    if not bash:
        pytest.skip("Exige Bash")
    raiz = tmp_path / "pasta do professor"
    (raiz / LANCADOR).parent.mkdir(parents=True)
    shutil.copyfile(RAIZ / LANCADOR, raiz / LANCADOR)
    (raiz / ".venv/R-library").mkdir(parents=True)
    escrever_comando(raiz / ".venv/bin/python", """
[[ "$1 $2 $3" == "-B -m timetable.experiments.irace_professor" ]]
[[ "$5" == --rscript && "$6" == "/R do professor/bin/Rscript" ]]
[[ "$PWD" == "$TIMETABLE_REPOSITORIO" && "$PWD" == "$PYTHONPATH" ]]
[[ "$PYTHONHASHSEED" == 0 && "$OMP_NUM_THREADS" == 1 && "$MKL_NUM_THREADS" == 1 ]]
[[ "$OPENBLAS_NUM_THREADS" == 1 && "$NUMEXPR_NUM_THREADS" == 1 && "$PYTHONUTF8" == 1 ]]
[[ "$R_LIBS_USER" == "$PWD/.venv/R-library" && -z ${TIMETABLE_CODIGO_JSON:-} ]]
if [[ "$4" == executar || "$4" == conferir ]]; then
    [[ "$INVOCATION_ID" == teste && "$TIMETABLE_PROFESSOR_SYSTEMD" == 1 ]]
fi
echo "$4"
exit 17
""")
    escrever_comando(raiz / "bin/systemd-run", """
[[ " $* " == *" --property=KillMode=control-group "* ]]
while [[ "$1" != -- ]]; do shift; done
shift
[[ "$1" == /usr/bin/systemd-inhibit && "$2" == --what=sleep:idle && "$3" == --mode=block ]]
shift 4
export INVOCATION_ID=teste
echo supervisor
exec "$@"
""")
    proc = subprocess.run(
        [bash, "-c", 'export PATH="$PWD/bin:$PATH"; bash "$1" "$2"', "teste",
         LANCADOR.as_posix(), etapa], cwd=raiz, stdin=subprocess.DEVNULL, capture_output=True,
        text=True, timeout=20, env=dict(os.environ, TT_RSCRIPT="/R do professor/bin/Rscript",
                                        TIMETABLE_CODIGO_JSON="revisao_anterior"),
    )
    assert proc.returncode == 17, proc.stderr
    assert proc.stdout.splitlines() == (
        ["supervisor", etapa] if etapa in {"executar", "conferir"} else [etapa]
    )
