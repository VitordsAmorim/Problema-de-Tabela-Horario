"""Transforma detalhes das penalidades soft em linhas para consulta tabular."""
from __future__ import annotations

import json
from typing import Any, Dict, List

SOFT_DETALHES_COLUNAS = [
    "metodo",
    "momento",
    "componente_soft",
    "entidade_1",
    "entidade_2",
    "entidade_3",
    "valor_1",
    "valor_2",
    "penalidade",
    "observacao",
]


def _serializar_valor(valor: Any) -> Any:
    """Mantém valores escalares e converte estruturas em JSON para caberem na célula."""
    if valor is None or isinstance(valor, (str, int, float, bool)):
        return valor
    return json.dumps(valor, ensure_ascii=False, sort_keys=True, default=str)


def _criar_linha(
    *,
    metodo: str,
    momento: str,
    componente_soft: str,
    entidade_1: Any = None,
    entidade_2: Any = None,
    entidade_3: Any = None,
    valor_1: Any = None,
    valor_2: Any = None,
    penalidade: Any = None,
    observacao: str | None = None,
) -> Dict[str, Any]:
    """Padroniza uma ocorrência soft com método, momento, entidades e penalidade."""
    return {
        "metodo": metodo,
        "momento": momento,
        "componente_soft": componente_soft,
        "entidade_1": entidade_1,
        "entidade_2": entidade_2,
        "entidade_3": entidade_3,
        "valor_1": _serializar_valor(valor_1),
        "valor_2": _serializar_valor(valor_2),
        "penalidade": penalidade,
        "observacao": observacao,
    }


def _linhas_estabilidade_sala(
    metodo: str, momento: str, detalhe: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Exporta salas distintas e penalidade por disciplina, incluindo o total."""
    por_curso = detalhe.get("por_curso") or {}
    penalidade_total = sum(float(info.get("penalidade", 0.0)) for info in por_curso.values())
    linhas = [
        _criar_linha(
            metodo=metodo,
            momento=momento,
            componente_soft="estabilidade_sala",
            entidade_1="TOTAL",
            penalidade=penalidade_total,
            observacao="penalidade_total_componente",
        )
    ]

    for curso, info in sorted(por_curso.items()):
        linhas.append(
            _criar_linha(
                metodo=metodo,
                momento=momento,
                componente_soft="estabilidade_sala",
                entidade_1=curso,
                valor_1=info.get("qtd_salas"),
                valor_2=info.get("salas_distintas", []),
                penalidade=float(info.get("penalidade", 0.0)),
            )
        )

    return linhas


def _linhas_estabilidade_horario(
    metodo: str, momento: str, detalhe: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Exporta períodos, horário modal e penalidade por disciplina."""
    linhas = [
        _criar_linha(
            metodo=metodo,
            momento=momento,
            componente_soft="estabilidade_horario",
            entidade_1="TOTAL",
            penalidade=float(detalhe.get("penalidade_total", 0.0)),
            observacao="penalidade_total_componente",
        )
    ]

    for curso, info in sorted((detalhe.get("por_curso") or {}).items()):
        linhas.append(
            _criar_linha(
                metodo=metodo,
                momento=momento,
                componente_soft="estabilidade_horario",
                entidade_1=curso,
                entidade_3=info.get("periodo_modal"),
                valor_1=info.get("periodos", []),
                valor_2={
                    "freq_modal": info.get("freq_modal"),
                    "freq_por_periodo": info.get("freq_por_periodo", {}),
                    "n_aulas": info.get("n_aulas"),
                },
                penalidade=float(info.get("penalidade", 0.0)),
            )
        )

    return linhas


def _linhas_janelas_professor(
    metodo: str, momento: str, detalhe: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Exporta períodos e lacunas por professor e dia, incluindo a penalidade total."""
    total = 0.0
    linhas = []

    for professor, info in sorted((detalhe.get("por_professor") or {}).items()):
        for dia, dados in sorted((info.get("dias") or {}).items()):
            gaps = int(dados.get("gaps", 0))
            penalidade = float(dados.get("penalidade", gaps))
            total += penalidade

            observacao = None
            if "pmin" in dados or "pmax" in dados:
                observacao = f"pmin={dados.get('pmin')}; pmax={dados.get('pmax')}"

            linhas.append(
                _criar_linha(
                    metodo=metodo,
                    momento=momento,
                    componente_soft="janelas_professor",
                    entidade_1=professor,
                    entidade_2=int(dia),
                    valor_1=dados.get("periodos", []),
                    valor_2=gaps,
                    penalidade=penalidade,
                    observacao=observacao,
                )
            )

    return [
        _criar_linha(
            metodo=metodo,
            momento=momento,
            componente_soft="janelas_professor",
            entidade_1="TOTAL",
            penalidade=total,
            observacao="penalidade_total_componente",
        ),
        *linhas,
    ]


def _linhas_compactacao_curriculo(
    metodo: str, momento: str, detalhe: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Exporta períodos e aulas isoladas por currículo e dia."""
    total = 0.0
    linhas = []

    for curriculo, info in sorted((detalhe.get("por_curriculo") or {}).items()):
        for dia, dados in sorted((info.get("por_dia") or {}).items()):
            penalidade = float(dados.get("penalidade", 0.0))
            total += penalidade
            linhas.append(
                _criar_linha(
                    metodo=metodo,
                    momento=momento,
                    componente_soft="compactacao_curriculo",
                    entidade_1=curriculo,
                    entidade_2=int(dia),
                    valor_1=dados.get("periodos", []),
                    valor_2=dados.get("isoladas", []),
                    penalidade=penalidade,
                )
            )

    return [
        _criar_linha(
            metodo=metodo,
            momento=momento,
            componente_soft="compactacao_curriculo",
            entidade_1="TOTAL",
            penalidade=total,
            observacao="penalidade_total_componente",
        ),
        *linhas,
    ]


def _linhas_optativas_turno(
    metodo: str, momento: str, detalhe: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Exporta ocorrências de optativas fora do turno preferido e seu total."""
    violacoes = detalhe.get("violacoes") or []
    total = sum(float(item.get("penalidade", 0.0)) for item in violacoes)
    linhas = [
        _criar_linha(
            metodo=metodo,
            momento=momento,
            componente_soft="optativas_turno",
            entidade_1="TOTAL",
            penalidade=total,
            observacao="penalidade_total_componente",
        )
    ]

    for item in violacoes:
        linhas.append(
            _criar_linha(
                metodo=metodo,
                momento=momento,
                componente_soft="optativas_turno",
                entidade_1=item.get("curriculo"),
                entidade_2=item.get("dia"),
                entidade_3=item.get("id_aula"),
                valor_1=item.get("curso"),
                valor_2={
                    "horario": item.get("horario"),
                    "turnos_preferidos": item.get("turnos_preferidos", []),
                },
                penalidade=float(item.get("penalidade", 0.0)),
                observacao="curso_optativo_fora_do_turno_preferido",
            )
        )

    return linhas


def serializar_soft_detalhes_resultado(
    *,
    metodo: str,
    momento: str,
    resultado: Any,
) -> List[Dict[str, Any]]:
    """Reúne os componentes atendidos por este exportador para um momento da solução."""
    detalhes = getattr(resultado, "soft_detalhes", {}) or {}

    return [
        *_linhas_estabilidade_sala(metodo, momento, detalhes.get("estabilidade_sala", {})),
        *_linhas_estabilidade_horario(metodo, momento, detalhes.get("estabilidade_horario", {})),
        *_linhas_janelas_professor(metodo, momento, detalhes.get("janelas_professor", {})),
        *_linhas_compactacao_curriculo(metodo, momento, detalhes.get("compactacao_curriculo", {})),
        *_linhas_optativas_turno(metodo, momento, detalhes.get("optativas_turno", {})),
    ]


def serializar_soft_detalhes_comparacao(
    *,
    metodo: str,
    res_antes: Any,
    res_depois: Any,
) -> List[Dict[str, Any]]:
    """Reúne linhas dos estados anterior e posterior, identificadas pelo momento."""
    return [
        *serializar_soft_detalhes_resultado(
            metodo=metodo,
            momento="antes",
            resultado=res_antes,
        ),
        *serializar_soft_detalhes_resultado(
            metodo=metodo,
            momento="depois",
            resultado=res_depois,
        ),
    ]
