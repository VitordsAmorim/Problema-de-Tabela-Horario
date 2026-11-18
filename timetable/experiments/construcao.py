"""Etapa independente: executar os construtivos e persistir o melhor."""

from __future__ import annotations

import os
import platform
import random
import time
from datetime import datetime, timezone
from pathlib import Path

from timetable.experiments.artefatos import (
    assinatura_modelo,
    escrever_json,
    estado_solucao,
    sha256_arquivo,
)
from timetable.solver.construtivos.ufes.config import PARAMETROS_EXPLOSAO
from timetable.solver.construtivos.ufes.construtivo import construir_solucao

CONSTRUTIVOS = ("guloso_restricao_mrv_lcv", "aleatorio", "fo_gulosa_cpp", "fo_elite")


def caminho_inicial(raiz, instancia, diretorio=None):
    """Resolve o destino da melhor inicial na coleção escolhida para a instância."""
    from timetable.experiments.catalogo import caminho_output

    return caminho_output(
        Path(diretorio or Path(raiz) / "outputs/ufes/solucoes_construtivas/construtivos")
        / Path(instancia).stem
        / "melhor.json", raiz=Path(raiz)
    )


def preparar_construtivos(
    ctx,
    instancia,
    destino,
    *,
    seed=42,
    elite=0.5,
    construtivos=CONSTRUTIVOS,
    explosao=None,
    progresso=None,
    exclusivo=False,
):
    """Executa os construtivos e preserva a melhor grade com avaliação e procedência."""
    if not 0 < elite <= 1:
        raise ValueError("elite deve estar em (0,1]")
    if not construtivos or any(n not in CONSTRUTIVOS for n in construtivos):
        raise ValueError("Lista de construtivos vazia ou desconhecida")
    explosao = PARAMETROS_EXPLOSAO if explosao is None else explosao
    resultados, estados = {}, {}
    for nome in construtivos:
        inicio = time.perf_counter()
        resultado = construir_solucao(
            nome,
            ctx.problema,
            ctx.aulas,
            ctx.doms,
            cache=ctx.cache,
            avaliador=ctx.avaliador,
            rng=random.Random(seed),
            percentual_elite=elite,
            explosao_config=explosao,
        )
        estado = estado_solucao(resultado.solucao, ctx)
        erros = estado["avaliacao"]["violacoes_hard"]
        if any(not v.startswith("RF1: Aula não alocada:") for v in erros):
            raise RuntimeError(f"Construtivo {nome} violou regras duras: {erros}")
        estados[nome] = estado
        resultados[nome] = {
            **estado["avaliacao"],
            "nao_alocadas": estado["solucao"]["nao_alocadas"],
            "tempo_s": time.perf_counter() - inicio,
            "explosoes_tentadas": resultado.n_explosoes_tentadas,
            "explosoes_sucesso": resultado.n_explosoes_sucesso,
        }
        if progresso is not None:
            progresso(nome, resultados[nome])
    melhor_nome = min(
        resultados,
        key=lambda n: (
            not resultados[n]["hard_ok"],
            resultados[n]["nao_alocadas"],
            resultados[n]["objetivo"],
        ),
    )
    payload = {
        "tipo": "melhor_construtivo",
        "versao": 2,
        "criado_em": datetime.now(timezone.utc).isoformat(),
        "instancia": str(Path(instancia).resolve()),
        "instancia_sha256": sha256_arquivo(instancia),
        "modelo_sha256": assinatura_modelo(),
        "seed_construcao": seed,
        "python": platform.python_version(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "elite": elite,
        "explosao": explosao,
        "variante_janelas": ctx.avaliador.variante_janelas,
        "pesos_soft": ctx.pesos_soft,
        "perfil_pesos": ctx.perfil_pesos,
        "construtivo_escolhido": melhor_nome,
        "resultados_construtivos": {
            nome: {k: v for k, v in avaliacao.items() if k != "soft_detalhes"}
            for nome, avaliacao in resultados.items()
        },
        "melhor": estados[melhor_nome],
    }
    escrever_json(destino, payload, exclusivo=exclusivo, compacto=True)
    return payload
