from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Optional

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.solucao import Solucao
from timetable.constraints.hard_preprocess import HardCache
from timetable.moves import tentar_swap_completo  # seu módulo de swap completo
from timetable.evaluation.avaliador import Avaliador, ResultadoAvaliacao


@dataclass
class ResultadoBuscaLocal:
    avaliacao_inicial: ResultadoAvaliacao
    avaliacao_final: ResultadoAvaliacao
    melhorias: int
    swaps_tentados: int
    swaps_viaveis: int
    swaps_aceitos: int


def melhorar_por_swaps(
    sol: Solucao,
    problema: Problema,
    aulas: List[Aula],
    avaliador: Avaliador,
    cache: HardCache,
    *,
    max_iter: int = 50,
    vizinhanca_por_iter: int = 400,
    eps: float = 1e-9,
    debug: bool = False,
    checar_regras_de_dominio: bool = True,
) -> ResultadoBuscaLocal:
    """
    Busca local simples (Hill Climbing) usando movimentos de SWAP completo.

    - Gera pares aleatórios de aulas já alocadas.
    - Tenta swap completo (slot+recurso) preservando professor.
    - Se objetivo (soft) melhora, aceita; senão faz rollback (swap de volta).

    Para quando não encontra melhoria em uma iteração.
    """
    aula_por_id: Dict[str, Aula] = {a.id_aula: a for a in aulas}

    # aval inicial
    best = avaliador.avaliar(sol)
    inicial = best

    melhorias = 0
    swaps_tentados = 0
    swaps_viaveis = 0
    swaps_aceitos = 0

    def ids_alocadas() -> List[str]:
        # solução guarda só alocadas; isso é o que queremos para swap
        return list(sol.alocacoes.keys())

    for it in range(1, max_iter + 1):
        ids = ids_alocadas()
        if len(ids) < 2:
            break

        melhorou_nessa_iter = False

        for _ in range(vizinhanca_por_iter):
            swaps_tentados += 1

            a_id, b_id = random.sample(ids, 2)
            aula_a = aula_por_id.get(a_id)
            aula_b = aula_por_id.get(b_id)
            if aula_a is None or aula_b is None:
                continue

            # tenta swap (HARD tem que respeitar)
            r = tentar_swap_completo(
                sol,
                problema,
                aula_a,
                aula_b,
                cache=cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if not r.ok:
                continue

            swaps_viaveis += 1

            # avalia novo objetivo (soft ponderado)
            novo = avaliador.avaliar(sol)

            if novo.objetivo < best.objetivo - eps:
                # aceita
                best = novo
                melhorias += 1
                swaps_aceitos += 1
                melhorou_nessa_iter = True

                if debug:
                    print(
                        f"[BL] it={it:02d} melhora: objetivo {inicial.objetivo:.4f} -> {best.objetivo:.4f} "
                        f"(+{melhorias} melhorias)"
                    )
                break
            else:
                # rollback: swap de volta (deve sempre funcionar)
                back = tentar_swap_completo(
                    sol,
                    problema,
                    aula_a,
                    aula_b,
                    cache=cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )
                if not back.ok:
                    # isso não deveria acontecer; se acontecer, é bug/inconsistência
                    raise RuntimeError(
                        f"Rollback do swap falhou ({aula_a.id_aula}, {aula_b.id_aula}): {back.motivo}"
                    )

        if not melhorou_nessa_iter:
            if debug:
                print(f"[BL] it={it:02d} sem melhoria -> para")
            break

    final = best

    return ResultadoBuscaLocal(
        avaliacao_inicial=inicial,
        avaliacao_final=final,
        melhorias=melhorias,
        swaps_tentados=swaps_tentados,
        swaps_viaveis=swaps_viaveis,
        swaps_aceitos=swaps_aceitos,
    )