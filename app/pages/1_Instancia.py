"""
Página 1 — Instância
====================
Carrega um arquivo .ctt/.txt e exibe os dados da instância em abas.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Garante que a raiz do repositório está no sys.path
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components import estado
from timetable.parsing.parser_ctt import load_ctt
from timetable.expansion.expandir_aulas import expandir_aulas

st.set_page_config(page_title="Instância · Tabela Horária", layout="wide")
estado._init()

st.title("Instância")
st.caption("Carregue um arquivo de instância `.ctt` ou `.txt` para começar.")
st.divider()


# ---------------------------------------------------------------------------
# Função de carregamento — definida ANTES de ser chamada
# ---------------------------------------------------------------------------
def _carregar(path: Path) -> None:
    try:
        with st.spinner(f"Parseando {path.name}…"):
            problema = load_ctt(str(path))
            aulas    = expandir_aulas(problema)
        estado.set_instancia(problema, aulas, path)
        st.success(f"`{path.name}` carregado com sucesso!")
        st.rerun()
    except Exception as e:
        st.error(f"Erro ao carregar: {e}")


# ---------------------------------------------------------------------------
# Seleção de arquivo
# ---------------------------------------------------------------------------
DIR_INSTANCES = ROOT / "data" / "instances"
arquivos_disponiveis = sorted(DIR_INSTANCES.glob("*.ctt")) + sorted(DIR_INSTANCES.glob("*.txt"))

col_sel, col_up = st.columns([2, 1])

with col_sel:
    st.markdown("#### Usar arquivo da pasta `data/instances/`")
    opcoes = {a.name: a for a in arquivos_disponiveis}
    nome_sel = st.selectbox(
        "Selecione uma instância",
        options=["— selecione —"] + list(opcoes.keys()),
        key="sel_instancia",
    )
    if nome_sel != "— selecione —" and st.button("Carregar selecionado", type="primary"):
        _carregar(opcoes[nome_sel])

with col_up:
    st.markdown("#### Ou faça upload de um arquivo")
    arquivo_up = st.file_uploader("Upload .ctt / .txt", type=["ctt", "txt"])
    if arquivo_up and st.button("Carregar upload"):
        tmp = ROOT / "data" / "instances" / arquivo_up.name
        tmp.write_bytes(arquivo_up.read())
        _carregar(tmp)


# ---------------------------------------------------------------------------
# Exibição dos dados
# ---------------------------------------------------------------------------
if not estado.instancia_carregada():
    st.info("Nenhuma instância carregada ainda.")
    st.stop()

problema = estado.get_problema()
aulas    = estado.get_aulas()
path     = estado.get_path()

st.success(f"**Arquivo:** `{path.name}`")

# Métricas resumo
m1, m2, m3, m4, m5, m6 = st.columns(6)
m1.metric("Cursos",       len(problema.cursos))
m2.metric("Salas",        len(problema.salas))
m3.metric("Laboratórios", len(problema.laboratorios))
m4.metric("Currículos",   len(problema.curriculos))
m5.metric("Dias",         problema.dias)
m6.metric("Períodos/dia", problema.periodos_por_dia)

st.divider()

# Abas de detalhe
aba_cur, aba_salas, aba_labs, aba_curriculos, aba_aulas, aba_restricoes = st.tabs([
    "Cursos", "Salas", "Laboratórios", "Currículos", "Aulas expandidas", "Restrições"
])

with aba_cur:
    rows = []
    for cod, curso in problema.cursos.items():
        rows.append({
            "Código":    cod,
            "Professor": getattr(curso, "professor", "—"),
            "Aulas/sem": getattr(curso, "num_aulas", "—"),
            "Min. dias": getattr(curso, "min_dias", "—"),
            "Alunos":    getattr(curso, "alunos", "—"),
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

with aba_salas:
    rows = [{"Código": cod, "Capacidade": s.capacidade}
            for cod, s in problema.salas.items()]
    st.dataframe(
        pd.DataFrame(rows) if rows else pd.DataFrame(columns=["Código", "Capacidade"]),
        use_container_width=True, hide_index=True,
    )

with aba_labs:
    rows = [{"Código": cod, "Capacidade": l.capacidade}
            for cod, l in problema.laboratorios.items()]
    st.dataframe(
        pd.DataFrame(rows) if rows else pd.DataFrame(columns=["Código", "Capacidade"]),
        use_container_width=True, hide_index=True,
    )

with aba_curriculos:
    rows = []
    for cod, cur in problema.curriculos.items():
        obrig  = ", ".join(cur.cursos_obrigatorios)
        optats = ", ".join(cur.cursos_optativos)
        turnos = ", ".join(cur.turnos) if cur.turnos else "—"
        rows.append({
            "Currículo":    cod,
            "Obrigatórios": obrig  or "—",
            "Optativos":    optats or "—",
            "Turnos":       turnos,
        })
    st.dataframe(
        pd.DataFrame(rows) if rows else pd.DataFrame(columns=["Currículo", "Cursos"]),
        use_container_width=True, hide_index=True,
    )

with aba_aulas:
    rows = [{
        "ID Aula":    a.id_aula,
        "Curso":      a.codigo_curso,
        "Alunos":     a.alunos,
        "Professores": ", ".join(a.professores),
        "Currículos": ", ".join(a.curriculos),
        "Lab?":       "Sim" if a.tipo == "L" else "Não",
    } for a in aulas]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

with aba_restricoes:
    indisponiveis = getattr(problema, "indisponibilidades", [])
    if indisponiveis:
        rows = [{"Curso": r.codigo_curso, "Dia": r.dia, "Período": r.periodo} for r in indisponiveis]
        st.markdown(f"**Indisponibilidades:** {len(rows)} registros")
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhuma restrição de indisponibilidade encontrada.")
