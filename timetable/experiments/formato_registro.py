"""Transformações de grades e resumos ALNS, independentes do armazenamento."""

from __future__ import annotations

import copy
import statistics

from .persistencia import serializar_json, sha256_bytes

CAMPOS_DINAMICOS = {"run_id", "timestamp", "seed", "cli_args"}
DETALHES_COMPARACAO = {"mudancas", "ocorrencias_resolvidas", "ocorrencias_novas"}


def compactar_solucao(solucao: dict) -> dict:
    """Troca dicionários de alocações por colunas e linhas, preservando os demais campos."""
    compacta = copy.deepcopy(solucao)
    alocacoes = compacta.pop("alocacoes")
    colunas = sorted({nome for linha in alocacoes for nome in linha})
    if any(set(linha) != set(colunas) for linha in alocacoes):
        raise ValueError("Alocações com colunas inconsistentes")
    compacta["colunas"] = colunas
    compacta["linhas"] = [[linha[nome] for nome in colunas] for linha in alocacoes]
    return compacta


def expandir_solucao(solucao: dict) -> dict:
    """Reconstrói alocações da grade compacta após conferir suas dimensões."""
    expandida = copy.deepcopy(solucao)
    colunas = expandida.pop("colunas")
    linhas = expandida.pop("linhas")
    if len(colunas) != len(set(colunas)) or any(len(x) != len(colunas) for x in linhas):
        raise ValueError("Grade compacta com dimensões inconsistentes")
    expandida["alocacoes"] = [dict(zip(colunas, linha, strict=False)) for linha in linhas]
    return expandida


def metricas_trajetoria(registro: dict) -> dict:
    """Calcula antes do descarte as mesmas estatísticas usadas pelos pilotos.

    Os campos de remoções e pioras seguem as definições históricas. Para uma
    inicial incompleta, a pontuação anterior e o número inicial de faltantes
    também entram no cálculo; não se presume factibilidade da construção.
    """
    alns = registro.get("alns", {})
    if "trajetoria" not in alns:
        return copy.deepcopy(alns.get("metricas_trajetoria", {}))
    traj = alns["trajetoria"]
    n = len(traj.get("iteracoes", []))
    campos = (
        "fo_corrente",
        "n_aulas_inviaveis",
        "pontuacao_candidata",
        "aceito",
        "destroy_limit",
        "n_removidas",
        "n_inseridas",
    )
    if any(len(traj.get(c, [])) != n for c in campos):
        raise ValueError("Trajetória incompleta: não é seguro descartar suas séries")
    faltantes = registro["antes"]["solucao"]["nao_alocadas"]
    penalidade = registro.get("parametros_alns", {}).get("penalidade_nao_alocada", 0)
    anteriores = [registro["antes"]["avaliacao"]["objetivo"] + penalidade * faltantes]
    anteriores.extend(
        fo + penalidade * falta
        for fo, falta in zip(
            traj.get("fo_corrente", []), traj.get("n_aulas_inviaveis", []), strict=False
        )
    )
    pioras = [i for i in range(n * 4 // 5, n) if traj["pontuacao_candidata"][i] > anteriores[i]]
    return {
        "checkpoints": n,
        "remocoes_pedidas_media": statistics.mean(traj["destroy_limit"]) if n else None,
        "remocoes_efetivas_media": statistics.mean(traj["n_removidas"]) if n else None,
        "candidatas_incompletas": sum(
            antes + removidas - inseridas > 0
            for antes, removidas, inseridas in zip(
                [faltantes, *traj.get("n_aulas_inviaveis", [])[:-1]],
                traj.get("n_removidas", []),
                traj.get("n_inseridas", []),
                strict=False,
            )
        ),
        "pioras_cauda": len(pioras),
        "pioras_aceitas_cauda": sum(traj["aceito"][i] for i in pioras),
    }


def eventos_melhoria(registro: dict) -> list[dict]:
    """Extrai melhorias lexicográficas de factibilidade, faltantes e FO da trajetória."""
    traj = registro.get("alns", {}).get("trajetoria", {})
    n = len(traj.get("iteracoes", []))
    for nome in ("fo_best_global", "best_hard_ok", "n_faltantes_best"):
        if len(traj.get(nome, [])) != n:
            raise ValueError("Trajetória sem identidade das incumbentes")
    antes = registro["antes"]
    anterior = (
        not antes["avaliacao"]["hard_ok"],
        antes["solucao"]["nao_alocadas"],
        antes["avaliacao"]["objetivo"],
    )
    eventos = []
    for i, iteracao in enumerate(traj.get("iteracoes", [])):
        chave = (
            not traj["best_hard_ok"][i],
            traj["n_faltantes_best"][i],
            traj["fo_best_global"][i],
        )
        if chave < anterior:
            eventos.append(
                {
                    "iteracao": iteracao,
                    "objetivo": chave[2],
                    "hard_ok": not chave[0],
                    "nao_alocadas": chave[1],
                }
            )
        anterior = chave
    return eventos


def grupo_alns(registro: dict) -> str:
    """Identifica execuções comparáveis pela instância, inicial, parâmetros e procedência."""
    config = registro.get("configuracao", {})
    ambiente = config.get("ambiente", {})
    identidade = {
        "tipo": registro["tipo"],
        "instancia": registro["instancia_sha256"],
        "parametros": registro.get("parametros_alns"),
        "pesos": config.get("pesos_soft"),
        "fontes": config.get("fontes_digest"),
        "modelo": registro["construcao"].get("modelo_sha256"),
        "inicial": registro["construcao"]["arquivo_sha256"],
        "python": ambiente.get("python_version"),
        "lock": ambiente.get("lock_sha256"),
        "pythonhashseed": registro.get("pythonhashseed"),
        "protocolo": registro.get("protocolo"),
    }
    if registro.get("problema") == "itc2007_cbctt":
        identidade["problema"] = "itc2007_cbctt"
        identidade["codigo"] = config.get("codigo")
    return sha256_bytes(serializar_json(identidade))


def ranking_alns(registro: dict) -> tuple:
    """Prioriza resultados completos e factíveis antes de comparar faltantes e FO."""
    depois = registro["depois"]
    concluida = registro.get("execucao_status") == "concluida"
    elegivel = bool(
        concluida
        and registro.get("orcamento", {}).get("orcamento_completo")
        and depois["avaliacao"]["hard_ok"]
        and depois["solucao"]["nao_alocadas"] == 0
    )
    return (
        not elegivel,
        not depois["avaliacao"]["hard_ok"],
        depois["solucao"]["nao_alocadas"],
        depois["avaliacao"]["objetivo"],
        not concluida,
        registro["run_id"],
    )
