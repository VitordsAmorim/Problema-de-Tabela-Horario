"""
timetable.utils.comparativo_exporter
====================================

Gera o arquivo XLSX consolidado cross-instance a partir de uma lista de
linhas (uma por combinacao instancia x variante x construtivo).

Estrutura do arquivo:
    Aba "Comparativo Instancias" — todos os resultados brutos com destaque
                                   melhor/pior por (instancia, variante).
    Aba "Resumo por Variante"    — ranking de construtivos por (instancia, variante).
    Aba "Melhor Variante"        — qual variante venceu para cada (instancia, construtivo).
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


# ── Descricoes (usadas nas tabelas) ──────────────────────────────────────────
DESC_VARIANTE = {
    "v1": "gaps internos (span - qtd_aulas)",
    "v2": "aulas isoladas - todos os dias penalizados",
    "v3": "aulas isoladas - dias com aula unica isentos",
}

DESC_CONSTRUTIVO = {
    "guloso_restricao_mrv_lcv": "Guloso orientado por restricao (MRV + LCV deterministico)",
    "aleatorio":                "MRV + selecao aleatoria",
    "fo_gulosa_cpp":            "MRV + menor DeltaFO (equiv. C++)",
    "fo_elite":                 "MRV + top-N% pela FO (elite)",
    # Apelido legado
    "guloso":                   "Guloso orientado por restricao (MRV + LCV deterministico)",
}

# ── Estilos ──────────────────────────────────────────────────────────────────
_COR_CAB    = "1F3864"
_COR_V1     = "D6E4F0"
_COR_V2     = "E8F5E9"
_COR_V3     = "FFF8E1"
_COR_MELHOR = "C6EFCE"
_COR_PIOR   = "FFCCCC"
_COR_INV    = "FFD700"
_COR_BRANCO = "FFFFFF"
_COR_VAR    = {"v1": _COR_V1, "v2": _COR_V2, "v3": _COR_V3}

_BFINA = Border(
    left=Side(style="thin"),  right=Side(style="thin"),
    top=Side(style="thin"),   bottom=Side(style="thin"),
)


def _fill(c: str) -> PatternFill:
    return PatternFill("solid", fgColor=c)


def _escrever_cabecalho(ws, row: int, col: int, texto: str, largura: float | None = None) -> None:
    cel = ws.cell(row=row, column=col, value=texto)
    cel.font      = Font(bold=True, color="FFFFFF", size=10)
    cel.fill      = _fill(_COR_CAB)
    cel.border    = _BFINA
    cel.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if largura:
        ws.column_dimensions[get_column_letter(col)].width = largura


def _escrever_celula(ws, row: int, col: int, valor, cor: str = _COR_BRANCO) -> None:
    cel = ws.cell(row=row, column=col, value=valor)
    cel.fill      = _fill(cor)
    cel.border    = _BFINA
    cel.alignment = Alignment(horizontal="center", vertical="center")
    if isinstance(valor, float):
        cel.number_format = "0.0000"


# ── Schema da aba "Comparativo Instancias" ──────────────────────────────────
_COLS_DADOS = [
    ("instancia",                  "Instancia",               20),
    ("variante_janelas",           "Var.",                     7),
    ("construtivo",                "Construtivo",             16),
    ("FO_total",                   "FO Total",                10),
    ("hard_ok",                    "Hard OK",                  9),
    ("alocadas",                   "Alocadas",                10),
    ("nao_alocadas",               "Nao Aloc.",                9),
    ("total_aulas",                "Total Aulas",             11),
    ("n_falhas",                   "Falhas",                   8),
    ("tempo_s",                    "Tempo (s)",               10),
    ("pen_janelas_professor",      "Pen.Janelas",             12),
    ("pen_estabilidade_sala",      "Pen.EstSala",             12),
    ("pen_estabilidade_horario",   "Pen.EstHor",              11),
    ("pen_compactacao_curriculo",  "Pen.Compact",             11),
    ("pen_optativas_turno",        "Pen.Optativ",             11),
    ("pen_sobrecarga_professor",   "Pen.Sobrec",              11),
    ("custo_janelas_professor",    "Custo Jan.(xpeso)",       18),
    ("custo_estabilidade_sala",    "Custo EstSala(xpeso)",    20),
    ("custo_estabilidade_horario", "Custo EstHor(xpeso)",     19),
    ("custo_compactacao",          "Custo Compact(xpeso)",    20),
    ("custo_optativas_turno",      "Custo Optativ(xpeso)",    19),
    ("custo_sobrecarga_professor", "Custo Sobrec(xpeso)",     20),
    # ── Bloco ALNS (preenchido somente quando EXECUTAR_ALNS=True) ────────
    ("fo_pos_alns",                "FO pos-ALNS",             12),
    ("alns_ganho_abs",             "Ganho Abs ALNS",          14),
    ("alns_ganho_pct",             "Ganho % ALNS",            13),
    ("alns_iters",                 "ALNS Iters",              11),
    ("alns_aceitos",               "ALNS Aceitos",            13),
    ("alns_melhorias_best",        "ALNS MelhBest",           14),
    ("alns_tempo_s",               "ALNS Tempo (s)",          14),
]


def _melhor_pior_por_grupo(linhas: list[dict]) -> tuple[dict, dict]:
    grupos: dict[tuple, list[float]] = defaultdict(list)
    for l in linhas:
        grupos[(l["instancia"], l["variante_janelas"])].append(l["FO_total"])
    return (
        {k: min(vs) for k, vs in grupos.items()},
        {k: max(vs) for k, vs in grupos.items()},
    )


def _aba_comparativo(ws, linhas: list[dict]) -> None:
    for c, (_, txt, larg) in enumerate(_COLS_DADOS, 1):
        _escrever_cabecalho(ws, 1, c, txt, larg)
    ws.row_dimensions[1].height = 30

    mf, pf = _melhor_pior_por_grupo(linhas)
    for r, linha in enumerate(linhas, 2):
        chave = (linha["instancia"], linha["variante_janelas"])
        fo    = linha["FO_total"]
        cor   = _COR_VAR.get(linha["variante_janelas"], _COR_BRANCO)
        if fo == mf[chave]:       cor = _COR_MELHOR
        elif fo == pf[chave]:     cor = _COR_PIOR
        if not linha["hard_ok"]:  cor = _COR_INV
        for c, (campo, _, _) in enumerate(_COLS_DADOS, 1):
            _escrever_celula(ws, r, c, linha.get(campo), cor)

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False


def _aba_resumo(ws, linhas: list[dict]) -> None:
    cab = [
        ("Instancia", 20), ("Variante", 9), ("Desc. Variante", 44),
        ("Rank", 6), ("Construtivo", 16), ("Desc. Construtivo", 34),
        ("FO Total", 10), ("Hard OK", 9), ("Alocadas", 10),
        ("Nao Aloc.", 9), ("Falhas", 8), ("Pen. Janelas (bruta)", 20),
    ]
    for c, (t, w) in enumerate(cab, 1):
        _escrever_cabecalho(ws, 1, c, t, w)
    ws.row_dimensions[1].height = 30

    grupos: dict[tuple, list[dict]] = defaultdict(list)
    for l in linhas:
        grupos[(l["instancia"], l["variante_janelas"])].append(l)

    row = 2
    for chave in sorted(grupos.keys()):
        grupo = sorted(grupos[chave], key=lambda l: (not l["hard_ok"], l["FO_total"]))
        for rank, linha in enumerate(grupo, 1):
            var = linha["variante_janelas"]
            cor = _COR_VAR.get(var, _COR_BRANCO)
            if rank == 1:           cor = _COR_MELHOR
            if not linha["hard_ok"]: cor = _COR_INV
            vals = [
                linha["instancia"], var, DESC_VARIANTE.get(var, var),
                rank, linha["construtivo"],
                DESC_CONSTRUTIVO.get(linha["construtivo"], linha["construtivo"]),
                linha["FO_total"], linha["hard_ok"],
                linha["alocadas"], linha["nao_alocadas"],
                linha["n_falhas"], linha["pen_janelas_professor"],
            ]
            for c, v in enumerate(vals, 1):
                _escrever_celula(ws, row, c, v, cor)
            row += 1

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False


def _aba_melhor_variante(
    ws,
    linhas: list[dict],
    construtivos_ativos: list[str],
    variantes_ativas: list[str],
) -> None:
    """
    Monta a aba "Melhor Variante".

    Layout das colunas (em ordem):
        Instancia | Construtivo | Desc. Construtivo
        FO v1..vN              (uma por variante)
        Pen.Jan v1..vN         (uma por variante)
        Exp.Acion v1..vN       (acionamentos do reparo por explosão)
        Exp.Suc   v1..vN       (sucessos do reparo por explosão)
        Melhor Variante (menor FO)
    """
    cab_base = [("Instancia", 20), ("Construtivo", 16), ("Desc. Construtivo", 32)]
    cab_vars = (
        [(f"FO {v}",       10) for v in variantes_ativas]
        + [(f"Pen.Jan {v}", 12) for v in variantes_ativas]
        + [(f"Exp.Acion {v}", 12) for v in variantes_ativas]
        + [(f"Exp.Suc {v}",   11) for v in variantes_ativas]
    )
    cab_fim = [("Melhor Variante (menor FO)", 26)]
    cab = cab_base + cab_vars + cab_fim
    for c, (t, w) in enumerate(cab, 1):
        _escrever_cabecalho(ws, 1, c, t, w)
    ws.row_dimensions[1].height = 30

    idx: dict[tuple, dict] = {}
    for l in linhas:
        idx[(l["instancia"], l["variante_janelas"], l["construtivo"])] = l

    insts = sorted({l["instancia"] for l in linhas})
    n_var = len(variantes_ativas)
    row = 2

    # Coluna onde inicia cada bloco (1-based), para realçar a vencedora.
    base_fo       = 4
    base_pen      = base_fo  + n_var
    base_explosao = base_pen + n_var          # Exp.Acion
    base_sucesso  = base_explosao + n_var     # Exp.Suc
    fo_col      = {v: base_fo       + i for i, v in enumerate(variantes_ativas)}
    exp_col     = {v: base_explosao + i for i, v in enumerate(variantes_ativas)}
    suc_col     = {v: base_sucesso  + i for i, v in enumerate(variantes_ativas)}

    for inst in insts:
        for nome_c in construtivos_ativos:
            fos = {
                v: idx[(inst, v, nome_c)]["FO_total"]
                for v in variantes_ativas if (inst, v, nome_c) in idx
            }
            pens = {
                v: idx[(inst, v, nome_c)]["pen_janelas_professor"]
                for v in variantes_ativas if (inst, v, nome_c) in idx
            }
            exps = {
                v: idx[(inst, v, nome_c)].get("n_explosoes_tentadas", 0)
                for v in variantes_ativas if (inst, v, nome_c) in idx
            }
            sucs = {
                v: idx[(inst, v, nome_c)].get("n_explosoes_sucesso", 0)
                for v in variantes_ativas if (inst, v, nome_c) in idx
            }
            mv = min(fos, key=lambda v: fos[v]) if fos else "--"

            vals = [inst, nome_c, DESC_CONSTRUTIVO.get(nome_c, nome_c)]
            vals += [fos.get(v,  "") for v in variantes_ativas]
            vals += [pens.get(v, "") for v in variantes_ativas]
            vals += [exps.get(v, "") for v in variantes_ativas]
            vals += [sucs.get(v, "") for v in variantes_ativas]
            vals += [mv]

            total_cols = len(cab)
            for c, v in enumerate(vals, 1):
                cor = _COR_BRANCO
                # Destaca, na variante vencedora, todas as 4 métricas (FO, Pen, Exp, Suc)
                if c == fo_col.get(mv):  cor = _COR_MELHOR
                if c == exp_col.get(mv): cor = _COR_MELHOR
                if c == suc_col.get(mv): cor = _COR_MELHOR
                if c == total_cols:      cor = _COR_MELHOR
                _escrever_celula(ws, row, c, v, cor)
            row += 1

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False


def exportar_comparativo_instancias(
    linhas: list[dict],
    caminho_saida: Path,
    construtivos_ativos: list[str],
    variantes_ativas: list[str],
) -> Path:
    """
    Cria (ou sobrescreve) as 3 abas comparativas no arquivo indicado.

    Parametros
    ----------
    linhas : lista de dicts. Cada linha representa uma combinacao
             (instancia x variante x construtivo). Campos esperados: ver _COLS_DADOS.
    caminho_saida : caminho do arquivo .xlsx a ser gerado/atualizado.
    construtivos_ativos : ordem dos construtivos para a aba "Melhor Variante".
    variantes_ativas    : ordem das variantes para as abas.
    """
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)

    if caminho_saida.exists():
        wb = openpyxl.load_workbook(caminho_saida)
    else:
        wb = openpyxl.Workbook()
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]

    for nome in ["Comparativo Instancias", "Resumo por Variante", "Melhor Variante"]:
        if nome in wb.sheetnames:
            del wb[nome]

    _aba_comparativo(wb.create_sheet("Comparativo Instancias"), linhas)
    _aba_resumo(wb.create_sheet("Resumo por Variante"), linhas)
    _aba_melhor_variante(wb.create_sheet("Melhor Variante"), linhas, construtivos_ativos, variantes_ativas)

    wb.save(caminho_saida)
    return caminho_saida


def construir_linha_comparativo(
    *,
    nome_instancia: str,
    variante: str,
    construtivo: str,
    res,
    aulas_alocadas: int,
    nao_alocadas: int,
    total_aulas: int,
    n_falhas: int,
    tempo_s: float | None,
    n_explosoes_tentadas: int = 0,
    n_explosoes_sucesso:  int = 0,
    alns_info: dict | None = None,
) -> dict:
    """
    Constroi um dict no formato esperado pelo consolidador a partir do
    resultado de uma execucao (variante x construtivo) para uma instancia.

    Parâmetros adicionais:
        n_explosoes_tentadas : nº de vezes em que o mecanismo de explosão
                               (ejection chain) foi acionado pelo construtivo.
        n_explosoes_sucesso  : subconjunto de acionamentos que efetivamente
                               alocaram a aula bloqueada.
        alns_info            : dicionário com métricas do ALNS aplicado
                               partindo da solução deste construtivo. Chaves
                               esperadas:
                                 - "fo_antes"        (float)
                                 - "fo_depois"      (float)
                                 - "iters"          (int)
                                 - "aceitos"        (int)
                                 - "melhorias_best" (int)
                                 - "tempo_s"        (float)
                               Se None ou vazio, as colunas ALNS no XLSX
                               ficam zeradas/vazias.
    """
    pens   = res.soft_penalidades or {}
    custos = res.soft_custos      or {}

    # ── Bloco ALNS (zera com segurança se a etapa não foi executada) ───────
    if alns_info:
        fo_antes  = float(alns_info.get("fo_antes",  res.objetivo))
        fo_depois = float(alns_info.get("fo_depois", res.objetivo))
        ganho_abs = round(fo_antes - fo_depois, 4)
        ganho_pct = (
            round(100.0 * (fo_antes - fo_depois) / fo_antes, 3)
            if fo_antes > 0.0 else 0.0
        )
        alns_block = {
            "fo_pos_alns":         round(fo_depois, 4),
            "alns_ganho_abs":      ganho_abs,
            "alns_ganho_pct":      ganho_pct,
            "alns_iters":          int(alns_info.get("iters", 0)),
            "alns_aceitos":        int(alns_info.get("aceitos", 0)),
            "alns_melhorias_best": int(alns_info.get("melhorias_best", 0)),
            "alns_tempo_s":        round(float(alns_info.get("tempo_s", 0.0)), 3),
        }
    else:
        alns_block = {
            "fo_pos_alns":         "",
            "alns_ganho_abs":      "",
            "alns_ganho_pct":      "",
            "alns_iters":          "",
            "alns_aceitos":        "",
            "alns_melhorias_best": "",
            "alns_tempo_s":        "",
        }

    linha = {
        "instancia":                  nome_instancia,
        "variante_janelas":           variante,
        "construtivo":                construtivo,
        "FO_total":                   round(res.objetivo, 4),
        "hard_ok":                    res.hard_ok,
        "alocadas":                   aulas_alocadas,
        "nao_alocadas":               nao_alocadas,
        "total_aulas":                total_aulas,
        "n_falhas":                   n_falhas,
        "tempo_s":                    round(tempo_s, 3) if tempo_s is not None else 0.0,
        "pen_janelas_professor":      round(pens.get("janelas_professor", 0), 4),
        "pen_estabilidade_sala":      round(pens.get("estabilidade_sala", 0), 4),
        "pen_estabilidade_horario":   round(pens.get("estabilidade_horario", 0), 4),
        "pen_compactacao_curriculo":  round(pens.get("compactacao_curriculo", 0), 4),
        "pen_optativas_turno":        round(pens.get("optativas_turno", 0), 4),
        "pen_sobrecarga_professor":   round(pens.get("sobrecarga_professor", 0), 4),
        "custo_janelas_professor":    round(custos.get("janelas_professor", 0), 4),
        "custo_estabilidade_sala":    round(custos.get("estabilidade_sala", 0), 4),
        "custo_estabilidade_horario": round(custos.get("estabilidade_horario", 0), 4),
        "custo_compactacao":          round(custos.get("compactacao_curriculo", 0), 4),
        "custo_optativas_turno":      round(custos.get("optativas_turno", 0), 4),
        "custo_sobrecarga_professor": round(custos.get("sobrecarga_professor", 0), 4),
        "n_explosoes_tentadas":       int(n_explosoes_tentadas),
        "n_explosoes_sucesso":        int(n_explosoes_sucesso),
    }
    linha.update(alns_block)
    return linha

