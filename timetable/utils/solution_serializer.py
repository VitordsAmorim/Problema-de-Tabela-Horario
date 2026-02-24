from __future__ import annotations

from typing import Any, Dict, List, Optional

# ajuste os imports conforme seu projeto
# from timetable.models.solucao import Solucao  # se existir
# from timetable.expansion.aula import Aula     # se existir


def serializar_solucao(
    sol: Any,
    *,
    aulas: Optional[List[Any]] = None,
    incluir_nao_alocadas: bool = True,
) -> Dict[str, Any]:
    """
    Converte uma Solucao em um dicionário serializável em JSON.

    Retorna algo do tipo:
    {
      "total_aulas": 16,
      "alocadas": 16,
      "nao_alocadas": 0,
      "alocacoes": [
        {"id_aula":"ArcTec#1","curso":"ArcTec","dia":0,"periodo":1,"recurso":"rB","tipo_recurso":"SALA","professor":"Indaco"},
        ...
      ],
      "nao_alocadas_ids": ["TecCos#2", ...]
    }
    """

    # Tentativas de acessar estrutura da sua Solucao sem "acoplar" demais
    # 1) se você tem um dict tipo sol.alocacoes[id_aula] -> AlgumaCoisa
    alocacoes_raw = getattr(sol, "alocacoes", None)

    alocacoes: List[Dict[str, Any]] = []
    nao_alocadas_ids: List[str] = []

    if isinstance(alocacoes_raw, dict):
        # caso clássico: dict id_aula -> Alocacao(slot, recurso, professor?)
        for id_aula, al in alocacoes_raw.items():
            if al is None:
                nao_alocadas_ids.append(str(id_aula))
                continue

            slot = getattr(al, "slot", None)
            recurso = getattr(al, "recurso", None)

            dia = getattr(slot, "dia", None)
            periodo = getattr(slot, "periodo", None)

            cod_recurso = getattr(recurso, "codigo", None) or getattr(recurso, "cod", None)
            tipo_recurso = getattr(recurso, "tipo", None)

            # professor pode estar no alocacao, ou pode ser por aula; pega o que existir
            professor = getattr(al, "professor", None)

            item = {
                "id_aula": str(id_aula),
                "dia": int(dia) if dia is not None else None,
                "periodo": int(periodo) if periodo is not None else None,
                "recurso": str(cod_recurso) if cod_recurso is not None else None,
                "tipo_recurso": str(tipo_recurso) if tipo_recurso is not None else None,
                "professor": str(professor) if professor is not None else None,
            }
            alocacoes.append(item)
    else:
        # fallback: tenta métodos do seu objeto
        # (ajuste se você tiver API diferente)
        if aulas is None:
            aulas = []
        for a in aulas:
            ida = getattr(a, "id_aula", None)
            if ida is None:
                continue
            # exemplo: sol.get(ida) -> Alocacao
            getter = getattr(sol, "get", None)
            al = getter(ida) if callable(getter) else None
            if al is None:
                nao_alocadas_ids.append(str(ida))
                continue

            slot = getattr(al, "slot", None)
            recurso = getattr(al, "recurso", None)

            item = {
                "id_aula": str(ida),
                "curso": getattr(a, "codigo_curso", None),
                "dia": getattr(slot, "dia", None),
                "periodo": getattr(slot, "periodo", None),
                "recurso": getattr(recurso, "codigo", None),
                "tipo_recurso": getattr(recurso, "tipo", None),
                "professor": getattr(al, "professor", None),
            }
            alocacoes.append(item)

    # Enriquecimento opcional com info da aula (curso/currículos/etc.)
    if aulas:
        mapa_aula = {getattr(a, "id_aula", None): a for a in aulas}
        for item in alocacoes:
            ida = item.get("id_aula")
            a = mapa_aula.get(ida) or mapa_aula.get(str(ida))
            if a is None:
                continue
            item.setdefault("curso", getattr(a, "codigo_curso", None))
            item.setdefault("curriculos", getattr(a, "curriculos", None))
            item.setdefault("obrig", getattr(a, "curriculos_obrigatorios", None))
            item.setdefault("tipo_aula", getattr(a, "tipo", None))
            item.setdefault("alunos", getattr(a, "alunos", None))

    # métricas
    total_aulas = len(aulas) if aulas else len(alocacoes) + len(nao_alocadas_ids)

    # tenta usar o seu método existente
    total_alocadas = None
    if hasattr(sol, "total_alocadas") and callable(getattr(sol, "total_alocadas")):
        total_alocadas = int(sol.total_alocadas())
    else:
        total_alocadas = len(alocacoes)

    payload = {
        "total_aulas": int(total_aulas),
        "alocadas": int(total_alocadas),
        "nao_alocadas": int(max(0, total_aulas - total_alocadas)),
        "alocacoes": alocacoes,
    }

    if incluir_nao_alocadas:
        payload["nao_alocadas_ids"] = nao_alocadas_ids

    return payload