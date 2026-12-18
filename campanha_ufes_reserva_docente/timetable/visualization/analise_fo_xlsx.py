"""
timetable.visualization.analise_fo_xlsx
=======================================

Escreve uma aba "Analise FO" em uma planilha openpyxl ja existente,
espelhando o conteudo do `analise_fo.pdf`: tabela resumo (componente,
peso, penalidade, custo ponderado, %FO) seguida das tabelas de detalhe
por componente (apenas as que possuem penalidade > 0).
"""

from __future__ import annotations

from typing import Any, Dict, List

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from timetable.visualization.nomes_curriculos import nome_curriculo

_COR_TITULO = "FF2F5496"
_COR_CABECALHO = "FFD6E4F0"
_COR_TOTAL = "FFD6E4F0"
_COR_ZEBRA = "FFEBF3FB"
_BORDA = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


_NOME_VARIANTE_JANELAS = {
    "periodos_vagos": "Períodos vagos entre aulas do professor",
    "v1": "Períodos vagos entre aulas do professor",
    "v2": "Aulas Isoladas (todos os dias)",
    "v3": "Aulas isoladas do professor (dia com aula única isento)",
}


def _fill(hex_argb: str) -> PatternFill:
    return PatternFill(fill_type="solid", fgColor=hex_argb)


def _fmt(valor: float) -> str:
    v = float(valor)
    if v == int(v):
        return str(int(v))
    return f"{v:.4f}"


def _pct(valor: float, total: float) -> str:
    if total == 0:
        return "0.00%"
    return f"{100 * valor / total:.1f}%"


def _escrever_titulo(ws, linha: int, n_colunas: int, texto: str) -> int:
    ws.merge_cells(
        start_row=linha,
        start_column=1,
        end_row=linha,
        end_column=n_colunas,
    )
    cel = ws.cell(row=linha, column=1, value=texto)
    cel.font = Font(bold=True, color="FFFFFFFF", size=12)
    cel.fill = _fill(_COR_TITULO)
    cel.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cel.border = _BORDA
    ws.row_dimensions[linha].height = 22
    return linha + 1


def _escrever_descricao(ws, linha: int, n_colunas: int, texto: str) -> int:
    ws.merge_cells(
        start_row=linha,
        start_column=1,
        end_row=linha,
        end_column=n_colunas,
    )
    cel = ws.cell(row=linha, column=1, value=texto)
    cel.font = Font(italic=True, color="FF444444", size=9)
    cel.fill = _fill("FFFFFFFF")
    cel.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    cel.border = _BORDA
    n_lines = max(1, int(len(texto) / 110) + 1)
    ws.row_dimensions[linha].height = 14 * n_lines + 6
    return linha + 1


def _escrever_cabecalho(ws, linha: int, colunas: List[str]) -> int:
    for j, txt in enumerate(colunas, start=1):
        c = ws.cell(row=linha, column=j, value=txt)
        c.font = Font(bold=True, size=10)
        c.fill = _fill(_COR_CABECALHO)
        c.border = _BORDA
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[linha].height = 28
    return linha + 1


def _escrever_linha(
    ws, linha: int, valores: List[Any], *, total: bool = False, zebra: bool = False
) -> None:
    cor = _COR_TOTAL if total else (_COR_ZEBRA if zebra else "FFFFFFFF")
    for j, val in enumerate(valores, start=1):
        c = ws.cell(row=linha, column=j, value=val)
        c.fill = _fill(cor)
        c.border = _BORDA
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if total:
            c.font = Font(bold=True)


# ── Tabelas de detalhe ───────────────────────────────────────────────────────

_DESC_ESTABILIDADE_SALA = (
    "Penaliza disciplinas cujas aulas ocorrem em salas diferentes ao longo da semana. "
    "Penalidade = (numero de salas distintas - 1)."
)

_DESC_ESTABILIDADE_HORARIO = (
    "Penaliza disciplinas com aulas alocadas em periodos diferentes entre os dias. "
    "O horario modal e a referencia; cada aula em horario distinto gera 1 ponto."
)

_DESC_JANELAS = {
    "periodos_vagos": "Cada período vazio entre aulas consecutivas vale 1; dia com uma aula é isento.",
    "v1": "Períodos vagos: (periodo_max - periodo_min) - (n_aulas - 1) por dia/professor.",
    "v2": "[V2] Aulas isoladas, todos os dias: aula sem vizinha em p-1 ou p+1 gera 1 ponto.",
    "v3": "Aulas isoladas: sem vizinha em p-1 ou p+1; dia com uma aula é isento.",
}

_DESC_COMPACTACAO = (
    "Penaliza aulas de um curriculo sem vizinha (p-1 ou p+1) no mesmo dia. "
    "Cada aula isolada gera 1 ponto de penalidade."
)

_DESC_OPTATIVAS = "Penaliza optativas alocadas em periodos fora do turno preferencial do curriculo."

_DESC_SOBRECARGA = (
    "Penaliza jornada adversa: transicao noturno->matutino em dias consecutivos "
    "e acumulo matutino+noturno no mesmo dia."
)


def _tabela_estabilidade_sala(ws, linha: int, detalhe: Dict[str, Any]) -> int:
    por_curso = detalhe.get("por_curso") or {}
    total_pen = sum(float(v.get("penalidade", 0.0)) for v in por_curso.values())
    if total_pen == 0:
        return linha

    n_cols = 4
    linha = _escrever_titulo(ws, linha, n_cols, "Estabilidade de Sala")
    linha = _escrever_descricao(ws, linha, n_cols, _DESC_ESTABILIDADE_SALA)
    linha = _escrever_cabecalho(
        ws, linha, ["Curso", "Nº Salas Distintas", "Salas Utilizadas", "Penalidade"]
    )
    _escrever_linha(ws, linha, ["TOTAL", "-", "-", _fmt(total_pen)], total=True)
    linha += 1
    i = 0
    for curso, info in sorted(por_curso.items()):
        pen = float(info.get("penalidade", 0.0))
        if pen == 0:
            continue
        salas = info.get("salas_distintas") or []
        _escrever_linha(
            ws,
            linha,
            [
                curso,
                str(info.get("qtd_salas", len(salas))),
                ", ".join(str(s) for s in salas),
                _fmt(pen),
            ],
            zebra=(i % 2 == 1),
        )
        linha += 1
        i += 1
    return linha + 1


def _tabela_estabilidade_horario(ws, linha: int, detalhe: Dict[str, Any]) -> int:
    por_curso = detalhe.get("por_curso") or {}
    total_pen = float(detalhe.get("penalidade_total", 0.0))
    if total_pen == 0:
        return linha

    n_cols = 4
    linha = _escrever_titulo(ws, linha, n_cols, "Estabilidade de Horário")
    linha = _escrever_descricao(ws, linha, n_cols, _DESC_ESTABILIDADE_HORARIO)
    linha = _escrever_cabecalho(
        ws, linha, ["Curso", "Períodos Usados", "Período Modal", "Penalidade"]
    )
    _escrever_linha(ws, linha, ["TOTAL", "-", "-", _fmt(total_pen)], total=True)
    linha += 1
    i = 0
    for curso, info in sorted(por_curso.items()):
        pen = float(info.get("penalidade", 0.0))
        if pen == 0:
            continue
        periodos = info.get("periodos") or []
        _escrever_linha(
            ws,
            linha,
            [
                curso,
                ", ".join(str(p) for p in periodos),
                str(info.get("periodo_modal", "-")),
                _fmt(pen),
            ],
            zebra=(i % 2 == 1),
        )
        linha += 1
        i += 1
    return linha + 1


def _tabela_janelas_professor(ws, linha: int, detalhe: Dict[str, Any], variante: str) -> int:
    por_prof = detalhe.get("por_professor") or {}
    linhas_dados: List[List[str]] = []
    total_pen = 0.0
    for prof, info in sorted(por_prof.items()):
        pen_prof = float(info.get("penalidade", 0.0))
        if pen_prof == 0:
            continue
        total_pen += pen_prof
        for dia, dados in sorted((info.get("dias") or {}).items(), key=lambda x: int(x[0])):
            gaps = int(dados.get("gaps", 0))
            if gaps == 0:
                continue
            periodos = dados.get("periodos") or []
            linhas_dados.append(
                [
                    prof,
                    str(dia),
                    ", ".join(str(p) for p in periodos),
                    (", ".join(map(str, dados["periodos_vagos"]))
                     if variante == "periodos_vagos" else str(gaps)),
                    _fmt(float(gaps)),
                ]
            )
    if total_pen == 0:
        return linha

    n_cols = 5
    var_key = variante.lower()
    nome_var = _NOME_VARIANTE_JANELAS.get(var_key, variante.upper())
    linha = _escrever_titulo(
        ws, linha, n_cols, nome_var
    )
    linha = _escrever_descricao(ws, linha, n_cols, _DESC_JANELAS.get(var_key, _DESC_JANELAS["v1"]))
    linha = _escrever_cabecalho(
        ws, linha, ["Professor", "Dia", "Períodos com Aula",
                    "Períodos vagos" if var_key in {"v1", "periodos_vagos"} else "Aulas isoladas",
                    "Penalidade"]
    )
    _escrever_linha(ws, linha, ["TOTAL", "-", "-", "-", _fmt(total_pen)], total=True)
    linha += 1
    for i, dados in enumerate(linhas_dados):
        _escrever_linha(ws, linha, dados, zebra=(i % 2 == 1))
        linha += 1
    return linha + 1


def _tabela_compactacao(ws, linha: int, detalhe: Dict[str, Any]) -> int:
    por_cur = detalhe.get("por_curriculo") or {}
    linhas_dados: List[List[str]] = []
    total_pen = 0.0
    for cur, info in sorted(por_cur.items()):
        for dia, dados in sorted((info.get("por_dia") or {}).items()):
            pen = float(dados.get("penalidade", 0.0))
            if pen == 0:
                continue
            total_pen += pen
            periodos = dados.get("periodos") or []
            isoladas = dados.get("isoladas") or []
            linhas_dados.append(
                [
                    nome_curriculo(cur),
                    str(dia),
                    ", ".join(str(p) for p in periodos),
                    ", ".join(str(p) for p in isoladas),
                    _fmt(pen),
                ]
            )
    if total_pen == 0:
        return linha

    n_cols = 5
    linha = _escrever_titulo(ws, linha, n_cols, "Compactação de Currículo")
    linha = _escrever_descricao(ws, linha, n_cols, _DESC_COMPACTACAO)
    linha = _escrever_cabecalho(
        ws, linha, ["Currículo", "Dia", "Períodos com Aula", "Períodos das aulas isoladas", "Penalidade"]
    )
    _escrever_linha(ws, linha, ["TOTAL", "-", "-", "-", _fmt(total_pen)], total=True)
    linha += 1
    for i, dados in enumerate(linhas_dados):
        _escrever_linha(ws, linha, dados, zebra=(i % 2 == 1))
        linha += 1
    return linha + 1


def _tabela_optativas(ws, linha: int, detalhe: Dict[str, Any]) -> int:
    violacoes = detalhe.get("violacoes") or []
    total_pen = sum(float(v.get("penalidade", 0.0)) for v in violacoes)
    if total_pen == 0:
        return linha

    n_cols = 6
    linha = _escrever_titulo(ws, linha, n_cols, "Optativas Fora do Turno Preferido")
    linha = _escrever_descricao(ws, linha, n_cols, _DESC_OPTATIVAS)
    linha = _escrever_cabecalho(
        ws,
        linha,
        ["Currículo", "Aula", "Dia", "Período", "Turnos Preferidos", "Penalidade"],
    )
    _escrever_linha(ws, linha, ["TOTAL", "-", "-", "-", "-", _fmt(total_pen)], total=True)
    linha += 1
    i = 0
    for v in violacoes:
        pen = float(v.get("penalidade", 0.0))
        if pen == 0:
            continue
        turnos = v.get("turnos_preferidos") or []
        _escrever_linha(
            ws,
            linha,
            [
                nome_curriculo(v["curriculo"]) if v.get("curriculo") else "-",
                str(v.get("id_aula", "-")),
                str(v.get("dia", "-")),
                str(v.get("horario", "-")),
                ", ".join(str(t) for t in turnos),
                _fmt(pen),
            ],
            zebra=(i % 2 == 1),
        )
        linha += 1
        i += 1
    return linha + 1


def _tabela_sobrecarga(ws, linha: int, detalhe: Dict[str, Any]) -> int:
    por_prof = detalhe.get("por_professor") or {}
    linhas_dados: List[List[str]] = []
    total_pen = 0.0
    for prof, info in sorted(por_prof.items()):
        pen_prof = float(info.get("penalidade", 0.0))
        if pen_prof == 0:
            continue
        total_pen += pen_prof
        for oc in info.get("transicao_noturno_matutino") or []:
            linhas_dados.append(
                [
                    prof,
                    "Transição Not→Mat",
                    f"dia {oc['dia_noturno']} → dia {oc['dia_matutino']}",
                    f"Not: {oc.get('periodos_not', [])}",
                    f"Mat: {oc.get('periodos_mat', [])}",
                    _fmt(1.0),
                ]
            )
        for oc in info.get("dupla_jornada") or []:
            linhas_dados.append(
                [
                    prof,
                    "Acúmulo Mat+Not",
                    f"dia {oc['dia']}",
                    f"Mat: {oc.get('periodos_mat', [])}",
                    f"Not: {oc.get('periodos_not', [])}",
                    _fmt(1.0),
                ]
            )
    if total_pen == 0:
        return linha

    n_cols = 6
    linha = _escrever_titulo(ws, linha, n_cols, "Sobrecarga de Professor, Jornada Adversa")
    linha = _escrever_descricao(ws, linha, n_cols, _DESC_SOBRECARGA)
    linha = _escrever_cabecalho(
        ws, linha, ["Professor", "Tipo", "Dias", "Períodos 1", "Períodos 2", "Penalidade"]
    )
    _escrever_linha(ws, linha, ["TOTAL", "-", "-", "-", "-", _fmt(total_pen)], total=True)
    linha += 1
    for i, dados in enumerate(linhas_dados):
        _escrever_linha(ws, linha, dados, zebra=(i % 2 == 1))
        linha += 1
    return linha + 1


_FUNCOES_DETALHE = {
    "estabilidade_sala": _tabela_estabilidade_sala,
    "estabilidade_horario": _tabela_estabilidade_horario,
    "compactacao_curriculo": _tabela_compactacao,
    "optativas_turno": _tabela_optativas,
    "sobrecarga_professor": _tabela_sobrecarga,
}


def escrever_aba_analise_fo(
    ws,
    *,
    res: Any,
    pesos_soft: Dict[str, float],
    nome_construtivo: str,
    variante_janelas: str = "periodos_vagos",
) -> None:
    """
    Preenche a worksheet `ws` com a tabela resumo da FO + tabelas de detalhe
    por componente (apenas componentes com penalidade > 0).
    """
    soft_custos = getattr(res, "soft_custos", {}) or {}
    soft_penalidades = getattr(res, "soft_penalidades", {}) or {}
    soft_detalhes = getattr(res, "soft_detalhes", {}) or {}
    objetivo = float(getattr(res, "objetivo", 0.0))

    # Largura/altura padrao das colunas (no maximo 6 colunas em uso)
    larguras = {1: 38, 2: 20, 3: 30, 4: 30, 5: 22, 6: 16}
    for col, w in larguras.items():
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.sheet_view.showGridLines = False

    linha = 1

    # ── Resumo ────────────────────────────────────────────────────────────
    n_cols = 5
    titulo_resumo = (
        f"Análise da Função Objetivo, {nome_construtivo.upper()}  "
        f"(FO = {_fmt(objetivo)})"
    )
    linha = _escrever_titulo(ws, linha, n_cols, titulo_resumo)
    linha = _escrever_cabecalho(
        ws,
        linha,
        ["Componente", "Peso", "Penalidade", "Custo Ponderado", "% da FO"],
    )

    componentes = sorted(soft_custos)
    for i, comp in enumerate(componentes):
        custo = float(soft_custos.get(comp, 0.0))
        pen = float(soft_penalidades.get(comp, 0.0))
        peso = float(pesos_soft.get(comp, 1.0))
        _escrever_linha(
            ws,
            linha,
            [(_NOME_VARIANTE_JANELAS.get(variante_janelas, comp)
              if comp == "janelas_professor" else comp),
             _fmt(peso), _fmt(pen), _fmt(custo), _pct(custo, objetivo)],
            zebra=(i % 2 == 1),
        )
        linha += 1
    _escrever_linha(
        ws,
        linha,
        [
            "TOTAL",
            "-",
            _fmt(sum(float(v) for v in soft_penalidades.values())),
            _fmt(objetivo),
            "100%",
        ],
        total=True,
    )
    linha += 2  # espacamento antes do proximo bloco

    # ── Tabelas de detalhe (mesma ordem alfabetica do PDF) ────────────────
    for comp in componentes:
        pen = float(soft_penalidades.get(comp, 0.0))
        if pen == 0:
            continue
        detalhe = soft_detalhes.get(comp, {})
        if comp == "janelas_professor":
            linha = _tabela_janelas_professor(ws, linha, detalhe, variante_janelas)
        else:
            fn = _FUNCOES_DETALHE.get(comp)
            if fn is not None:
                linha = fn(ws, linha, detalhe)
