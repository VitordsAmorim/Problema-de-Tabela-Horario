from __future__ import annotations

from typing import Any, Dict, List, Optional

PRINT_SOFT_DETAILS_TERMINAL = False


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------


def _fmt_list(x: List[int]) -> str:
    return "[" + ", ".join(str(i) for i in x) + "]"


# ---------------------------------------------------------------------
# Estabilidade de sala (RFc2)
# ---------------------------------------------------------------------


def print_estabilidade_sala(titulo: str, detalhe: Optional[Dict[str, Any]]) -> None:
    if not detalhe:
        return

    print("\n" + "-" * 60)
    print(titulo)
    print("-" * 60)
    print(f"{'Curso':<15} {'Qtd Salas':>10} {'PenCurso':>9} {'Salas':>20}")
    print("-" * 60)

    total = 0.0

    for curso, info in sorted(detalhe.get("por_curso", {}).items()):
        qtd = int(info.get("qtd_salas", 0))
        pen = info.get("penalidade")
        if pen is None:
            pen = max(0, qtd - 1)
        pen = float(pen)

        total += pen

        print(
            f"{curso:<15} "
            f"{qtd:>10} "
            f"{pen:>9.1f} "
            f"{str(info.get('salas_distintas', [])):>20}"
        )

    print("-" * 60)
    print(f"Penalidade total: {float(detalhe.get('penalidade_total', total)):.1f}")
    print("-" * 60)


# ---------------------------------------------------------------------
# Estabilidade de horario (RFc4)
# ---------------------------------------------------------------------


def print_estabilidade_horario(titulo: str, detalhe: Optional[Dict[str, Any]]) -> None:
    if not detalhe:
        print(f"\n{titulo} - sem dados")
        return

    por_curso = detalhe.get("por_curso", {})

    print("\n" + "-" * 70)
    print(titulo)
    print("-" * 70)
    print(f"{'Curso':<12} {'Periodos':>18} {'Moda':>6} {'Freq':>6} {'Pen':>6} {'FreqPorPer':>18}")
    print("-" * 70)

    for curso, info in sorted(por_curso.items()):
        periodos = info.get("periodos", [])
        moda = info.get("periodo_modal", None)
        freq = info.get("freq_modal", 0)
        pen = info.get("penalidade", 0.0)
        freq_map = info.get("freq_por_periodo", {})

        print(
            f"{curso:<12} "
            f"{str(periodos):>18} "
            f"{str(moda):>6} "
            f"{freq:>6} "
            f"{pen:>6.0f} "
            f"{str(freq_map):>18}"
        )

    print("-" * 70)
    print(f"Penalidade total: {detalhe.get('penalidade_total', 0.0)}")
    print("-" * 70)


# ---------------------------------------------------------------------
# Janelas professor (RFc5)
# ---------------------------------------------------------------------


def print_janelas_professor(
    titulo: str,
    detalhe: Optional[Dict[str, Any]],
    *,
    somente_violacoes: bool = False,
) -> None:
    if not detalhe:
        print(f"\n{titulo} - sem dados")
        return

    print("\n" + "=" * 70)
    print(titulo)
    print("=" * 70)

    print(f"{'Professor':<15} {'Dia':>5} {'Periodos':>20} {'Vagos':>8} {'PenDia':>8}")
    print("-" * 70)

    total_geral = 0.0

    for prof, info in sorted(detalhe.get("por_professor", {}).items()):
        penalidade_prof = float(info.get("penalidade", 0.0))
        dias_info = info.get("dias", {})

        imprimiu_prof = False
        total_prof_calc = 0.0

        for dia, dados in sorted(dias_info.items()):
            periodos = dados.get("periodos", [])
            gaps = int(dados.get("gaps", 0))

            pen_dia = dados.get("penalidade")
            if pen_dia is None:
                pen_dia = gaps
            pen_dia = float(pen_dia)

            if somente_violacoes and pen_dia <= 0:
                continue

            imprimiu_prof = True
            total_prof_calc += pen_dia

            print(
                f"{prof:<15} "
                f"{int(dia):>5} "
                f"{str(periodos):>20} "
                f"{gaps:>8} "
                f"{pen_dia:>8.1f}"
            )

        if not imprimiu_prof:
            continue

        pen_prof_final = penalidade_prof if "penalidade" in info else total_prof_calc
        total_geral += pen_prof_final

        print(f"{'':<15} {'':>5} {'Penalidade prof:':>20} {'':>8} {pen_prof_final:>8.1f}")
        print("-" * 70)

    print(f"{'TOTAL GERAL':<15} {'':>5} {'':>20} {'':>8} {total_geral:>8.1f}")
    print("=" * 70)


# ---------------------------------------------------------------------
# Compactacao curriculo
# ---------------------------------------------------------------------


def print_compactacao_curriculo(
    titulo: str,
    detalhe: Optional[Dict[str, Any]],
    *,
    somente_violacoes: bool = True,
) -> None:
    print("")
    print("-" * 94)
    print(titulo.upper())
    print("-" * 94)

    if not detalhe:
        print("(sem detalhes)")
        print("-" * 94)
        return

    por_curr = detalhe.get("por_curriculo") or {}
    if not isinstance(por_curr, dict) or not por_curr:
        print("(sem detalhes)")
        print("-" * 94)
        return

    print(f"{'Curriculo':<10} {'Dia':>3} {'Periodos':<22} {'Isoladas':<18} {'Pen':>6}")
    print("-" * 94)

    total_geral = 0.0
    linhas = 0
    resumo_curr: Dict[str, float] = {}

    for cur, info in sorted(por_curr.items()):
        if not isinstance(info, dict):
            continue

        por_dia = info.get("por_dia") or {}
        if not isinstance(por_dia, dict):
            continue

        pen_curr_calc = 0.0

        for dia, d in sorted(por_dia.items(), key=lambda t: int(t[0])):
            if not isinstance(d, dict):
                continue

            periodos = sorted(d.get("periodos") or [])
            isoladas = sorted(d.get("isoladas") or [])
            pen = float(d.get("penalidade", 0.0))

            if somente_violacoes and pen <= 0:
                continue

            periodos_txt = str(periodos)
            isoladas_txt = str(isoladas)

            if len(periodos_txt) > 22:
                periodos_txt = periodos_txt[:19] + "..."
            if len(isoladas_txt) > 18:
                isoladas_txt = isoladas_txt[:15] + "..."

            print(f"{cur:<10} {int(dia):>3} {periodos_txt:<22} {isoladas_txt:<18} {pen:>6.1f}")

            pen_curr_calc += pen
            total_geral += pen
            linhas += 1

        pen_curr_final = float(info.get("penalidade", pen_curr_calc))
        resumo_curr[cur] = pen_curr_final

    if linhas == 0:
        print("Sem violacoes (0).")
        print("-" * 94)
    else:
        print("-" * 94)

    if resumo_curr:
        print("Resumo por curriculo (penalidade):")
        for cur, pen in sorted(resumo_curr.items()):
            print(f" - {cur}: {pen:.1f}")

    print(f"Penalidade total: {float(detalhe.get('penalidade_total', total_geral)):.1f}")
    print("-" * 94)


# ---------------------------------------------------------------------
# Optativas no turno (RFc3)
# ---------------------------------------------------------------------


def print_optativas_turno(titulo: str, detalhe: Optional[Dict[str, Any]]) -> None:
    print("")
    print("-" * 94)
    print(f"{titulo}".upper())
    print("-" * 94)

    if not detalhe:
        print("(sem detalhes)")
        print("-" * 94)
        return

    viols = detalhe.get("violacoes", [])
    if not viols:
        print("Sem violacoes (0).")
        print("-" * 94)
        return

    print(
        f"{'Curriculo':<10} {'Aula':<10} {'Curso':<10} {'Dia':>3} {'Per':>3} {'Turnos pref':<18} {'Pen':>5}"
    )
    print("-" * 94)

    total = 0.0
    for v in viols:
        cur = v.get("curriculo", "?")
        ida = v.get("id_aula", "?")
        curso = v.get("curso", "?")
        dia = v.get("dia", "?")
        per = v.get("horario", "?")
        tp = v.get("turnos_preferidos", [])
        pen = float(v.get("penalidade", 0.0))
        total += pen

        tp_txt = str(tp)
        if len(tp_txt) > 18:
            tp_txt = tp_txt[:15] + "..."

        print(
            f"{cur:<10} {ida:<10} {curso:<10} {str(dia):>3} {str(per):>3} {tp_txt:<18} {pen:>5.1f}"
        )

    print("-" * 94)
    print(f"Penalidade total: {total:.1f}")
    print("-" * 94)


# ---------------------------------------------------------------------
# Resumo das softs (Antes x Depois)
# ---------------------------------------------------------------------


def print_soft_resumo(res_antes: Any, res_depois: Any) -> None:
    print("\n" + "=" * 70)
    print("SOFT CONSTRAINTS - RESUMO")
    print("=" * 70)

    print(f"{'Componente':<25} {'Antes':>12} {'Depois':>12} {'Delta':>12}")
    print("-" * 70)

    nomes = sorted(set(res_antes.soft_penalidades) | set(res_depois.soft_penalidades))
    for nome in nomes:
        antes = float(res_antes.soft_penalidades.get(nome, 0.0))
        depois = float(res_depois.soft_penalidades.get(nome, 0.0))
        delta = depois - antes
        print(f"{nome:<25} {antes:>12.4f} {depois:>12.4f} {delta:>12.4f}")

    print("-" * 70)
    print(
        f"{'OBJETIVO':<25} "
        f"{res_antes.objetivo:>12.4f} {res_depois.objetivo:>12.4f} {(res_depois.objetivo - res_antes.objetivo):>12.4f}"
    )
    print("=" * 70)


# ---------------------------------------------------------------------
# Orquestrador: imprime todas as softs (ANTES/DEPOIS)
# ---------------------------------------------------------------------


def print_softs_todas(
    res_antes: Any,
    res_depois: Any,
    *,
    detalhar_terminal: bool = PRINT_SOFT_DETAILS_TERMINAL,
) -> None:
    """
    Centraliza todos os prints de soft constraints.

    `res_antes` e `res_depois` sao ResultadoAvaliacao (ou compativel),
    contendo `soft_detalhes`, `soft_penalidades` e `objetivo`.
    """
    if detalhar_terminal:
        print_estabilidade_sala(
            "ESTABILIDADE SALA (ANTES)", res_antes.soft_detalhes.get("estabilidade_sala")
        )
        print_estabilidade_sala(
            "ESTABILIDADE SALA (DEPOIS)", res_depois.soft_detalhes.get("estabilidade_sala")
        )

        print_estabilidade_horario(
            "ESTABILIDADE HORARIO (ANTES)", res_antes.soft_detalhes.get("estabilidade_horario")
        )
        print_estabilidade_horario(
            "ESTABILIDADE HORARIO (DEPOIS)", res_depois.soft_detalhes.get("estabilidade_horario")
        )

        print_janelas_professor(
            "PERÍODOS VAGOS DO PROFESSOR (ANTES)", res_antes.soft_detalhes.get("janelas_professor")
        )
        print_janelas_professor(
            "PERÍODOS VAGOS DO PROFESSOR (DEPOIS)", res_depois.soft_detalhes.get("janelas_professor")
        )

        print_compactacao_curriculo(
            "Compactacao Curriculo (ANTES)", res_antes.soft_detalhes.get("compactacao_curriculo")
        )
        print_compactacao_curriculo(
            "Compactacao Curriculo (DEPOIS)", res_depois.soft_detalhes.get("compactacao_curriculo")
        )

        print_optativas_turno(
            "Optativas no Turno (ANTES)", res_antes.soft_detalhes.get("optativas_turno")
        )
        print_optativas_turno(
            "Optativas no Turno (DEPOIS)", res_depois.soft_detalhes.get("optativas_turno")
        )

    print_soft_resumo(res_antes, res_depois)
