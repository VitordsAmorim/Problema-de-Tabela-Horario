"""Preservação integral do legado, sem certificar resultados nem corrigir seus metadados."""

from __future__ import annotations

import platform
from datetime import datetime, timezone
from pathlib import Path

from timetable.experiments.fechamento import arquivos, inventario, ler
from timetable.experiments.fechamento_adicional import csv_bytes


def conferir_inatividade(pasta: Path, *, processos_conferidos: bool = False) -> list[dict]:
    """Recusa locks e atividade; um estado órfão exige PID local comprovadamente morto."""
    from timetable.experiments.irace_campanha import _processo_ativo

    orfaos = []
    for path in arquivos(pasta):
        relativo = path.relative_to(pasta)
        if "fontes" in relativo.parts:
            continue
        if path.name == "em_uso.lock":
            raise ValueError(f"Experimento em uso; confira o lock antes de arquivar: {relativo}")
        if path.name == "colecao.sqlite3":
            from .irace_colecao import metadado_existe

            path = path.parent / "execucao.json"
            if not metadado_existe(path):
                continue
            relativo = path.relative_to(pasta)
        if path.name not in {"execucao.json", "estado.json"}:
            continue
        registro = ler(path)
        estados = [registro, *registro.get("tarefas", {}).values()]
        ativos = [r for r in estados if r.get("estado") in {"em_execucao", "em_andamento"}]
        for ativo in ativos:
            if not processos_conferidos:
                raise ValueError(f"Estado ativo em {relativo}; fechamento recusado.")
            if str(ativo.get("host", "")).casefold() != platform.node().casefold():
                raise ValueError(f"Atividade de outro host ou sem host verificável: {relativo}")
            pids = [ativo.get("pid"), ativo.get("worker_pid")]
            pids = [pid for pid in pids if pid is not None]
            if not pids or any(_processo_ativo(int(pid)) for pid in pids):
                raise ValueError(f"Processo ativo ou sem PID verificável: {relativo}")
            orfaos.append({"arquivo": relativo.as_posix(), "registro": ativo})
    return orfaos


def descrever_historico(pasta: Path, motivo: str, *, processos_conferidos: bool) -> tuple[dict, bytes]:
    """Inventaria os bytes presentes; divergências antigas ficam explícitas no novo pacote."""
    if not motivo.strip() or not processos_conferidos:
        raise ValueError("Acervo histórico exige motivo e --processos-conferidos.")
    orfaos = conferir_inatividade(pasta, processos_conferidos=True)
    presentes = inventario(pasta)
    divergencias = []
    for nome in ("manifesto.json", "plano.json"):
        if nome not in presentes:
            continue
        registro = ler(pasta / nome)
        for relativo, esperado in registro.get("hashes", {}).items():
            atual = presentes.get(f"fontes/{relativo}")
            if atual != esperado:
                divergencias.append({"manifesto": nome, "arquivo": f"fontes/{relativo}",
                                     "esperado": esperado, "encontrado": atual})
    meta = {
        "tipo": "historico", "estado": "preservada_sem_certificacao", "rodadas": 0,
        "motivo": motivo, "reavaliacao": "integridade dos bytes presentes; sem validação científica",
        "conferido_em": datetime.now(timezone.utc).isoformat(), "host": platform.node(),
        "processos_conferidos": True, "estados_orfaos_preservados": orfaos,
        "divergencias_fontes": divergencias,
    }
    resumo = csv_bytes([{
        "campanha": pasta.name, "estado": meta["estado"], "motivo": motivo,
        "arquivos_originais": len(presentes), "divergencias_fontes": len(divergencias),
        "estados_orfaos": len(orfaos),
    }])
    return meta, resumo
