# timetable/visualization/prints_debug.py
from __future__ import annotations

from typing import Any, List, Optional, Tuple


def print_debug_parser(
    *,
    problema: Any,
    caminho_arquivo: str,
    secoes_vistas: List[str],
    linhas_desconhecidas: Optional[List[Tuple[str, str]]] = None,
) -> None:
    total = int(problema.dias) * int(problema.horarios_por_dia)

    print("\n--- DEBUG PARSER CTT ---")
    print("Arquivo:", caminho_arquivo)
    print("Instância:", problema.nome)
    print("Dias:", problema.dias, "Períodos/dia:", problema.horarios_por_dia, "Total:", total)
    print("Seções vistas:", secoes_vistas)

    # -------------------------
    # Cursos
    # -------------------------
    cursos = getattr(problema, "cursos", {}) or {}

    print("Cursos:", len(cursos))
    print("-" * 100)
    print(
        f"{'Código':<12} "
        f"{'Código':<12} "
        f"{'Aulas':>7} "
        f"{'MinDias':>8} "
        f"{'Alunos':>8} "
        f"{'Tipo':>6} "
        f"{'Professores'}"
    )
    print("-" * 100)

    for cod in sorted(cursos.keys()):
        c = cursos[cod]

        n_prof = int(getattr(c, "n_prof", len(getattr(c, "professores", []) or [])))
        aulas = getattr(c, "aulas", "?")
        min_dias = getattr(c, "min_dias_trabalho", "?")
        alunos = getattr(c, "alunos", "?")
        tipo = getattr(c, "tipo", "?")
        professores = getattr(c, "professores", [])

        print(
            f"{cod:<12} "
            f"{n_prof:>7} "
            f"{aulas:>7} "
            f"{min_dias:>8} "
            f"{alunos:>8} "
            f"{tipo:>6} "
            f"{str(professores)}"
        )

    print("-" * 100)

    # -------------------------
    # Salas / Labs / Turnos
    # -------------------------
    salas = getattr(problema, "salas", {}) or {}
    labs = getattr(problema, "laboratorios", {}) or {}
    turnos = getattr(problema, "turnos", {}) or {}
    curriculos = getattr(problema, "curriculos", {}) or {}

    print("\nSalas:", len(salas))
    print("-" * 40)
    print(f"{'Código':<10} {'Capacidade':>10}")
    print("-" * 40)

    for cod in sorted(salas.keys()):
        print(f"{cod:<10} {salas[cod].capacidade:>10}")

    print("-" * 40)

    print("\nLaboratórios:", len(labs))
    print("-" * 40)
    print(f"{'Código':<10} {'Capacidade':>10}")
    print("-" * 40)

    for cod in sorted(labs.keys()):
        print(f"{cod:<10} {labs[cod].capacidade:>10}")

    print("-" * 40)

    print("\nTurnos:", len(turnos))
    print("-" * 50)
    print(f"{'Turno':<10} {'Início':>10} {'Fim':>10}")
    print("-" * 50)

    for cod in sorted(turnos.keys()):
        t = turnos[cod]
        print(f"{cod:<10} {t.periodo_inicio:>10} {t.periodo_fim:>10}")

    print("-" * 50)

    print("\nCurrículos:", len(curriculos))
    print("-" * 100)
    print(f"{'Código':<10} " f"{'Turnos':<15} " f"{'Obrigatórias':<35} " f"{'Optativas'}")
    print("-" * 100)

    for cod in sorted(curriculos.keys()):
        c = curriculos[cod]

        turnos_txt = str(c.turnos)
        obrig_txt = str(c.cursos_obrigatorios)
        opt_txt = str(c.cursos_optativos)

        print(f"{cod:<10} " f"{turnos_txt:<15} " f"{obrig_txt:<35} " f"{opt_txt}")

    print("-" * 100)

    # -------------------------
    # Fixas / Indisp / Pesos
    # -------------------------
    aulas_fixas = getattr(problema, "aulas_fixas", []) or []
    indisps = getattr(problema, "indisponibilidades", []) or []
    pesos = getattr(problema, "pesos", []) or []

    print("\nAulas Fixas:", len(aulas_fixas))
    print("-" * 40)
    print(f"{'Curso':<12} {'Dia':>5} {'Período':>8}")
    print("-" * 40)

    for af in aulas_fixas:
        print(f"{af.codigo_curso:<12} {af.dia:>5} {af.horario:>8}")

    print("-" * 40)

    print("\nIndisponibilidades:", len(indisps))
    print("-" * 40)
    print(f"{'Curso':<12} {'Dia':>5} {'Período':>8}")
    print("-" * 40)

    for ind in indisps:
        print(f"{ind.codigo_curso:<12} {ind.dia:>5} {ind.horario:>8}")

    print("-" * 40)

    print("\nPesos:", len(pesos))
    print("-" * 40)
    print(pesos)
    print("-" * 40)

    # -------------------------
    # Linhas desconhecidas (opcional)
    # -------------------------
    if linhas_desconhecidas:
        print("\nLinhas desconhecidas (até 20):")
        for s, ln in linhas_desconhecidas[:20]:
            print(f"  secao={s!r} -> {ln!r}")

    print("--- FIM DEBUG ---\n")
