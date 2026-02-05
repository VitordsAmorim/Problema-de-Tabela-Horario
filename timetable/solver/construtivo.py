from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema

from timetable.solution.solucao import Solucao
from timetable.solution.operacoes import alocar

from timetable.domain.dominio import OpcaoAlocacao
from timetable.constraints.hard_preprocess import construir_cache_hard, HardCache
from timetable.constraints.hard_checks import violacoes_hard


@dataclass
class FalhaAlocacao:
    id_aula: str
    tentativas: int
    motivo_exemplo: Optional[str] = None


@dataclass
class ResultadoConstrutivo:
    solucao: Solucao
    falhas: List[FalhaAlocacao]


def _ordenar_aulas_mrv(aulas: List[Aula], doms: Dict[str, List[OpcaoAlocacao]]) -> List[Aula]:
    """
    MRV (Minimum Remaining Values): aloca primeiro quem tem menos opções de domínio.
    Em empate, usa critérios secundários simples para priorizar aulas "mais restritas":
      - mais currículos (conflita com mais coisas)
      - mais alunos (pode restringir mais por capacidade)
    """
    return sorted(
        aulas,
        key=lambda a: (len(doms.get(a.id_aula, [])), -len(a.curriculos), -a.alunos),
    )


def construir_solucao_gulosa(
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    *,
    cache: Optional[HardCache] = None,
    debug: bool = False,
    checar_regras_de_dominio: bool = True,
) -> ResultadoConstrutivo:
    """
    Construtivo guloso (greedy):
    - ordena aulas por menor domínio (MRV)
    - para cada aula, tenta alocar na primeira opção viável (domínio × professor)
    - respeita HARD via violacoes_hard()

    Retorna:
      - solucao (com o que conseguiu alocar)
      - falhas (aulas não alocadas + motivo exemplo)
    """
    sol = Solucao()
    if cache is None:
        cache = construir_cache_hard(problema)

    aulas_ord = _ordenar_aulas_mrv(aulas, doms)

    falhas: List[FalhaAlocacao] = []

    for aula in aulas_ord:
        opcoes = doms.get(aula.id_aula, [])
        if not opcoes:
            falhas.append(FalhaAlocacao(aula.id_aula, tentativas=0, motivo_exemplo="Domínio vazio"))
            continue

        alocou = False
        tentativas = 0
        primeiro_motivo: Optional[str] = None

        for op in opcoes:
            for prof in aula.professores:
                tentativas += 1

                erros = violacoes_hard(
                    sol=sol,
                    problema=problema,
                    aula=aula,
                    slot=op.slot,
                    recurso=op.recurso,
                    professor=prof,
                    cache=cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )

                if not erros:
                    alocar(sol, problema, aula, op.slot, op.recurso, prof)
                    alocou = True

                    if debug:
                        print(
                            f"✅ {aula.id_aula} -> "
                            f"({op.slot.dia},{op.slot.periodo}) "
                            f"{op.recurso.tipo}={op.recurso.codigo} "
                            f"cap={op.recurso.capacidade} "
                            f"prof={prof}"
                        )
                    break
                else:
                    if primeiro_motivo is None:
                        primeiro_motivo = erros[0]

            if alocou:
                break

        if not alocou:
            falhas.append(
                FalhaAlocacao(
                    id_aula=aula.id_aula,
                    tentativas=tentativas,
                    motivo_exemplo=primeiro_motivo,
                )
            )
            if debug:
                print(f"❌ Falhou {aula.id_aula} | tentativas={tentativas} | motivo={primeiro_motivo}")

    return ResultadoConstrutivo(solucao=sol, falhas=falhas)