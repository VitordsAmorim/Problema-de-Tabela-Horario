"""
timetable.utils.comparativo_alns_exporter
==========================================

Exportador do comparativo DIRETO entre as duas implementações de ALNS
(``sbpo`` × ``proposto``), gerado quando ``ALNS_VARIANTE="ambos"``.

Cada linha corresponde a um par (variante_janelas × construtivo) no qual os
dois ALNS foram executados a partir da MESMA solução construtiva. Como ambos
partem da mesma origem e usam a mesma FO, a comparação de ``fo_depois`` é
direta: vence o de MENOR FO (problema de minimização).

Nota: ``proposto`` é o ALNS do projeto (antes chamado ``atual``).

Saídas:
    - ``exportar_comparativo_alns_metodos`` → XLSX por instância.
    - ``imprimir_comparativo_alns_metodos`` → tabela no terminal.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Sequence

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


# Colunas: (chave_no_dict, rótulo, formato_numérico_ou_None)
_COLUNAS: Sequence[tuple] = (
    ("instancia",              "Instância",           None),
    ("variante",               "Variante",            None),
    ("construtivo",            "Construtivo",         None),
    ("fo_inicial",             "FO inicial",          "0.0000"),
    ("sbpo_fo",                "SBPO FO",             "0.0000"),
    ("proposto_fo",            "Proposto FO",         "0.0000"),
    ("vencedor",               "Vencedor",            None),
    ("dif_fo",                 "Δ (proposto−sbpo)",   "0.0000"),
    ("dif_pct",                "Δ %",                 "0.00"),
    ("sbpo_ganho",             "SBPO ganho",          "0.0000"),
    ("proposto_ganho",         "Proposto ganho",      "0.0000"),
    ("sbpo_iters",             "SBPO iters",          None),
    ("proposto_iters",         "Proposto iters",      None),
    ("sbpo_aceitos",           "SBPO aceitos",        None),
    ("proposto_aceitos",       "Proposto aceitos",    None),
    ("sbpo_melhorias_best",    "SBPO melh. best",     None),
    ("proposto_melhorias_best","Proposto melh. best", None),
    ("sbpo_tempo_s",           "SBPO tempo (s)",      "0.00"),
    ("proposto_tempo_s",       "Proposto tempo (s)",  "0.00"),
)


def _enriquecer(linha: Dict) -> Dict:
    """Adiciona vencedor, diferença absoluta e percentual entre os métodos."""
    out = dict(linha)
    sbpo = float(linha["sbpo_fo"])
    proposto = float(linha["proposto_fo"])
    dif = proposto - sbpo  # > 0 → sbpo melhor (menor FO)
    if abs(dif) < 1e-9:
        out["vencedor"] = "empate"
    elif sbpo < proposto:
        out["vencedor"] = "sbpo"
    else:
        out["vencedor"] = "proposto"
    out["dif_fo"] = dif
    # Δ % relativo ao pior dos dois (positivo = sbpo melhor em %).
    base = max(abs(sbpo), abs(proposto), 1e-9)
    out["dif_pct"] = 100.0 * dif / base
    return out


def imprimir_comparativo_alns_metodos(linhas: List[Dict]) -> None:
    """Imprime uma tabela resumida no terminal."""
    if not linhas:
        return
    print("\n--- COMPARATIVO ALNS (sbpo x proposto) ---")
    cab = f"  {'variante':<8}  {'construtivo':<26}  {'SBPO FO':>11}  {'Proposto FO':>13}  {'vencedor':<9}  {'Δ%':>7}"
    print(cab)
    print(f"  {'-'*8}  {'-'*26}  {'-'*11}  {'-'*13}  {'-'*9}  {'-'*7}")
    for ln in linhas:
        e = _enriquecer(ln)
        print(
            f"  {e['variante']:<8}  {e['construtivo']:<26}  "
            f"{e['sbpo_fo']:11.4f}  {e['proposto_fo']:13.4f}  "
            f"{e['vencedor']:<9}  {e['dif_pct']:>6.2f}%"
        )


def exportar_comparativo_alns_metodos(
    *,
    linhas: List[Dict],
    caminho_saida: Path,
) -> Path:
    """
    Gera um XLSX com uma linha por par (variante × construtivo), comparando
    os dois ALNS. Devolve o caminho do arquivo escrito.
    """
    caminho_saida = Path(caminho_saida)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "ALNS sbpo x proposto"

    # Estilos
    fonte_cab = Font(bold=True, color="FFFFFF")
    fill_cab = PatternFill("solid", fgColor="305496")
    fill_sbpo = PatternFill("solid", fgColor="E2EFDA")      # verde claro
    fill_proposto = PatternFill("solid", fgColor="FCE4D6")  # laranja claro
    centro = Alignment(horizontal="center", vertical="center")
    borda = Border(*[Side(style="thin", color="D9D9D9")] * 4)

    # Cabeçalho
    for col_idx, (_chave, rotulo, _fmt) in enumerate(_COLUNAS, start=1):
        c = ws.cell(row=1, column=col_idx, value=rotulo)
        c.font = fonte_cab
        c.fill = fill_cab
        c.alignment = centro
        c.border = borda

    # Linhas
    for r, linha in enumerate(linhas, start=2):
        e = _enriquecer(linha)
        for col_idx, (chave, _rotulo, fmt) in enumerate(_COLUNAS, start=1):
            valor = e.get(chave)
            c = ws.cell(row=r, column=col_idx, value=valor)
            c.alignment = centro
            c.border = borda
            if fmt and isinstance(valor, (int, float)):
                c.number_format = fmt
            if chave.startswith("sbpo_"):
                c.fill = fill_sbpo
            elif chave.startswith("proposto_"):
                c.fill = fill_proposto
            if chave == "vencedor" and isinstance(valor, str):
                c.font = Font(bold=True, color="548235" if valor == "sbpo" else
                              ("C55A11" if valor == "proposto" else "808080"))

    # Largura das colunas
    for col_idx, (_chave, rotulo, _fmt) in enumerate(_COLUNAS, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = max(12, len(rotulo) + 2)

    ws.freeze_panes = "A2"

    # ── Aba de resumo: agregados sbpo x proposto ────────────────────────────
    if linhas:
        ws2 = wb.create_sheet("Resumo")
        enriquecidas = [_enriquecer(l) for l in linhas]
        n = len(enriquecidas)
        media_sbpo = sum(e["sbpo_fo"] for e in enriquecidas) / n
        media_proposto = sum(e["proposto_fo"] for e in enriquecidas) / n
        vitorias_sbpo = sum(1 for e in enriquecidas if e["vencedor"] == "sbpo")
        vitorias_proposto = sum(1 for e in enriquecidas if e["vencedor"] == "proposto")
        empates = sum(1 for e in enriquecidas if e["vencedor"] == "empate")
        tempo_sbpo = sum(e["sbpo_tempo_s"] for e in enriquecidas)
        tempo_proposto = sum(e["proposto_tempo_s"] for e in enriquecidas)

        resumo = [
            ("Pares comparados", n),
            ("FO média — SBPO", round(media_sbpo, 4)),
            ("FO média — Proposto", round(media_proposto, 4)),
            ("Δ médio (proposto−sbpo)", round(media_proposto - media_sbpo, 4)),
            ("Vitórias SBPO", vitorias_sbpo),
            ("Vitórias Proposto", vitorias_proposto),
            ("Empates", empates),
            ("Tempo total SBPO (s)", round(tempo_sbpo, 2)),
            ("Tempo total Proposto (s)", round(tempo_proposto, 2)),
        ]
        for r, (rotulo, valor) in enumerate(resumo, start=1):
            cr = ws2.cell(row=r, column=1, value=rotulo)
            cr.font = Font(bold=True)
            ws2.cell(row=r, column=2, value=valor)
        ws2.column_dimensions["A"].width = 26
        ws2.column_dimensions["B"].width = 16

    wb.save(caminho_saida)
    return caminho_saida
