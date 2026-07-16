"""
timetable.utils.alns_metrics_exporter
=====================================

Exportador de métricas detalhadas do ALNS para integração com o XLSX
de experimentos do projeto.

Gera, a partir de um ``ResultadoALNS`` (ver ``timetable.solver.alns``),
um conjunto de abas adicionais com:

    - ``alns_trajetoria``      — série temporal por iteração (FO, T,
      destroy_limit, penalidade, n_inviáveis, operadores usados).
    - ``alns_destroy_ops``     — tabela detalhada dos 16 destroy
      operators ativos: descrição, regra de k, soft que ataca, total de usos.
    - ``alns_repair_ops``      — tabela detalhada dos 13 repair operators
      (9 genéricos + 4 soft-específicos).
    - ``alns_features_kiefer`` — sumário das 5 features adaptativas e
      eventos de reheat.

API principal
-------------
- ``construir_abas_alns(resultado, parametros_alns)`` → ``dict``
  ``{nome_aba: (colunas, linhas)}``.
- ``mesclar_abas_em_xlsx(arquivo_existente, abas)`` → adiciona/atualiza
  as abas no XLSX existente sem perder as outras.

Compatível com ``experiment_exporter.exportar_experimento_xlsx``: as
abas geradas podem ser passadas pelo ``ExperimentLogger`` ou anexadas
a posteriori.

Referências
-----------
Kiefer, A., Hartl, R. F., & Schnell, A. (2017). Adaptive large
neighborhood search for the curriculum-based course timetabling problem.
Annals of Operations Research, 252(2), 255–282.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

# NOTA de desacoplamento (2026-07): este módulo NÃO importa mais nada de
# ``timetable.solver``. O catálogo descritivo dos destroy operators
# (``DESCRICOES_DESTROY`` de ``timetable.solver.alns_destroy_ops``) passou a
# ser INJETADO pelo chamador via parâmetro ``descricoes_operadores`` — ver
# ``construir_abas_alns``/``exportar_alns_xlsx_standalone``.

# =====================================================================
# Catálogo enriquecido — para abas detalhadas
# =====================================================================

# Para cada destroy: (nome, "regra de k" curta, "soft alvo", "categoria")
CATALOGO_DESTROY: List[Dict[str, str]] = [
    {
        "nome": "random_destroy",
        "regra_k": "exatamente k aulas",
        "soft_alvo": "nenhum (baseline)",
        "categoria": "Kiefer §3.2.2",
    },
    {
        "nome": "worst_destroy",
        "regra_k": "k aulas de uma amostra de tamanho worst_sample_size",
        "soft_alvo": "FO total (delta de remoção)",
        "categoria": "Kiefer §3.2.3 (variante por aula)",
    },
    {
        "nome": "worst_curso_destroy",
        "regra_k": "blocos de curso — pode exceder k",
        "soft_alvo": "FO total agregada por curso",
        "categoria": "Kiefer §3.2.3 (fiel ao artigo)",
    },
    {
        "nome": "related_destroy",
        "regra_k": "exatamente k aulas similares à semente",
        "soft_alvo": "nenhum (estrutural)",
        "categoria": "Kiefer §3.2.1 / Shaw 1998",
    },
    {
        "nome": "random_penalty_destroy",
        "regra_k": "exatamente k entre aulas penalizadas, completa com aleatórias",
        "soft_alvo": "FO soma por curso",
        "categoria": "Kiefer §3.2.4",
    },
    {
        "nome": "random_period_destroy",
        "regra_k": "blocos de (dia, período) — pode variar",
        "soft_alvo": "estabilidade_sala (rearranjo)",
        "categoria": "Kiefer §3.2.5",
    },
    {
        "nome": "room_day_destroy",
        "regra_k": "blocos de (sala, dia) — pode variar",
        "soft_alvo": "compactacao_curriculo, estabilidade_horario",
        "categoria": "Kiefer §3.2.6",
    },
    {
        "nome": "isolation_capacity_destroy",
        "regra_k": "até k entre aulas isoladas no currículo",
        "soft_alvo": "compactacao_curriculo (isolated lectures)",
        "categoria": "Kiefer §3.2.7 (adaptado)",
    },
    {
        "nome": "spread_stability_destroy",
        "regra_k": "blocos de curso ordenados por penalidade — pode exceder k",
        "soft_alvo": "estabilidade_horario + estabilidade_sala",
        "categoria": "Kiefer §3.2.8 (adaptado)",
    },
    {
        "nome": "curriculum_destroy",
        "regra_k": "blocos de currículo — pode exceder k",
        "soft_alvo": "compactacao_curriculo",
        "categoria": "Kiefer §3.2.9",
    },
    {
        "nome": "teacher_destroy",
        "regra_k": "blocos de professor — pode exceder k",
        "soft_alvo": "conflitos de professor (e janelas)",
        "categoria": "Kiefer §3.2.10",
    },
    {
        "nome": "unassigned_focused_destroy",
        "regra_k": "até k aulas bloqueadoras",
        "soft_alvo": "estrutural (libera espaço para não-alocadas)",
        "categoria": "Específico do projeto",
    },
    {
        "nome": "worst_turno_destroy",
        "regra_k": "até k aulas do turno escolhido",
        "soft_alvo": "soma soft por turno (mat/vesp/not)",
        "categoria": "Específico do projeto",
    },
    {
        "nome": "janelas_professor_destroy",
        "regra_k": "até k aulas extremas (primeira/última do dia)",
        "soft_alvo": "janelas_professor",
        "categoria": "Específico do projeto",
    },
    {
        "nome": "sobrecarga_professor_destroy",
        "regra_k": "até k aulas do professor sobrecarregado",
        "soft_alvo": "sobrecarga_professor",
        "categoria": "Específico do projeto",
    },
    {
        "nome": "optativas_turno_destroy",
        "regra_k": "até k aulas optativas fora do turno",
        "soft_alvo": "optativas_turno",
        "categoria": "Específico do projeto",
    },
]


# Para cada repair: (nome, "regra de inserção", "complexidade", "categoria")
CATALOGO_REPAIR: List[Dict[str, str]] = [
    {
        "nome": "greedy_repair",
        "regra_insercao": "1ª opção viável após ordenação MRV",
        "complexidade": "barata",
        "categoria": "1-stage clássico",
    },
    {
        "nome": "best_insertion_repair",
        "regra_insercao": "posição de menor delta da FO",
        "complexidade": "cara (avalia todas as posições)",
        "categoria": "1-stage clássico",
    },
    {
        "nome": "regret_repair",
        "regra_insercao": "5-regret: maior custo de oportunidade primeiro",
        "complexidade": "cara",
        "categoria": "Kiefer Alg. 5 / Ropke & Pisinger 2006",
    },
    {
        "nome": "greedy_noise_repair",
        "regra_insercao": "greedy com ruído uniforme μ·p_max",
        "complexidade": "barata",
        "categoria": "Kiefer Alg. 5 com noise",
    },
    {
        "nome": "regret_noise_repair",
        "regra_insercao": "5-regret com ruído",
        "complexidade": "cara",
        "categoria": "Kiefer Alg. 5 com noise",
    },
    {
        "nome": "2stage_best_repair",
        "regra_insercao": "prioridade SD/LD/random (ν=0) + melhor inserção sem ruído",
        "complexidade": "cara",
        "categoria": "Kiefer Alg. 4 — versão pura",
    },
    {
        "nome": "2stage_mean_repair",
        "regra_insercao": "como best, sem ruído, penalidade suavizada por η=1.3",
        "complexidade": "cara",
        "categoria": "Kiefer Alg. 4 — versão pura",
    },
    {
        "nome": "2stage_best_noise_repair",
        "regra_insercao": "2stage_best + ruído ν=6 na prioridade + μ·p_max no custo",
        "complexidade": "cara",
        "categoria": "Kiefer Alg. 4 — variante noise",
    },
    {
        "nome": "2stage_mean_noise_repair",
        "regra_insercao": "2stage_mean + ruído ν=6 na prioridade + μ·p_max no custo",
        "complexidade": "cara",
        "categoria": "Kiefer Alg. 4 — variante noise",
    },
    {
        "nome": "sobrecarga_professor_repair",
        "regra_insercao": "posição viável de menor custo da soft sobrecarga_professor (desempate FO)",
        "complexidade": "cara (reavalia softs por posição)",
        "categoria": "soft-específico (subpacote reparos/)",
    },
    {
        "nome": "compactacao_curriculo_repair",
        "regra_insercao": "posição viável de menor custo da soft compactacao_curriculo (desempate FO)",
        "complexidade": "cara (reavalia softs por posição)",
        "categoria": "soft-específico (subpacote reparos/)",
    },
    {
        "nome": "janelas_professor_repair",
        "regra_insercao": "posição viável de menor custo da soft janelas_professor v3 (desempate FO)",
        "complexidade": "cara (reavalia softs por posição)",
        "categoria": "soft-específico (subpacote reparos/)",
    },
    {
        "nome": "optativas_turno_repair",
        "regra_insercao": "posição viável de menor custo da soft optativas_turno (desempate FO)",
        "complexidade": "cara (reavalia softs por posição)",
        "categoria": "soft-específico (subpacote reparos/)",
    },
]


# =====================================================================
# Construção das abas
# =====================================================================


def _aba_trajetoria(
    resultado, head_limit: Optional[int] = None
) -> Tuple[List[str], List[Dict[str, Any]]]:
    t = resultado.trajetoria
    cols = [
        "iteracao",
        "fo_corrente",
        "fo_best_global",
        "temperatura",
        "destroy_limit",
        "penalidade_inviavel",
        "n_aulas_inviaveis",
        "aceito",
        "operador_destroy",
        "operador_repair",
        "n_removidas",
        "n_inseridas",
    ]
    n = len(t.iteracoes)
    if head_limit:
        n = min(n, head_limit)
    linhas: List[Dict[str, Any]] = []
    for i in range(n):
        linhas.append(
            {
                "iteracao": t.iteracoes[i],
                "fo_corrente": round(t.fo_corrente[i], 4),
                "fo_best_global": round(t.fo_best_global[i], 4),
                "temperatura": round(t.temperatura[i], 5),
                "destroy_limit": t.destroy_limit[i],
                "penalidade_inviavel": round(t.penalidade_inviavel[i], 4),
                "n_aulas_inviaveis": t.n_aulas_inviaveis[i],
                "aceito": t.aceito[i],
                "operador_destroy": t.operador_destroy[i],
                "operador_repair": t.operador_repair[i],
                "n_removidas": t.n_removidas[i],
                "n_inseridas": t.n_inseridas[i],
            }
        )
    return cols, linhas


def _aba_destroy_ops(
    resultado,
    descricoes: Mapping[str, str],
) -> Tuple[List[str], List[Dict[str, Any]]]:
    cols = [
        "nome",
        "descricao",
        "regra_k",
        "soft_alvo",
        "categoria",
        "vezes_usado",
        "melhorias",
        "aceitos",
        "peso_final",
    ]
    # Indexa estatísticas por nome
    stats_por_nome = {
        s.nome_operador: s
        for s in resultado.estatisticas_operadores
        if s.tipo_operador == "destroy"
    }
    linhas: List[Dict[str, Any]] = []
    for entrada in CATALOGO_DESTROY:
        nome = entrada["nome"]
        s = stats_por_nome.get(nome)
        linhas.append(
            {
                "nome": nome,
                "descricao": descricoes.get(nome, ""),
                "regra_k": entrada["regra_k"],
                "soft_alvo": entrada["soft_alvo"],
                "categoria": entrada["categoria"],
                "vezes_usado": s.vezes_usado if s else 0,
                "melhorias": s.melhorias if s else 0,
                "aceitos": s.aceitos if s else 0,
                "peso_final": round(s.peso_final, 4) if s else 0.0,
            }
        )
    return cols, linhas


def _aba_repair_ops(resultado) -> Tuple[List[str], List[Dict[str, Any]]]:
    cols = [
        "nome",
        "regra_insercao",
        "complexidade",
        "categoria",
        "vezes_usado",
        "melhorias",
        "aceitos",
        "peso_final",
    ]
    stats_por_nome = {
        s.nome_operador: s for s in resultado.estatisticas_operadores if s.tipo_operador == "repair"
    }
    linhas: List[Dict[str, Any]] = []
    for entrada in CATALOGO_REPAIR:
        nome = entrada["nome"]
        s = stats_por_nome.get(nome)
        linhas.append(
            {
                "nome": nome,
                "regra_insercao": entrada["regra_insercao"],
                "complexidade": entrada["complexidade"],
                "categoria": entrada["categoria"],
                "vezes_usado": s.vezes_usado if s else 0,
                "melhorias": s.melhorias if s else 0,
                "aceitos": s.aceitos if s else 0,
                "peso_final": round(s.peso_final, 4) if s else 0.0,
            }
        )
    return cols, linhas


def _aba_features_kiefer(
    resultado,
    parametros_alns: Optional[Dict[str, Any]] = None,
) -> Tuple[List[str], List[Dict[str, Any]]]:
    cols = ["feature", "ativo", "valor", "observacao"]
    p = parametros_alns or {}
    aval_ini = resultado.avaliacao_inicial.objetivo
    aval_best = resultado.avaliacao_best_global.objetivo
    linhas: List[Dict[str, Any]] = [
        {
            "feature": "destroy_limit_decrescente",
            "ativo": p.get("destroy_limit_decrescente", "—"),
            "valor": (
                f"pct_inicial={p.get('destroy_pct_inicial')}, " f"delta={p.get('destroy_delta')}"
            ),
            "observacao": "n_max(i) decai com i^y; piso = n0/delta.",
        },
        {
            "feature": "penalidade_adaptativa",
            "ativo": p.get("penalidade_adaptativa", "—"),
            "valor": (f"alpha={p.get('penalidade_alpha')}, " f"p_max={p.get('penalidade_p_max')}"),
            "observacao": "p ajustada por aceitação viável/inviável (Gendreau 1994).",
        },
        {
            "feature": "normalizar_pesos_por_tempo",
            "ativo": p.get("normalizar_pesos_por_tempo", "—"),
            "valor": p.get("operador_referencia_tempo", ""),
            "observacao": "w_j ← w_j·(1-r)+r·(π/φ)·(t_ref/t_j). Repair only.",
        },
        {
            "feature": "reheat_ativo",
            "ativo": p.get("reheat_ativo", "—"),
            "valor": (
                f"iters={p.get('reheat_iters')}, "
                f"psi={p.get('reheat_psi')}, "
                f"reheats_disparados={resultado.n_reheats}"
            ),
            "observacao": "T = -psi·f(incumb.)/ln 0.5 + restaura destroy limit.",
        },
        {
            "feature": "usar_scores_kiefer",
            "ativo": p.get("usar_scores_kiefer", "—"),
            "valor": (f"σ1={p.get('sigma1')}, σ2={p.get('sigma2')}, σ3={p.get('sigma3')}"),
            "observacao": "σ3 > σ2: recompensa diversificação via SA.",
        },
        # Métricas finais
        {
            "feature": "[métrica] FO inicial",
            "ativo": "",
            "valor": round(aval_ini, 4),
            "observacao": "",
        },
        {
            "feature": "[métrica] FO best",
            "ativo": "",
            "valor": round(aval_best, 4),
            "observacao": f"Δ = {round(aval_ini - aval_best, 4)}",
        },
        {
            "feature": "[métrica] iteracoes",
            "ativo": "",
            "valor": resultado.iteracoes,
            "observacao": "",
        },
        {
            "feature": "[métrica] aceitos / melhorias_globais",
            "ativo": "",
            "valor": f"{resultado.movimentos_aceitos} / {resultado.melhorias_best_global}",
            "observacao": "",
        },
        {
            "feature": "[métrica] inviáveis geradas / aceitas",
            "ativo": "",
            "valor": f"{resultado.n_inviaveis_geradas} / {resultado.n_inviaveis_aceitas}",
            "observacao": "",
        },
    ]
    # Adiciona eventos de reheat (uma linha por evento)
    for ev in resultado.eventos_reheat:
        linhas.append(
            {
                "feature": f"[reheat #{ev['n_reheats_acumulados']}]",
                "ativo": "",
                "valor": f"it={ev['iteracao']}, T_new={ev['temperatura_nova']:.4f}",
                "observacao": f"f(inc.)={ev['objetivo_incumbente']:.3f}, best={ev['objetivo_best_global']:.3f}",
            }
        )
    return cols, linhas


# =====================================================================
# API pública
# =====================================================================


def construir_abas_alns(
    resultado,
    *,
    parametros_alns: Optional[Dict[str, Any]] = None,
    trajetoria_head_limit: Optional[int] = 5000,
    descricoes_operadores: Optional[Mapping[str, str]] = None,
) -> Dict[str, Tuple[List[str], List[Dict[str, Any]]]]:
    """
    Constrói o conjunto de abas extras (colunas, linhas) para o XLSX.

    Args:
        resultado: ``ResultadoALNS`` retornado por ``alns_search``.
        parametros_alns: snapshot dos parâmetros usados (opcional;
            preenche a aba ``alns_features_kiefer``).
        trajetoria_head_limit: corta a aba ``alns_trajetoria`` em N
            linhas. None para incluir todas as iterações.
        descricoes_operadores: mapeamento ``nome_operador -> descrição``
            para a coluna "descricao" da aba ``alns_destroy_ops``. O
            chamador tipicamente injeta ``DESCRICOES_DESTROY`` de
            ``timetable.solver.alns_destroy_ops`` (este módulo não importa
            nada do solver). ``None`` = descrições em branco.

    Returns:
        ``{nome_aba: (colunas, linhas_dict)}``.
    """
    descricoes = descricoes_operadores or {}
    return {
        "alns_trajetoria": _aba_trajetoria(resultado, head_limit=trajetoria_head_limit),
        "alns_destroy_ops": _aba_destroy_ops(resultado, descricoes),
        "alns_repair_ops": _aba_repair_ops(resultado),
        "alns_features_kiefer": _aba_features_kiefer(resultado, parametros_alns),
    }


def mesclar_abas_em_xlsx(
    caminho_xlsx: Path,
    abas: Dict[str, Tuple[List[str], List[Dict[str, Any]]]],
    *,
    substituir_existentes: bool = True,
) -> Path:
    """
    Adiciona/atualiza abas em um XLSX existente sem perder as demais.

    Se ``substituir_existentes=True``, abas com mesmo nome são reescritas;
    caso contrário, abas existentes são preservadas.

    Returns:
        Caminho do XLSX modificado.
    """
    caminho_xlsx = Path(caminho_xlsx)

    # Lê estado atual (todas as abas) se existir
    if caminho_xlsx.exists():
        try:
            wb = load_workbook(caminho_xlsx)
            existentes = set(wb.sheetnames)
        except Exception:
            wb = None
            existentes = set()
    else:
        wb = None
        existentes = set()

    # Constrói DataFrames novos
    dfs_novos: Dict[str, pd.DataFrame] = {}
    for nome, (cols, linhas) in abas.items():
        if not substituir_existentes and nome in existentes:
            continue
        dfs_novos[nome] = (
            pd.DataFrame(linhas, columns=cols) if linhas else pd.DataFrame(columns=cols)
        )

    # Escreve usando append
    caminho_xlsx.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if caminho_xlsx.exists() else "w"
    kwargs: Dict[str, Any] = {"engine": "openpyxl", "mode": mode}
    if mode == "a":
        kwargs["if_sheet_exists"] = "replace" if substituir_existentes else "new"

    with pd.ExcelWriter(caminho_xlsx, **kwargs) as writer:
        for nome, df in dfs_novos.items():
            df.to_excel(writer, sheet_name=nome, index=False)
        # Ajustes visuais nas abas novas
        for nome in dfs_novos:
            try:
                ws = writer.book[nome]
                ws.freeze_panes = "A2"
                ws.sheet_view.showGridLines = False
                for col_idx, coluna in enumerate(
                    ws.iter_cols(min_row=1, max_row=ws.max_row), start=1
                ):
                    largura = max(len(str(c.value)) if c.value is not None else 0 for c in coluna)
                    ws.column_dimensions[get_column_letter(col_idx)].width = min(
                        max(largura + 2, 12), 60
                    )
            except Exception:
                pass

    return caminho_xlsx


def exportar_alns_xlsx_standalone(
    resultado,
    *,
    caminho_xlsx: Path,
    parametros_alns: Optional[Dict[str, Any]] = None,
    trajetoria_head_limit: Optional[int] = 5000,
    descricoes_operadores: Optional[Mapping[str, str]] = None,
) -> Path:
    """
    Atalho: gera um XLSX dedicado contendo apenas as abas do ALNS.
    Útil quando você quer um arquivo separado focado nas métricas Kiefer.
    ``descricoes_operadores``: ver ``construir_abas_alns``.
    """
    abas = construir_abas_alns(
        resultado,
        parametros_alns=parametros_alns,
        trajetoria_head_limit=trajetoria_head_limit,
        descricoes_operadores=descricoes_operadores,
    )
    return mesclar_abas_em_xlsx(caminho_xlsx, abas, substituir_existentes=True)
