"""Validação de planos antes de qualquer busca ou leitura de resultados finais."""

import math
import os
import platform
import re
import tomllib
from dataclasses import asdict
from pathlib import Path

from timetable.experiments.persistencia import serializar_json, sha256_bytes

ETAPAS = {
    "execucao_congelada": "descritivo",
    "piloto": "treino",
    "sintonia": "treino",
    "selecao": "validacao",
    "avaliacao_final": "avaliacao_final",
    "controle_referencia": "avaliacao_final",
}
ETAPAS_FINAIS = {"avaliacao_final", "controle_referencia"}
PARTICOES = ("treino", "validacao", "avaliacao_final", "descritivo")
PROTOCOLO_ITC_ICCSA = "config/itc2007/cb_ctt/protocolo_iccsa.toml"


def protocolo_itc_iccsa(raiz: Path) -> tuple[dict, int]:
    dados = tomllib.loads((raiz / PROTOCOLO_ITC_ICCSA).read_text(encoding="utf-8"))
    grupos = {"treino": dados["treino"], "validacao": [],
              "avaliacao_final": dados["avaliacao_final"], "descritivo": []}
    return grupos, dados["tempo_total_s"]


def identidade(valor: object) -> str:
    return sha256_bytes(serializar_json(valor))


def assinatura_lock(arquivo: Path) -> str:
    """Hash LF do lock textual, igual no checkout Windows e no git archive."""
    return sha256_bytes(arquivo.read_bytes().replace(b"\r\n", b"\n"))


def ambiente() -> dict:
    return {
        "python": platform.python_version(),
        "maquina": platform.node(),
        "plataforma": platform.platform(),
        "processador": platform.processor(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "cpu_logicas": os.cpu_count(),
        "lock_sha256": assinatura_lock(
            Path(__file__).resolve().parents[3] / "requirements-lock.txt"
        ),
        "lock_serializacao": "lf_v1",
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


def conferir_protocolo_ativo(plano: dict) -> None:
    if plano.get("etapa") == "ablacao":
        raise ValueError("Plano de ablação desativado, somente para consulta")
    if plano.get("espaco_parametros") == "alns_ufes_selecao":
        raise ValueError("Espaço histórico de seleção disponível somente para consulta")


def validar_plano(
    plano: dict, raiz: Path, *, preservado: bool, conferir_iniciais: bool = True
) -> dict:
    if plano.get("versao") != 1 or plano.get("problema") not in {"ufes", "itc2007_cbctt"}:
        raise ValueError("Versão ou problema do plano inválido")
    conferir_protocolo_ativo(plano)
    if "avaliacao_ufes" in plano and (
        plano["problema"] != "ufes" or plano["etapa"] not in ETAPAS_FINAIS
        or plano["avaliacao_ufes"] not in ("prospectiva", "independente")
    ):
        raise ValueError("Modalidade de avaliação reservada às etapas finais UFES")
    if plano.get("metodo") not in {"alns", "brkga"} or plano.get("etapa") not in ETAPAS:
        raise ValueError("Método ou etapa inválido")
    from .motor_brkga import conferir_motor

    conferir_motor(plano, binario=preservado)
    nome_seguro(plano["nome"])
    validar_particoes(plano["particoes"])
    if plano.get("protocolo_iccsa"):
        grupos, tempo = protocolo_itc_iccsa(raiz)
        if (plano["problema"] != "itc2007_cbctt" or plano["particoes"] != grupos
                or plano.get("escopo_selecao") != "treino" or plano["tempo_total_s"] != tempo):
            raise ValueError("Plano diverge das partições, seleção ou prazo do ITC ICCSA")
    if plano["problema"] == "ufes":
        from .exposicao import TREINO_UFES, protocolo_ufes

        if (raiz / "config/ufes/protocolo.toml").exists():
            vigente = protocolo_ufes(raiz)
            if set(plano["particoes"]["treino"]) & set(vigente["avaliacao_final"]):
                raise ValueError("Teste reservado UFES não pode participar de treino ou piloto")
        if preservado and set(plano["particoes"]["treino"]) - set(TREINO_UFES):
            raise ValueError("Campanhas UFES usam somente instâncias de treino do protocolo vigente")
    grupo = ETAPAS[plano["etapa"]]
    if plano["etapa"] == "selecao" and plano.get("escopo_selecao") == "treino":
        if plano["problema"] != "ufes" and not plano.get("protocolo_iccsa"):
            raise ValueError("Seleção no treino exige protocolo UFES ou ITC ICCSA")
        grupo = "treino"
    nomes = plano["instancias"]
    if not nomes or len(nomes) != len(set(nomes)):
        raise ValueError("Declare instâncias únicas para a etapa")
    permitidas = (set().union(*map(set, plano["particoes"].values()))
                  if plano["etapa"] == "execucao_congelada" else set(plano["particoes"][grupo]))
    if set(nomes) - permitidas:
        raise ValueError(f'A etapa {plano["etapa"]} só admite a partição {grupo}')
    if plano["etapa"] == "execucao_congelada":
        if plano["metodo"] == "brkga":
            from timetable.experiments.brkga_pos_irace import conferir_plano_congelado
        else:
            from timetable.experiments.alns_pos_irace import conferir_plano_congelado

        conferir_plano_congelado(plano, raiz)
        if preservado and platform.node().casefold() != "brisingr":
            raise ValueError("Execução congelada UFES preparada somente para a Brisingr")
    sementes = plano["sementes"]
    if plano.get("decisoes_experimentais") and plano["etapa"] in {"selecao", "avaliacao_final"}:
        from .planejamento import conferir_sementes_planejadas

        conferir_sementes_planejadas(plano, plano["etapa"], sementes)
    if (
        (not sementes and not (plano.get("perfil_direto") and plano["etapa"] == "sintonia"))
        or any(type(s) is not int or s < 1 for s in sementes)
        or len(sementes) != len(set(sementes))
    ):
        raise ValueError("Sementes devem ser inteiros positivos únicos")
    if set(sementes) & set(plano.get("sementes_utilizadas", [])):
        raise ValueError("Seleção/avaliação requer sementes reservadas, sem reutilização")
    if plano["etapa"] in ETAPAS_FINAIS | {"selecao"} and len(sementes) < 2:
        raise ValueError("Seleção e avaliação estocásticas exigem várias sementes")
    if (
        type(plano["parallel"]) is not int
        or plano["parallel"] < 1
        or not isinstance(plano["tempo_total_s"], (int, float))
        or not math.isfinite(plano["tempo_total_s"])
        or plano["tempo_total_s"] <= 0
    ):
        raise ValueError("Paralelismo ou orçamento inválido")
    if plano["etapa"] in ETAPAS_FINAIS and plano["parallel"] != 1:
        raise ValueError("Comparação temporal final exige execução sequencial")
    if plano["etapa"] != "piloto" and not plano.get("particoes_aprovadas"):
        raise ValueError("Aprovar as partições antes de sintonia, seleção ou avaliação")
    if plano.get("perfil_direto") is not None:
        from timetable.experiments.irace_professor import conferir_plano_direto

        conferir_plano_direto(plano, raiz)
    if plano["etapa"] == "sintonia":
        from .sintonia import arquivo_parametros

        arquivo_parametros(plano)
        validar_racing(plano)
        if preservado and plano.get("perfil_direto") is None:
            from .piloto import conferir_calibracao

            conferir_calibracao(plano)
        amostra = plano.get("instancias_sintonia", nomes)
        if amostra != nomes:
            raise ValueError("Instâncias executadas divergem da amostra declarada do racing")
        if set(amostra) != set(plano["particoes"]["treino"]):
            motivo = plano.get("justificativa_amostragem", "")
            if not isinstance(motivo, str) or len(motivo.strip()) < 20:
                raise ValueError("Subconjunto do treino exige justificativa prévia de amostragem")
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
    if plano["etapa"] in ETAPAS_FINAIS:
        if not plano.get("selecao_origem"):
            raise ValueError("Final exige uma configuração congelada e seleção de origem")
        if plano["etapa"] == "avaliacao_final" and len(cfgs) != 1:
            raise ValueError("Final exige uma configuração congelada e seleção de origem")
        if plano["etapa"] == "controle_referencia":
            from .controle_referencia import conferir_configuracoes as conferir_controle

            conferir_controle(plano)
        if not plano.get("dados_aprovados"):
            raise ValueError("Dados finais precisam de aprovação científica explícita")
        if plano["problema"] == "ufes":
            from .exposicao import conferir_teste_ufes

            conferir_teste_ufes(plano, raiz)
    if preservado and (
        platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0"
    ):
        raise ValueError("Campanhas exigem Python 3.11.9 e PYTHONHASHSEED=0")
    fontes = {}
    if plano.get("protocolo_iccsa"):
        fontes[PROTOCOLO_ITC_ICCSA] = sha256_bytes((raiz / PROTOCOLO_ITC_ICCSA).read_bytes())
    for relativo, esperado in plano.get("fontes_auxiliares_sha256", {}).items():
        if sha256_bytes(caminho(raiz, relativo).read_bytes()) != esperado:
            raise ValueError(f"Fonte auxiliar alterada: {relativo}")
        fontes[relativo] = esperado
    if plano["problema"] == "ufes":
        relativo = "config/ufes/pesos_soft.toml"
        fontes[relativo] = sha256_bytes((raiz / relativo).read_bytes())
        relativo = "config/ufes/protocolo.toml"
        if (raiz / relativo).exists():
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
        if precisa_inicial and conferir_iniciais:
            campo = "manifesto" if plano["problema"] == "itc2007_cbctt" else "inicial"
            arq = caminho(raiz, entry[campo])
            fontes[entry[campo]] = sha256_bytes(arq.read_bytes())
            if type(entry.get("seed_construcao")) is not int:
                raise ValueError("Declare a semente de construção separadamente")
        exige_medicao = plano["etapa"] in ETAPAS_FINAIS | {"execucao_congelada"} or (
            plano.get("perfil_direto") is not None
        )
        if precisa_inicial and conferir_iniciais and exige_medicao:
            if entry.get("maquina_construcao") != platform.node():
                raise ValueError("Tempo total final exige construção medida nesta máquina")
            if plano["metodo"] == "alns":
                from .iniciais import conferir_medicao

                relativo = entry.get("medicao_construcao", "")
                arq = caminho(raiz, relativo)
                conferir_medicao(plano, nome, raiz)
                fontes[relativo] = sha256_bytes(arq.read_bytes())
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
    bloco = 0
    for s in plano["sementes"]:
        for nome in plano["instancias"]:
            ids = [c["id"] for c in plano["configuracoes"]]
            if plano["etapa"] == "controle_referencia":
                inicio = bloco % len(ids)
                ids = ids[inicio:] + ids[:inicio]
            else:
                random.Random(f'{plano["nome"]}:{s}:{nome}').shuffle(ids)
            bloco += 1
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

    if plano["etapa"] not in ETAPAS_FINAIS | {"selecao"}:
        return
    campo = "sintonia_origem" if plano["etapa"] == "selecao" else "selecao_origem"
    if campo not in plano:
        raise ValueError(f"Etapa exige procedência: {campo}")
    ref = plano[campo]
    from timetable.experiments.revisoes import raiz_dados

    if ref.get("tipo") == "elites_iccsa_ufes":
        from .avaliacao_ufes_iccsa import conferir_origem_ufes_iccsa

        if campo != "selecao_origem":
            raise ValueError("A origem de elites ICCSA exige a avaliação final UFES")
        if ref.get("estudo") == "origens_e_prazo":
            from .final_treino_ufes_iccsa import conferir_origem as conferir_treino_ufes

            if plano["etapa"] != "avaliacao_final" or plano["problema"] != "ufes":
                raise ValueError("A decisão de treino da UFES exige avaliação final UFES")
            conferir_treino_ufes(plano, raiz_dados(), codigo)
            return
        conferir_origem_ufes_iccsa(plano, raiz_dados(), codigo)
        return
    if ref.get("tipo") == "selecoes_iccsa_itc":
        from .avaliacao_itc_iccsa import conferir_origem_itc_iccsa

        if plano["etapa"] != "avaliacao_final" or plano["problema"] != "itc2007_cbctt":
            raise ValueError("A origem das três seleções ICCSA exige avaliação final ITC")
        conferir_origem_itc_iccsa(plano, raiz_dados(), codigo)
        return
    pasta = Path(ref["pasta"])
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
        "aprovacoes_ufes",
        "escopo_selecao",
        "protocolo_iccsa",
        "espaco_parametros",
        "instancias_sintonia",
        "justificativa_amostragem",
        "calibracao_temporal",
        "perfil_direto",
        "decisoes_experimentais",
        "racing",
        "motor_brkga",
        "decodificador_brkga",
        "genes_por_aula",
        "compilacao_api",
        "fontes_auxiliares_sha256",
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
        if plano["etapa"] == "controle_referencia":
            from .controle_referencia import controles as controles_referencia

            if anterior["etapa"] != "selecao":
                raise ValueError("Controle exige seleção concluída como origem")
            referencias = [c for c in anterior["configuracoes"] if c.get("referencia")]
            esperadas = controles_referencia(plano, esperadas[0], referencias)
            atuais_por_id = {c["id"]: identidade(parametros_canonicos(plano, c))
                             for c in plano["configuracoes"]}
            esperados_por_id = {c["id"]: identidade(parametros_canonicos(plano, c))
                               for c in esperadas}
            if atuais_por_id != esperados_por_id:
                raise ValueError("Controle difere do selecionado ou da referência congelada")
        usadas = anterior.get("sementes_utilizadas", []) + anterior["sementes"]
    atuais = {identidade(parametros_canonicos(plano, c)) for c in plano["configuracoes"]}
    esperados = {identidade(parametros_canonicos(plano, c)) for c in esperadas}
    if atuais != esperados:
        raise ValueError("Configurações diferem das selecionadas na etapa anterior")
    if not set(usadas) <= set(plano.get("sementes_utilizadas", [])):
        raise ValueError("Histórico de sementes não pode ser reduzido")


def validar_racing(plano: dict) -> None:
    r = plano.get("racing", {})
    nomes = {"firstTest", "blockSize", "eachTest", "mu", "confidence", "elitist",
             "postselection", "testType"}
    controles = {"nbIterations", "minNbSurvival"}
    if set(r) not in (nomes, nomes | controles):
        raise ValueError("Declare os oito parâmetros do racing e, opcionalmente, "
                         "nbIterations e minNbSurvival juntos")
    if controles <= set(r) and any(type(r[k]) is not int or r[k] < 1 for k in controles):
        raise ValueError("Iterações e sobreviventes do irace devem ser inteiros positivos")
    if any(type(r[k]) is not int or r[k] < 1
           for k in ("firstTest", "blockSize", "eachTest", "mu")):
        raise ValueError("Calendário do racing e mu devem ser inteiros positivos")
    if r["firstTest"] % r["eachTest"]:
        raise ValueError("firstTest deve ser múltiplo de eachTest")
    if (type(r["confidence"]) not in {int, float}
            or not 0 < r["confidence"] < 1
            or type(r["elitist"]) is not bool or type(r["postselection"]) is not bool):
        raise ValueError("Confiança e flags do racing inválidos")
    if r["postselection"] or r["testType"] != "friedman":
        raise ValueError("Protocolo temporal usa Friedman e postselection desligado")
    if r["blockSize"] > 1 and len(plano["instancias"]) % r["blockSize"]:
        raise ValueError("blockSize exige blocos completos na lista de treino")
