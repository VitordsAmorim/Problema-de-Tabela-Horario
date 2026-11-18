"""Proteções reais do Windows em processo isolado; não inicia campanhas."""

import ctypes
import os
import subprocess
import sys

import pytest

pytestmark = [pytest.mark.integracao, pytest.mark.skipif(os.name != "nt", reason="Windows")]


def test_job_encerra_descendente_ao_sair_do_coordenador(tmp_path):
    pid = tmp_path / "pid.txt"
    filho = (
        "import os, time; from pathlib import Path; "
        "from timetable.experiments.execucao_dedicada import vincular_worker; "
        f"vincular_worker(); Path({str(pid)!r}).write_text(str(os.getpid())); time.sleep(60)"
    )
    codigo = (
        "import subprocess, sys, time; from pathlib import Path; "
        "from timetable.experiments.execucao_dedicada import proteger_processos, impedir_suspensao; "
        "proteger_processos(); "
        f"p = subprocess.Popen([sys.executable, '-c', {filho!r}]); "
        "ctx = impedir_suspensao(); ctx.__enter__(); ctx.__exit__(None, None, None)\n"
        f"for _ in range(100):\n"
        f"    if Path({str(pid)!r}).exists(): break\n"
        "    time.sleep(0.1)\n"
        f"assert Path({str(pid)!r}).exists()\n"
    )
    subprocess.run([sys.executable, "-B", "-c", codigo], check=True, timeout=20)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(0x100000, False, int(pid.read_text()))
    if handle:
        try:
            assert kernel.WaitForSingleObject(handle, 5000) == 0
        finally:
            kernel.CloseHandle(handle)
    else:
        assert ctypes.get_last_error() == 87  # Processo já removido da tabela do SO.


@pytest.mark.parametrize("entrada", ["piloto", "worker", "target"])
def test_worker_sem_coordenador_recusa_antes_da_busca(monkeypatch, tmp_path, entrada):
    from timetable.experiments.comparacao import campanha, piloto, sintonia
    from timetable.experiments.execucao_dedicada import VARIAVEL_JOB

    monkeypatch.setenv(VARIAVEL_JOB, "Local\\Timetable-teste-coordenador-inexistente")
    with pytest.raises(RuntimeError, match="Coordenador ausente"):
        if entrada == "piloto":
            piloto.main()
        elif entrada == "worker":
            campanha.worker(tmp_path, "inexistente")
        else:
            sintonia.target([])


def test_suspensao_restaurada_apos_excecao(monkeypatch):
    from timetable.experiments import execucao_dedicada as modulo

    chamadas = []

    class Funcao:
        def __call__(self, estado):
            chamadas.append(estado)
            return 0x80000000

    class Kernel:
        SetThreadExecutionState = Funcao()

    monkeypatch.setattr(modulo.ctypes, "WinDLL", lambda *a, **kw: Kernel())
    with pytest.raises(RuntimeError):
        with modulo.impedir_suspensao():
            raise RuntimeError("interromper")
    assert chamadas == [0x80000001, 0x80000000]
