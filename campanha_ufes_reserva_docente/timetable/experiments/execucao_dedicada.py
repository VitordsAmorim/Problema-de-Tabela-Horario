"""Proteções Windows para o coordenador de uma campanha dedicada."""

import ctypes
import os
from contextlib import contextmanager
from ctypes import wintypes
from threading import Thread
from typing import Iterator

_JOB = None
_VIGIA = None
VARIAVEL_JOB = "TIMETABLE_JOB_SEQUENCIA"


def _criacao_processo(kernel, processo) -> int:
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE, *([ctypes.c_void_p] * 4)]
    tempos = [ctypes.c_ulonglong() for _ in range(4)]
    if not kernel.GetProcessTimes(processo, *(ctypes.byref(t) for t in tempos)):
        raise ctypes.WinError(ctypes.get_last_error())
    return tempos[0].value


def proteger_processos() -> None:
    """Vincula os descendentes ao coordenador; fechar a janela encerra sua árvore."""
    global _JOB
    if os.name != "nt":
        raise RuntimeError("A sequência dedicada exige Windows")
    if _JOB is not None:
        return

    class Limites(ctypes.Structure):
        _fields_ = [("tempo_processo", ctypes.c_longlong), ("tempo_job", ctypes.c_longlong),
                    ("flags", wintypes.DWORD), ("min_memoria", ctypes.c_size_t),
                    ("max_memoria", ctypes.c_size_t), ("processos", wintypes.DWORD),
                    ("afinidade", ctypes.c_size_t), ("prioridade", wintypes.DWORD),
                    ("escalonamento", wintypes.DWORD)]

    class LimitesEstendidos(ctypes.Structure):
        _fields_ = [("basicos", Limites), ("io", ctypes.c_ulonglong * 6),
                    ("memoria_processo", ctypes.c_size_t), ("memoria_job", ctypes.c_size_t),
                    ("pico_processo", ctypes.c_size_t), ("pico_job", ctypes.c_size_t)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int,
                                              ctypes.c_void_p, wintypes.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    limites = LimitesEstendidos()
    limites.basicos.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not kernel.SetInformationJobObject(job, 9, ctypes.byref(limites), ctypes.sizeof(limites)):
        erro = ctypes.get_last_error()
        kernel.CloseHandle(job)
        raise ctypes.WinError(erro)
    if not kernel.AssignProcessToJobObject(job, kernel.GetCurrentProcess()):
        erro = ctypes.get_last_error()
        kernel.CloseHandle(job)
        raise ctypes.WinError(erro)
    # Intencionalmente aberto até o SO encerrar este processo. Fechá-lo aqui também
    # encerraria o próprio coordenador; nenhum filho herda este handle.
    _JOB = job
    criacao = _criacao_processo(kernel, kernel.GetCurrentProcess())
    os.environ[VARIAVEL_JOB] = f"{os.getpid()}:{criacao}"


def vincular_worker() -> None:
    """Python Store cria outro Job: vigiar o coordenador pelo handle real, sem polling."""
    global _VIGIA
    identidade = os.environ.get(VARIAVEL_JOB)
    if not identidade or _VIGIA is not None:
        return
    if os.name != "nt":
        raise RuntimeError("Grupo de campanha Windows recebido em outro sistema")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    try:
        pid, criacao = map(int, identidade.split(":"))
    except ValueError:
        raise RuntimeError("Coordenador ausente ou identidade inválida") from None
    processo = kernel.OpenProcess(0x100000 | 0x1000, False, pid)
    if not processo:
        raise RuntimeError("Coordenador ausente; recusar worker órfão")
    try:
        if (_criacao_processo(kernel, processo) != criacao
                or kernel.WaitForSingleObject(processo, 0) != 258):
            raise RuntimeError("Coordenador ausente ou PID reutilizado; recusar worker órfão")
    except BaseException:
        kernel.CloseHandle(processo)
        raise

    def vigiar() -> None:
        try:
            kernel.WaitForSingleObject(processo, 0xFFFFFFFF)
        finally:
            kernel.CloseHandle(processo)
        # Não há conclusão publicada: a tentativa interrompida permanece recuperável.
        os._exit(130)

    _VIGIA = Thread(target=vigiar, name="coordenador_campanha", daemon=True)
    _VIGIA.start()


@contextmanager
def impedir_suspensao() -> Iterator[None]:
    """Mantém o sistema ativo só durante a execução, sem alterar o plano de energia."""
    if os.name != "nt":
        raise RuntimeError("Prevenção de suspensão exige Windows")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.SetThreadExecutionState.argtypes = [wintypes.DWORD]
    kernel.SetThreadExecutionState.restype = wintypes.DWORD
    anterior = kernel.SetThreadExecutionState(0x80000001)
    if not anterior:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        kernel.SetThreadExecutionState(anterior)
