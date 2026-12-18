"""Persistência e identidade privadas da campanha UFES."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import signal
import subprocess
import tempfile
import time
from contextlib import contextmanager
from functools import cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "outputs"
TEMP = RAIZ / ".tmp"
PLANO = json.loads((RAIZ / "config/campanha.json").read_bytes())
REFERENCIAS = json.loads((RAIZ / "config/referencias.json").read_bytes())
METODOS = tuple(REFERENCIAS)
TOY = "toy_UFES"


def ambiente():
    for nome in list(os.environ):
        if nome.startswith("TIMETABLE_"):
            del os.environ[nome]
    os.environ.update(TIMETABLE_REPOSITORIO=str(RAIZ), PYTHONPATH=str(RAIZ),
                      PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
                      OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    binarios = RAIZ / ".venv" / ("Scripts" if os.name == "nt" else "bin")
    if binarios.is_dir():
        os.environ["PATH"] = str(binarios) + os.pathsep + os.environ["PATH"]
    lib = RAIZ / ".venv/R-library"
    if lib.is_dir():
        os.environ["R_LIBS_USER"] = str(lib)


def ler(p: Path):
    return json.loads(p.read_bytes())


def hash_arq(p: Path):
    with p.open("rb") as arq:
        return hashlib.file_digest(arq, "sha256").hexdigest()


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False,
                                     separators=(",", ":")).encode()).hexdigest()


def gravar(p: Path, dados):
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, mode="w", encoding="utf-8",
                                     delete=False, newline="\n") as arq:
        json.dump(dados, arq, ensure_ascii=False, sort_keys=True, indent=1, allow_nan=False)
        arq.flush()
        os.fsync(arq.fileno())
    os.replace(arq.name, p)


def conferir_pasta(p: Path):
    if not p.resolve().is_relative_to(RAIZ) or p.absolute() != p.resolve():
        raise ValueError(f"Caminho externo ou redirecionado: {p}")
    return p


@cache
def fontes():
    dirs = ("timetable", "data", "config", "manuais", "publicacao", "r")
    arquivos = [p for nome in dirs for p in (RAIZ / nome).rglob("*")
                if p.is_file() and "__pycache__" not in p.parts]
    arquivos.extend(p for p in RAIZ.iterdir() if p.suffix in {".py", ".sh", ".json", ".txt"}
                    and p.name != "integridade.json")
    return {p.relative_to(RAIZ).as_posix(): hash_arq(conferir_pasta(p))
            for p in sorted(arquivos)}


@cache
def codigo():
    manifesto = ler(RAIZ / "integridade.json")
    if manifesto != fontes():
        raise ValueError("A cópia diverge do manifesto de código e entradas da campanha.")
    return {"base_git": ler(RAIZ / "origem.json")["revisao_base"],
            "regra": "titular_primeiro_reserva_demais_v1", "sha256": digest(manifesto)}


def instancia(nome: str):
    if nome not in [TOY, *PLANO["treino"], *PLANO["reservadas"]]:
        raise ValueError(f"Instância fora do protocolo UFES: {nome}")
    return RAIZ / "data/instances/ufes" / (nome + (".ctt" if nome == TOY else ".txt"))


def identidade_host():
    from importlib.metadata import version
    from timetable.solver.brkga.compilar_api import conferir_binario

    return {"maquina": platform.node(), "sistema": platform.platform(),
            "python": platform.python_version(), "cpu": platform.processor(),
            "hashseed": os.environ.get("PYTHONHASHSEED"), "api": conferir_binario()[1]["sha256"],
            "pacotes": {n: version(n) for n in ("cplex", "docplex", "highspy", "numpy")}}


@contextmanager
def trancar(raiz):
    conferir_pasta(raiz).mkdir(parents=True, exist_ok=True)
    with (raiz / "campanha.lock").open("a+b") as f:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def produto(pasta, pedido, executar):
    """O recibo aponta para uma tentativa concluída. Falhas preservam o diagnóstico."""
    conferir_pasta(pasta)
    recibo = pasta / "concluido.json"
    chave = digest([codigo(), pedido])
    if recibo.exists():
        r = ler(recibo)
        if r["chave"] != chave or hash_arq(pasta / r["arquivo"]) != r["sha256"]:
            raise ValueError(f"Recibo ou resultado divergente: {recibo}")
        for nome, sha in r["evidencias"].items():
            if hash_arq(conferir_pasta(pasta / nome)) != sha:
                raise ValueError(f"Evidência ausente ou modificada: {pasta / nome}")
        return ler(pasta / r["arquivo"])
    pasta.mkdir(parents=True, exist_ok=True)
    tentativa = Path(tempfile.mkdtemp(prefix="exec_", dir=pasta))
    dados = executar(tentativa)
    resultado = tentativa / "resultado.json"
    gravar(resultado, dados)
    evidencias = {p.relative_to(pasta).as_posix(): hash_arq(p) for p in tentativa.rglob("*")
                  if p.is_file() and p.name in {"melhor.json", "colecao.sqlite3", "medicao.json"}}
    gravar(recibo, {"chave": chave, "evidencias": evidencias, "pedido": pedido, "arquivo": str(resultado.relative_to(pasta)),
                    "sha256": hash_arq(resultado)})
    return ler(resultado)


def vigiar(comando, *, prazo, cwd=RAIZ, log=None):
    restante = prazo - time.time()
    if restante <= 0:
        raise TimeoutError("Orçamento de parede esgotado.")
    p = subprocess.Popen(comando, cwd=cwd, stdout=log, stderr=subprocess.STDOUT if log else None,
                         start_new_session=(os.name != "nt"))
    try:
        if p.wait(timeout=restante) != 0:
            raise RuntimeError(f"Etapa falhou com código {p.returncode}: {comando[0]}")
    except BaseException:
        if p.poll() is None:
            if os.name == "nt":
                p.kill()
            else:
                os.killpg(p.pid, signal.SIGTERM)
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                if os.name != "nt":
                    os.killpg(p.pid, signal.SIGKILL)
                else:
                    p.kill()
                p.wait()
        raise
