from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from timetable.constraints.hard_checks import violacoes_hard
from timetable.constraints.hard_preprocess import HardCache, construir_cache_hard
from timetable.domain.dominio import OpcaoAlocacao
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.operacoes import alocar
from timetable.solution.solucao import Solucao
from timetable.utils.operator_metrics import (
    OperatorMetricsCollector,
    formatar_recurso,
    formatar_slot,
)


OPERADOR_INSERCAO = "insercao"
VARIANTE_INSERCAO = "mrv_lcv"
DESCRICAO_INSERCAO = (
    "Insere uma aula escolhida por MRV dinamico com candidato selecionado por LCV aproximado."
)


@dataclass
class FalhaAlocacao:
    id_aula: str
    tentativas: int
    motivo_exemplo: Optional[str] = None


@dataclass
class ResultadoConstrutivo:
    solucao: Solucao
    falhas: List[FalhaAlocacao]


def _slot_respeita_turnos(problema: Problema, aula: Aula, periodo: int) -> bool:
    """
    Turno HARD baseado na propria aula.
    """
    if not aula.turnos_curriculos:
        return True

    for nome_turno in aula.turnos_curriculos:
        t = problema.turnos.get(nome_turno)
        if t is None:
            continue
        if t.periodo_inicio <= periodo <= t.periodo_fim:
            return True
    return False


def _candidatos_ordenados(
    problema: Problema,
    aula: Aula,
    opcoes: List[OpcaoAlocacao],
) -> List[Tuple[OpcaoAlocacao, str]]:
    """
    Expande para (opcao, professor) e ordena de forma deterministica.
    """
    candidatos: List[Tuple[OpcaoAlocacao, str]] = []
    for op in opcoes:
        for prof in aula.professores:
            candidatos.append((op, prof))

    candidatos.sort(
        key=lambda c: (
            0 if _slot_respeita_turnos(problema, aula, c[0].slot.periodo) else 1,
            c[0].slot.periodo,
            c[0].slot.dia,
            c[1],
        )
    )
    return candidatos


def _contar_opcoes_distintas(cands: List[Tuple[OpcaoAlocacao, str]]) -> int:
    """
    Conta opcoes (slot,recurso) distintas; ignora duplicidade por professor.
    """
    return len({(op.slot.dia, op.slot.periodo, op.recurso.codigo) for op, _ in cands})


def _conflita_lcv(
    aula_a: Aula,
    op_a: OpcaoAlocacao,
    prof_a: str,
    aula_b: Aula,
    op_b: OpcaoAlocacao,
    prof_b: str,
) -> bool:
    """
    Aproximacao de LCV: conta eliminacoes por conflito em mesmo slot.
    """
    if op_a.slot.dia != op_b.slot.dia or op_a.slot.periodo != op_b.slot.periodo:
        return False
    if op_a.recurso.codigo == op_b.recurso.codigo:
        return True
    if prof_a == prof_b:
        return True
    if aula_a.codigo_curso == aula_b.codigo_curso:
        return True
    if set(aula_a.curriculos) & set(aula_b.curriculos):
        return True
    return False


def _escolher_candidato_lcv(
    *,
    aula_escolhida: Aula,
    candidatos_validos: List[Tuple[OpcaoAlocacao, str]],
    validos_por_aula: Dict[str, List[Tuple[OpcaoAlocacao, str]]],
    aula_por_id: Dict[str, Aula],
) -> Tuple[OpcaoAlocacao, str]:
    """
    Escolhe o candidato com menor impacto estimado sobre os dominios restantes.
    """
    melhor_cand = candidatos_validos[0]
    melhor_impacto = float("inf")

    for op, prof in candidatos_validos:
        impacto = 0
        for outro_id, outros in validos_por_aula.items():
            if outro_id == aula_escolhida.id_aula:
                continue
            aula_outro = aula_por_id[outro_id]
            for op2, prof2 in outros:
                if _conflita_lcv(aula_escolhida, op, prof, aula_outro, op2, prof2):
                    impacto += 1

        chave = (op.slot.periodo, op.slot.dia, op.recurso.codigo, prof)
        chave_melhor = (
            melhor_cand[0].slot.periodo,
            melhor_cand[0].slot.dia,
            melhor_cand[0].recurso.codigo,
            melhor_cand[1],
        )
        if impacto < melhor_impacto or (impacto == melhor_impacto and chave < chave_melhor):
            melhor_impacto = impacto
            melhor_cand = (op, prof)

    return melhor_cand


def construir_solucao_gulosa(
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    *,
    cache: Optional[HardCache] = None,
    avaliador: Optional[Any] = None,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    debug: bool = False,
    checar_regras_de_dominio: bool = True,
) -> ResultadoConstrutivo:
    """
    Construtivo guloso com dominio dinamico:
    - recalcula candidatos validos de cada aula nao alocada a cada iteracao;
    - escolhe proxima aula por MRV dinamico;
    - escolhe valor por LCV aproximado.
    """
    sol = Solucao()
    if cache is None:
        cache = construir_cache_hard(problema)

    aula_por_id = {a.id_aula: a for a in aulas}
    ordem_original = {a.id_aula: i for i, a in enumerate(aulas)}
    ids_pendentes = [a.id_aula for a in aulas]

    tentativas_por_aula: Dict[str, int] = {a.id_aula: 0 for a in aulas}
    primeiro_motivo_por_aula: Dict[str, Optional[str]] = {a.id_aula: None for a in aulas}
    falhas: List[FalhaAlocacao] = []
    ids_falha = set()
    iteracao_construtivo = 0

    while ids_pendentes:
        validos_por_aula: Dict[str, List[Tuple[OpcaoAlocacao, str]]] = {}
        opcoes_validas_por_aula: Dict[str, int] = {}
        proximos_pendentes: List[str] = []

        for id_aula in ids_pendentes:
            aula = aula_por_id[id_aula]
            opcoes = doms.get(id_aula, [])

            if not opcoes:
                if id_aula not in ids_falha:
                    ids_falha.add(id_aula)
                    falhas.append(
                        FalhaAlocacao(
                            id_aula=id_aula,
                            tentativas=tentativas_por_aula[id_aula],
                            motivo_exemplo="Dominio vazio",
                        )
                    )
                continue

            candidatos = _candidatos_ordenados(problema, aula, opcoes)
            candidatos_validos: List[Tuple[OpcaoAlocacao, str]] = []

            for op, prof in candidatos:
                inicio_tentativa = time.perf_counter()
                tentativas_por_aula[id_aula] += 1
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
                duracao_tentativa = time.perf_counter() - inicio_tentativa

                if operator_metrics is not None:
                    operator_metrics.registrar_tentativa(
                        nome_operador=OPERADOR_INSERCAO,
                        variante=VARIANTE_INSERCAO,
                        descricao_curta=DESCRICAO_INSERCAO,
                        viavel=not erros,
                        duracao_s=duracao_tentativa,
                    )
                if not erros:
                    candidatos_validos.append((op, prof))
                elif primeiro_motivo_por_aula[id_aula] is None:
                    primeiro_motivo_por_aula[id_aula] = erros[0]

            if not candidatos_validos:
                if id_aula not in ids_falha:
                    ids_falha.add(id_aula)
                    falhas.append(
                        FalhaAlocacao(
                            id_aula=id_aula,
                            tentativas=tentativas_por_aula[id_aula],
                            motivo_exemplo=primeiro_motivo_por_aula[id_aula],
                        )
                    )
                    if debug:
                        print(
                            f"Falhou {id_aula} | tentativas={tentativas_por_aula[id_aula]} "
                            f"| motivo={primeiro_motivo_por_aula[id_aula]}"
                        )
                continue

            validos_por_aula[id_aula] = candidatos_validos
            opcoes_validas_por_aula[id_aula] = _contar_opcoes_distintas(candidatos_validos)
            proximos_pendentes.append(id_aula)

        ids_pendentes = proximos_pendentes
        if not ids_pendentes:
            break

        id_escolhida = min(
            ids_pendentes,
            key=lambda id_a: (
                opcoes_validas_por_aula[id_a],
                -len(aula_por_id[id_a].curriculos),
                -aula_por_id[id_a].alunos,
                ordem_original[id_a],
            ),
        )
        aula_escolhida = aula_por_id[id_escolhida]
        candidatos_validos = validos_por_aula[id_escolhida]

        if debug:
            print(
                f"[GULOSO-MRV] aula={id_escolhida} | "
                f"dominio_restante={opcoes_validas_por_aula[id_escolhida]} | "
                f"candidatos_validos={len(candidatos_validos)}"
            )

        op_escolhida, prof_escolhido = _escolher_candidato_lcv(
            aula_escolhida=aula_escolhida,
            candidatos_validos=candidatos_validos,
            validos_por_aula=validos_por_aula,
            aula_por_id=aula_por_id,
        )

        iteracao_construtivo += 1
        objetivo_antes = None
        objetivo_depois = None
        observacao_objetivo = None

        if avaliador is not None:
            objetivo_antes = avaliador.avaliar(sol).objetivo
            observacao_objetivo = "FO medida em solucao parcial durante o construtivo."

        inicio_aceite = time.perf_counter()
        alocar(
            sol=sol,
            problema=problema,
            aula=aula_escolhida,
            slot=op_escolhida.slot,
            recurso=op_escolhida.recurso,
            professor=prof_escolhido,
        )
        duracao_aceite = time.perf_counter() - inicio_aceite

        if avaliador is not None:
            objetivo_depois = avaliador.avaliar(sol).objetivo

        if operator_metrics is not None:
            operator_metrics.registrar_aceite(
                nome_operador=OPERADOR_INSERCAO,
                variante=VARIANTE_INSERCAO,
                descricao_curta=DESCRICAO_INSERCAO,
                duracao_s=duracao_aceite,
                objetivo_antes=objetivo_antes,
                objetivo_depois=objetivo_depois,
                acumular_objetivos=True,
                observacoes=observacao_objetivo,
            )
            operator_metrics.registrar_movimento(
                etapa="construtivo",
                iteracao=iteracao_construtivo,
                nome_operador=OPERADOR_INSERCAO,
                variante=VARIANTE_INSERCAO,
                descricao_curta=DESCRICAO_INSERCAO,
                aula_1=aula_escolhida.id_aula,
                aula_2=None,
                slot_antes=None,
                slot_depois=formatar_slot(op_escolhida.slot),
                recurso_antes=None,
                recurso_depois=formatar_recurso(op_escolhida.recurso),
                objetivo_antes=objetivo_antes,
                objetivo_depois=objetivo_depois,
                aceito=True,
                viavel=True,
                motivo="Insercao aceita pelo construtivo guloso.",
                duracao_ms=duracao_aceite * 1000.0,
            )

        ids_pendentes.remove(id_escolhida)

        if debug:
            print(
                f"[GULOSO-ALOC] {id_escolhida} -> "
                f"({op_escolhida.slot.dia},{op_escolhida.slot.periodo}) "
                f"{op_escolhida.recurso.codigo} prof={prof_escolhido}"
            )

    return ResultadoConstrutivo(solucao=sol, falhas=falhas)
