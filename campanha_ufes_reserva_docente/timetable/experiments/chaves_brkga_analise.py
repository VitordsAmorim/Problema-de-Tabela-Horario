"""Análise da representação BRKGA, sem executar busca ou reavaliar soluções."""

from __future__ import annotations

import math
import random
import statistics as st
from collections import defaultdict
from pathlib import Path

from timetable.experiments.lote_ufes import csv_atomico
from timetable.experiments.persistencia import escrever_atomico, serializar_json, sha256_bytes
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.experiments.selecao_resumo import estatisticas

VARIANTES = ("duas_chaves", "compartilhada")


def wilcoxon_exato(diferencas: list[float]) -> float | None:
    """Bilateral por troca de sinais; postos médios reais, zeros descartados."""
    if not diferencas:
        return None
    valores = sorted((abs(d), d > 0) for d in diferencas if d != 0)
    if not valores:
        return 1.0
    postos, soma_positiva, i = [], 0, 0
    while i < len(valores):
        j = i + 1
        while j < len(valores) and valores[j][0] == valores[i][0]:
            j += 1
        posto_dobrado = i + 1 + j
        postos.extend([posto_dobrado] * (j - i))
        soma_positiva += posto_dobrado * sum(sinal for _, sinal in valores[i:j])
        i = j
    distribuicao = [1] + [0] * sum(postos)
    maximo = 0
    for posto in postos:
        for soma in range(maximo, -1, -1):
            distribuicao[soma + posto] += distribuicao[soma]
        maximo += posto
    observado = min(soma_positiva, maximo - soma_positiva)
    return min(1.0, 2 * sum(distribuicao[:observado + 1]) / 2 ** len(postos))


def sinais_exato(diferencas: list[float]) -> float | None:
    """Teste bilateral das vitórias; empates são informados mas não testados."""
    if not diferencas:
        return None
    positivos = sum(d > 0 for d in diferencas)
    negativos = sum(d < 0 for d in diferencas)
    n = positivos + negativos
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(positivos, negativos) + 1))
               / 2 ** n)


def holm(valores: list[float | None]) -> list[float | None]:
    """Mantém o tamanho da família pré-especificada mesmo com hipótese sem dados."""
    ordem = sorted(range(len(valores)), key=lambda i: 1.0 if valores[i] is None else valores[i])
    corrigidos: list[float | None] = [None] * len(valores)
    anterior = 0.0
    for posicao, indice in enumerate(ordem):
        p = valores[indice]
        if p is not None:
            anterior = max(anterior, min(1.0, (len(valores) - posicao) * p))
            corrigidos[indice] = anterior
    return corrigidos


def _quantil(valores: list[float], probabilidade: float) -> float:
    posicao = (len(valores) - 1) * probabilidade
    indice = math.floor(posicao)
    proximo = min(indice + 1, len(valores) - 1)
    return valores[indice] + (posicao - indice) * (valores[proximo] - valores[indice])


def intervalo_media(diferencas: list[float], replicas: int, seed: int) -> list[float] | None:
    """IC percentil de 95%, reamostrando pares dentro da instância; não simultâneo."""
    if len(diferencas) < 2:
        return None
    rng = random.Random(seed)
    medias = sorted(st.mean(rng.choices(diferencas, k=len(diferencas)))
                    for _ in range(replicas))
    return [_quantil(medias, 0.025), _quantil(medias, 0.975)]


def _completo(registro: dict) -> bool:
    orcamento = registro["orcamento"]
    return (registro["execucao_status"] == "concluida"
            and orcamento["orcamento_completo"] and orcamento["motivo_parada"] == "tempo")


def selecionar_pares(registros: list[dict], plano: dict, *,
                      variantes: tuple[str, str] = VARIANTES,
                      tipo: str = "comparacao_chaves_ufes") -> tuple[list[dict], dict]:
    """Seleciona o primeiro par integral; nunca junta braços de tentativas diferentes."""
    tarefas = {t["id"]: t for t in plano["tarefas"]}
    if len(tarefas) != len(plano["tarefas"]):
        raise ValueError("Tarefas duplicadas no plano")
    por_par: dict[str, list[dict]] = defaultdict(list)
    for tarefa in tarefas.values():
        por_par[tarefa["par_id"]].append(tarefa)
    for par in por_par.values():
        if (len(par) != 2 or {t["grupo"] for t in par} != set(variantes)
                or len({(t["instancia"], t["seed"]) for t in par}) != 1):
            raise ValueError("Cada par deve conter as duas variantes da mesma instância e semente")
    tentativas: dict[tuple[str, int], dict[str, dict]] = defaultdict(dict)
    for registro in registros:
        p = registro["protocolo"]
        tarefa = tarefas.get(p.get("tarefa_id"))
        if tarefa is None or p.get("tipo") != tipo:
            raise ValueError("Registro fora do plano da comparação de chaves")
        if (registro.get("tipo") != "execucao_brkga" or registro.get("problema") != "ufes"
                or p.get("par_id") != tarefa["par_id"]
                or p.get("variante") != tarefa["grupo"]
                or registro["seed_brkga"] != tarefa["seed"]
                or Path(registro["instancia"]).stem != tarefa["instancia"]):
            raise ValueError("Identidade do registro diverge da tarefa")
        tentativa = p.get("tentativa_par")
        if type(tentativa) is not int or tentativa < 1:
            raise ValueError("Tentativa do par deve ser inteira e positiva")
        if (registro["configuracao"]["codigo"] != plano["codigo"]
                or registro["contabilidade"]["limite_s"] != plano["limite_total_s"]):
            raise ValueError("Revisão ou orçamento diverge do plano")
        ref = plano["instancias"][tarefa["instancia"]]
        if ("instancia_sha256" in ref
                and registro["instancia_sha256"] != ref["instancia_sha256"]):
            raise ValueError("Hash da instância diverge do plano")
        if ("referencia_sha256" in ref and registro["entrada"]["referencia_fixas"]["sha256"]
                != ref["referencia_sha256"]):
            raise ValueError("Hash da referência diverge do plano")
        if ("pesos_sha256" in plano
                and registro["entrada"]["perfil_pesos"]["sha256"] != plano["pesos_sha256"]):
            raise ValueError("Hash dos pesos diverge do plano")
        if "parametros" in plano:
            esperado = {**plano["parametros"],
                        "tempo_max_s": registro["contabilidade"]["limite_busca_s"]}
            if registro.get("parametros_brkga") != esperado:
                raise ValueError("Parâmetros BRKGA divergem do plano")
        if ("rcl" in plano
                and registro["entrada"]["decodificador"]["rcl_tamanho"] != plano["rcl"]):
            raise ValueError("RCL diverge do plano")
        if plano.get("motor_brkga") == "api_cpp":
            motor = registro["configuracao"].get("motor_brkga", {})
            dec = registro["entrada"]["decodificador"]
            genes = plano["genes_por_variante"][tarefa["grupo"]]
            versao = ("ufes_chave_compartilhada_mrv_rcl_v1" if genes == 1
                      else "ufes_prioridades_mrv_rcl_v1")
            if (motor.get("nome") != "api_cpp"
                    or motor.get("compilacao") != plano["compilacao_api"]
                    or dec.get("genes_por_aula") != genes or dec["versao"] != versao):
                raise ValueError("Motor, compilação ou representação diverge do plano API")
        grupo = tentativas[(tarefa["par_id"], tentativa)]
        if tarefa["grupo"] in grupo:
            raise ValueError("Registro duplicado para a tarefa e tentativa")
        grupo[tarefa["grupo"]] = registro
    selecionados, escolhidas = [], {}
    for par_id in por_par:
        for (par, tentativa), grupo in sorted(tentativas.items()):
            if (par == par_id and set(grupo) == set(variantes)
                    and all(_completo(r) for r in grupo.values())):
                selecionados.extend(grupo[v] for v in variantes)
                escolhidas[par_id] = tentativa
                break
    usados = {id(r) for r in selecionados}
    return selecionados, {
        "previstas": len(tarefas), "pares_previstos": len(por_par),
        "registros_encontrados": len(registros), "execucoes_selecionadas": len(selecionados),
        "pares_completos": len(escolhidas), "completo": len(escolhidas) == len(por_par),
        "tentativas_selecionadas": escolhidas,
        "pares_pendentes": [p for p in por_par if p not in escolhidas],
        "interrompidas": sum(not _completo(r) for r in registros),
        "completas_fora_dos_pares_selecionados": sum(
            _completo(r) and id(r) not in usados for r in registros),
    }


def _numero(valor: float, nome: str) -> float:
    if not isinstance(valor, (int, float)) or not math.isfinite(valor) or valor < 0:
        raise ValueError(f"Métrica inválida: {nome}")
    return float(valor)


def observacao(registro: dict, plano: dict) -> tuple[dict, list[dict]]:
    """Curva usa tempo de preparação mais tempo do evento; overhead final é separado."""
    nome = Path(registro["instancia"]).stem
    protocolo = registro["protocolo"]
    conta, tempos = registro["contabilidade"], registro["tempos_s"]
    limite = plano["limite_total_s"]
    deslocamento = _numero(conta["deslocamento_curva_s"], "deslocamento")
    eventos = []
    for evento in registro["brkga"]["eventos_melhoria"]:
        eventos.append({"tempo_s": deslocamento + _numero(evento["tempo_s"], "tempo_evento"),
                        "fo": _numero(evento["objetivo"], "fo_evento")})
    if any(b["tempo_s"] < a["tempo_s"] or b["fo"] >= a["fo"]
           for a, b in zip(eventos, eventos[1:], strict=False)):
        raise ValueError("Eventos não formam uma curva de melhorias ordenada")
    final = registro["depois"]
    if bool(final) != bool(eventos):
        raise ValueError("Grade final e eventos divergem na factibilidade")
    if final and (not final["avaliacao"]["hard_ok"]
                  or final["avaliacao"]["objetivo"] != eventos[-1]["fo"]
                  or final["solucao"].get("nao_alocadas", 0) != 0):
        raise ValueError("Grade final inválida ou divergente da curva")
    dentro = [e for e in eventos if e["tempo_s"] <= limite]
    busca = _numero(tempos["brkga"], "busca")
    total = _numero(tempos["total_contabilizado"], "total")
    if busca == 0 or total == 0:
        raise ValueError("Execução concluída exige tempo positivo")
    avaliacoes = registro["orcamento"]["avaliacoes"]
    return {
        "instancia": nome, "seed": registro["seed_brkga"],
        "variante": protocolo["variante"], "par_id": protocolo["par_id"],
        "tentativa_par": protocolo["tentativa_par"], "run_id": registro["run_id"],
        "inicio_utc": protocolo.get("inicio_utc"), "maquina": protocolo.get("maquina"),
        "factivel": bool(dentro), "fo": dentro[-1]["fo"] if dentro else None,
        "fo_final_registro": final["avaliacao"]["objetivo"] if final else None,
        "limite_total_s": limite, "tempo_total_s": total, "tempo_busca_s": busca,
        "preparacao_s": _numero(conta["preparacao_s"], "preparacao"),
        "avaliacoes": avaliacoes, "avaliacoes_por_s": avaliacoes / total if total else None,
        "avaliacoes_por_s_busca": avaliacoes / busca if busca else None,
        "geracoes": registro["orcamento"]["geracoes_completas"],
        "tempo_primeira_s": dentro[0]["tempo_s"] if dentro else None,
        "tempo_primeira_limitado_s": dentro[0]["tempo_s"] if dentro else limite,
        "primeira_censurada": not bool(dentro), "eventos_apos_teto": len(eventos) - len(dentro),
    }, eventos


def _estatisticas_planas(valores: list[float], prefixo: str) -> dict:
    estatistica = estatisticas(valores)
    return {f"{prefixo}_{'minimo' if k == 'melhor' else 'maximo' if k == 'pior' else k}": v
            for k, v in estatistica.items()}


def resumir_registros(registros: list[dict], plano: dict) -> dict:
    """Produz descritivas parciais; testes só com a matriz integral de pares."""
    selecionados, diagnostico = selecionar_pares(registros, plano)
    execucoes, marcos, alvos, curvas = [], [], [], []
    for registro in selecionados:
        linha, eventos = observacao(registro, plano)
        execucoes.append(linha)
        chave = {k: linha[k] for k in ("instancia", "seed", "variante", "par_id",
                                      "tentativa_par", "inicio_utc", "maquina")}
        curvas.extend({**chave, **evento} for evento in eventos)
        for marco in plano["marcos_s"]:
            anteriores = [e for e in eventos if e["tempo_s"] <= marco]
            marcos.append({**chave, "marco_s": marco, "factivel": bool(anteriores),
                           "fo": anteriores[-1]["fo"] if anteriores else None})
        for relativo in plano["alvos_relativos"]:
            alvo = plano["instancias"][linha["instancia"]]["fo_referencia"] * relativo
            atingiu = next((e for e in eventos if e["fo"] <= alvo
                           and e["tempo_s"] <= plano["limite_total_s"]), None)
            alvos.append({**chave, "alvo_relativo": relativo, "alvo_fo": alvo,
                          "atingiu": atingiu is not None, "censurado": atingiu is None,
                          "tempo_s": atingiu["tempo_s"] if atingiu else None,
                          "tempo_limitado_s": atingiu["tempo_s"] if atingiu
                          else plano["limite_total_s"]})
    grupos, comparacoes, alvos_resumo = [], [], []
    config = plano.get("estatistica", {})
    for nome in plano["instancias"]:
        for variante in VARIANTES:
            rs = [r for r in execucoes if r["instancia"] == nome and r["variante"] == variante]
            grupos.append({
                "instancia": nome, "variante": variante, "concluidas_em_pares": len(rs),
                "factiveis": sum(r["factivel"] for r in rs),
                "taxa_factivel": st.mean(r["factivel"] for r in rs) if rs else None,
                **_estatisticas_planas([r["fo"] for r in rs if r["factivel"]], "fo_condicional"),
                **_estatisticas_planas([r["tempo_primeira_s"] for r in rs if r["factivel"]],
                                      "primeira_condicional_s"),
                **_estatisticas_planas([r["tempo_primeira_limitado_s"] for r in rs],
                                      "primeira_limitado_s"),
                **_estatisticas_planas([r["avaliacoes_por_s"] for r in rs], "avaliacoes_por_s"),
            })
            for relativo in plano["alvos_relativos"]:
                observados = [a for a in alvos if a["instancia"] == nome
                              and a["variante"] == variante and a["alvo_relativo"] == relativo]
                sucessos = [a["tempo_s"] for a in observados if a["atingiu"]]
                alvos_resumo.append({
                    "instancia": nome, "variante": variante, "alvo_relativo": relativo,
                    "alvo_fo": plano["instancias"][nome]["fo_referencia"] * relativo,
                    "execucoes_em_pares": len(observados), "atingiram": len(sucessos),
                    "censuradas": len(observados) - len(sucessos),
                    "taxa_alcance": len(sucessos) / len(observados) if observados else None,
                    **_estatisticas_planas(sucessos, "tempo_condicional_s"),
                    **_estatisticas_planas([a["tempo_limitado_s"] for a in observados],
                                          "tempo_limitado_s"),
                })
        pares = defaultdict(dict)
        for linha in execucoes:
            if linha["instancia"] == nome:
                pares[linha["par_id"]][linha["variante"]] = linha
        completos = [(par["duas_chaves"], par["compartilhada"]) for par in pares.values()]
        ambos = [(a, b) for a, b in completos if a["factivel"] and b["factivel"]]
        difs = [a["fo"] - b["fo"] for a, b in ambos]
        medias = [st.mean(p[i]["fo"] for p in ambos) if ambos else None for i in (0, 1)]
        comparacao = {
            "instancia": nome, "pares_completos": len(completos),
            "pares_ambos_factiveis": len(ambos),
            "so_duas_factivel": sum(a["factivel"] and not b["factivel"] for a, b in completos),
            "so_uma_factivel": sum(b["factivel"] and not a["factivel"] for a, b in completos),
            "nenhuma_factivel": sum(not a["factivel"] and not b["factivel"] for a, b in completos),
            "fo_media_duas_pareada": medias[0], "fo_media_uma_pareada": medias[1],
            "reducao_relativa_fo_pct": 100 * (medias[1] - medias[0]) / medias[1]
            if medias[1] else None,
            **_estatisticas_planas(difs, "diferenca_fo"),
            "duas_melhor": sum(d < 0 for d in difs), "uma_melhor": sum(d > 0 for d in difs),
            "empates_fo": sum(d == 0 for d in difs),
        }
        for familia, valores in (
            ("fo", difs),
            ("primeira_limitado", [a["tempo_primeira_limitado_s"] - b["tempo_primeira_limitado_s"]
                                  for a, b in completos]),
            ("vazao", [a["avaliacoes_por_s"] - b["avaliacoes_por_s"] for a, b in completos]),
        ):
            comparacao[f"p_{familia}"] = (
                wilcoxon_exato(valores) if diagnostico["completo"] else None)
        comparacao["p_sinais_fo"] = sinais_exato(difs) if diagnostico["completo"] else None
        comparacao["p_factibilidade"] = sinais_exato(
            [int(a["factivel"]) - int(b["factivel"]) for a, b in completos]
        ) if diagnostico["completo"] else None
        intervalo = (intervalo_media(difs, config.get("bootstrap_replicas", 5000),
                                     config.get("seed_bootstrap", 2026111499))
                     if diagnostico["completo"] else None)
        comparacao["ic95_diferenca_fo_inferior"] = intervalo[0] if intervalo else None
        comparacao["ic95_diferenca_fo_superior"] = intervalo[1] if intervalo else None
        comparacoes.append(comparacao)
    for familia in ("fo", "primeira_limitado", "vazao", "sinais_fo", "factibilidade"):
        ajustados = holm([r[f"p_{familia}"] for r in comparacoes])
        for linha, p in zip(comparacoes, ajustados, strict=True):
            linha[f"p_{familia}_holm"] = p
    return {
        **diagnostico, "plano_sha256": sha256_bytes(serializar_json(plano)),
        "execucoes": execucoes, "marcos": marcos, "alvos": alvos, "eventos": curvas,
        "grupos": grupos, "comparacoes": comparacoes, "alvos_resumo": alvos_resumo,
        "estatistica": {"bootstrap_replicas": config.get("bootstrap_replicas", 5000),
                        "seed_bootstrap": config.get("seed_bootstrap", 2026111499),
                        "alpha": config.get("alpha", 0.05), "ic_nivel": 0.95,
                        "unidade_bootstrap": "par de execução dentro da instância",
                        "familias_holm": ["fo", "primeira_limitado", "vazao",
                                          "sinais_fo", "factibilidade"]},
        "interpretacao": [
            "FO: diferença duas menos uma; negativa favorece duas. FO só em pares ambos factíveis.",
            "Taxas usam todos os pares selecionados; pendências não são insucessos.",
            "Tempos limitados incluem censura no teto; mediana condicional só inclui sucessos.",
            "Vazão usa avaliações divididas pelo tempo total observado, incluindo overhead final.",
            "Wilcoxon bilateral exato com postos médios e zeros removidos; requer simetria sob H0.",
            "Holm por família nas instâncias; FO é primária, demais hipóteses são secundárias.",
            "Sinais para FO: sensibilidade. Factibilidade: discordâncias (McNemar exato).",
            "IC95 percentil da diferença média, bootstrap de pares, não simultâneo e condicional.",
            "Sementes são repetições dentro da instância; não aumentam o número de instâncias.",
            "Ausência de significância não prova equivalência de tempo nem de qualidade.",
            "Marcos e alvos são descritivos; não representam amostras independentes.",
        ],
    }


def resumir(pasta: Path, plano: dict) -> dict:
    """Reconstrói somente derivados usando os leitores canônicos da coleção."""
    registros = [ler_registro(p) for p in listar_registros(pasta / "resultados")]
    resultado = resumir_registros(registros, plano)
    destino = pasta / "analise"
    for nome in ("execucoes", "marcos", "alvos", "alvos_resumo", "eventos", "grupos",
                 "comparacoes"):
        if resultado[nome]:
            csv_atomico(destino / f"{nome}.csv", resultado[nome])
        else:
            escrever_atomico(destino / f"{nome}.csv", b"")
    escrever_atomico(destino / "resumo.json", serializar_json(resultado))
    return resultado
