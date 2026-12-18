from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional

if TYPE_CHECKING:
    from timetable.experiments.contratos import SolucaoRegistrada


def _obter_alocacao(sol: Any, id_aula: str) -> Any | None:
    """
    Busca uma alocação sem acoplar o serializer a uma implementação única.
    """
    obter = getattr(sol, "obter", None)
    if callable(obter):
        return obter(id_aula)

    alocacoes = getattr(sol, "alocacoes", None)
    if isinstance(alocacoes, dict):
        return alocacoes.get(id_aula)

    getter = getattr(sol, "get", None)
    if callable(getter):
        return getter(id_aula)

    return None


def _serializar_linha_aula(
    aula: Any, alocacao: Any | None, origem: Optional[str]
) -> Dict[str, Any]:
    periodo = getattr(alocacao, "periodo", None)
    recurso = getattr(alocacao, "recurso", None)

    linha = {
        "id_aula": str(getattr(aula, "id_aula", "")),
        "curso": getattr(aula, "codigo_curso", None),
        "professor": getattr(alocacao, "professor", None),
        "dia": getattr(periodo, "dia", None),
        "horario": getattr(periodo, "horario", None),
        "recurso": getattr(recurso, "codigo", None),
        "tipo_recurso": getattr(recurso, "tipo", None),
        "alocada": alocacao is not None,
    }

    if origem is not None:
        linha["origem"] = origem

    return linha


def serializar_solucao_em_linhas(
    sol: Any,
    *,
    aulas: Optional[List[Any]] = None,
    origem: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Serializa a solução em formato tabular, uma linha por aula.
    """
    linhas: List[Dict[str, Any]] = []

    if aulas:
        for aula in aulas:
            id_aula = getattr(aula, "id_aula", None)
            if id_aula is None:
                continue
            alocacao = _obter_alocacao(sol, str(id_aula))
            linhas.append(_serializar_linha_aula(aula, alocacao, origem))
        return linhas

    alocacoes = getattr(sol, "alocacoes", None)
    if not isinstance(alocacoes, dict):
        return linhas

    for id_aula in sorted(alocacoes):
        alocacao = alocacoes[id_aula]
        aula_fake = type(
            "AulaSerializada",
            (),
            {"id_aula": id_aula, "codigo_curso": None},
        )()
        linhas.append(_serializar_linha_aula(aula_fake, alocacao, origem))

    return linhas


def serializar_solucao(
    sol: Any,
    *,
    aulas: Optional[List[Any]] = None,
    incluir_nao_alocadas: bool = True,
) -> SolucaoRegistrada:
    """
    Converte uma solução em um dicionário serializável em JSON.
    """
    linhas = serializar_solucao_em_linhas(sol, aulas=aulas)
    alocacoes = []
    nao_alocadas_ids: List[str] = []

    for linha in linhas:
        if linha["alocada"]:
            alocacoes.append(
                {
                    "id_aula": linha["id_aula"],
                    "curso": linha["curso"],
                    "dia": linha["dia"],
                    "horario": linha["horario"],
                    "recurso": linha["recurso"],
                    "tipo_recurso": linha["tipo_recurso"],
                    "professor": linha["professor"],
                }
            )
        else:
            nao_alocadas_ids.append(linha["id_aula"])

    if aulas is None:
        total_aulas = len(linhas)
    else:
        total_aulas = len(aulas)

    if hasattr(sol, "total_alocadas") and callable(sol.total_alocadas):
        total_alocadas = int(sol.total_alocadas())
    else:
        total_alocadas = len(alocacoes)

    payload: SolucaoRegistrada = {
        "professores_fixos": dict(sorted(getattr(sol, "professores_fixos", {}).items())),
        "total_aulas": int(total_aulas),
        "alocadas": int(total_alocadas),
        "nao_alocadas": int(max(0, total_aulas - total_alocadas)),
        "alocacoes": alocacoes,
    }

    if incluir_nao_alocadas:
        payload["nao_alocadas_ids"] = nao_alocadas_ids

    return payload
