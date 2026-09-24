"""Cenários pequenos e verificações independentes do modelo UFES."""
from types import SimpleNamespace

from timetable.problems.ufes.constraints.hard_preprocess import construir_cache_hard
from timetable.problems.ufes.domain.dominio import dominios
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.evaluation.pesos import PENALIDADES
from timetable.problems.ufes.expansion.expandir_aulas import expandir_aulas
from timetable.problems.ufes.models.problema import (
    AulaFixa,
    Curriculo,
    Curso,
    Indisponibilidade,
    Laboratorio,
    Problema,
    Sala,
    Turno,
)
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.operacoes import alocar
from timetable.problems.ufes.solution.solucao import Solucao


def contexto(
    cursos=None, *, dias=2, horarios=6, turnos=None, curriculos=None, fixas=None, indisps=None
):
    cursos = cursos or {"A": Curso("A", 1, ["PA"], 1, 1, 20, "S")}
    p = Problema(
        "teste",
        dias,
        horarios,
        cursos,
        {"r": Sala("r", 50), "r2": Sala("r2", 50), "pequena": Sala("pequena", 5)},
        {"lab": Laboratorio("lab", 50)},
        turnos or {},
        curriculos or {},
        fixas or [],
        indisps or [],
        [],
    )
    aulas = expandir_aulas(p)
    cache = construir_cache_hard(p)
    return SimpleNamespace(
        problema=p,
        aulas=aulas,
        doms=dominios(p, aulas),
        cache=cache,
        avaliador=Avaliador(p, aulas, pesos_soft={k: 1.0 for k in PENALIDADES}),
        pesos_soft={k: 1.0 for k in PENALIDADES},
    )


def inserir(ctx, sol, aula=0, dia=0, h=0, sala="r", prof=None):
    a = ctx.aulas[aula]
    alocar(
        sol,
        ctx.problema,
        a,
        Periodo(dia, h),
        Recurso("SALA", sala, ctx.problema.salas[sala].capacidade),
        prof or a.professores[0],
    )


def conferir_indices(ctx, sol):
    outra = Solucao(professores_fixos=dict(sol.professores_fixos))
    for a in ctx.aulas:
        if a.id_aula in sol.alocacoes:
            x = sol.alocacoes[a.id_aula]
            alocar(outra, ctx.problema, a, x.periodo, x.recurso, x.professor)
    assert sol == outra


def cenario(sala_fixa=None, *, fixar_segunda=False):
    ctx = contexto(
        {"A": Curso("A", 2, ["PA", "PB"], 2, 1, 20, "S")},
        fixas=[AulaFixa("A", 0, 0, sala_fixa)]
        + ([AulaFixa("A", 0, 1, "r2")] if fixar_segunda else []),
    )
    sol = Solucao()
    inserir(ctx, sol, prof="PB")
    inserir(ctx, sol, aula=1, h=1, sala="r2", prof="PB")
    vincular_professores_fixos(sol, ctx.aulas)
    return ctx, sol


def caso_hard(regra):
    """A#1 pendente, demais aulas presentes; candidato viola só uma regra."""
    cursos = {c: Curso(c, 1, ["P" + c], 1, 1, 20, "S") for c in "AB"}
    if regra == "professor":
        cursos["B"] = Curso("B", 1, ["PA"], 1, 1, 20, "S")
    if regra == "disciplina":
        cursos = {"A": Curso("A", 2, ["PA", "PB"], 2, 1, 20, "S")}
    currs = {"C": Curriculo("C", ["U"], ["A"], ["B"])} if regra == "curriculo" else {}
    if regra == "turno":
        currs = {"C": Curriculo("C", ["M"], ["A"], [])}
    ctx = contexto(
        cursos, turnos={"U": Turno("U", 0, 5), "M": Turno("M", 0, 1)},
        curriculos=currs,
        fixas=[AulaFixa("A", 0, 0, "r" if regra == "fixa_sala" else None)]
        if regra in ("fixa_periodo", "fixa_sala") else [],
        indisps=[Indisponibilidade("A", 0, 2)] if regra == "indisponibilidade" else [],
    )
    s = Solucao()
    inserir(ctx, s, aula=1, h=1, sala="r2", prof="PA" if regra == "professor" else "PB")
    valido = (Periodo(0, 0), Recurso("SALA", "r", 50), "PA")
    invalidos = {
        "professor": (Periodo(0, 1), valido[1], "PA"),
        "curriculo": (Periodo(0, 1), valido[1], "PA"),
        "disciplina": (Periodo(0, 1), valido[1], "PA"),
        "recurso": (Periodo(0, 1), Recurso("SALA", "r2", 50), "PA"),
        "capacidade": (Periodo(0, 0), Recurso("SALA", "pequena", 5), "PA"),
        "tipo": (Periodo(0, 0), Recurso("LAB", "lab", 50), "PA"),
        "indisponibilidade": (Periodo(0, 2), valido[1], "PA"),
        "fixa_periodo": (Periodo(0, 2), valido[1], "PA"),
        "fixa_sala": (Periodo(0, 0), Recurso("SALA", "r2", 50), "PA"),
        "turno": (Periodo(0, 2), valido[1], "PA"),
        "horizonte": (Periodo(-1, 0), valido[1], "PA"),
        "elegibilidade": (Periodo(0, 0), valido[1], "OUTRO"),
    }
    return ctx, s, valido, invalidos[regra]


ENTRADA_MINIMA = """Nome: Sintetica
Dias: 1
Horarios_por_dia: 4
CURSOS:
A 1 PA 1 1 10 S
B 1 PB 1 1 10 L
SALAS:
r 20
LABS:
lab 20
TURNOS:
U 0 3
CURRICULA:
CA 1 U 1 A 0
CB 1 U 1 B 0
FIM.
"""
