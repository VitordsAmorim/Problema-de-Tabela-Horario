"""Janela de tempo da sequência UFES, compartilhada pelo coordenador e pelos targets."""

from datetime import datetime, timedelta, timezone


class PrazoAtingido(RuntimeError):
    """Acabou o período destinado a novas avaliações."""


def janela(inicio: datetime) -> dict:
    fim = inicio + timedelta(days=14)
    return {"inicio_utc": inicio.isoformat(), "fim_utc": fim.isoformat(),
            "limite_buscas_utc": (fim - timedelta(hours=6)).isoformat()}


def conferir_prazo(periodo: dict) -> None:
    if datetime.now(timezone.utc) >= datetime.fromisoformat(periodo["limite_buscas_utc"]):
        raise PrazoAtingido("Janela para novas buscas encerrada. Preparar a entrega parcial.")
