"""Validação de planos antes de qualquer busca ou leitura de resultados finais."""

import math
import os
import platform
import re
from dataclasses import asdict
from pathlib import Path

from timetable.experiments.persistencia import serializar_json, sha256_bytes

ETAPAS = {
    "piloto": "treino",
    "sintonia": "treino",
    "selecao": "validacao",
    "avaliacao_final": "avaliacao_final",
}
PARTICOES = ("treino", "validacao", "avaliacao_final", "descritivo")


def identidade(valor: object) -> str:
    return sha256_bytes(serializar_json(valor))


def ambiente() -> dict:
    return {
        "python": platform.python_version(),
        "maquina": platform.node(),
        "plataforma": platform.platform(),
        "processador": platform.processor(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "cpu_logicas": os.cpu_count(),
        "lock_sha256": sha256_bytes(
            (Path(__file__).resolve().parents[3] / "requirements-lock.txt").read_bytes()
        ),
    }


def nome_seguro(valor: str) -> str:
    if not isinstance(valor, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", valor):
        raise ValueError(f"Identificador inválido: {valor!r}")
    return valor


def caminho(raiz: Path, relativo: str) -> Path:
    p = raiz / relativo
    if Path(relativo).is_absolute() or ".." in Path(relativo).parts:
        raise ValueError("Entradas devem usar caminhos relativos ao repositório")
    if not p.resolve().is_relative_to(raiz.resolve()):
        raise ValueError("Entrada fora do repositório")
    return p


def identidade_ud2(arquivo: Path) -> str:
    """Equivalência UD2 sob renomeação de salas; não é um teste geral de isomorfismo."""
    from timetable.problems.itc2007.cb_ctt import ler_instancia

    inst = ler_instancia(arquivo)
    return identidade(
        {
            "dias": inst.dias,
            "periodos": inst.periodos_por_dia,
            "disciplinas": {k: asdict(v) for k, v in inst.disciplinas.items()},
            "capacidades": sorted(s.capacidade for s in inst.salas.values()),
            "curriculos": sorted(sorted(g) for g in inst.curriculos.values()),
            "indisponibilidades": sorted(inst.indisponibilidades),
        }
    )


def validar_particoes(particoes: dict) -> None:
    if set(particoes) != set(PARTICOES):
        raise ValueError(f"Declare as quatro partições: {PARTICOES}")
    todos = [nome for grupo in PARTICOES for nome in particoes[grupo]]
    if len(todos) != len(set(todos)):
        raise ValueError("Uma instância não pode ocupar duas partições")
    for nome in todos:
        nome_seguro(nome)
    if not particoes["treino"]:
        raise ValueError("Treino vazio")


def validar_plano(plano: dict, raiz: Path, *, preservado: bool) -> dict:
    if plano.get("versao") != 1 or plano.get("problema") not in {"ufes", "itc2007_cbctt"}:
        raise ValueError("Versão ou problema do plano inválido")
    if plano.get("metodo") not in {"alns", "brkga"} or plano.get("etapa") not in ETAPAS:
        raise ValueError("Método ou etapa inválido")
    nome_seguro(plano["nome"])
    validar_particoes(plano["particoes"])
    grupo = ETAPAS[plano["etapa"]]
    nomes = plano["instancias"]
    if not nomes or len(nomes) != len(set(nomes)):
        raise ValueError("Declare instâncias únicas para a etapa")
    if set(nomes) - set(plano["particoes"][grupo]):
        raise ValueError(f'A etapa {plano["etapa"]} só admite a partição {grupo}')
    sementes = plano["sementes"]
    if (
        not sementes
        or any(type(s) is not int or s < 1 for s in sementes)
        or len(sementes) != len(set(sementes))
    ):
        raise ValueError("Sementes devem ser inteiros positivos únicos")
    if set(sementes) & set(plano.get("sementes_utilizadas", [])):
        raise ValueError("Seleção/avaliação requer sementes reservadas, sem reutilização")
    if (
        type(plano["parallel"]) is not int
        or plano["parallel"] < 1
        or not isinstance(plano["tempo_total_s"], (int, float))
        or not math.isfinite(plano["tempo_total_s"])
        or plano["tempo_total_s"] <= 0
    ):
        raise ValueError("Paralelismo ou orçamento inválido")
    if plano["etapa"] == "avaliacao_final" and plano["parallel"] != 1:
        raise ValueError("Comparação temporal final exige execução sequencial")
    if plano["etapa"] != "piloto" and not plano.get("particoes_aprovadas"):
        raise ValueError("Aprovar as partições antes de sintonia, seleção ou avaliação")
    if plano["etapa"] == "sintonia":
        ss = plano.get("seeds_irace", [])
        if (
            not ss
            or len(set(ss)) != len(ss)
            or any(type(s) is not int or s < 1 for s in ss)
            or type(plano.get("max_experiments")) is not int
            or plano["max_experiments"] < 1
        ):
            raise ValueError("Declare sementes irace independentes e max_experiments positivo")
        if len(plano["configuracoes"]) != 1:
            raise ValueError("Sintonia exige exatamente uma configuração de referência")
    cfgs = plano["configuracoes"]
    ids = [nome_seguro(c["id"]) for c in cfgs]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Configurações precisam de IDs únicos")
    from .adaptadores import parametros_canonicos

    if len({identidade(parametros_canonicos(plano, c)) for c in cfgs}) != len(cfgs):
        raise ValueError("Configurações repetidas: deduplique antes de preparar")
    if plano["etapa"] == "selecao" and not any(c.get("referencia") for c in cfgs):
        raise ValueError("Seleção exige configuração de referência")
    if plano["etapa"] == "avaliacao_final":
        if len(cfgs) != 1 or not plano.get("selecao_origem"):
            raise ValueError("Final exige uma configuração congelada e seleção de origem")
        if not plano.get("dados_aprovados"):
            raise ValueError("Dados finais precisam de aprovação científica explícita")
    if preservado and (
        platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0"
    ):
        raise ValueError("Campanhas exigem Python 3.11.9 e PYTHONHASHSEED=0")
    fontes = {}
    if plano["problema"] == "ufes":
        relativo = "config/ufes/pesos_soft.toml"
        fontes[relativo] = sha256_bytes((raiz / relativo).read_bytes())
    if plano["etapa"] == "sintonia":
        from .sintonia import arquivo_parametros

        arq = arquivo_parametros(plano)
        relativo = arq.relative_to(Path(__file__).resolve().parents[3]).as_posix()
        fontes[relativo] = sha256_bytes(arq.read_bytes())
    equivalencias = {}
    for particao in PARTICOES:
        for nome in plano["particoes"][particao]:
            entry = plano["entradas"][nome]
            arq = caminho(raiz, entry["arquivo"])
            fontes[entry["arquivo"]] = sha256_bytes(arq.read_bytes())
            chave = (
                identidade_ud2(arq)
                if plano["problema"] == "itc2007_cbctt"
                else fontes[entry["arquivo"]]
            )
            if particao != "descritivo":
                if chave in equivalencias:
                    anterior = equivalencias[chave]
                    declarada = (
                        plano["problema"] == "itc2007_cbctt"
                        and particao == "avaliacao_final"
                        and anterior in plano["particoes"]["treino"]
                        and {"treino": anterior, "avaliacao_final": nome}
                        in plano.get("equivalencias_declaradas", [])
                    )
                    if not declarada:
                        raise ValueError(f"Instâncias equivalentes: {anterior} e {nome}")
                else:
                    equivalencias[chave] = nome
    for nome in nomes:
        entry = plano["entradas"][nome]
        precisa_inicial = plano["metodo"] == "alns" or plano["problema"] == "ufes"
        if precisa_inicial:
            campo = "manifesto" if plano["problema"] == "itc2007_cbctt" else "inicial"
            arq = caminho(raiz, entry[campo])
            fontes[entry[campo]] = sha256_bytes(arq.read_bytes())
            if type(entry.get("seed_construcao")) is not int:
                raise ValueError("Declare a semente de construção separadamente")
        if plano["etapa"] == "avaliacao_final" and plano["metodo"] == "alns":
            if entry.get("maquina_construcao") != platform.node():
                raise ValueError("Tempo total final exige construção medida nesta máquina")
    return fontes


def conferir_fontes(fontes: dict, raiz: Path) -> None:
    for relativo, esperado in fontes.items():
        if sha256_bytes(caminho(raiz, relativo).read_bytes()) != esperado:
            raise ValueError(f"Entrada alterada desde a preparação: {relativo}")


def tarefas(plano: dict) -> list[dict]:
    """Alterna configurações por bloco para reduzir confundimento com a ordem."""
    import random

    if plano["etapa"] == "sintonia":
        return [
            {"id": f"rodada{i:02d}", "seed_irace": seed}
            for i, seed in enumerate(plano["seeds_irace"], 1)
        ]
    saida = []
    for s in plano["sementes"]:
        for nome in plano["instancias"]:
            ids = [c["id"] for c in plano["configuracoes"]]
            random.Random(f'{plano["nome"]}:{s}:{nome}').shuffle(ids)
            for cfg in ids:
                saida.append(
                    {
                        "id": f"{nome}__{cfg}__s{s}",
                        "instancia": nome,
                        "configuracao": cfg,
                        "seed": s,
                    }
                )
    return saida


def conferir_origem(plano: dict, codigo: dict) -> None:
    """Não aceitar alteração silenciosa da configuração entre seleção e avaliação."""
    import json

    if plano["etapa"] not in {"selecao", "avaliacao_final"}:
        return
    campo = "sintonia_origem" if plano["etapa"] == "selecao" else "selecao_origem"
    if campo not in plano:
        raise ValueError(f"Etapa exige procedência: {campo}")
    ref = plano[campo]
    pasta = Path(ref["pasta"])
    from timetable.experiments.revisoes import raiz_dados

    if not pasta.is_absolute():
        pasta = raiz_dados() / pasta
    m = json.loads((pasta / "manifesto.json").read_bytes())
    if (
        identidade({k: v for k, v in m.items() if k != "sha256"}) != m["sha256"]
        or m["sha256"] != ref["manifesto_sha256"]
        or m["codigo"] != codigo
    ):
        raise ValueError("Origem, manifesto ou revisão divergem da etapa anterior")
    anterior = m["plano"]
    for k in (
        "problema",
        "metodo",
        "particoes",
        "tempo_total_s",
        "horizonte_resfriamento_iteracoes",
        "equivalencias_declaradas",
    ):
        if plano.get(k) != anterior.get(k):
            raise ValueError(f"Protocolo alterado após a sintonia/seleção: {k}")
    from .adaptadores import parametros_canonicos

    if plano["etapa"] == "selecao":
        from .sintonia import coletar_elites

        esperadas, usadas = coletar_elites(pasta)
    else:
        from .analise import resumir

        resumo = resumir(pasta)
        if resumo["vencedor_sem_empate"] is None or identidade(resumo) != ref["resumo_sha256"]:
            raise ValueError("Resultado da seleção difere da configuração congelada")
        esperadas = [
            c for c in anterior["configuracoes"] if c["id"] == resumo["vencedor_sem_empate"]
        ]
        usadas = anterior.get("sementes_utilizadas", []) + anterior["sementes"]
    atuais = {identidade(parametros_canonicos(plano, c)) for c in plano["configuracoes"]}
    esperados = {identidade(parametros_canonicos(plano, c)) for c in esperadas}
    if atuais != esperados:
        raise ValueError("Configurações diferem das selecionadas na etapa anterior")
    if not set(usadas) <= set(plano.get("sementes_utilizadas", [])):
        raise ValueError("Histórico de sementes não pode ser reduzido")
