"""
Página 4 — Horários
===================
Visualiza as grades geradas por currículo, professor e sala.
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components import estado
from app.components.grade_html import renderizar_grade
from timetable.visualization.grade import (
    construir_grade_curriculo,
    construir_grade_professor,
    construir_grade_recurso,
)

st.set_page_config(page_title="Horários · Tabela Horária", layout="wide")
estado._init()

st.title("Horários Gerados")
st.caption("Visualize as grades por currículo, professor e sala.")
st.divider()

if not estado.instancia_carregada():
    st.warning("Carregue uma instância primeiro (página **Instância**).")
    st.stop()

if estado.get_solucao() is None:
    st.warning("Execute o solver primeiro (página **Executar**).")
    st.stop()

problema = estado.get_problema()
aulas    = estado.get_aulas()
sol      = estado.get_solucao()

aula_por_id      = {a.id_aula: a for a in aulas}
prof_por_aula    = {id_a: al.professor for id_a, al in sol.alocacoes.items()
                    if getattr(al, "professor", None)}
recurso_por_aula = {id_a: al.recurso.codigo for id_a, al in sol.alocacoes.items()
                    if getattr(al, "recurso", None)}
alunos_por_aula  = {a.id_aula: a.alunos for a in aulas}

n_dias    = problema.dias
n_per     = problema.periodos_por_dia

# ---------------------------------------------------------------------------
# Abas
# ---------------------------------------------------------------------------
aba_cur, aba_prof, aba_sala = st.tabs(["Por Currículo", "Por Professor", "Por Sala"])


def _altura(n_linhas: int) -> int:
    return max(200, 80 + n_linhas * 45)


with aba_cur:
    curriculos = list(problema.curriculos.keys())
    sel_cur = st.selectbox("Currículo", curriculos, key="sel_cur")
    if sel_cur:
        df = construir_grade_curriculo(
            sol, curriculo_codigo=sel_cur,
            dias=n_dias, periodos=n_per,
            aula_por_id=aula_por_id,
        )
        info = {id_a: f"{recurso_por_aula.get(id_a,'?')} / {prof_por_aula.get(id_a,'?')}"
                for id_a in sol.alocacoes}
        html = renderizar_grade(df, titulo=f"Currículo {sel_cur}", info_extra=info)
        components.html(html, height=_altura(n_per), scrolling=True)


with aba_prof:
    professores = sorted({al.professor for al in sol.alocacoes.values()
                          if getattr(al, "professor", None)})
    sel_prof = st.selectbox("Professor", professores, key="sel_prof")
    if sel_prof:
        df = construir_grade_professor(
            sol, professor=sel_prof, dias=n_dias, periodos=n_per,
        )
        info = {id_a: recurso_por_aula.get(id_a, "") for id_a in sol.alocacoes}
        html = renderizar_grade(df, titulo=f"Professor {sel_prof}", info_extra=info)
        components.html(html, height=_altura(n_per), scrolling=True)


with aba_sala:
    salas  = list(problema.salas.keys())
    labs   = list(problema.laboratorios.keys())
    todos  = salas + labs
    sel_sala = st.selectbox("Sala / Laboratório", todos, key="sel_sala")
    if sel_sala:
        df = construir_grade_recurso(sol, sel_sala, n_dias, n_per)
        info = {id_a: prof_por_aula.get(id_a, "") for id_a in sol.alocacoes}
        cap = (problema.salas.get(sel_sala) or problema.laboratorios.get(sel_sala))
        cap_txt = f" (cap. {cap.capacidade})" if cap else ""
        html = renderizar_grade(df, titulo=f"Sala {sel_sala}{cap_txt}", info_extra=info)
        components.html(html, height=_altura(n_per), scrolling=True)
