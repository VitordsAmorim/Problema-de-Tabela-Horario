from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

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


# ---------------------------
# Ordenação MRV 
# ---------------------------

def _ordenar_aulas_mrv(aulas: List[Aula], doms: Dict[str, List[OpcaoAlocacao]]) -> List[Aula]:
    """
    MRV (Minimum Remaining Values): aloca primeiro quem tem menos opções de domínio.
    Em empate, prioriza:
      - mais currículos (conflita com mais coisas)
      - mais alunos (pode restringir mais por capacidade)
    """
    return sorted(
        aulas,
        key=lambda a: (len(doms.get(a.id_aula, [])), -len(a.curriculos), -a.alunos),
    )


# ---------------------------
# Heurística para RFt7 (turno)
# ---------------------------

def _intervalo_turno_curriculo(problema: Problema, cod_curriculo: str) -> Optional[Tuple[int, int]]:
    """
    Retorna (inicio, fim) do turno do currículo, em termos de 'periodo'.
    Se não achar informações, retorna None (não impõe preferência).
    """
    cur = problema.curriculos.get(cod_curriculo)
    if cur is None:
        return None

    turno_nome = cur.turno
    turno = problema.turnos.get(turno_nome)
    if turno is None:
        return None

    return (turno.periodo_inicio, turno.periodo_fim)


def _slot_respeita_turnos(problema: Problema, aula: Aula, periodo: int) -> bool:
    """
    RFt7: para cada currículo da aula, o período precisa cair dentro do turno do currículo.
    Se não houver currículos, consideramos True.
    Se faltar info do currículo/turno, não bloqueia (retorna True).
    """
    if not aula.curriculos:
        return True

    for cod_cur in aula.curriculos:
        intervalo = _intervalo_turno_curriculo(problema, cod_cur)
        if intervalo is None:
            continue  # não impõe
        ini, fim = intervalo
        if not (ini <= periodo <= fim):
            return False

    return True


# ---------------------------
# Etapa 2: domínio = (opção, professor) + ordenação
# ---------------------------

def _candidatos_ordenados(
    problema: Problema,
    aula: Aula,
    opcoes: List[OpcaoAlocacao],
) -> List[Tuple[OpcaoAlocacao, str]]:
    """
    Expande domínio para (opcao, professor) e ordena tentando primeiro
    candidatos que têm mais chance de passar nas HARD.

    Prioridades:
      1) Respeita RFt7 (turno) -> primeiro
      2) Período menor -> primeiro (só para dar previsibilidade)
      3) Dia menor -> primeiro
      4) Professor (ordem estável)
    """
    candidatos: List[Tuple[OpcaoAlocacao, str]] = []
    for op in opcoes:
        for prof in aula.professores:
            candidatos.append((op, prof))

    def chave(cand: Tuple[OpcaoAlocacao, str]) -> Tuple[int, int, int, str]:
        op, prof = cand
        ok_turno = _slot_respeita_turnos(problema, aula, op.slot.periodo)
        # ok_turno True deve vir primeiro => usamos 0 para True, 1 para False
        return (0 if ok_turno else 1, op.slot.periodo, op.slot.dia, prof)

    candidatos.sort(key=chave)
    return candidatos


# ---------------------------
# Construtivo
# ---------------------------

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
    Construtivo guloso (greedy) com melhorias:
    - ordena aulas por MRV (menos opções primeiro)
    - trata cada candidato como (opção, professor)
    - ordena candidatos priorizando os que respeitam RFt7 (turno)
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

    W_AULA   = 9    # ex.: TecCos#12
    W_SLOT   = 7    # ex.: (3,12)
    W_RECUR  = 9    # ex.: S=rB203
    W_CAP    = 7    # ex.: cap=120
    W_PROF   = 12


    for aula in aulas_ord:
        opcoes = doms.get(aula.id_aula, [])
        if not opcoes:
            falhas.append(FalhaAlocacao(aula.id_aula, tentativas=0, motivo_exemplo="Domínio vazio"))
            continue

        candidatos = _candidatos_ordenados(problema, aula, opcoes)

        alocou = False
        tentativas = 0
        primeiro_motivo: Optional[str] = None

        for op, prof in candidatos:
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
                        f"✅ {aula.id_aula:<{W_AULA}} -> "
                        f"{f'({op.slot.dia},{op.slot.periodo})':<{W_SLOT}} "
                        f"{f'{op.recurso.tipo}={op.recurso.codigo}':<{W_RECUR}} "
                        f"{f'cap={op.recurso.capacidade}':<{W_CAP}} "
                        f"{f'prof={prof}':<{W_PROF}}"
                    )
                break
            else:
                if primeiro_motivo is None:
                    primeiro_motivo = erros[0]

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