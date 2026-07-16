"""
Pagina 3 - Executar
===================
Executa o solver com a instancia e configuracoes carregadas.
"""
from __future__ import annotations

import sys
import time
import random
import traceback
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components import estado

st.set_page_config(page_title="Executar - Tabela Horaria", layout="wide")
estado._init()

st.title("Executar Solver")
st.caption("Execute o algoritmo e acompanhe o progresso.")
st.divider()

if not estado.instancia_carregada():
    st.warning("Carregue uma instancia primeiro (pagina **Instancia**).")
    st.stop()

problema = estado.get_problema()
aulas    = estado.get_aulas()
cfg      = estado.get_config()


def _exibir_resultado(res, sol):
    st.divider()
    st.subheader("Resultado")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Funcao Objetivo (FO)",   f"{res.objetivo:.2f}")
    c2.metric("Aulas alocadas",         len(sol.alocacoes))
    c3.metric("Aulas nao alocadas",     len(getattr(res, "nao_alocadas", [])))
    soft = getattr(res, "soft_custos", {})
    c4.metric("Componentes soft",       len(soft))

    if soft:
        import pandas as pd
        df_fo = pd.DataFrame([
            {"Componente": k, "Penalidade": f"{getattr(res, 'soft_penalidades', {}).get(k, 0):.2f}",
             "Custo ponderado": f"{v:.2f}"}
            for k, v in sorted(soft.items())
        ])
        st.dataframe(df_fo, use_container_width=True, hide_index=True)
    st.caption("Acesse **Horarios** para visualizar as grades e **Analise FO** para o detalhe.")


# ---------------------------------------------------------------------------
# Resumo da configuracao atual
# ---------------------------------------------------------------------------
with st.expander("Configuracao atual", expanded=False):
    c1, c2, c3 = st.columns(3)
    c1.markdown(f"**Construtivo:** `{cfg['construtivo']}`")
    c1.markdown(f"**Variante janelas:** `{cfg['variante_janelas'].upper()}`")
    c1.markdown(f"**Seed:** `{cfg['seed']}`")
    c2.markdown(f"**Explosao:** {'ativa' if cfg['explosao']['ativada'] else 'inativa'}")
    c2.markdown(f"**Tabu Search:** {'ativo' if cfg['tabu']['ativada'] else 'inativo'}")
    c3.markdown(f"**ALNS:** {'ativo' if cfg['alns']['ativada'] else 'inativo'}")
    # Pesos
    pesos = cfg.get("pesos_soft", {})
    if pesos:
        c3.markdown("**Pesos soft:** " + ", ".join(f"{k}={v:.1f}" for k, v in sorted(pesos.items())))

st.divider()

# ---------------------------------------------------------------------------
# Botao de execucao
# ---------------------------------------------------------------------------
col_btn, col_info = st.columns([1, 3])

with col_btn:
    executar = st.button("Executar agora", type="primary", use_container_width=True)

with col_info:
    st.caption(
        f"Instancia: `{estado.get_path().name}` - "
        f"{len(aulas)} aulas - "
        f"{problema.dias} dias x {problema.periodos_por_dia} periodos"
    )

if not executar:
    resultado_existente = estado.get_resultado()
    if resultado_existente:
        st.info("Execucao anterior disponivel. Clique em **Executar agora** para rodar novamente.")
        _exibir_resultado(resultado_existente, estado.get_solucao())
    st.stop()

# ---------------------------------------------------------------------------
# Execucao — montagem canonica (montar_contexto) + dispatch uniforme (SOLVERS)
# ---------------------------------------------------------------------------
from timetable.experiments.pipeline import montar_contexto
from timetable.solver.base import SOLVERS
from timetable.solver.config import PARAMETROS_ALNS, PARAMETROS_TABU
from timetable.solver.construtivo import construir_solucao

estado.limpar_log()
log_placeholder  = st.empty()
prog_placeholder = st.progress(0, text="Iniciando...")

def _log(msg: str):
    estado.adicionar_log(msg)
    log_placeholder.text_area("Log", "\n".join(estado.get_log()), height=200)

try:
    t0 = time.time()
    _log("Montando pipeline (dominios, cache hard, avaliador)...")
    prog_placeholder.progress(10, "Montando pipeline...")

    pesos_soft = cfg.get("pesos_soft", {})
    ctx = montar_contexto(
        estado.get_path(),
        variante_janelas=cfg["variante_janelas"],
        pesos_soft=pesos_soft or None,
    )
    _log(f"   {sum(len(v) for v in ctx.doms.values())} opcoes no dominio total")
    _log(f"   Pesos soft ativos: {len(ctx.pesos_soft)} componentes")

    _log(f"Executando construtivo `{cfg['construtivo']}`...")
    prog_placeholder.progress(25, "Executando construtivo...")

    rng = random.Random(cfg["seed"])

    resultado_c = construir_solucao(
        cfg["construtivo"], ctx.problema, ctx.aulas, ctx.doms,
        cache=ctx.cache,
        avaliador=ctx.avaliador,
        rng=rng,
        percentual_elite=cfg.get("percentual_elite", 0.5),
        explosao_config=cfg["explosao"],
    )

    sol = resultado_c.solucao
    n_alocadas = len(sol.alocacoes)
    n_falhas   = len(resultado_c.falhas)
    _log(f"   Alocadas: {n_alocadas} | Falhas: {n_falhas}")

    prog_placeholder.progress(60, "Avaliando solucao...")
    _log("Avaliando funcao objetivo...")
    res = ctx.avaliador.avaliar(sol)
    _log(f"   FO = {res.objetivo:.2f}")

    # Tabu Search
    if cfg["tabu"]["ativada"]:
        prog_placeholder.progress(70, "Tabu Search...")
        _log("Executando Tabu Search...")
        params_tabu = {**PARAMETROS_TABU,
                       "iters": cfg["tabu"]["iters"],
                       "tenure": cfg["tabu"]["tenure"],
                       "amostras_por_iter": cfg["tabu"]["amostras_por_iter"],
                       "max_iters_sem_melhoria": cfg["tabu"]["max_iters_sem_melhoria"]}
        resultado_tabu = SOLVERS["tabu"](sol, ctx, params=params_tabu, rng=rng)
        sol, res = resultado_tabu.solucao_best, resultado_tabu.avaliacao_final
        _log(f"   FO apos Tabu = {res.objetivo:.2f}")

    # ALNS (variante proposta do projeto)
    if cfg["alns"]["ativada"]:
        prog_placeholder.progress(85, "ALNS...")
        _log("Executando ALNS...")
        params_alns = {**PARAMETROS_ALNS,
                       "iters": cfg["alns"]["iters"],
                       "fracao_destroy": cfg["alns"]["fracao_destroy"],
                       "temperatura_inicial": cfg["alns"]["temperatura_inicial"],
                       "taxa_resfriamento": cfg["alns"]["taxa_resfriamento"]}
        resultado_alns = SOLVERS["alns_proposto"](sol, ctx, params=params_alns, rng=rng)
        sol, res = resultado_alns.solucao_best, resultado_alns.avaliacao_final
        _log(f"   FO apos ALNS = {res.objetivo:.2f}")

    tempo = time.time() - t0
    _log(f"Concluido em {tempo:.1f}s")
    prog_placeholder.progress(100, "Concluido!")

    estado.set_resultado(sol, res)
    st.success(f"Solver concluido em **{tempo:.1f}s** - FO = **{res.objetivo:.2f}**")
    _exibir_resultado(res, sol)

except Exception as e:
    prog_placeholder.empty()
    st.error(f"Erro durante a execucao: {e}")
    st.code(traceback.format_exc())
