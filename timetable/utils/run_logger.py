"""Gera identificadores e resumos JSON substituíveis de execução."""
from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


def _json_default(o: Any) -> Any:
    # is_dataclass() pode ser True para classe e instância.
    # asdict() só funciona para INSTÂNCIA.
    """Converte instâncias dataclass em campos e outros objetos em texto para o JSON."""
    if is_dataclass(o) and not isinstance(o, type):
        return asdict(o)
    return str(o)


def gerar_run_id(seed: int) -> str:
    """Combina horário local com microssegundos e semente para identificar uma execução."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")  # com microssegundos
    return f"{ts}_seed{seed}"


def salvar_run_summary(
    dir_logs: Path,
    nome_arquivo: str,
    payload: Dict[str, Any],
    enabled: bool = True,
) -> Path | None:
    """Salva um resumo substituível; não preserva o histórico de execuções.

    Args:
        dir_logs: Base do destino ``runs/{nome_arquivo}.json``.
        nome_arquivo: Nome sem extensão, geralmente a instância.
        payload: Dados da execução; incluir o run_id para rastreabilidade.
        enabled: Se False, não grava nada.

    Returns:
        Caminho gravado, ou None quando a gravação está desabilitada.
    """
    if not enabled:
        return None

    dir_runs = dir_logs / "runs"
    dir_runs.mkdir(parents=True, exist_ok=True)

    caminho = dir_runs / f"{nome_arquivo}.json"
    caminho.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default),
        encoding="utf-8",
    )
    return caminho
