"""
Pagina 2 - Configurar
=====================
Permite ajustar os parametros do solver antes de executar.
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components import estado

st.set_page_config(page_title="Configurar - Tabela Horaria", layout="wide")
estado._init()

st.title("Configurar Solver")
st.caption("Ajuste os parametros antes de executar o algoritmo.")
st.divider()

if not estado.instancia_carregada():
    st.warning("Carregue uma instancia primeiro (pagina **Instancia**).")
    st.stop()

cfg = estado.get_config()

# ---------------------------------------------------------------------------
# Construtivo
# ---------------------------------------------------------------------------
st.subheader("Metodo Construtivo")
col1, col2, col3 = st.columns(3)

with col1:
    construtivos = {
        "Aleatorio (MRV)":              "aleatorio",
        "Guloso por FO":                "fo_gulosa_cpp",
        "Elite por FO":                 "fo_elite",
        "Guloso por restricao (MRV+LCV)": "guloso_restricao_mrv_lcv",
    }
    nome_sel = st.selectbox(
        "Metodo",
        options=list(construtivos.keys()),
        index=list(construtivos.values()).index(cfg["construtivo"])
              if cfg["construtivo"] in construtivos.values() else 0,
    )
    cfg["construtivo"] = construtivos[nome_sel]

with col2:
    variantes = {"V1 - Gaps Internos": "v1",
                 "V2 - Aulas Isoladas (todos os dias)": "v2",
                 "V3 - Aulas Isoladas (com isencao)": "v3"}
    nome_var = st.selectbox(
        "Variante Janelas Professor",
        options=list(variantes.keys()),
        index=list(variantes.values()).index(cfg["variante_janelas"])
              if cfg["variante_janelas"] in variantes.values() else 0,
    )
    cfg["variante_janelas"] = variantes[nome_var]

with col3:
    cfg["seed"] = st.number_input("Seed (reprodutibilidade)", value=cfg["seed"],
                                   min_value=0, step=1)

st.divider()

# ---------------------------------------------------------------------------
# Pesos das Restricoes Soft
# ---------------------------------------------------------------------------
st.subheader("Pesos das Restricoes Soft")
st.caption(
    "Valores carregados automaticamente do arquivo .ctt. "
    "Peso 0 = restricao ignorada. Peso 1 = sem ponderacao adicional."
)

problema = estado.get_problema()
pesos_arquivo = getattr(problema, "pesos_soft", {}) or {}

LABELS_SOFT = {
    "compactacao_curriculo": "Compactacao de Curriculo",
    "estabilidade_horario":  "Estabilidade de Horario",
    "estabilidade_sala":     "Estabilidade de Sala",
    "janelas_professor":     "Janelas de Professor",
    "optativas_turno":       "Optativas fora do Turno",
    "sobrecarga_professor":  "Sobrecarga de Professor",
}

if "pesos_soft" not in cfg:
    cfg["pesos_soft"] = {c: 1.0 for c in LABELS_SOFT}

cols_p = st.columns(3)
for i, (chave, label) in enumerate(LABELS_SOFT.items()):
    valor_atual = float(cfg["pesos_soft"].get(chave, 1.0))
    valor_arquivo = pesos_arquivo.get(chave)
    caption = f"(arquivo: {valor_arquivo:.1f})" if valor_arquivo is not None else "(padrao: 1.0)"
    with cols_p[i % 3]:
        cfg["pesos_soft"][chave] = st.number_input(
            label,
            value=valor_atual,
            min_value=0.0,
            step=0.5,
            format="%.1f",
            help=caption,
            key=f"peso_{chave}",
        )

st.divider()

# ---------------------------------------------------------------------------
# Cadeia de Ejecao (Explosao)
# ---------------------------------------------------------------------------
st.subheader("Cadeia de Ejecao")
col_e1, col_e2, col_e3 = st.columns(3)

with col_e1:
    cfg["explosao"]["ativada"] = st.toggle(
        "Ativar cadeia de ejecao",
        value=cfg["explosao"]["ativada"],
    )

with col_e2:
    modos_prof = {"Ilimitada": None, "Automatica (fracao)": "auto", "Fixo": 20}
    modo_atual = cfg["explosao"]["max_profundidade"]
    modo_nome  = {None: "Ilimitada", "auto": "Automatica (fracao)"}.get(
        modo_atual, "Fixo" if isinstance(modo_atual, int) else "Ilimitada"
    )
    modo_sel   = st.selectbox("Profundidade maxima", options=list(modos_prof.keys()),
                               index=list(modos_prof.keys()).index(modo_nome),
                               disabled=not cfg["explosao"]["ativada"])
    cfg["explosao"]["max_profundidade"] = modos_prof[modo_sel]

with col_e3:
    if cfg["explosao"]["max_profundidade"] == "auto":
        cfg["explosao"]["fator_limite"] = st.slider(
            "Fator limite (x total aulas)", 0.1, 1.0,
            value=float(cfg["explosao"]["fator_limite"]), step=0.05,
        )

st.divider()

# ---------------------------------------------------------------------------
# Tabu Search
# ---------------------------------------------------------------------------
st.subheader("Tabu Search")
cfg["tabu"]["ativada"] = st.toggle("Ativar Tabu Search", value=cfg["tabu"]["ativada"])

if cfg["tabu"]["ativada"]:
    c1, c2, c3, c4 = st.columns(4)
    cfg["tabu"]["iters"]                = c1.number_input("Iteracoes", value=cfg["tabu"]["iters"], min_value=1, step=10)
    cfg["tabu"]["tenure"]               = c2.number_input("Tenure (lista tabu)", value=cfg["tabu"]["tenure"], min_value=1)
    cfg["tabu"]["amostras_por_iter"]    = c3.number_input("Amostras/iter", value=cfg["tabu"]["amostras_por_iter"], min_value=10, step=100)
    cfg["tabu"]["max_iters_sem_melhoria"] = c4.number_input("Max. iter. sem melhoria", value=cfg["tabu"]["max_iters_sem_melhoria"], min_value=1)

st.divider()

# ---------------------------------------------------------------------------
# ALNS
# ---------------------------------------------------------------------------
st.subheader("ALNS")
cfg["alns"]["ativada"] = st.toggle("Ativar ALNS", value=cfg["alns"]["ativada"])

if cfg["alns"]["ativada"]:
    c1, c2, c3, c4 = st.columns(4)
    cfg["alns"]["iters"]               = c1.number_input("Iteracoes", value=cfg["alns"]["iters"], min_value=1, step=10)
    cfg["alns"]["fracao_destroy"]      = c2.slider("Fracao destroy", 0.05, 0.5, value=float(cfg["alns"]["fracao_destroy"]), step=0.01)
    cfg["alns"]["temperatura_inicial"] = c3.number_input("Temperatura inicial", value=float(cfg["alns"]["temperatura_inicial"]), min_value=0.1)
    cfg["alns"]["taxa_resfriamento"]   = c4.slider("Taxa resfriamento", 0.80, 0.999, value=float(cfg["alns"]["taxa_resfriamento"]), step=0.001, format="%.3f")

st.divider()

# ---------------------------------------------------------------------------
# Salvar configuracao
# ---------------------------------------------------------------------------
if st.button("Salvar configuracao", type="primary"):
    estado.set_config(cfg)
    st.success("Configuracao salva! Acesse **Executar** para rodar o solver.")
