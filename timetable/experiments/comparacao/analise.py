"""Resumos completos, curvas por tempo e confronto com referências documentadas."""

import csv
import statistics
from pathlib import Path

from .campanha import gravar, resultados
from .estatistica import comparar_blocos, intervalo_media, postos


def estatisticas(valores: list[float]) -> dict:
    """Resume qualidade e dispersão sem tratar ausência de observações como valor zero."""
    if not valores:
        return {
            "n": 0,
            "media": None,
            "mediana": None,
            "desvio": None,
            "melhor": None,
            "pior": None,
            "ic95_media_bootstrap": None,
        }
    return {
        "n": len(valores),
        "media": statistics.mean(valores),
        "mediana": statistics.median(valores),
        "desvio": statistics.stdev(valores) if len(valores) > 1 else None,
        "melhor": min(valores),
        "pior": max(valores),
        "ic95_media_bootstrap": intervalo_media(valores) if len(valores) > 1 else None,
    }


def resumir(pasta: Path) -> dict:
    """Analisa a matriz completa por instância e configuração e exporta métricas e eventos."""
    m, linhas = resultados(pasta)
    p = m["plano"]
    cfgs = [c["id"] for c in p["configuracoes"]]
    grupos = []
    ranks = {c: [] for c in cfgs}
    for nome in p["instancias"]:
        for seed in p["sementes"]:
            bloco = {
                r["tarefa"]["configuracao"]: r["observacao"]
                for r in linhas
                if r["tarefa"]["instancia"] == nome and r["tarefa"]["seed"] == seed
            }
            chaves = [(not bloco[c]["factivel"], bloco[c]["fo"] or 0) for c in cfgs]
            for c, posto in zip(cfgs, postos(chaves), strict=True):
                ranks[c].append(posto)
        for cfg in cfgs:
            obs = [
                r["observacao"]
                for r in linhas
                if r["tarefa"]["instancia"] == nome and r["tarefa"]["configuracao"] == cfg
            ]
            validos = [o["fo"] for o in obs if o["factivel"]]
            grupos.append(
                {
                    "instancia": nome,
                    "configuracao": cfg,
                    "n_execucoes": len(obs),
                    "instancia_sha256": m["entradas_sha256"][p["entradas"][nome]["arquivo"]],
                    "taxa_factivel": len(validos) / len(obs),
                    "fo_condicional_factivel": estatisticas(validos),
                    "tempo_s": estatisticas([o["tempo"] for o in obs]),
                }
            )
    ranking = sorted(
        ({"configuracao": c, "posto_medio": statistics.mean(ranks[c])} for c in cfgs),
        key=lambda x: (x["posto_medio"], x["configuracao"]),
    )
    vencedor = None
    if len(ranking) == 1 or ranking[0]["posto_medio"] < ranking[1]["posto_medio"]:
        candidato = ranking[0]["configuracao"]
        if all(g["taxa_factivel"] == 1 for g in grupos if g["configuracao"] == candidato):
            vencedor = candidato
    resumo = {
        "manifesto_sha256": m["sha256"],
        "etapa": p["etapa"],
        "equivalencias_declaradas": p.get("equivalencias_declaradas", []),
        "grupos": grupos,
        "ranking": ranking,
        "vencedor_sem_empate": vencedor,
        "regra": "FO disponível no prazo; posto por instância/semente; inviáveis no último posto",
        "limitacao": "IC bootstrap descritivo, condicionado às sementes desta instância",
    }
    if p["etapa"] == "selecao":
        resumo["limitacao"] = (
            "Dados usados para escolher a configuração: ranking e dispersão descritivos; "
            "não constituem teste confirmatório de superioridade da vencedora. "
            "Confirmação exige configuração congelada e dados reservados."
        )
        resumo["uso"] = "escolha_operacional"
    if p["etapa"] == "ablacao":
        pares = []
        medias = {c: [] for c in ("reativa", "uniforme")}
        for nome in p["instancias"]:
            por_seed = {
                (r["tarefa"]["seed"], r["tarefa"]["configuracao"]): r["observacao"]
                for r in linhas if r["tarefa"]["instancia"] == nome
            }
            completos = all(o["factivel"] for o in por_seed.values())
            difs = [por_seed[s, "uniforme"]["fo"] - por_seed[s, "reativa"]["fo"]
                    for s in p["sementes"]] if completos else []
            pares.append({"instancia": nome, "diferenca_uniforme_menos_reativa": estatisticas(difs),
                          "todos_pares_factiveis": completos})
            for c in medias:
                medias[c].append(statistics.mean(por_seed[s, c]["fo"] for s in p["sementes"])
                                 if completos else None)
        resumo["ablacao"] = {
            "pares": pares, "efeito": "Diferença positiva favorece a seleção reativa.",
            "inferencia_por_instancia": comparar_blocos(medias)
            if all(v is not None for vs in medias.values() for v in vs) and len(pares) > 1
            else {"motivo": "Poucas instâncias ou pares inviáveis"},
            "alcance": "Efeito de retirar adaptação mantendo os parâmetros da configuração reativa.",
        }
    if p["etapa"] == "controle_referencia":
        from .controle_referencia import resumir_controle

        resumo["controle_referencia"] = resumir_controle(p, linhas)
        resumo["uso"] = "avaliacao_configuracao_congelada"
        resumo["vencedor_sem_empate"] = None
        resumo["configuracao_congelada"] = "selecionado"
    gravar(pasta / "resumo.json", resumo)
    pontos = []
    for linha in linhas:
        for tempo, fo, passo in eventos(linha["registro"]):
            pontos.append(
                {
                    **linha["tarefa"],
                    "tempo_total_s": tempo,
                    "fo": fo,
                    "passo": passo,
                    "unidade_passo": "iteracao" if p["metodo"] == "alns" else "geracao",
                }
            )
    salvar_csv(pasta / "eventos_melhoria.csv", pontos)
    return resumo


def eventos(registro: dict) -> list[tuple[float, float, int]]:
    """Extrai melhorias factíveis com tempos deslocados para o orçamento total contabilizado."""
    deslocamento = registro["contabilidade"]["deslocamento_curva_s"]
    if registro["tipo"] == "execucao_brkga":
        evs = registro["brkga"]["eventos_melhoria"]
        return [(e["tempo_s"] + deslocamento, e["objetivo"], e["geracao"]) for e in evs]
    return [
        (e["tempo_s"] + deslocamento, e["objetivo"], e["iteracao"])
        for e in registro["alns"]["historico_fo"]
        if e.get("hard_ok", True) and not e.get("nao_alocadas", 0)
    ]


def curva(registros: list[dict], limite: float) -> list[dict]:
    """Calcula a FO ao longo do tempo, separando média condicional e cobertura factível total."""
    series = [eventos(r) for r in registros]
    saida = []
    tempos = {limite * i / 100 for i in range(101)}
    tempos.update(t for evs in series for t, _, _ in evs if 0 <= t <= limite)
    for t in sorted(tempos):
        valores = []
        for evs in series:
            disponiveis = [fo for tempo, fo, _ in evs if tempo <= t]
            if disponiveis:
                valores.append(min(disponiveis))
        saida.append(
            {
                "tempo_s": t,
                "n_factiveis": len(valores),
                "n_execucoes": len(series),
                "media_todas_factiveis": (
                    statistics.mean(valores) if len(valores) == len(series) else None
                ),
                "media_condicional_factivel": statistics.mean(valores) if valores else None,
            }
        )
    return saida


def salvar_csv(path: Path, linhas: list[dict]) -> None:
    """Exporta uma tabela não vazia em UTF-8 com BOM para consulta no Excel."""
    if not linhas:
        return
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)


def grafico_svg(path: Path, series: dict[str, list[dict]], titulo: str) -> None:
    """Desenha a média temporal somente onde todas as execuções têm incumbente factível."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 4.6), layout="constrained")
    tem_pontos = False
    for nome, pontos in series.items():
        validos = [p for p in pontos if p["media_todas_factiveis"] is not None]
        if not validos:
            continue
        tem_pontos = True
        ax.step(
            [p["tempo_s"] for p in validos],
            [p["media_todas_factiveis"] for p in validos],
            where="post",
            label=nome,
        )
    if tem_pontos:
        ax.set(
            title=titulo,
            xlabel="Tempo total contabilizado (s)",
            ylabel="FO média da melhor solução factível",
        )
        ax.grid(alpha=0.2)
        ax.legend()
        fig.savefig(path)
        fig.savefig(path.with_suffix(".png"), dpi=160)
    plt.close(fig)


def comparar(pastas: list[Path], destino: Path) -> dict:
    """Confere comparabilidade entre campanhas completas antes de gerar tabelas e curvas."""
    from .execucao_pareada import conferir_comparabilidade

    coletados = [resultados(p) for p in pastas]
    conferir_comparabilidade([m for m, _ in coletados])
    primeiro = coletados[0][0]
    base = primeiro["plano"]
    campos = (
        "problema",
        "etapa",
        "particoes",
        "instancias",
        "sementes",
        "tempo_total_s",
        "parallel",
    )
    if len(coletados) < 2 or base["parallel"] != 1:
        raise ValueError("Comparação temporal exige dois planos sequenciais completos")
    matrizes = {}
    resumos = []
    curvas = {}
    for pasta, (m, linhas) in zip(pastas, coletados, strict=True):
        p = m["plano"]
        if any(p[k] != base[k] for k in campos) or p.get(
            "equivalencias_declaradas", []
        ) != base.get("equivalencias_declaradas", []):
            raise ValueError("Protocolos, instâncias, sementes ou orçamentos diferentes")
        if m["ambiente"] != primeiro["ambiente"] or m["codigo"] != primeiro["codigo"]:
            raise ValueError("Comparação exige mesma máquina, ambiente e revisão")
        if len(p["configuracoes"]) != 1:
            raise ValueError("Congele uma configuração por método antes da comparação")
        nome_metodo = p["metodo"]
        if nome_metodo in matrizes:
            raise ValueError("Método repetido")
        medias = []
        r = resumir(pasta)
        resumos.append({"metodo": nome_metodo, **r})
        for nome in p["instancias"]:
            relativo = p["entradas"][nome]["arquivo"]
            outro = base["entradas"][nome]["arquivo"]
            if m["entradas_sha256"][relativo] != primeiro["entradas_sha256"][outro]:
                raise ValueError("Bytes das instâncias diferem")
            regs = [x["registro"] for x in linhas if x["tarefa"]["instancia"] == nome]
            obs = [x["observacao"] for x in linhas if x["tarefa"]["instancia"] == nome]
            medias.append(
                statistics.mean(o["fo"] for o in obs) if all(o["factivel"] for o in obs) else None
            )
            curvas.setdefault(nome, {})[nome_metodo] = curva(regs, p["tempo_total_s"])
        matrizes[nome_metodo] = medias
    pode_inferir = all(v is not None for serie in matrizes.values() for v in serie)
    inferencia = (
        comparar_blocos(matrizes)
        if pode_inferir and len(base["instancias"]) > 1
        else {"motivo": "Inferência recusada: poucas instâncias ou execução inviável"}
    )
    equivalentes = {e["avaliacao_final"] for e in base.get("equivalencias_declaradas", [])}
    independentes = [n for n in base["instancias"] if n not in equivalentes]
    sensibilidade = None
    if equivalentes.intersection(base["instancias"]):
        filtrada = {
            metodo: [
                v for n, v in zip(base["instancias"], valores, strict=True) if n in independentes
            ]
            for metodo, valores in matrizes.items()
        }
        sensibilidade = {
            "instancias": independentes,
            "inferencia": (
                comparar_blocos(filtrada)
                if len(independentes) > 1
                and all(v is not None for serie in filtrada.values() for v in serie)
                else {"motivo": "Poucas instâncias ou execução inviável"}
            ),
        }
    destino.mkdir(parents=True, exist_ok=True)
    saida = {
        "problema": base["problema"],
        "etapa": base["etapa"],
        "resumos": resumos,
        "inferencia": inferencia,
        "instancias": base["instancias"],
        "equivalencias_declaradas": base.get("equivalencias_declaradas", []),
        "sensibilidade_sem_equivalentes_ao_treino": sensibilidade,
        "manifestos": [m["sha256"] for m, _ in coletados],
        "limites": [
            "Sementes não constituem instâncias independentes.",
            "Tempos incluem construção creditada e excluem persistência.",
            *(
                [
                    "O conjunto principal inclui instância equivalente ao treino; "
                    "a estimativa de generalização não é inteiramente independente."
                ]
                if equivalentes.intersection(base["instancias"])
                else []
            ),
        ],
    }
    gravar(destino / "comparacao.json", saida)
    for nome, series in curvas.items():
        rows = [{"metodo": metodo, **p} for metodo, pontos in series.items() for p in pontos]
        salvar_csv(destino / f"{nome}_tempo.csv", rows)
        grafico_svg(destino / f"{nome}_tempo.svg", series, nome)
    return saida


def confrontar_referencias(grupos: list[dict], referencias: list[dict]) -> list[dict]:
    """Calcula gaps contra referências UD2 documentadas sem presumir tempos comparáveis."""
    saida = []
    for ref in referencias:
        campos = {
            "instancia",
            "variante",
            "valor",
            "tipo",
            "fonte",
            "url",
            "consultado_em",
            "orcamento",
            "hardware",
            "repeticoes",
        }
        if not campos <= ref.keys() or ref["variante"] != "UD2":
            raise ValueError("Referência precisa de variante e contexto experimental documentados")
        import math

        if not isinstance(ref["valor"], (int, float)) or (
            not math.isfinite(ref["valor"]) or ref["valor"] < 0
        ):
            raise ValueError("Valor de referência deve ser finito e não negativo")
        if ref["tipo"] not in {"melhor_conhecido", "limite_inferior", "otimo_provado"}:
            raise ValueError("Tipo de referência desconhecido")
        for g in grupos:
            if g["instancia"] != ref["instancia"]:
                continue
            if ref.get("instancia_sha256") and ref["instancia_sha256"] != g.get("instancia_sha256"):
                raise ValueError("Referência corresponde a outros bytes de instância")
            for medida in ("media", "melhor"):
                fo = g["fo_condicional_factivel"][medida]
                if fo is None:
                    continue
                valor = ref["valor"]
                saida.append(
                    {
                        "instancia": g["instancia"],
                        "configuracao": g["configuracao"],
                        "medida": medida,
                        "fo": fo,
                        "referencia": valor,
                        "tipo": ref["tipo"],
                        "referencia_em": ref.get("referencia_em"),
                        "diferenca": fo - valor,
                        "gap_percentual": 100 * (fo - valor) / valor if valor else None,
                        "fonte": ref["fonte"],
                        "url": ref["url"],
                        "comparabilidade_tempo": "não presumida; conferir orçamento/hardware",
                    }
                )
    return saida
