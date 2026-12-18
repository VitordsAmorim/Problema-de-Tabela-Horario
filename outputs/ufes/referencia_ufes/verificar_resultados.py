"""Confere, sem escrever, os resultados Manual que alimentam artigo e dissertação."""

from __future__ import annotations

import csv
import json
from collections import Counter

from openpyxl import load_workbook

from calcular_fo_ufes import (
    COMPONENTES,
    INSTANCIAS,
    PASTA,
    ROOT,
    assinatura_modelo,
    conferir_geracao,
    conferir_horario,
    entradas,
    ler_txt,
    montar_contexto,
    montar_solucao,
    sha256,
)


def verificar() -> None:
    manifesto = json.loads((PASTA / "resultados/manifesto.json").read_text(encoding="utf-8"))
    conferir_geracao(manifesto["geracao"])
    assert assinatura_modelo() == manifesto["assinatura_modelo"], "Modelo divergente"
    pesos = manifesto["pesos"]
    assert sha256(ROOT / pesos["arquivo"]) == pesos["sha256"], "Pesos divergentes"
    for campo in ("script", "script_alegre"):
        script = manifesto[campo]
        assert sha256(ROOT / script["arquivo"]) == script["sha256"], "Script divergente"
    for grupo in ("publicacao", "planilhas_sha256"):
        for nome, esperado in manifesto[grupo].items():
            assert sha256(ROOT / nome) == esperado, f"Saída divergente: {nome}"

    with (PASTA / "resultados/fo_ufes.csv").open(encoding="utf-8", newline="") as arquivo:
        resultados = list(csv.DictReader(arquivo))
    assert len(resultados) == len(INSTANCIAS)
    assert {r["instancia"] for r in resultados} == set(INSTANCIAS)
    macros = (PASTA / "resultados/valores_manual.tex").read_text(encoding="utf-8")

    for linha in resultados:
        inst = linha["instancia"]
        ctx = montar_contexto(entradas(inst)["instancia"])
        encontros = ler_txt(PASTA / "solucoes" / f"{inst}.txt")
        conferir_horario(inst, encontros, ctx)
        sol = montar_solucao(encontros, ctx)
        aval = ctx.avaliador.avaliar(sol)
        assert aval.hard_ok, (inst, aval.violacoes_hard)
        assert aval.stats == {"total_aulas": len(ctx.aulas), "alocadas": len(ctx.aulas)}
        assert int(linha["aulas"]) == len(ctx.aulas)
        assert linha["factivel"] == "True" and int(linha["violacoes_hard"]) == 0
        assert aval.objetivo == float(linha["fo"]) == manifesto["avaliacao"][inst]["fo"]
        assert sum(float(linha[c]) for c in COMPONENTES) == aval.objetivo
        for componente in COMPONENTES:
            assert aval.soft_custos[componente] == float(linha[componente])
        macro = rf"\csname ManualFO@{inst}\endcsname" + "{" + f"{aval.objetivo:g}" + "}"
        assert macro in macros, f"Valor LaTeX divergente: {inst}"

        with (PASTA / "salas" / f"{inst}.csv").open(encoding="utf-8", newline="") as arquivo:
            salas = list(csv.DictReader(arquivo))
        def chaves(itens: list[dict]) -> Counter:
            return Counter(
                (r["curso"], int(r["dia"]), int(r["horario"]), r["professor"], r["recurso"])
                for r in itens
            )
        assert chaves(salas) == chaves(encontros), f"Salas e solução divergentes: {inst}"
        assert all(int(r["viola_tipo_ou_capacidade"]) == 0 for r in salas)
        nome_planilha = f"outputs/ufes/referencia_ufes/excel/UFES_{inst}.xlsx"
        if nome_planilha in manifesto["planilhas_sha256"]:
            wb = load_workbook(ROOT / nome_planilha, data_only=True)
            ws = wb["Análise FO"]
            assert float(ws["D9"].value) == aval.objetivo, f"Total Excel divergente: {inst}"
            for row in ws.iter_rows(min_row=3, max_row=8, values_only=True):
                nome = row[0]
                if nome == "Períodos vagos entre aulas do professor":
                    nome = "janelas_professor"
                assert float(row[3]) == aval.soft_custos[nome]
            wb.close()
        print(f"{inst}: {len(encontros)} aulas, FO {aval.objetivo:g}, factível e rastreável")
    print("OK: hashes, cobertura, horários, salas, parcelas, Excel e LaTeX conferidos.")


if __name__ == "__main__":
    verificar()
