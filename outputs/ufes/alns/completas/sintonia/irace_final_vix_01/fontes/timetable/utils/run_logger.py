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


def salvar_run_summary(
    dir_logs: Path,
    nome_arquivo: str,
    payload: Dict[str, Any],
    enabled: bool = True,
) -> Path | None:
    """
    Salva um resumo da execução em JSON, com 1 arquivo por instância.

    Cada chamada SOBRESCREVE o arquivo correspondente: não há histórico
    de runs anteriores. O `run_id` da execução fica registrado dentro do
    próprio payload, para rastreabilidade.

    Parâmetros
    ----------
    dir_logs:
        Diretório base de logs (geralmente ``outputs/logs``).
        O JSON é salvo em ``dir_logs/runs/{nome_arquivo}.json``.
    nome_arquivo:
        Stem do arquivo (sem extensão). Tipicamente o nome da instância
        (ex.: ``"ALG_20232"``), resultando em ``ALG_20232.json``.
    payload:
        Dicionário a ser serializado em JSON.
    enabled:
        Se ``False``, a função não escreve nada e retorna ``None``.

    Returns
    -------
    Caminho do arquivo salvo, ou ``None`` se ``enabled=False``.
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
