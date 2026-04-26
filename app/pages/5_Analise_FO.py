"""
Pagina 5 - Analise da FO
========================
Exibe a analise da funcao objetivo com tabelas de penalidade por componente.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components import estado

st.set_page_config(page_title="Analise FO - Tabela Horaria", layout="wide")
estado._init()

st.title("Analise da Funcao Objetivo")
st.caption("Penalidades por componente soft e detalhamento das violacoes.")
st.divider()

if not estado.instancia_carregada():
    st.warning("Carregue uma instancia primeiro (pagina **Instancia**).")
    st.stop()

res = estado.get_resultado()
if res is None:
    st.warning("Execute o solver primeiro (pagina **Executar**).")
    st.stop()

cfg      = estado.get_config()
problema = estado.get_problema()
pesos    = cfg.get("pesos_soft", {})

soft_custos      = getattr(res, "soft_custos",      {}) or {}
soft_penalidades = getattr(res, "soft_penalidades", {}) or {}
soft_detalhes    = getattr(res, "soft_detalhes",    {}) or {}
objetivo         = float(getattr(res, "objetivo",   0.0))

# ---------------------------------------------------------------------------
# Resumo
# ---------------------------------------------------------------------------
st.subheader(f"FO Total = {objetivo:.2f}")

rows = []
for comp in sorted(soft_custos):
    pen   = float(soft_penalidades.get(comp, 0.0))
    custo = float(soft_custos.get(comp, 0.0))
    peso  = float(pesos.get(comp, 1.0))
    rows.append({
        "Componente":      comp,
        "Peso":            f"{peso:.1f}",
        "Penalidade":      f"{pen:.2f}",
        "Custo ponderado": f"{custo:.2f}",
        "% da FO":         f"{100*custo/objetivo:.1f}%" if objetivo else "--",
    })
rows.append({
    "Componente": "TOTAL", "Peso": "--",
    "Penalidade": f"{sum(float(v) for v in soft_penalidades.values()):.2f}",
    "Custo ponderado": f"{objetivo:.2f}", "% da FO": "100%",
})

st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
st.divider()

# ---------------------------------------------------------------------------
# Detalhe por componente
# ---------------------------------------------------------------------------
st.subheader("Detalhe por componente")

componentes_com_pen = [c for c in sorted(soft_custos)
                       if float(soft_penalidades.get(c, 0)) > 0]

if not componentes_com_pen:
    st.success("Nenhuma penalidade soft registrada.")
    st.stop()

sel_comp = st.selectbox("Componente", componentes_com_pen)
detalhe  = soft_detalhes.get(sel_comp, {})

if not detalhe:
    st.info("Detalhe nao disponivel para este componente.")
    st.stop()

# --- Janelas de professor ---
if sel_comp == "janelas_professor":
    variante = cfg.get("variante_janelas", "v1")
    st.caption(f"Variante: **{variante.upper()}**")
    por_prof = detalhe.get("por_professor") or {}
    rows = []
    for prof, info in sorted(por_prof.items()):
        if float(info.get("penalidade", 0)) == 0:
            continue
        for dia, dados in sorted((info.get("dias") or {}).items(), key=lambda x: int(x[0])):
            gaps = int(dados.get("gaps", 0))
            if gaps == 0:
                continue
            rows.append({"Professor": prof, "Dia": dia,
                         "Periodos": ", ".join(str(p) for p in dados.get("periodos", [])),
                         "Gaps": gaps})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# --- Compactacao de curriculo ---
elif sel_comp == "compactacao_curriculo":
    por_cur = detalhe.get("por_curriculo") or {}
    rows = []
    for cur, info in sorted(por_cur.items()):
        for dia, dados in sorted((info.get("por_dia") or {}).items()):
            if float(dados.get("penalidade", 0)) == 0:
                continue
            rows.append({"Curriculo": cur, "Dia": dia,
                         "Periodos": ", ".join(str(p) for p in dados.get("periodos", [])),
                         "Isoladas": ", ".join(str(p) for p in dados.get("isoladas", [])),
                         "Penalidade": dados.get("penalidade", 0)})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# --- Estabilidade de sala ---
elif sel_comp == "estabilidade_sala":
    por_curso = detalhe.get("por_curso") or {}
    rows = [{"Curso": k,
             "Salas": ", ".join(str(s) for s in v.get("salas_distintas", [])),
             "Penalidade": v.get("penalidade", 0)}
            for k, v in sorted(por_curso.items()) if float(v.get("penalidade", 0)) > 0]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# --- Estabilidade de horario ---
elif sel_comp == "estabilidade_horario":
    por_curso = detalhe.get("por_curso") or {}
    rows = [{"Curso": k,
             "Periodos": ", ".join(str(p) for p in v.get("periodos", [])),
             "Modal": v.get("periodo_modal", "--"),
             "Penalidade": v.get("penalidade", 0)}
            for k, v in sorted(por_curso.items()) if float(v.get("penalidade", 0)) > 0]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# --- Sobrecarga de professor ---
elif sel_comp == "sobrecarga_professor":
    por_prof = detalhe.get("por_professor") or {}
    rows = []
    for prof, info in sorted(por_prof.items()):
        for oc in info.get("transicao_noturno_matutino") or []:
            rows.append({"Professor": prof, "Tipo": "Transicao Not->Mat",
                         "Dias": f"dia {oc['dia_noturno']} -> dia {oc['dia_matutino']}"})
        for oc in info.get("dupla_jornada") or []:
            rows.append({"Professor": prof, "Tipo": "Acumulo Mat+Not",
                         "Dias": f"dia {oc['dia']}"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# --- Optativas fora do turno ---
elif sel_comp == "optativas_turno":
    violacoes = detalhe.get("violacoes") or []
    rows = [{"Curriculo": v.get("curriculo"), "Aula": v.get("id_aula"),
             "Dia": v.get("dia"), "Periodo": v.get("periodo")}
            for v in violacoes]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

else:
    st.json(detalhe)

st.divider()

# ---------------------------------------------------------------------------
# Exportar PDF
# ---------------------------------------------------------------------------
st.subheader("Exportar")
col_pdf, _ = st.columns(2)

with col_pdf:
    if st.button("Gerar analise_fo.pdf"):
        from timetable.visualization.export_softs_pdf import exportar_pdf_analise_fo
        dir_pdf = ROOT / "outputs" / "app"
        caminho = exportar_pdf_analise_fo(
            res, pesos, dir_pdf,
            nome_construtivo=cfg.get("construtivo", "app"),
            variante_janelas=cfg.get("variante_janelas", "v1"),
        )
        st.success(f"PDF gerado: `{caminho}`")
        with open(caminho, "rb") as f:
            st.download_button("Baixar PDF", f, file_name="analise_fo.pdf",
                               mime="application/pdf")
