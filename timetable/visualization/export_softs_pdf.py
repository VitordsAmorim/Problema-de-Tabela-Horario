from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

# ---------------------------------------------------------------------------
# Helpers de renderização
# ---------------------------------------------------------------------------

_COR_HEADER = "#2F5496"
_COR_TOTAL = "#D6E4F0"
_COR_LINHA_PAR = "#EBF3FB"
_COR_LINHA_IMPAR = "#FFFFFF"


def _fig_tabela(
    titulo: str,
    colunas: List[str],
    linhas: List[List[str]],
    col_widths: List[float] | None = None,
    descricao: Optional[str] = None,
) -> plt.Figure:
    """
    Cria uma figura matplotlib com uma tabela formatada.
    Usa GridSpec para separar corretamente as regiões de título, descrição e tabela.
    Se `descricao` for fornecida, exibe um parágrafo explicativo entre o título e a tabela.
    """
    n_linhas = len(linhas)

    # Altura da região de descrição (em polegadas)
    if descricao:
        wrapped = textwrap.fill(descricao, width=115)
        n_desc_lines = wrapped.count("\n") + 1
        desc_h = n_desc_lines * 0.30 + 0.25
    else:
        wrapped = ""
        desc_h = 0.0

    # Altura da região de tabela e total da figura
    table_h = max(2.5, 0.5 + n_linhas * 0.38)
    title_h = 0.55
    total_h = title_h + desc_h + table_h

    fig = plt.figure(figsize=(14, total_h))

    # Título via suptitle — posicionado no topo absoluto da figura
    title_frac = title_h / total_h
    fig.suptitle(
        titulo,
        fontsize=13,
        fontweight="bold",
        y=1.0 - title_frac * 0.35,
    )

    # Margem superior disponível para os subplots (abaixo do título)
    top_frac = 1.0 - title_frac
    bottom_frac = 0.02

    if descricao:
        desc_ratio = desc_h / (desc_h + table_h)
        table_ratio = table_h / (desc_h + table_h)
        gs = fig.add_gridspec(
            2,
            1,
            height_ratios=[desc_ratio, table_ratio],
            top=top_frac,
            bottom=bottom_frac,
            hspace=0.05,
        )

        # Subplot de descrição
        ax_desc = fig.add_subplot(gs[0])
        ax_desc.axis("off")
        ax_desc.text(
            0.5,
            0.5,
            wrapped,
            ha="center",
            va="center",
            fontsize=9,
            style="italic",
            color="#444444",
            transform=ax_desc.transAxes,
            multialignment="center",
        )

        ax = fig.add_subplot(gs[1])
    else:
        gs = fig.add_gridspec(1, 1, top=top_frac, bottom=bottom_frac)
        ax = fig.add_subplot(gs[0])

    ax.axis("off")

    if not linhas:
        ax.text(
            0.5,
            0.5,
            "Nenhuma violação registrada.",
            ha="center",
            va="center",
            fontsize=11,
            color="gray",
        )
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
    """Formata um número: inteiros sem casas decimais, floats com até 4 casas."""
    v = float(valor)
    if v == int(v):
        return str(int(v))
    return f"{v:.4f}"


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
        pen = float(soft_penalidades.get(comp, 0.0))
        peso = float(pesos_soft.get(comp, 1.0))
        linhas.append([comp, _fmt(peso), _fmt(pen), _fmt(custo), _pct(custo, objetivo)])

    # Linha de total
    linhas.append(
        [
            "TOTAL",
            "—",
            _fmt(sum(float(v) for v in soft_penalidades.values())),
            _fmt(objetivo),
            "100%",
        ]
    )

    titulo = f"Análise da Função Objetivo — {nome_construtivo.upper()}   (FO = {_fmt(objetivo)})"
    fig = _fig_tabela(titulo, colunas, linhas, col_widths=[0.28, 0.10, 0.16, 0.22, 0.12])
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 2 — Estabilidade de Sala
# ---------------------------------------------------------------------------

_DESC_ESTABILIDADE_SALA = (
    "Penaliza disciplinas cujas aulas ocorrem em salas diferentes ao longo da semana. "
    "A penalidade por disciplina é calculada como (número de salas distintas − 1), "
    "incentivando a concentração de todas as aulas em uma única sala."
)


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
        linhas.append(
            [
                curso,
                str(info.get("qtd_salas", len(salas))),
                ", ".join(str(s) for s in salas),
                _fmt(pen),
            ]
        )

    fig = _fig_tabela(
        "Estabilidade de Sala — detalhe por curso",
        colunas,
        linhas,
        descricao=_DESC_ESTABILIDADE_SALA,
    )
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 3 — Estabilidade de Horário
# ---------------------------------------------------------------------------

_DESC_ESTABILIDADE_HORARIO = (
    "Penaliza disciplinas com aulas alocadas em períodos diferentes entre os dias da semana. "
    "O período mais frequente (modal) é usado como referência; "
    "cada aula em período distinto do modal gera 1 ponto de penalidade, "
    "incentivando a regularidade do horário da disciplina ao longo da semana."
)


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
        linhas.append(
            [
                curso,
                ", ".join(str(p) for p in periodos),
                str(info.get("periodo_modal", "—")),
                _fmt(pen),
            ]
        )

    fig = _fig_tabela(
        "Estabilidade de Horário — detalhe por curso",
        colunas,
        linhas,
        descricao=_DESC_ESTABILIDADE_HORARIO,
    )
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 4 — Janelas de Professor
# ---------------------------------------------------------------------------

_NOME_VARIANTE_JANELAS = {
    "v1": "Gaps Internos",
    "v2": "Aulas Isoladas, todos os dias",
    "v3": "Aulas Isoladas, com isenção para dia único",
}

_DESC_JANELAS = {
    "v1": (
        "[Variante V1 — Gaps Internos] "
        "Penaliza o espaço ocioso entre a primeira e a última aula do professor em cada dia. "
        "Fórmula: (período_máx − período_mín) − (nº de aulas − 1). "
        "Representa o número de períodos vagos dentro do bloco de aulas do professor naquele dia."
    ),
    "v2": (
        "[Variante V2 — Aulas Isoladas, todos os dias] "
        "Penaliza aulas sem vizinho adjacente no horário diário do professor: "
        "um período é isolado quando não há outra aula do mesmo professor em p−1 ou p+1. "
        "Inclui dias com apenas uma aula, que é sempre isolada por definição. "
        "Cada aula isolada gera 1 ponto de penalidade."
    ),
    "v3": (
        "[Variante V3 — Aulas Isoladas, com isenção para dia único] "
        "Mesmo critério da V2, mas dias em que o professor tem exatamente uma aula são isentos de penalidade, "
        "reconhecendo que a aula única não pode ter vizinhos. "
        "Penaliza apenas aulas isoladas em dias com 2 ou mais aulas do professor."
    ),
}


def _pagina_janelas_professor(
    pdf: PdfPages,
    detalhe: Dict[str, Any],
    variante_janelas: str = "v3",
) -> None:
    """
    Exibe gaps (janelas) no horário diário de cada professor.

    Estrutura esperada de `detalhe`:
      { "por_professor": { prof: { "penalidade": float,
                                   "dias": { dia: { "periodos": [...],
                                                    "gaps": int } } } } }
    A penalidade de cada dia equivale ao número de gaps naquele dia.
    """
    por_prof = detalhe.get("por_professor") or {}
    total_pen = 0.0
    linhas_dados: List[List[str]] = []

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
                    str(gaps),
                    _fmt(float(gaps)),
                ]
            )

    if total_pen == 0:
        return

    colunas = ["Professor", "Dia", "Períodos com Aula", "Janelas (gaps)", "Penalidade"]
    linhas = [["TOTAL", "—", "—", "—", _fmt(total_pen)]] + linhas_dados

    variante_key = variante_janelas.lower()
    nome_variante = _NOME_VARIANTE_JANELAS.get(variante_key, variante_janelas.upper())
    descricao = _DESC_JANELAS.get(variante_key, _DESC_JANELAS["v1"])

    fig = _fig_tabela(
        f"Janelas de Professor — detalhe por dia  [{variante_janelas.upper()} — {nome_variante}]",
        colunas,
        linhas,
        descricao=descricao,
    )
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 5 — Compactação de Currículo
# ---------------------------------------------------------------------------

_DESC_COMPACTACAO_CURRICULO = (
    "Penaliza aulas de um currículo que não possuem aulas adjacentes no mesmo dia. "
    "Uma aula é considerada isolada quando não há outra aula do mesmo currículo "
    "no período imediatamente anterior (p−1) ou posterior (p+1). "
    "Cada aula isolada gera 1 ponto de penalidade, incentivando blocos contínuos de aulas por currículo."
)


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
            periodos = dados.get("periodos") or []
            isoladas = dados.get("isoladas") or []
            linhas_dados.append(
                [
                    cur,
                    str(dia),
                    ", ".join(str(p) for p in periodos),
                    ", ".join(str(p) for p in isoladas),
                    _fmt(pen),
                ]
            )

    if total_pen == 0:
        return

    colunas = ["Currículo", "Dia", "Períodos com Aula", "Aulas Isoladas", "Penalidade"]
    linhas = [["TOTAL", "—", "—", "—", _fmt(total_pen)]] + linhas_dados

    fig = _fig_tabela(
        "Compactação de Currículo — detalhe por dia",
        colunas,
        linhas,
        descricao=_DESC_COMPACTACAO_CURRICULO,
    )
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página 6 — Optativas Fora do Turno
# ---------------------------------------------------------------------------

_DESC_OPTATIVAS_TURNO = (
    "Penaliza disciplinas optativas alocadas em períodos fora do turno preferencial "
    "definido pelo currículo ao qual pertencem. "
    "Cada alocação fora do turno gera 1 ponto de penalidade (multiplicado pelo peso da restrição), "
    "incentivando que optativas sejam oferecidas no mesmo turno das demais disciplinas do currículo."
)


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
        linhas.append(
            [
                str(v.get("curriculo", "—")),
                str(v.get("id_aula", "—")),
                str(v.get("dia", "—")),
                str(v.get("horario", "—")),
                ", ".join(str(t) for t in turnos),
                _fmt(pen),
            ]
        )

    fig = _fig_tabela(
        "Optativas Fora do Turno Preferido",
        colunas,
        linhas,
        descricao=_DESC_OPTATIVAS_TURNO,
    )
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Página — Sobrecarga de Professor
# ---------------------------------------------------------------------------

_DESC_SOBRECARGA_PROFESSOR = (
    "Penaliza dois padrões de jornada adversa do professor: "
    "(1) Transição noturno→matutino: professor com aula no noturno em um dia "
    "e no matutino no dia imediatamente seguinte — intervalo de descanso insuficiente; "
    "(2) Acúmulo mat+not: professor com aulas em horários matutinos e noturnos no mesmo dia "
    "— presença nos dois extremos da grade diária. "
    "Cada ocorrência de qualquer dos dois padrões gera 1 ponto de penalidade."
)


def _pagina_sobrecarga_professor(pdf: PdfPages, detalhe: Dict[str, Any]) -> None:
    """
    Exibe penalizações de sobrecarga: transições noturno→matutino entre dias
    consecutivos e acúmulo mat+not no mesmo dia.
    """
    por_prof = detalhe.get("por_professor") or {}
    total_pen = 0.0
    linhas_dados: List[List[str]] = []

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
        return

    colunas = ["Professor", "Tipo", "Dias", "Períodos 1", "Períodos 2", "Penalidade"]
    linhas = [["TOTAL", "—", "—", "—", "—", _fmt(total_pen)]] + linhas_dados

    fig = _fig_tabela(
        "Sobrecarga de Professor — Jornada Adversa (noturno→matutino e acúmulo mat+not)",
        colunas,
        linhas,
        descricao=_DESC_SOBRECARGA_PROFESSOR,
    )
    _salvar(pdf, fig)


# ---------------------------------------------------------------------------
# Mapeamento componente → função de detalhe
# ---------------------------------------------------------------------------

# Cada função recebe (pdf: PdfPages, detalhe: dict) e gera 0 ou 1 páginas.
# Se a penalidade do componente for zero, a função retorna sem criar página.
_FUNCOES_DETALHE: Dict[str, Any] = {
    "compactacao_curriculo": _pagina_compactacao_curriculo,
    "estabilidade_horario": _pagina_estabilidade_horario,
    "estabilidade_sala": _pagina_estabilidade_sala,
    "janelas_professor": _pagina_janelas_professor,
    "optativas_turno": _pagina_optativas_turno,
    "sobrecarga_professor": _pagina_sobrecarga_professor,
}


# ---------------------------------------------------------------------------
# Ponto de entrada público
# ---------------------------------------------------------------------------


def exportar_pdf_analise_fo(
    res: Any,
    pesos_soft: Dict[str, float],
    dir_pdf: Path,
    nome_construtivo: str,
    variante_janelas: str = "v3",
) -> str:
    """
    Gera 'analise_fo.pdf' em dir_pdf com tabelas de penalização por componente soft.

    Página 1: tabela resumo com todas as componentes (ordenadas alfabeticamente).
    Páginas seguintes: uma página de detalhe por componente que tenha penalidade > 0,
    NA MESMA ORDEM da tabela resumo (alfabética), garantindo correspondência visual
    direta entre a lista da página 1 e as páginas de detalhe.

    `variante_janelas`: "v3" (v1/v2 arquivadas em legacy/) — formulação de janelas do
    professor foi usada, exibida no título e na descrição da página correspondente.

    Retorna o caminho do arquivo gerado (string).
    """
    dir_pdf.mkdir(parents=True, exist_ok=True)
    caminho = dir_pdf / "03_analise_fo.pdf"

    soft_custos = getattr(res, "soft_custos", {}) or {}
    soft_penalidades = getattr(res, "soft_penalidades", {}) or {}
    soft_detalhes = getattr(res, "soft_detalhes", {}) or {}
    objetivo = float(getattr(res, "objetivo", 0.0))

    # Ordem dos componentes: mesma usada na tabela resumo (sorted)
    componentes_ordenados = sorted(soft_custos)

    with PdfPages(str(caminho)) as pdf:
        # Página 1 — Resumo
        _pagina_resumo(pdf, soft_custos, soft_penalidades, pesos_soft, objetivo, nome_construtivo)

        # Páginas de detalhe — mesma ordem da tabela resumo
        for comp in componentes_ordenados:
            pen = float(soft_penalidades.get(comp, 0.0))
            if pen == 0:
                continue

            fn_detalhe = _FUNCOES_DETALHE.get(comp)
            if fn_detalhe is None:
                continue

            detalhe = soft_detalhes.get(comp, {})

            # janelas_professor recebe a variante como kwarg extra
            if comp == "janelas_professor":
                fn_detalhe(pdf, detalhe, variante_janelas=variante_janelas)
            else:
                fn_detalhe(pdf, detalhe)

    return str(caminho)


# ---------------------------------------------------------------------------
# Comparativo ALNS — antes vs depois
# ---------------------------------------------------------------------------


def _fmt_delta(valor: float) -> str:
    v = float(valor)
    if v == int(v):
        return f"{int(v):+d}"
    return f"{v:+.4f}"


def exportar_pdf_comparativo_alns(
    res_antes: Any,
    res_depois: Any,
    pesos_soft: Dict[str, float],
    nome_construtivo: str,
    variante_janelas: str,
    dir_saida: Path,
) -> str:
    """
    Gera 'comparativo_alns.pdf' em dir_saida comparando a FO antes e depois
    do ALNS, componente a componente.

    Retorna o caminho do arquivo gerado (string).
    """
    dir_saida.mkdir(parents=True, exist_ok=True)
    caminho = dir_saida / "comparativo_alns.pdf"

    custos_antes = getattr(res_antes, "soft_custos", {}) or {}
    custos_depois = getattr(res_depois, "soft_custos", {}) or {}
    fo_antes = float(getattr(res_antes, "objetivo", 0.0))
    fo_depois = float(getattr(res_depois, "objetivo", 0.0))
    ganho = fo_antes - fo_depois

    componentes = sorted(set(custos_antes) | set(custos_depois))

    colunas = ["Componente", "Peso", "FO Construtivo", "FO Pós-ALNS", "Δ (ganho)", "% Melhoria"]
    linhas: List[List[str]] = []

    for comp in componentes:
        ca = float(custos_antes.get(comp, 0.0))
        cd = float(custos_depois.get(comp, 0.0))
        delta = ca - cd
        peso = float(pesos_soft.get(comp, 1.0))
        pct = f"{100.0 * delta / ca:.1f}%" if ca != 0.0 else "—"
        linhas.append([comp, _fmt(peso), _fmt(ca), _fmt(cd), _fmt_delta(delta), pct])

    pct_total = f"{100.0 * ganho / fo_antes:.1f}%" if fo_antes != 0.0 else "—"
    linhas.append(["TOTAL", "—", _fmt(fo_antes), _fmt(fo_depois), _fmt_delta(ganho), pct_total])

    titulo = (
        f"Comparativo ALNS — {nome_construtivo.upper()}   "
        f"FO: {_fmt(fo_antes)} → {_fmt(fo_depois)}   "
        f"(ganho = {_fmt_delta(ganho)},  {pct_total})"
    )

    with PdfPages(str(caminho)) as pdf:
        fig = _fig_tabela(
            titulo,
            colunas,
            linhas,
            col_widths=[0.27, 0.07, 0.16, 0.16, 0.14, 0.14],
        )
        _salvar(pdf, fig)

    return str(caminho)
