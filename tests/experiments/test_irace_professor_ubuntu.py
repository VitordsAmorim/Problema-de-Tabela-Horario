"""Lançamento e encerramento do coordenador no Ubuntu sem acionar buscas."""

import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from tests.apoio.caminhos import RAIZ

pytestmark = pytest.mark.integracao
LANCADOR = Path("scripts/experimentos/irace_professor_ufes.sh")
ENTRADA_PYTHON = LANCADOR.with_name("rodar_irace.py")


def escrever_comando(path: Path, corpo: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/usr/bin/env bash\nset -eu\n" + corpo, encoding="utf-8", newline="\n")
    path.chmod(0o755)


@pytest.fixture
def bash():
    bash = shutil.which("bash")
    if os.name == "nt" and (git := shutil.which("git")):
        candidato = Path(git).parents[1] / "bin/bash.exe"
        if candidato.is_file():
            bash = str(candidato)
    if not bash:
        pytest.skip("Exige Bash")
    return bash


@pytest.fixture
def repositorio(tmp_path):
    raiz = tmp_path / "pasta do professor"
    (raiz / LANCADOR).parent.mkdir(parents=True)
    shutil.copyfile(RAIZ / LANCADOR, raiz / LANCADOR)
    shutil.copyfile(RAIZ / ENTRADA_PYTHON, raiz / ENTRADA_PYTHON)
    (raiz / ".venv/R-library").mkdir(parents=True)
    return raiz


@pytest.mark.parametrize("modo", ["--systemd", "--docker", "--terminal", "auto"])
@pytest.mark.parametrize("etapa", ["conferir", "executar", "status", "empacotar"])
def test_lancador_ubuntu_preserva_ambiente_e_propaga_retorno(bash, repositorio, etapa, modo):
    raiz = repositorio
    escrever_comando(raiz / ".venv/bin/python", """
[[ "$1 $2 $3" == "-B -m timetable.experiments.irace_professor" ]]
[[ "$5" == --rscript && "$6" == "/R do professor/bin/Rscript" ]]
[[ "$PWD" == "$TIMETABLE_REPOSITORIO" && "$PWD" == "$PYTHONPATH" ]]
[[ "$PYTHONHASHSEED" == 0 && "$OMP_NUM_THREADS" == 1 && "$MKL_NUM_THREADS" == 1 ]]
[[ "$OPENBLAS_NUM_THREADS" == 1 && "$NUMEXPR_NUM_THREADS" == 1 && "$PYTHONUTF8" == 1 ]]
[[ "$R_LIBS_USER" == "$PWD/.venv/R-library" && -z ${TIMETABLE_CODIGO_JSON:-} ]]
if [[ ${SUPERVISOR_TESTE:-} == tini ]]; then
    [[ "$TIMETABLE_PROFESSOR_TINI" == 1 && -z ${TIMETABLE_PROFESSOR_SYSTEMD:-} ]]
elif [[ ${SUPERVISOR_TESTE:-} == systemd ]]; then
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
export SUPERVISOR_TESTE=systemd
echo systemd
exec "$@"
""")
    escrever_comando(raiz / "bin/tini", """
[[ "$1 $2 $3" == "-s -g --" ]]
shift 3
export SUPERVISOR_TESTE=tini
echo tini
exec "$@"
""")
    argumentos = [] if modo == "auto" else [modo]
    proc = subprocess.run(
        [bash, "-c", 'export PATH="$PWD/bin:$PATH"; exec bash "$@"', "teste",
         LANCADOR.as_posix(), etapa, *argumentos], cwd=raiz, stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True, timeout=20, env=dict(os.environ, TT_RSCRIPT="/R do professor/bin/Rscript",
                                        TIMETABLE_CODIGO_JSON="revisao_anterior"),
    )
    assert proc.returncode == 17, proc.stderr
    supervisor = "systemd" if modo == "--systemd" else "tini"
    if modo == "auto":
        container = Path("/.dockerenv").is_file() or Path("/run/.containerenv").is_file()
        supervisor = "tini" if container else "systemd"
    esperado = [supervisor, etapa] if etapa in {"executar", "conferir"} else [etapa]
    assert proc.stdout.splitlines() == esperado


@pytest.mark.skipif(
    sys.platform != "linux" or not shutil.which("tini"), reason="Exige Linux e tini"
)
@pytest.mark.parametrize("sinal", [signal.SIGTERM, signal.SIGINT])
def test_tini_encerra_worker_que_ignora_ctrl_c(repositorio, sinal):
    (repositorio / "grupo.py").write_text("""
import os
import signal
import sys
from subprocess import Popen

signal.alarm(10)
if sys.argv[1] == "worker":
    def terminar(sinal, quadro):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        print("worker recebeu TERM", flush=True)
        raise SystemExit(0)
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, terminar)
    print("worker pronto", flush=True)
    signal.pause()
else:
    sys.path.insert(0, os.environ["FONTES_TESTE"])
    from timetable.experiments.irace_professor import interromper_grupo_tini
    assert os.getpgrp() == os.getpid()
    signal.signal(signal.SIGINT, interromper_grupo_tini)
    signal.signal(signal.SIGTERM, interromper_grupo_tini)
    Popen([sys.executable, __file__, "worker"])
    signal.pause()
""", encoding="utf-8")
    escrever_comando(repositorio / ".venv/bin/python", 'exec "$PYTHON_TESTE" grupo.py coordenador')
    with subprocess.Popen(
        [sys.executable, ENTRADA_PYTHON.as_posix()], cwd=repositorio,
        env=dict(os.environ, PYTHON_TESTE=sys.executable, FONTES_TESTE=str(RAIZ)),
        start_new_session=True, stdout=subprocess.PIPE, text=True,
    ) as processo:
        try:
            assert processo.stdout.readline() == "worker pronto\n"
            processo.send_signal(sinal)
            saida, _ = processo.communicate(timeout=5)
            assert processo.returncode == 128 + sinal
            assert "worker recebeu TERM" in saida
        finally:
            if processo.poll() is None:
                processo.kill()
