from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


# ---------------------------------------------------------------------------
# Helpers de renderização
# ---------------------------------------------------------------------------

_COR_HEADER     = "#2F5496"
_COR_TOTAL      = "#D6E4F0"
_COR_LINHA_PAR  = "#EBF3FB"
_COR_LINHA_IMPAR = "#FFFFFF"


def _fig_tabela(
    titulo: str,
    colunas: List[str],
    linhas: List[List[str]],
    col_widths: List[float] | None = None,
) -> plt.Figure:
    """Cria uma figura matplotlib com uma tabela formatada."""
    n_linhas = len(linhas)
    altura = max(4.0, 1.5 + n_linhas * 0.35)
    fig, ax = plt.subplots(figsize=(14, altura))
    ax.axis("off")
    fig.suptitle(titulo, fontsize=13, fontweight="bold", y=1.0)

    if not linhas:
        ax.text(0.5, 0.5, "Nenhuma violação registrada.", ha="center",
                va="center", fontsize=11, color="gray")
        return fig

    table = ax.table(
        cellText=linhas,
        colLabels=colunas,
        cellLoc="left",
        loc="center",
        bbox=[0, 0, 1, 1],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.5)

    if col_widths:
        for j, w in enumerate(col_widths):
            for i in range(n_linhas + 1):
                table[i, j].set_width(w)
    else:
        table.auto_set_column_width(range(len(colunas)))

    # Cabeçalho
    for j in range(len(colunas)):
        cell = table[0, j]
        cell.set_facecolor(_COR_HEADER)
        cell.set_text_props(color="white", fontweight="bold")

    # Linhas de dados
    for i, linha in enumerate(linhas, start=1):
        eh_total = any(str(v).strip().upper() == "TOTAL" for v in linha)
        for j in range(len(colunas)):
            cell = table[i, j]
            if eh_total:
                cell.set_facecolor(_COR_TOTAL)
                cell.set_text_props(fontweight="bold")
            else:
                cell.set_facecolor(_COR_LINHA_PAR if i % 2 == 0 else _COR_LINHA_IMPAR)

    return fig


def _salvar(pdf: PdfPages, fig: plt.Figure) -> None:
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def _fmt(valor: float) -> str:
    return f"{valor:.4f}"


def _pct(valor: float, total: float) -> str:
    if total == 0:
        return "0.00%"
    return f"{100 * valor / total:.1f}%"


# ---------------------------------------------------------------------------
# Página 1 — Resumo da FO
# ---------------------------------------------------------------------------

def _pagina_resumo(
    pdf: PdfPages,
    soft_custos: Dict[str, float],
    soft_penalidades: Dict[str, float],
    pesos_soft: Dict[str, float],
    objetivo: float,
    nome_construtivo: str,
) -> None:
    colunas = ["Componente", "Peso", "Penalidade", "Custo Ponderado", "% da FO"]
    componentes = sorted(soft_custos)
    linhas: List[List[str]] = []

    for comp in componentes:
        custo = float(soft_custos.get(comp, 0.0))
        pen   = float(soft_penalidades.get(comp, 0.0))
        peso  = float(pesos_soft.get(comp, 1.0))
        linhas.append([comp, _fmt(peso), _fmt(pen), _fmt(custo), _pct(custo, objetivo)])

    # Linha de total
    linhas.append([
        "TOTAL",
        "—",
        _fmt(sum(float(v) for v in soft_penalidades.values())),
        _fmt(objetivo),
        "100%",
    ])

    titulo = f"Análise da Função Objetivo — {nome_construtivo.upper()}   (FO = {_fmt(objetivo)})"
    fig = _fig_tabela(titulo, colunas, linhas, col_widths=[0.28, 0.10, 0.16, 0.22, 0.12])
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 2 — Estabilidade de Sala
# ---------------------------------------------------------------------------

def _pagina_estabilidade_sala(pdf: PdfPages, detalhe: Dict[str, Any]) -> None:
    por_curso = detalhe.get("por_curso") or {}
    total_pen = sum(float(v.get("penalidade", 0.0)) for v in por_curso.values())
    if total_pen == 0:
        return

    colunas = ["Curso", "Nº Salas Distintas", "Salas Utilizadas", "Penalidade"]
    linhas: List[List[str]] = [["TOTAL", "—", "—", _fmt(total_pen)]]

    for curso, info in sorted(por_curso.items()):
        pen = float(info.get("penalidade", 0.0))
        if pen == 0:
            continue
        salas = info.get("salas_distintas") or []
        linhas.append([
            curso,
            str(info.get("qtd_salas", len(salas))),
            ", ".join(str(s) for s in salas),
            _fmt(pen),
        ])

    fig = _fig_tabela("Estabilidade de Sala — detalhe por curso", colunas, linhas)
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 3 — Estabilidade de Horário
# ---------------------------------------------------------------------------

def _pagina_estabilidade_horario(pdf: PdfPages, detalhe: Dict[str, Any]) -> None:
    por_curso = detalhe.get("por_curso") or {}
    total_pen = float(detalhe.get("penalidade_total", 0.0))
    if total_pen == 0:
        return

    colunas = ["Curso", "Períodos Usados", "Período Modal", "Penalidade"]
    linhas: List[List[str]] = [["TOTAL", "—", "—", _fmt(total_pen)]]

    for curso, info in sorted(por_curso.items()):
        pen = float(info.get("penalidade", 0.0))
        if pen == 0:
            continue
        periodos = info.get("periodos") or []
        linhas.append([
            curso,
            ", ".join(str(p) for p in periodos),
            str(info.get("periodo_modal", "—")),
            _fmt(pen),
        ])

    fig = _fig_tabela("Estabilidade de Horário — detalhe por curso", colunas, linhas)
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 4 — Janelas de Professor
# ---------------------------------------------------------------------------

def _pagina_janelas_professor(pdf: PdfPages, detalhe: Dict[str, Any]) -> None:
    por_prof = detalhe.get("por_professor") or {}
    total_pen = 0.0
    linhas_dados: List[List[str]] = []

    for prof, info in sorted(por_prof.items()):
        for dia, dados in sorted((info.get("dias") or {}).items()):
            pen = float(dados.get("penalidade", 0.0))
            if pen == 0:
                continue
            total_pen += pen
            periodos = dados.get("periodos") or []
            gaps = int(dados.get("gaps", 0))
            linhas_dados.append([
                prof,
                str(dia),
                ", ".join(str(p) for p in periodos),
                str(gaps),
                _fmt(pen),
            ])

    if total_pen == 0:
        return

    colunas = ["Professor", "Dia", "Períodos com Aula", "Janelas (gaps)", "Penalidade"]
    linhas = [["TOTAL", "—", "—", "—", _fmt(total_pen)]] + linhas_dados

    fig = _fig_tabela("Janelas de Professor — detalhe por dia", colunas, linhas)
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 5 — Compactação de Currículo
# ---------------------------------------------------------------------------

def _pagina_compactacao_curriculo(pdf: PdfPages, detalhe: Dict[str, Any]) -> None:
    por_cur = detalhe.get("por_curriculo") or {}
    total_pen = 0.0
    linhas_dados: List[List[str]] = []

    for cur, info in sorted(por_cur.items()):
        for dia, dados in sorted((info.get("por_dia") or {}).items()):
            pen = float(dados.get("penalidade", 0.0))
            if pen == 0:
                continue
            total_pen += pen
            periodos  = dados.get("periodos") or []
            isoladas  = dados.get("isoladas") or []
            linhas_dados.append([
                cur,
                str(dia),
                ", ".join(str(p) for p in periodos),
                ", ".join(str(p) for p in isoladas),
                _fmt(pen),
            ])

    if total_pen == 0:
        return

    colunas = ["Currículo", "Dia", "Períodos com Aula", "Aulas Isoladas", "Penalidade"]
    linhas = [["TOTAL", "—", "—", "—", _fmt(total_pen)]] + linhas_dados

    fig = _fig_tabela("Compactação de Currículo — detalhe por dia", colunas, linhas)
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 6 — Optativas Fora do Turno
# ---------------------------------------------------------------------------

def _pagina_optativas_turno(pdf: PdfPages, detalhe: Dict[str, Any]) -> None:
    violacoes = detalhe.get("violacoes") or []
    total_pen = sum(float(v.get("penalidade", 0.0)) for v in violacoes)
    if total_pen == 0:
        return

    colunas = ["Currículo", "Aula", "Dia", "Período", "Turnos Preferidos", "Penalidade"]
    linhas: List[List[str]] = [["TOTAL", "—", "—", "—", "—", _fmt(total_pen)]]

    for v in violacoes:
        pen = float(v.get("penalidade", 0.0))
        if pen == 0:
            continue
        turnos = v.get("turnos_preferidos") or []
        linhas.append([
            str(v.get("curriculo", "—")),
            str(v.get("id_aula", "—")),
            str(v.get("dia", "—")),
            str(v.get("periodo", "—")),
            ", ".join(str(t) for t in turnos),
            _fmt(pen),
        ])

    fig = _fig_tabela("Optativas Fora do Turno Preferido", colunas, linhas)
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Ponto de entrada público
# ---------------------------------------------------------------------------

def exportar_pdf_analise_fo(
    res: Any,
    pesos_soft: Dict[str, float],
    dir_pdf: Path,
    nome_construtivo: str,
) -> str:
    """
    Gera 'analise_fo.pdf' em dir_pdf com tabelas de penalização por componente soft.

    Retorna o caminho do arquivo gerado (string).
    """
    dir_pdf.mkdir(parents=True, exist_ok=True)
    caminho = dir_pdf / "analise_fo.pdf"

    soft_custos     = getattr(res, "soft_custos", {}) or {}
    soft_penalidades = getattr(res, "soft_penalidades", {}) or {}
    soft_detalhes   = getattr(res, "soft_detalhes", {}) or {}
    objetivo        = float(getattr(res, "objetivo", 0.0))

    with PdfPages(str(caminho)) as pdf:
        _pagina_resumo(pdf, soft_custos, soft_penalidades, pesos_soft, objetivo, nome_construtivo)
        _pagina_estabilidade_sala(pdf, soft_detalhes.get("estabilidade_sala", {}))
        _pagina_estabilidade_horario(pdf, soft_detalhes.get("estabilidade_horario", {}))
        _pagina_janelas_professor(pdf, soft_detalhes.get("janelas_professor", {}))
        _pagina_compactacao_curriculo(pdf, soft_detalhes.get("compactacao_curriculo", {}))
        _pagina_optativas_turno(pdf, soft_detalhes.get("optativas_turno", {}))

    return str(caminho)
