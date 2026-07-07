"""
timetable.experiments.avaliacao_operadores_xlsx
===============================================

Consolida os CSVs por operador do ALNS "proposto" numa **planilha única de
avaliação** (``outputs/analises/avaliacao_operadores.xlsx``), com rankings de
eficiência para destrutivos e reparos lado a lado.

Entrada
-------
- ``outputs/analises/destrutivos/*__destrutivos.csv``  (uma linha por destrutivo,
  por instância; gerado por ``destrutivos_stats.py``).
- ``outputs/analises/reparos/*__reparos.csv``          (idem, reparos; gerado por
  ``reparos_stats.py``).

Colunas de entrada (ambos): ``instancia, operador, chamadas, aceitos, melhorias,
taxa_melhora_pct, ganho_fo_total, ganho_fo_medio, peso_final``.

Saída (abas)
------------
- ``Leia-me``               — objetivo, fonte, fórmula do escore, ressalvas.
- ``Destrutivos (detalhe)`` — linhas cruas de todas as instâncias.
- ``Ranking Destrutivos``   — agregado por operador (soma/média entre instâncias),
  escore de eficiência e posição.
- ``Reparos (detalhe)``     — idem, reparos.
- ``Ranking Reparos``       — idem, reparos.

Escore de eficiência (documentado, reproduzível e ajustável)
------------------------------------------------------------
Para cada grupo (destrutivos / reparos), agregam-se as métricas por operador
somando ``chamadas / aceitos / melhorias / ganho_fo_total`` entre as instâncias e
recomputando ``taxa_melhora_pct`` e ``ganho_fo_medio`` a partir das somas;
``peso_final`` é a média entre instâncias. Em seguida, três SINAIS DE QUALIDADE
são normalizados por *min-max* para [0, 1] entre os operadores do grupo:

    ganho_fo_total, taxa_melhora_pct, peso_final

e o escore é a média simples dos três normalizados:

    escore = (norm(ganho_fo_total) + norm(taxa_melhora_pct) + norm(peso_final)) / 3

``chamadas`` (exposição/uso) é reportada como contexto, mas NÃO entra no escore de
qualidade — é reflexo da frequência de seleção (já correlacionada ao ``peso_final``)
e penalizaria operadores raramente escolhidos porém bons. Pesos iguais (1/3) são
um ponto de partida neutro; para reponderar, ajuste ``PESOS_ESCORE`` abaixo.

Uso
---
    python -m timetable.experiments.avaliacao_operadores_xlsx
    # ou, standalone (sem importar o pacote):
    python timetable/experiments/avaliacao_operadores_xlsx.py \
        --raiz . --saida outputs/analises/avaliacao_operadores.xlsx

Este módulo depende apenas da biblioteca padrão + openpyxl (sem importar o solver),
para poder rodar de forma isolada e barata.
"""

from __future__ import annotations

import argparse
import csv
import glob
import os
from datetime import datetime
from typing import Dict, List, Optional, Sequence, Tuple

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------

# Sinais de qualidade usados no escore e seus pesos (devem somar 1.0). Ajuste
# aqui para reponderar o ranking sem tocar no restante do código.
PESOS_ESCORE: Dict[str, float] = {
    "ganho_fo_total": 1 / 3,
    "taxa_melhora_pct": 1 / 3,
    "peso_final": 1 / 3,
}

# Colunas numéricas lidas dos CSVs.
_NUM_COLS = (
    "chamadas",
    "aceitos",
    "melhorias",
    "taxa_melhora_pct",
    "ganho_fo_total",
    "ganho_fo_medio",
    "peso_final",
)

# Estilo
_FILL_HEADER = PatternFill("solid", fgColor="1F4E78")
_FILL_TOP1 = PatternFill("solid", fgColor="C6EFCE")
_FILL_TOP2 = PatternFill("solid", fgColor="E2EFDA")
_FILL_NOTE = PatternFill("solid", fgColor="FFF2CC")
_FONT_HEADER = Font(bold=True, color="FFFFFF")
_FONT_TITLE = Font(bold=True, size=13)
_THIN = Side(style="thin", color="BFBFBF")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)


# ---------------------------------------------------------------------------
# Leitura / agregação
# ---------------------------------------------------------------------------


def _ler_csvs(padrao: str) -> List[Dict[str, object]]:
    """Lê todos os CSVs que casam com ``padrao`` e devolve as linhas parseadas."""
    linhas: List[Dict[str, object]] = []
    for caminho in sorted(glob.glob(padrao)):
        with open(caminho, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                reg: Dict[str, object] = {
                    "instancia": row.get("instancia", ""),
                    "operador": row.get("operador", ""),
                }
                for c in _NUM_COLS:
                    try:
                        reg[c] = float(row.get(c, 0) or 0)
                    except (TypeError, ValueError):
                        reg[c] = 0.0
                linhas.append(reg)
    return linhas


def _agregar_por_operador(linhas: Sequence[Dict[str, object]]) -> List[Dict[str, object]]:
    """
    Agrega por operador entre instâncias: soma chamadas/aceitos/melhorias/
    ganho_fo_total; recomputa taxa e ganho médio; média do peso_final.
    """
    acc: Dict[str, Dict[str, float]] = {}
    n_inst: Dict[str, int] = {}
    for r in linhas:
        op = str(r["operador"])
        a = acc.setdefault(
            op,
            {
                "chamadas": 0.0,
                "aceitos": 0.0,
                "melhorias": 0.0,
                "ganho_fo_total": 0.0,
                "peso_soma": 0.0,
            },
        )
        a["chamadas"] += float(r["chamadas"])
        a["aceitos"] += float(r["aceitos"])
        a["melhorias"] += float(r["melhorias"])
        a["ganho_fo_total"] += float(r["ganho_fo_total"])
        a["peso_soma"] += float(r["peso_final"])
        n_inst[op] = n_inst.get(op, 0) + 1

    saida: List[Dict[str, object]] = []
    for op, a in acc.items():
        ch = a["chamadas"]
        mel = a["melhorias"]
        ni = max(n_inst[op], 1)
        saida.append(
            {
                "operador": op,
                "n_instancias": ni,
                "chamadas": int(ch),
                "aceitos": int(a["aceitos"]),
                "melhorias": int(mel),
                "taxa_melhora_pct": round(100.0 * mel / ch, 2) if ch else 0.0,
                "ganho_fo_total": round(a["ganho_fo_total"], 4),
                "ganho_fo_medio": round(a["ganho_fo_total"] / mel, 4) if mel else 0.0,
                "peso_final_medio": round(a["peso_soma"] / ni, 6),
            }
        )
    return saida


def _minmax(valores: Sequence[float]) -> List[float]:
    if not valores:
        return []
    lo, hi = min(valores), max(valores)
    if hi - lo < 1e-12:
        # métrica sem poder de discriminação neste grupo → contribui 0 a todos
        # (deslocamento uniforme não altera o ranking).
        return [0.0 for _ in valores]
    return [(v - lo) / (hi - lo) for v in valores]


def _ranquear(agregados: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Adiciona colunas de escore normalizado e posição; ordena por escore desc."""
    if not agregados:
        return []

    norm = {
        met: _minmax(
            [float(a[met if met != "peso_final" else "peso_final_medio"]) for a in agregados]
        )
        for met in PESOS_ESCORE
    }
    for i, a in enumerate(agregados):
        escore = sum(PESOS_ESCORE[met] * norm[met][i] for met in PESOS_ESCORE)
        a["escore_eficiencia"] = round(escore, 4)

    agregados.sort(
        key=lambda a: (
            -float(a["escore_eficiencia"]),
            -float(a["ganho_fo_total"]),
            -float(a["taxa_melhora_pct"]),
            str(a["operador"]),
        )
    )
    for pos, a in enumerate(agregados, start=1):
        a["posicao"] = pos
    return agregados


# ---------------------------------------------------------------------------
# Escrita das abas
# ---------------------------------------------------------------------------


def _cabecalho(ws: Worksheet, colunas: Sequence[str], linha: int = 1) -> None:
    for j, nome in enumerate(colunas, start=1):
        c = ws.cell(row=linha, column=j, value=nome)
        c.fill = _FILL_HEADER
        c.font = _FONT_HEADER
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = _BORDER
    ws.freeze_panes = ws.cell(row=linha + 1, column=1)


def _autolargura(ws: Worksheet, larguras: Dict[int, int]) -> None:
    for col, w in larguras.items():
        ws.column_dimensions[get_column_letter(col)].width = w


def _aba_detalhe(wb: Workbook, titulo: str, linhas: Sequence[Dict[str, object]]) -> None:
    ws = wb.create_sheet(titulo)
    cols = [
        "instancia",
        "operador",
        "chamadas",
        "aceitos",
        "melhorias",
        "taxa_melhora_pct",
        "ganho_fo_total",
        "ganho_fo_medio",
        "peso_final",
    ]
    _cabecalho(ws, cols)
    if not linhas:
        ws.cell(
            row=2,
            column=1,
            value="Sem dados ainda — rode o experimento "
            "(python -m timetable.cli) na máquina Windows para gerar os CSVs.",
        )
        ws.cell(row=2, column=1).fill = _FILL_NOTE
        _autolargura(ws, {1: 18, 2: 30})
        return
    # ordena por instancia, depois operador
    linhas = sorted(linhas, key=lambda r: (str(r["instancia"]), str(r["operador"])))
    for i, r in enumerate(linhas, start=2):
        for j, c in enumerate(cols, start=1):
            cell = ws.cell(row=i, column=j, value=r.get(c, ""))
            cell.border = _BORDER
            if c in ("ganho_fo_total", "ganho_fo_medio"):
                cell.number_format = "0.0000"
            elif c == "taxa_melhora_pct":
                cell.number_format = "0.00"
            elif c == "peso_final":
                cell.number_format = "0.000000"
    _autolargura(ws, {1: 16, 2: 30, 3: 11, 4: 10, 5: 11, 6: 17, 7: 15, 8: 15, 9: 13})


def _aba_ranking(wb: Workbook, titulo: str, agregados: Sequence[Dict[str, object]]) -> None:
    ws = wb.create_sheet(titulo)
    cols = [
        "posicao",
        "operador",
        "escore_eficiencia",
        "n_instancias",
        "chamadas",
        "aceitos",
        "melhorias",
        "taxa_melhora_pct",
        "ganho_fo_total",
        "ganho_fo_medio",
        "peso_final_medio",
    ]
    _cabecalho(ws, cols)
    if not agregados:
        ws.cell(
            row=2,
            column=1,
            value="Sem dados ainda — gere os CSVs rodando o " "experimento na máquina Windows.",
        )
        ws.cell(row=2, column=1).fill = _FILL_NOTE
        _autolargura(ws, {1: 9, 2: 34})
        return
    for i, r in enumerate(agregados, start=2):
        for j, c in enumerate(cols, start=1):
            cell = ws.cell(row=i, column=j, value=r.get(c, ""))
            cell.border = _BORDER
            if c in ("ganho_fo_total", "ganho_fo_medio"):
                cell.number_format = "0.0000"
            elif c in ("taxa_melhora_pct", "escore_eficiencia"):
                cell.number_format = "0.00" if c == "taxa_melhora_pct" else "0.0000"
            elif c == "peso_final_medio":
                cell.number_format = "0.000000"
        # destaca os dois primeiros colocados
        if r.get("posicao") == 1:
            for j in range(1, len(cols) + 1):
                ws.cell(row=i, column=j).fill = _FILL_TOP1
        elif r.get("posicao") == 2:
            for j in range(1, len(cols) + 1):
                ws.cell(row=i, column=j).fill = _FILL_TOP2
    _autolargura(ws, {1: 9, 2: 34, 3: 16, 4: 12, 5: 11, 6: 10, 7: 11, 8: 17, 9: 15, 10: 15, 11: 17})


def _aba_leia_me(wb: Workbook, n_destr_inst: int, n_rep_inst: int) -> None:
    ws = wb.create_sheet("Leia-me", 0)
    ws.sheet_view.showGridLines = False
    linhas = [
        ("Avaliação de operadores do ALNS — destrutivos e reparos", _FONT_TITLE),
        (f"Gerado em {datetime.now():%Y-%m-%d %H:%M}", None),
        ("", None),
        ("Fonte:", Font(bold=True)),
        (
            "  outputs/analises/destrutivos/*__destrutivos.csv  "
            f"({n_destr_inst} instância(s) encontrada(s))",
            None,
        ),
        (
            "  outputs/analises/reparos/*__reparos.csv          "
            f"({n_rep_inst} instância(s) encontrada(s))",
            None,
        ),
        ("", None),
        ("Escore de eficiência (0 a 1, maior é melhor):", Font(bold=True)),
        ("  Agrega por operador entre instâncias (soma de chamadas/aceitos/", None),
        ("  melhorias/ganho_fo_total; taxa e ganho médio recomputados; peso_final", None),
        ("  = média). Normaliza min-max, entre os operadores do grupo, três sinais", None),
        ("  de qualidade e faz a média ponderada:", None),
        ("      escore = 1/3·norm(ganho_fo_total) + 1/3·norm(taxa_melhora_pct)", None),
        ("               + 1/3·norm(peso_final)", None),
        ("  Pesos em PESOS_ESCORE (edite para reponderar). 'chamadas' é contexto", None),
        ("  de uso e NÃO entra no escore (reflete frequência de seleção).", None),
        ("", None),
        ("Ressalvas metodológicas:", Font(bold=True)),
        ("  • O escore é relativo ao conjunto avaliado (min-max) — comparável", None),
        ("    dentro de um grupo, não entre execuções diferentes.", None),
        ("  • Com 1 só instância, o ranking reflete apenas aquela instância;", None),
        ("    rode as 5 instâncias para conclusões robustas.", None),
        ("  • Escore alto com poucas 'chamadas' pode indicar operador subutilizado", None),
        ("    mas promissor — inspecione as colunas cruas antes de descartar.", None),
    ]
    for i, (txt, fonte) in enumerate(linhas, start=1):
        c = ws.cell(row=i, column=1, value=txt)
        if fonte is not None:
            c.font = fonte
    ws.column_dimensions["A"].width = 82


# ---------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------


def gerar_avaliacao_xlsx(*, raiz: str = ".", saida: Optional[str] = None) -> str:
    """
    Lê os CSVs sob ``<raiz>/outputs/analises/{destrutivos,reparos}`` e grava a
    planilha de avaliação. Retorna o caminho do arquivo gerado.
    """
    base = os.path.join(raiz, "outputs", "analises")
    destr = _ler_csvs(os.path.join(base, "destrutivos", "*__destrutivos.csv"))
    rep = _ler_csvs(os.path.join(base, "reparos", "*__reparos.csv"))

    rank_destr = _ranquear(_agregar_por_operador(destr))
    rank_rep = _ranquear(_agregar_por_operador(rep))

    n_di = len({str(r["instancia"]) for r in destr})
    n_ri = len({str(r["instancia"]) for r in rep})

    wb = Workbook()
    # remove a aba default vazia (Leia-me é criada em posição 0)
    wb.remove(wb.active)
    _aba_leia_me(wb, n_di, n_ri)
    _aba_detalhe(wb, "Destrutivos (detalhe)", destr)
    _aba_ranking(wb, "Ranking Destrutivos", rank_destr)
    _aba_detalhe(wb, "Reparos (detalhe)", rep)
    _aba_ranking(wb, "Ranking Reparos", rank_rep)

    if saida is None:
        saida = os.path.join(base, "avaliacao_operadores.xlsx")
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    wb.save(saida)
    return saida


def main(argv: Optional[Sequence[str]] = None) -> None:
    p = argparse.ArgumentParser(
        description="Consolida CSVs de operadores do ALNS " "numa planilha de avaliação/ranking."
    )
    p.add_argument("--raiz", default=".", help="raiz do projeto (contém outputs/).")
    p.add_argument(
        "--saida",
        default=None,
        help="caminho do .xlsx (default: outputs/analises/avaliacao_operadores.xlsx).",
    )
    args = p.parse_args(argv)
    caminho = gerar_avaliacao_xlsx(raiz=args.raiz, saida=args.saida)
    print(f"[avaliacao] planilha salva: {caminho}")


if __name__ == "__main__":
    main()
