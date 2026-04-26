"""
app/main.py
===========
Pagina inicial do Sistema de Tabela Horaria - UFES.

Execucao:
    streamlit run app/main.py
    (a partir da raiz do repositorio)
"""
import sys
from pathlib import Path

import streamlit as st

# Garante que a raiz do repositorio esta no sys.path
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components import estado

st.set_page_config(
    page_title="Tabela Horaria UFES",
    layout="wide",
    initial_sidebar_state="expanded",
)

estado._init()

# ---------------------------------------------------------------------------
# Cabecalho
# ---------------------------------------------------------------------------
st.title("Sistema de Tabela Horaria")
st.caption("Geracao automatica de horarios academicos - UFES - Mestrado em Informatica")
st.divider()

# ---------------------------------------------------------------------------
# Status da instancia carregada
# ---------------------------------------------------------------------------
if estado.instancia_carregada():
    problema = estado.get_problema()
    path     = estado.get_path()
    st.success(
        f"**Instancia carregada:** `{path.name}`  |  "
        f"{len(problema.cursos)} cursos - "
        f"{len(problema.salas) + len(problema.laboratorios)} salas - "
        f"{problema.dias} dias - "
        f"{problema.periodos_por_dia} periodos/dia"
    )
else:
    st.info("Nenhuma instancia carregada. Acesse **Instancia** no menu lateral para comecar.")

st.divider()

# ---------------------------------------------------------------------------
# Cards de navegacao
# ---------------------------------------------------------------------------
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.markdown("### 1 - Instancia")
    st.markdown(
        "Carregue um arquivo `.ctt` ou `.txt` existente. "
        "Visualize cursos, salas, professores e restricoes."
    )

with col2:
    st.markdown("### 2 - Configurar")
    st.markdown(
        "Ajuste os parametros do solver: metodo construtivo, "
        "variante de janelas, explosao, Tabu Search e ALNS."
    )

with col3:
    st.markdown("### 3 - Executar")
    st.markdown(
        "Execute o algoritmo e acompanhe o progresso. "
        "Veja o log de construcao e o resultado resumido."
    )

with col4:
    st.markdown("### 4 - Horarios")
    st.markdown(
        "Visualize as grades geradas por curriculo, "
        "por professor e por sala."
    )

with col5:
    st.markdown("### 5 - Analise FO")
    st.markdown(
        "Analise a funcao objetivo: penalidades por componente "
        "soft e detalhamento das violacoes."
    )

st.divider()

# ---------------------------------------------------------------------------
# Rodape
# ---------------------------------------------------------------------------
st.caption(
    "Motor: `timetable/` - heuristica construtiva MRV + cadeia de ejecao + "
    "Tabu Search + ALNS  |  Instancias em `data/instances/`"
)
