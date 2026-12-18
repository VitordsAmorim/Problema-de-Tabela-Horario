"""Tabelas, grades por semente, manuscritos de consulta e pacote de retorno."""
from __future__ import annotations

import csv
from contextlib import closing
import json
import os
import shutil
import statistics
import subprocess
import tarfile
import zipfile

from comum import METODOS, PLANO, RAIZ, TOY, codigo, gravar, hash_arq, ler
from execucoes import conferir_grade, manual
from timetable.experiments.registros import ler_registro


def csv_tabela(dest, linhas):
    with dest.open("w", encoding="utf-8-sig", newline="") as arq:
        nomes = list(dict.fromkeys(k for r in linhas for k in r))
        w = csv.DictWriter(arq, nomes)
        w.writeheader()
        for r in linhas:
            w.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict))
                        else v for k, v in r.items()})


def wilcoxon(dif):
    """Bilateral exato por sinais, exclui zeros e atribui posto médio aos empates."""
    dif = [d for d in dif if d]
    mag = sorted(abs(d) for d in dif)
    pesos = [2 * mag.index(abs(d)) + mag.count(abs(d)) + 1 for d in dif]
    obs = sum(p for p, d in zip(pesos, dif) if d > 0)
    totais = [0]
    for p in pesos:
        totais += [v + p for v in totais]
    return min(1., 2 * min(sum(x <= obs for x in totais), sum(x >= obs for x in totais))
               / len(totais))


def estatisticas(finais, milps, manuais):
    resumo, testes = [], []
    for n in PLANO["reservadas"]:
        limites = [r["limite_inferior"] for r in milps if r["instancia"] == n
                   and r.get("limite_inferior") is not None]
        li = max(limites, default=None)
        manual_fo = next(r["fo"] for r in manuais if r["instancia"] == n)
        pares = {}
        for m in METODOS:
            grupo = [r for r in finais if (r["instancia"], r["metodo"]) == (n, m)]
            obs = {r["seed"]: r["fo"] for r in grupo}
            if len(grupo) != len(PLANO["seeds_finais"]) or set(obs) != set(PLANO["seeds_finais"]):
                raise ValueError(f"Bloco final incompleto ou duplicado: {n}, {m}")
            pares[m] = obs
            vals = [v for v in obs.values() if v is not None]
            melhor = min(vals, default=None)
            if melhor is not None and li is not None and li > melhor + 1e-5:
                raise ValueError(f"Limite inferior incompatível com a incumbente em {n}")
            resumo.append({"instancia": n, "metodo": m, "factiveis": len(vals),
                           "total": len(grupo), "media_factiveis": statistics.mean(vals) if vals else None,
                           "desvio_amostral": statistics.stdev(vals) if len(vals) > 1 else None,
                           "melhor": melhor, "pior": max(vals, default=None), "limite_inferior": li,
                           "gap_melhor_pct_sobre_li": (100 * (melhor - li) / abs(li)
                                                       if li and melhor is not None else None),
                           "manual": manual_fo})
        dif = [pares["alns"][s] - pares["brkga"][s] for s in PLANO["seeds_finais"]
               if None not in (pares["alns"][s], pares["brkga"][s])]
        testes.append({"instancia": n, "pares_factiveis": len(dif),
                       "mediana_alns_menos_brkga": statistics.median(dif) if dif else None,
                       "p_bilateral": wilcoxon(dif) if len(dif) == len(PLANO["seeds_finais"]) else None})
    anterior = 0.
    elegiveis = sorted((r for r in testes if r["p_bilateral"] is not None),
                       key=lambda r: r["p_bilateral"])
    for i, r in enumerate(elegiveis):
        anterior = min(1., max(anterior, (len(testes) - i) * r["p_bilateral"]))
        r["p_holm"] = anterior
    return resumo, testes


def valor(x):
    if x is None:
        return "--"
    if isinstance(x, bool):
        return "sim" if x else "não"
    if isinstance(x, float):
        return f"{x:.2f}".replace(".", ",")
    return str(x).replace("_", r"\_")


def tabular(titulo, colunas, linhas):
    texto = [r"\begin{table}[htbp]", r"\centering\small", r"\caption{" + titulo + "}",
             r"\begin{tabular}{" + "l" + "r" * (len(colunas) - 1) + "}", r"\hline",
             " & ".join(colunas) + r"\\\hline"]
    texto += [" & ".join(valor(v) for v in linha) + r"\\" for linha in linhas]
    return "\n".join(texto + [r"\hline\end{tabular}", r"\end{table}"])


def texto_tex(selecao, resumo, milps, manuais, testes):
    s = [r"\section*{UFES com reserva docente}",
         "A primeira pessoa listada ministra todos os encontros. Cada pessoa adicional "
         "fica disponível nos mesmos períodos. A carga docente contabiliza as aulas ministradas.",
         f"O treino selecionou {selecao['tempo_s']} segundos por execução. "
         "As médias e os desvios amostrais consideram as execuções factíveis no prazo. "
         "A instância ALG\\_20252 integra a avaliação prospectiva com exposição histórica prévia.",
         tabular("Configurações selecionadas no treino", ["Método", "Configuração", "Tempo (s)"],
                 [(m.upper(), selecao["vencedores"][m]["id"], selecao["tempo_s"]) for m in METODOS]),
         tabular("Resultados pareados nas instâncias reservadas",
                 ["Instância", "Método", "Factíveis", "Média", "DP", "Melhor", "Pior"],
                 [(r["instancia"], r["metodo"].upper(), f"{r['factiveis']}/{r['total']}",
                   r["media_factiveis"], r["desvio_amostral"], r["melhor"], r["pior"])
                  for r in resumo]),
         tabular("Referências manuais reavaliadas sob a reserva docente",
                 ["Instância", "Situação", "FO"],
                 [(r["instancia"], r["situacao"], r["fo"]) for r in manuais]),
         tabular("Diferenças pareadas de FO (ALNS menos BRKGA) e teste de Wilcoxon",
                 ["Instância", "Pares", "Mediana", "$p$", "$p$ Holm"],
                 [(r["instancia"], r["pares_factiveis"], r["mediana_alns_menos_brkga"],
                   r["p_bilateral"], r.get("p_holm")) for r in testes])]
    for solver in PLANO["solvers"]:
        s.append(tabular(f"Limites, incumbentes e tempo até a prova com {solver.upper()}",
                         ["Instância", "Limite (s)", "FO", "LI", "Prova (s)"],
                         [(r["instancia"], r["tempo_max_s"], r["fo"], r["limite_inferior"],
                           r["tempo_solver_s"] if r["otimo_comprovado"] else None)
                          for r in milps if r["solver"] == solver]))
    return "\n\n".join(s) + "\n"


def documentos(pasta, trecho):
    documentos = pasta / "manuscritos"
    documentos.mkdir(exist_ok=True, parents=True)
    with tarfile.open(RAIZ / "publicacao/fontes.tar.gz") as tar:
        for item in tar:
            dest = documentos / item.name
            if not item.isfile() or not dest.resolve().is_relative_to(documentos.resolve()):
                raise ValueError(f"Fonte de publicação inválido: {item.name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(item) as origem, dest.open("wb") as arq:
                shutil.copyfileobj(origem, arq)
    raiz = documentos / "Artigo_Dissertacao"
    (raiz / "tabelas/campanha_reserva_docente.tex").write_text(trecho, encoding="utf-8")
    for sub, nome in [("Artigo_ICCSA2027_AAMDA", "rascunho_pt"),
                      ("dissertacao_mestrado", "dissertacao-vitor_amorim")]:
        cwd = raiz / sub
        with (pasta / (nome + ".log")).open("w", encoding="utf-8") as log:
            subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error",
                            nome + ".tex"], cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                           check=True)
        pdf = cwd / "build" / (nome + ".pdf")
        import pypdfium2 as pdfium
        with pdfium.PdfDocument(str(pdf)) as doc:
            encontrado = False
            for pagina in doc:
                with closing(pagina.get_textpage()) as texto:
                    encontrado = "UFES com reserva docente" in " ".join(
                        texto.get_text_bounded().split())
                pagina.close()
                if encontrado:
                    break
            if not encontrado:
                raise ValueError(f"Seção da nova campanha ausente no PDF: {pdf}")
        shutil.copyfile(pdf, pasta / pdf.name)


def tabelas_treino(base):
    iniciais = []
    for n in [TOY, *PLANO["treino"], *PLANO["reservadas"]]:
        ref = ler(base / "referencias" / (n + ".json"))
        iniciais.append({"instancia": n, **ref})
    rodadas = []
    for m in METODOS:
        for i, seed in enumerate(PLANO["seeds_irace"][m], 1):
            pasta = base / "racing" / m / f"r{i:02}"
            rodadas.append({"metodo": m, "rodada": i, "seed_irace": seed,
                            **ler(pasta / "orcamento_irace.json"),
                            "sha_elites": hash_arq(pasta / "elites.csv")})
    return iniciais, rodadas


def publicacao(base):
    selecao = ler(base / "congelamento.json")
    finais, milps = ler(base / "finais.json"), ler(base / "milp.json")
    manuais = [manual(n) for n in [*PLANO["treino"], *PLANO["reservadas"]]]
    resumo, testes = estatisticas(finais, milps, manuais)
    pasta = base / "entrega"
    pasta.mkdir(parents=True, exist_ok=True)
    notas = [{"instancia": n, **r.get("aprovacao", {}), "sha256": r["sha256"]}
             for n, r in PLANO["metadados_reservadas"].items()]
    iniciais, rodadas = tabelas_treino(base)
    grades = []
    for r in finais:
        registro = ler_registro(RAIZ / r["registro"])
        conferir_grade(registro, r["instancia"])
        if r["factivel"] and r["fo"] == r["fo_encerramento"]:
            for al in registro["depois"]["solucao"]["alocacoes"]:
                grades.append({"instancia": r["instancia"], "metodo": r["metodo"],
                               "seed": r["seed"], "fo": r["fo"], **al})
    confirmacao = [{"metodo": m, "tempo_s": int(t), **r} for m, marcos in
                   selecao["evidencias"].items() for t, d in marcos.items() for r in d["ranking"]]
    tabelas = {"iniciais": iniciais, "irace": rodadas, "confirmacao": confirmacao, "execucoes": [{k: v for k, v in r.items() if k != "eventos"} for r in finais],
               "resumo": resumo, "pareado": testes, "milp": milps, "manuais": manuais,
               "grades_no_prazo": grades, "procedencia": notas,
               "selecao": [{"metodo": m, **r} for m in METODOS for r in
                           ler(base / "selecao" / m / "ranking.json")],
               "configuracoes": [{"metodo": m, "tempo_s": selecao["tempo_s"], **v}
                                 for m, v in selecao["vencedores"].items()]}
    from openpyxl import Workbook
    livro = Workbook(write_only=True)
    for nome, linhas in tabelas.items():
        csv_tabela(pasta / (nome + ".csv"), linhas)
        aba = livro.create_sheet(nome)
        col = list(dict.fromkeys(k for r in linhas for k in r))
        aba.append(col)
        for r in linhas:
            aba.append([json.dumps(r[k], ensure_ascii=False) if isinstance(r.get(k), (dict, list))
                        else r.get(k) for k in col])
    livro.save(pasta / "resultados_ufes.xlsx")
    trecho = texto_tex(selecao, resumo, milps, manuais, testes)
    trecho += tabular("Iniciais locais do modelo com reserva docente",
                      ["Instância", "Semente", "FO", "Tempo (s)"],
                      [(r["instancia"], r["seed"], r["fo"], r["tempo_s"]) for r in iniciais])
    trecho += "\n\n" + tabular("Avaliações de configurações no irace",
                      ["Método", "Rodada", "Previstas", "Realizadas"],
                      [(r["metodo"].upper(), r["rodada"], r["solicitadas"], r["realizadas"])
                       for r in rodadas])
    trecho += "\n\n" + tabular("Finalistas e postos pareados na confirmação de treino",
                      ["Método", "Tempo (s)", "Finalista", "Factíveis", "Posto médio"],
                      [(r["metodo"].upper(), r["tempo_s"], r["id"], r["n"], r["posto"])
                       for r in confirmacao])
    if base.parent.name == ".tmp":
        trecho = r"\section*{Diagnóstico de publicação com a Toy}" + "\n" + trecho
    documentos(pasta, trecho)
    gravar(pasta / "origem_resultados.json", {"codigo": codigo(), "ambiente": ler(base / "estado.json"),
                                               "congelamento": selecao})
    # Inclui recibos, coleções SQLite, fontes LaTeX e melhores grades. Descarta auxiliares LaTeX.
    destino = base / "entrega_ufes.zip"
    tmp = destino.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3) as zip_:
        for p in sorted(base.rglob("*")):
            if (not p.is_file() or p in {tmp, destino} or "build" in p.relative_to(base).parts
                    or p.name.endswith(".lock")):
                continue
            zip_.write(p, p.relative_to(base))
        zip_.write(RAIZ / "integridade.json", "integridade_fontes.json")
    os.replace(tmp, destino)
    return {"arquivo": destino.name, "sha256": hash_arq(destino)}
