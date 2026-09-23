"""Efeitos descritivos de um cruzamento destrutivo x reparo, bloqueado por seed.

Cada célula usa um par fixo. A referência é o portfólio reativo completo.
Interação = média da célula - média da linha - média da coluna + média geral.
Não estima a contribuição marginal de operadores dentro da seleção reativa.
"""
from collections import defaultdict
import math
import statistics


def estatistica(valores):
    return {"n": len(valores), "media": statistics.mean(valores) if valores else None,
            "desvio_amostral": statistics.stdev(valores) if len(valores) > 1 else None}


def resumir_fatorial(linhas, tarefas):
    esperadas = defaultdict(dict)
    for t in tarefas:
        inst = t["instancia"].replace("\\", "/").split("/")[-1].rsplit(".", 1)[0]
        chave = (inst, t["semente"])
        if t["configuracao"] in esperadas[chave]:
            raise ValueError("Tarefa fatorial duplicada")
        esperadas[chave][t["configuracao"]] = t
    recebidas = defaultdict(dict)
    for r in linhas:
        chave = (r["instancia"], r["semente"])
        if chave not in esperadas or r["configuracao"] not in esperadas[chave]:
            raise ValueError("Resultado não previsto no plano fatorial")
        if r["configuracao"] in recebidas[chave]:
            raise ValueError("Resultado fatorial duplicado")
        recebidas[chave][r["configuracao"]] = r
    blocos = []
    medidas = defaultdict(list)
    for (inst, seed), plano in sorted(esperadas.items()):
        rs = recebidas[inst, seed]
        valido = set(rs) == set(plano) and "base" in rs
        base = rs.get("base", {})
        for nome, r in rs.items():
            t = plano[nome]
            valido &= bool(
                r.get("status") == "concluida" and r.get("hard_ok")
                and r.get("orcamento_completo")
                and math.isfinite(r.get("fo_best", float("nan")))
                and math.isfinite(r.get("tempo_s", float("nan")))
                and r.get("iteracoes") == t["iters"] == r.get("iters_orcamento")
                and bool(base.get("inicial_sha256"))
                and r.get("inicial_sha256") == base.get("inicial_sha256")
                and r.get("destroy", "") == t.get("destroy", "")
                and r.get("repair", "") == t.get("repair", ""))
        pares = {(t["destroy"], t["repair"]): nome for nome, t in plano.items()
                 if t["tipo"] == "par"}
        ds, reparos = sorted({d for d, _ in pares}), sorted({r for _, r in pares})
        if not pares or len(pares) != len(ds) * len(reparos):
            raise ValueError("O plano deve conter o cruzamento completo")
        blocos.append({"instancia": inst, "seed": seed, "completo": valido,
                       "previstas": len(plano), "recebidas": len(rs)})
        if not valido:
            continue
        ys = {(d, r): rs[nome]["fo_best"] for (d, r), nome in pares.items()}
        media = statistics.mean(ys.values())
        linhas_media = {d: statistics.mean(ys[d, r] for r in reparos) for d in ds}
        colunas_media = {r: statistics.mean(ys[d, r] for d in ds) for r in reparos}
        for (d, r), y in ys.items():
            medidas[inst, "celula_fo", d, r].append(y)
            medidas[inst, "delta_base", d, r].append(y - base["fo_best"])
            medidas[inst, "tempo_s", d, r].append(rs[pares[d, r]]["tempo_s"])
            medidas[inst, "interacao", d, r].append(
                y - linhas_media[d] - colunas_media[r] + media)
        for d in ds:
            medidas[inst, "efeito_destroy", d, ""].append(linhas_media[d] - media)
        for r in reparos:
            medidas[inst, "efeito_repair", "", r].append(colunas_media[r] - media)
    return {
        "metodo": "fatorial_completo_destroy_x_repair",
        "campanha_completa": bool(blocos) and all(b["completo"] for b in blocos),
        "blocos": blocos,
        "efeitos": [{"instancia": inst, "medida": medida, "destroy": d, "repair": r,
                     **estatistica(v)} for (inst, medida, d, r), v in sorted(medidas.items())],
        "interpretacao": (
            "FO menor é melhor. Delta_base negativo favorece o par fixo. Efeitos e "
            "interações são centrados na média do cruzamento, calculados por seed. "
            "Somente blocos completos entram nas médias; instâncias não são misturadas. "
            "Resultados descritivos, sem prova causal de contribuição no portfólio reativo."
        ),
    }
