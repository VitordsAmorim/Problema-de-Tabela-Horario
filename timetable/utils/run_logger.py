from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


def _json_default(o: Any) -> Any:
    # is_dataclass() pode ser True para classe e instância.
    # asdict() só funciona para INSTÂNCIA.
    if is_dataclass(o) and not isinstance(o, type):
        return asdict(o)
    return str(o)


def gerar_run_id(seed: int) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")  # com microssegundos
    return f"{ts}_seed{seed}"


def _aplicar_retencao_por_quantidade(dir_runs: Path, max_runs: int) -> None:
    """
    Mantém apenas os max_runs arquivos mais recentes (por mtime).
    Ignora latest.json e arquivos que não terminem com .json.
    """
    if max_runs <= 0:
        return

    arquivos = [
        p for p in dir_runs.glob("*.json")
        if p.name != "latest.json"
    ]

    if len(arquivos) <= max_runs:
        return

    # Ordena por "modification time" (mais antigo primeiro)
    arquivos.sort(key=lambda p: p.stat().st_mtime)

    excesso = len(arquivos) - max_runs
    for p in arquivos[:excesso]:
        try:
            p.unlink()
        except OSError:
            pass


def salvar_run_summary(
    dir_logs: Path,
    run_id: str,
    payload: Dict[str, Any],
    enabled: bool = True,
    salvar_latest: bool = True,
    max_runs: int = 50,
) -> Path | None:
    """
    Salva um resumo da execução em JSON (1 arquivo por execução),
    com opção de desligar e retenção por quantidade.

    Returns:
        Caminho do arquivo salvo, ou None se enabled=False.
    """
    if not enabled:
        return None

    dir_runs = dir_logs / "runs"
    dir_runs.mkdir(parents=True, exist_ok=True)

    caminho = dir_runs / f"{run_id}.json"
    caminho.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default),
        encoding="utf-8",
    )

    if salvar_latest:
        latest = dir_runs / "latest.json"
        latest.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default),
            encoding="utf-8",
        )

    _aplicar_retencao_por_quantidade(dir_runs, max_runs=max_runs)

    return caminho
