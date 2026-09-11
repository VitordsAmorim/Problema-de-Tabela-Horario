"""
timetable.utils.config_snapshot
===============================

Snapshot da configuracao usada em uma execucao experimental.

Para cada execucao do pipeline, salva em
``outputs/experimentos/<run_id>/config_snapshot.json`` um JSON com tudo
que afeta o resultado: argumentos do CLI, flags de execucao, parametros
de Tabu/ALNS, hash do commit git, status do working tree, versao do
Python, plataforma, e SHA-256 das instancias de entrada.

Esse arquivo torna a execucao 100% rastreavel: daqui a 6 meses, com o
JSON na mao e o commit hash, e possivel reconstituir o estado exato em
que a execucao rodou e reproduzir o experimento.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from importlib.metadata import distributions
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


def _git(args: List[str], raiz: Path) -> Optional[str]:
    """Executa um comando git, devolvendo stdout strip ou None se falhar."""
    try:
        out = subprocess.check_output(
            ["git", *args],
            cwd=str(raiz),
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        )
        return out.strip()
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return None


def _git_metadata(raiz: Path) -> Dict[str, Any]:
    """Coleta hash, branch, status do working tree e short_hash."""
    commit = _git(["rev-parse", "HEAD"], raiz)
    short = _git(["rev-parse", "--short", "HEAD"], raiz)
    branch = _git(["rev-parse", "--abbrev-ref", "HEAD"], raiz)
    porcelain = _git(["status", "--porcelain"], raiz)
    dirty = bool(porcelain) if porcelain is not None else None
    arquivos_modificados = [linha for linha in porcelain.splitlines() if linha] if porcelain else []
    return {
        "commit": commit,
        "commit_short": short,
        "branch": branch,
        "dirty": dirty,
        "arquivos_modificados": arquivos_modificados,
    }


def _sha256_arquivo(caminho: Path, chunk: int = 65536) -> Optional[str]:
    """Calcula SHA-256 de um arquivo. None se inexistente."""
    if not caminho.exists() or not caminho.is_file():
        return None
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        while True:
            data = f.read(chunk)
            if not data:
                break
            h.update(data)
    return h.hexdigest()


def _checksums_instancias(instancias: Iterable[Path]) -> Dict[str, Any]:
    """Para cada instancia, calcula tamanho + sha256."""
    out: Dict[str, Any] = {}
    for p in instancias:
        out[p.name] = {
            "caminho": str(p),
            "tamanho_bytes": p.stat().st_size if p.exists() else None,
            "sha256": _sha256_arquivo(p),
        }
    return out


def _serializar_args(args: argparse.Namespace) -> Dict[str, Any]:
    """Converte argparse.Namespace para dict, normalizando Path -> str."""
    raw = vars(args)
    out: Dict[str, Any] = {}
    for k, v in raw.items():
        if isinstance(v, Path):
            out[k] = str(v)
        else:
            out[k] = v
    return out


def criar_config_snapshot(
    *,
    run_id: str,
    seed: int,
    args: argparse.Namespace,
    raiz: Path,
    instancias: Iterable[Path],
    construtivos_a_executar: List[str],
    cli_constants: Dict[str, Any],
    solver_params: Optional[Dict[str, Any]] = None,
    pesos_soft: Optional[Dict[str, float]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Constroi o dicionario do snapshot. Nao escreve em disco: para gravar,
    use ``salvar_config_snapshot``.

    Parameters
    ----------
    run_id : str
        Identificador da execucao (ex.: "20260507_023600_123456_seed42").
    seed : int
        Seed efetivamente usada.
    args : argparse.Namespace
        Namespace devolvido pelo argparse do CLI.
    raiz : Path
        Raiz do projeto, usada para chamar git.
    instancias : Iterable[Path]
        Caminhos das instancias que serao executadas.
    construtivos_a_executar : List[str]
        Nomes dos construtivos ativos nesta execucao.
    cli_constants : Dict[str, Any]
        Snapshot das constantes module-level do cli.py
        (INSTANCIAS, VARIANTES_JANELAS, EXECUTAR_*, ENABLE_RUN_LOGS, etc.).
    solver_params : Dict[str, Any], optional
        PARAMETROS_TABU, PARAMETROS_ALNS, PARAMETROS_EXPLOSAO etc.
    pesos_soft : Dict[str, float], optional
        Pesos efetivos das soft constraints.
    extra : Dict[str, Any], optional
        Campos arbitrarios para incluir no snapshot.
    """
    fontes_raiz = Path(__file__).resolve().parents[2]
    fontes_sha256 = {
        p.relative_to(fontes_raiz).as_posix(): _sha256_arquivo(p)
        for p in sorted((fontes_raiz / "timetable").rglob("*.py"))
    }
    snapshot: Dict[str, Any] = {
        "run_id": run_id,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "seed": seed,
        "cli_args": _serializar_args(args),
        "construtivos_a_executar": list(construtivos_a_executar),
        "cli_constants": cli_constants,
        "solver_params": solver_params or {},
        "pesos_soft": pesos_soft or {},
        "instancias": _checksums_instancias(instancias),
        "git": _git_metadata(raiz),
        "fontes_sha256": fontes_sha256,
        "fontes_digest": hashlib.sha256(
            json.dumps(fontes_sha256, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "ambiente": {
            "python_version": sys.version,
            "python_implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "dependencias": dict(sorted(
                (d.metadata["Name"], d.version) for d in distributions() if d.metadata["Name"]
            )),
        },
    }
    if extra:
        snapshot["extra"] = extra
    return snapshot


def salvar_config_snapshot(
    snapshot: Dict[str, Any],
    caminho: Path,
) -> Path:
    """Persiste o snapshot em JSON formatado. Retorna o caminho efetivo."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        json.dumps(snapshot, indent=2, ensure_ascii=False, sort_keys=False),
        encoding="utf-8",
    )
    return caminho
