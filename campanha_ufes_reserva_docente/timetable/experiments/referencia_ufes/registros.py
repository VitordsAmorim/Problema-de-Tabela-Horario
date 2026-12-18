"""Localização e restauração de resultados ALNS para a comparação institucional."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from timetable.experiments.artefatos import (
    assinatura_modelo_compativel,
    restaurar_solucao,
    sha256_arquivo,
)
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.solucao import Solucao


def localizar_resultado_alns(instancia: Path, diretorio: Path | None = None) -> Path:
    from timetable.experiments.armazenamento import caminho_teste
    from timetable.experiments.registros import ler_registro, listar_registros

    raiz = Path(__file__).resolve().parents[3]
    bases = (
        [diretorio]
        if diretorio is not None
        else [
            caminho_teste(raiz, "alns") / "atual/resultados" / instancia.stem,
            raiz / "outputs/acervo/ufes/derivados/execucoes" / instancia.stem,
        ]
    )
    candidatos = []
    paths = set()
    for base in bases:
        paths.update(base.glob("*.json"))
        paths.update(p for p in listar_registros(base.parent) if p.parent == base)
    for path in paths:
        try:
            payload = ler_registro(path)
        except (OSError, json.JSONDecodeError):
            continue
        if (
            payload.get("tipo") == "execucao_alns"
            and payload.get("execucao_status") == "concluida"
            and payload.get("status") == "admissivel"
            and payload.get("instancia_sha256") == sha256_arquivo(instancia)
            and assinatura_modelo_compativel(payload.get("construcao", {}).get("modelo_sha256"))
        ):
            fisico = path if path.exists() else path.parent.parent / "colecao.sqlite3"
            candidatos.append((fisico.stat().st_mtime_ns, path))
    if not candidatos:
        raise FileNotFoundError(
            f"Nenhuma execução ALNS concluída e compatível encontrada em {bases}. "
            "Execute uma avaliação com o modelo atual ou informe o diretório do resultado."
        )
    return max(candidatos)[1]


def carregar_solucao_alns(path: Path, instancia: Path, ctx) -> tuple[Solucao, dict[str, Any]]:
    from timetable.experiments.registros import ler_registro

    payload = ler_registro(path)
    if not assinatura_modelo_compativel(payload.get("construcao", {}).get("modelo_sha256")):
        raise ValueError("Modelo do resultado ALNS diferente do avaliador atual")
    if payload.get("instancia_sha256") != sha256_arquivo(instancia):
        raise ValueError("O resultado ALNS foi gerado para outra versão da instância")
    configuracao = payload.get("configuracao", {})
    if configuracao.get("pesos_soft") != ctx.pesos_soft:
        raise ValueError("Os pesos do resultado ALNS diferem do perfil operacional atual")
    solucao = restaurar_solucao(payload["depois"]["solucao"], ctx)
    vincular_professores_fixos(solucao, ctx.aulas)
    atual = ctx.avaliador.avaliar(solucao)
    gravada = payload["depois"]["avaliacao"]
    if atual.hard_ok != gravada["hard_ok"] or atual.soft_custos != gravada["soft_custos"]:
        raise ValueError("A avaliação ALNS recalculada difere daquela salva na execução")
    return solucao, payload
