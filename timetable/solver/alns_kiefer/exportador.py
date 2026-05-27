"""
timetable.solver.alns_kiefer.exportador
=======================================

Exportação dos resultados do ALNS Kiefer para XLSX no estilo das
Tabelas 3 (parâmetros), 4 (resultados por instância), 10 (estatísticas
de operadores) e 11 (sensibilidade) do artigo.

Estrutura do arquivo gerado:
    - "Resultados"        : sumário por execução (uma linha por run)
    - "Operadores"        : seleção % e estatísticas por operador
    - "Trajetoria"        : trajetória da FO/temperatura/destroy_limit
    - "Iteracoes"         : log iteração-a-iteração (opcional)
    - "Parametros"        : snapshot da Tabela 3 com valores usados
    - "Sensibilidade"     : preenchida pelo runner de sensibilidade
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

import pandas as pd
from openpyxl.utils import get_column_letter

from timetable.solver.alns_kiefer.algoritmo import ResultadoALNSKiefer
from timetable.solver.alns_kiefer.estado import OperadorState


# ---------------------------------------------------------------------
# Auxiliares
# ---------------------------------------------------------------------

def _ajustar_planilhas(writer: pd.ExcelWriter) -> None:
    for ws in writer.book.worksheets:
        ws.freeze_panes = "A2"
        ws.sheet_view.showGridLines = False
        for col_idx, coluna in enumerate(
            ws.iter_cols(min_row=1, max_row=ws.max_row), start=1
        ):
            largura = max(
                len(str(c.value)) if c.value is not None else 0 for c in coluna
            )
            ws.column_dimensions[get_column_letter(col_idx)].width = min(
                max(largura + 2, 12), 60
            )


# ---------------------------------------------------------------------
# Construtores de DataFrame
# ---------------------------------------------------------------------

def _df_resultados(resultados: Sequence[ResultadoALNSKiefer], *, instancia: str) -> pd.DataFrame:
    """
    Sumário por run, com colunas estilo Tabela 7 do artigo:

        It.       → iters_executadas
        Found %   → found_pct        (= iteracao_do_best / iters_executadas)
        Inf. %    → inf_pct          (= n_inviaveis_geradas / iters_executadas)
        Accept %  → accept_inf_pct   (= n_inviaveis_aceitas / n_inviaveis_geradas)
        2-stage % → 2stage_pct       (= inviaveis_2stage / chamadas_2stage)
        Greedy %  → greedy_pct       (= inviaveis_greedy / chamadas_greedy)
        Regret %  → regret_pct       (= inviaveis_regret / chamadas_regret)
        Reh.      → n_reheats
    """
    linhas = []
    for i, r in enumerate(resultados, start=1):
        iters = max(1, r.iteracoes_executadas)
        # Found %: posição relativa em que o best global foi encontrado.
        # Quando não houve melhoria global (best == inicial), iteracao_do_best
        # fica em 0; reportamos NaN para sinalizar "não atingiu novo best".
        if r.iteracao_do_best_global > 0:
            found_pct = round(100.0 * r.iteracao_do_best_global / iters, 2)
        else:
            found_pct = None

        inf_pct = round(100.0 * r.n_inviaveis_geradas / iters, 2)
        if r.n_inviaveis_geradas > 0:
            accept_inf_pct = round(
                100.0 * r.n_inviaveis_aceitas / r.n_inviaveis_geradas, 2
            )
        else:
            accept_inf_pct = 0.0

        def _pct_grupo(grupo: str) -> Optional[float]:
            chamadas = r.chamadas_por_grupo.get(grupo, 0)
            if chamadas <= 0:
                return None
            return round(
                100.0 * r.inviaveis_por_grupo.get(grupo, 0) / chamadas, 2
            )

        linhas.append({
            "instancia": instancia,
            "run": i,
            "seed": r.seed,
            "iters_executadas": r.iteracoes_executadas,
            "tempo_s": round(r.tempo_total_s, 3),
            "fo_inicial": round(r.avaliacao_inicial.objetivo, 4),
            "fo_final_corrente": round(r.avaliacao_final_corrente.objetivo, 4),
            "fo_best_global": round(r.avaliacao_best_global.objetivo, 4),
            "melhorias_best_global": r.melhorias_best_global,
            "melhorias_corrente": r.melhorias_corrente,
            "movimentos_aceitos": r.movimentos_aceitos,
            "n_reheats": r.n_reheats,
            # ── Tabela 7 do artigo ────────────────────────────────────
            "iteracao_do_best": r.iteracao_do_best_global,
            "found_pct": found_pct,
            "inviaveis_geradas": r.n_inviaveis_geradas,
            "inviaveis_aceitas": r.n_inviaveis_aceitas,
            "inf_pct": inf_pct,
            "accept_inf_pct": accept_inf_pct,
            "2stage_pct": _pct_grupo("2stage"),
            "greedy_pct": _pct_grupo("greedy"),
            "regret_pct": _pct_grupo("regret"),
            # ──────────────────────────────────────────────────────────
            "hard_ok_final": r.avaliacao_best_global.hard_ok,
        })
    return pd.DataFrame(linhas)


def _df_operadores(resultados: Sequence[ResultadoALNSKiefer]) -> pd.DataFrame:
    """
    Tabela 10 do artigo: Selection % e contribuição relativa por operador.
    Agregado ao longo de todos os runs informados.

    Inclui adicionalmente:
        - ``grupo``: classificação Tabela 7 (destroy / 2stage / greedy / regret).
        - ``inviaveis_geradas``: nº de soluções inviáveis geradas pelo
          operador (vazio para destroy operators).
        - ``inf_pct_operador``: ``inviaveis_geradas / chamadas`` (em %).
    """
    soma_chamadas = {}  # {(tipo, nome): chamadas}
    soma_aceitos = {}
    soma_melhorias_globais = {}
    soma_melhorias_correntes = {}
    soma_inviaveis = {}
    soma_tempo_medio = {}
    grupos_obs: Dict[tuple, str] = {}
    total_calls_por_tipo = {"destroy": 0, "repair": 0}

    for r in resultados:
        for op_list in (r.operadores_destroy, r.operadores_repair):
            for op in op_list:
                k = (op.tipo, op.nome)
                grupos_obs[k] = op.grupo or op.tipo
                soma_chamadas[k] = soma_chamadas.get(k, 0) + op.total_chamadas
                soma_aceitos[k] = soma_aceitos.get(k, 0) + op.total_aceitos
                soma_melhorias_globais[k] = (
                    soma_melhorias_globais.get(k, 0) + op.total_melhorias_globais
                )
                soma_melhorias_correntes[k] = (
                    soma_melhorias_correntes.get(k, 0) + op.total_melhorias_correntes
                )
                soma_inviaveis[k] = (
                    soma_inviaveis.get(k, 0) + op.total_inviaveis_geradas
                )
                soma_tempo_medio[k] = soma_tempo_medio.get(k, 0.0) + op.tempo_medio
                total_calls_por_tipo[op.tipo] = (
                    total_calls_por_tipo.get(op.tipo, 0) + op.total_chamadas
                )

    linhas = []
    for (tipo, nome), chamadas in sorted(soma_chamadas.items()):
        total_tipo = total_calls_por_tipo.get(tipo, 0)
        selection_pct = 100.0 * chamadas / total_tipo if total_tipo > 0 else 0.0
        invs = soma_inviaveis.get((tipo, nome), 0)
        inf_pct_op = (
            round(100.0 * invs / chamadas, 2) if chamadas > 0 else None
        )
        linhas.append({
            "tipo": tipo,
            "grupo": grupos_obs.get((tipo, nome), tipo),
            "operador": nome,
            "chamadas": chamadas,
            "aceitos": soma_aceitos.get((tipo, nome), 0),
            "melhorias_corrente": soma_melhorias_correntes.get((tipo, nome), 0),
            "melhorias_global": soma_melhorias_globais.get((tipo, nome), 0),
            "inviaveis_geradas": invs,
            "inf_pct_operador": inf_pct_op,
            "selection_pct": round(selection_pct, 2),
            "tempo_medio_s": round(
                soma_tempo_medio.get((tipo, nome), 0.0) / max(1, len(resultados)),
                6,
            ),
        })
    return pd.DataFrame(linhas)


def _df_resumo_tabela7(
    resultados: Sequence[ResultadoALNSKiefer], *, instancia: str
) -> pd.DataFrame:
    """
    Reproduz a Tabela 7 do artigo: uma linha agregando as médias sobre os
    runs informados. Útil para o relatório final cross-instance.
    """
    if not resultados:
        return pd.DataFrame()

    n = len(resultados)
    iters_med = sum(r.iteracoes_executadas for r in resultados) / n

    # "Found %": média entre runs que efetivamente acharam novo best
    founds = [
        r.iteracao_do_best_global / max(1, r.iteracoes_executadas)
        for r in resultados
        if r.iteracao_do_best_global > 0
    ]
    found_pct_med = round(100.0 * sum(founds) / len(founds), 2) if founds else None

    inf_pct_med = round(
        100.0 * sum(
            r.n_inviaveis_geradas / max(1, r.iteracoes_executadas)
            for r in resultados
        ) / n,
        2,
    )
    accs = [
        r.n_inviaveis_aceitas / r.n_inviaveis_geradas
        for r in resultados
        if r.n_inviaveis_geradas > 0
    ]
    accept_pct_med = round(100.0 * sum(accs) / len(accs), 2) if accs else 0.0

    def _grupo_pct(grupo: str) -> Optional[float]:
        invs = sum(r.inviaveis_por_grupo.get(grupo, 0) for r in resultados)
        chamadas = sum(r.chamadas_por_grupo.get(grupo, 0) for r in resultados)
        if chamadas <= 0:
            return None
        return round(100.0 * invs / chamadas, 2)

    reh_med = round(sum(r.n_reheats for r in resultados) / n, 2)

    return pd.DataFrame([{
        "instancia": instancia,
        "n_runs": n,
        "iters_media": int(round(iters_med)),
        "found_pct": found_pct_med,
        "inf_pct": inf_pct_med,
        "accept_pct": accept_pct_med,
        "2stage_pct": _grupo_pct("2stage"),
        "greedy_pct": _grupo_pct("greedy"),
        "regret_pct": _grupo_pct("regret"),
        "reheats_media": reh_med,
    }])


def _df_trajetoria(resultado: ResultadoALNSKiefer) -> pd.DataFrame:
    t = resultado.trajetoria
    return pd.DataFrame({
        "iteracao": t.iteracoes,
        "fo_corrente": t.objetivos_correntes,
        "fo_best_global": t.objetivos_best_global,
        "temperatura": t.temperaturas,
        "destroy_limit": t.destroy_limit,
        "penalidade_inviavel": t.penalidades_inviavel,
        "n_aulas_inviaveis": t.n_aulas_inviaveis,
    })


def _df_iteracoes(resultado: ResultadoALNSKiefer, *, head_limit: Optional[int] = None) -> pd.DataFrame:
    its = resultado.iteracoes if head_limit is None else resultado.iteracoes[:head_limit]
    return pd.DataFrame([
        {
            "iteracao": it.iteracao,
            "operador_destroy": it.operador_destroy,
            "operador_repair": it.operador_repair,
            "n_removidas": it.n_removidas,
            "n_inseridas": it.n_inseridas,
            "fo_antes": it.objetivo_antes,
            "fo_depois": it.objetivo_depois,
            "delta": round(it.objetivo_depois - it.objetivo_antes, 6),
            "aceito": it.aceito,
            "motivo": it.motivo_aceitacao,
            "melhorou_global": it.melhorou_global,
            "melhorou_corrente": it.melhorou_corrente,
            "temperatura": round(it.temperatura, 6),
            "penalidade_inviavel": round(it.penalidade_inviavel, 4),
            "dur_destroy_ms": round(it.duracao_destroy_s * 1000, 3),
            "dur_repair_ms": round(it.duracao_repair_s * 1000, 3),
        }
        for it in its
    ])


def _df_parametros(resultado: ResultadoALNSKiefer) -> pd.DataFrame:
    return pd.DataFrame([
        {"parametro": k, "valor": str(v)}
        for k, v in sorted(resultado.parametros.items())
    ])


# ---------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------

def exportar_alns_kiefer_xlsx(
    resultados: Sequence[ResultadoALNSKiefer],
    *,
    caminho_saida: Path,
    instancia: str,
    sensibilidade_df: Optional[pd.DataFrame] = None,
    limite_iteracoes_log: Optional[int] = 5000,
) -> Path:
    """
    Exporta um ou mais resultados em XLSX multi-aba conforme as tabelas
    do artigo.

    Args:
        resultados: lista de ResultadoALNSKiefer (tipicamente 10 runs).
        caminho_saida: caminho do arquivo .xlsx.
        instancia: nome da instância (usado na coluna "instancia").
        sensibilidade_df: DataFrame opcional com a Tabela 11 (análise de
            sensibilidade); se None, a aba fica em branco.
        limite_iteracoes_log: limita o número de linhas na aba "Iteracoes"
            para arquivos grandes; None inclui todas.

    Returns:
        Path absoluto do arquivo gerado.
    """
    caminho_saida = Path(caminho_saida)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)

    df_resultados = _df_resultados(resultados, instancia=instancia)
    df_operadores = _df_operadores(resultados)
    df_tabela7 = _df_resumo_tabela7(resultados, instancia=instancia)
    df_parametros = _df_parametros(resultados[0]) if resultados else pd.DataFrame()
    df_sensibilidade = sensibilidade_df if sensibilidade_df is not None else pd.DataFrame()

    # Trajetória e iterações: uma aba por run, prefixadas com índice
    with pd.ExcelWriter(caminho_saida, engine="openpyxl") as writer:
        df_resultados.to_excel(writer, sheet_name="Resultados", index=False)
        df_operadores.to_excel(writer, sheet_name="Operadores", index=False)
        df_tabela7.to_excel(writer, sheet_name="Tabela7", index=False)
        df_parametros.to_excel(writer, sheet_name="Parametros", index=False)
        df_sensibilidade.to_excel(writer, sheet_name="Sensibilidade", index=False)

        # Trajetória + iterações: agrega todas em duas abas com coluna "run"
        partes_traj = []
        partes_iter = []
        for i, r in enumerate(resultados, start=1):
            df_t = _df_trajetoria(r)
            df_t.insert(0, "run", i)
            partes_traj.append(df_t)

            df_i = _df_iteracoes(r, head_limit=limite_iteracoes_log)
            df_i.insert(0, "run", i)
            partes_iter.append(df_i)

        if partes_traj:
            pd.concat(partes_traj, ignore_index=True).to_excel(
                writer, sheet_name="Trajetoria", index=False
            )
        if partes_iter:
            pd.concat(partes_iter, ignore_index=True).to_excel(
                writer, sheet_name="Iteracoes", index=False
            )

        _ajustar_planilhas(writer)

    return caminho_saida


def construir_tabela_sensibilidade(
    *,
    nome_baseline: str,
    fo_baseline: float,
    variantes: dict,
) -> pd.DataFrame:
    """
    Constrói a Tabela 11 (sensibilidade): para cada variante (com algum
    feature removido/alterado), calcula a deterioração relativa à baseline.

    Args:
        nome_baseline: ex. "ALNS completo".
        fo_baseline: FO média da baseline.
        variantes: dict {nome_variante: fo_media_variante}.

    Returns:
        DataFrame com colunas: variante, fo_media, deterioration_pct.
    """
    linhas = [{
        "variante": nome_baseline,
        "fo_media": round(fo_baseline, 4),
        "deterioration_pct": 0.0,
    }]
    for nome, fo in variantes.items():
        det = (fo - fo_baseline) / max(fo_baseline, 1e-9) * 100.0
        linhas.append({
            "variante": nome,
            "fo_media": round(fo, 4),
            "deterioration_pct": round(det, 4),
        })
    return pd.DataFrame(linhas)
