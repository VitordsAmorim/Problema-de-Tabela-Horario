"""Avaliação de uma grade institucional que já informa sala, dia e horário."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
from typing import Any

from timetable.experiments.referencia_ufes.alegre import docente_da_disciplina
from timetable.problems.ufes.contexto import ContextoPipeline
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.solucao import Alocacao, Solucao


@dataclass(frozen=True)
class Encontro:
    linha: int
    periodo: Periodo
    recurso: Recurso
    professores: tuple[str, ...]


def _ler_encontros(
    fonte: Path, ctx: ContextoPipeline,
) -> tuple[dict[str, Encontro], dict[str, str]]:
    """Associa as linhas às aulas, preservando inclusive fixações descumpridas."""
    problema = ctx.problema
    recursos = {s.codigo: Recurso("SALA", s.codigo, s.capacidade) for s in problema.salas.values()}
    recursos.update(
        {s.codigo: Recurso("LAB", s.codigo, s.capacidade) for s in problema.laboratorios.values()}
    )
    por_curso: dict[str, list[Encontro]] = defaultdict(list)
    for numero, linha in enumerate(fonte.read_text(encoding="utf-8-sig").splitlines(), start=1):
        campos = linha.partition("#")[0].split()
        if not campos:
            continue
        local = f"{fonte.name}, linha {numero}"
        if len(campos) not in (4, 5):
            raise ValueError(f"{local}: esperado curso recurso dia horario [professor]")
        curso, sala, dia, horario, *informado = campos
        if curso not in problema.cursos or sala not in recursos:
            raise ValueError(f"{local}: curso ou recurso fora do cadastro: {curso} {sala}")
        elegiveis = problema.cursos[curso].professores
        if informado and informado[0] not in elegiveis:
            raise ValueError(f"{local}: professor inelegível para {curso}: {informado[0]}")
        try:
            periodo = Periodo(int(dia), int(horario))
        except ValueError as exc:
            raise ValueError(f"{local}: dia e horário devem ser inteiros") from exc
        professores = tuple(informado or elegiveis)
        por_curso[curso].append(Encontro(numero, periodo, recursos[sala], professores))

    docentes_por_disciplina = {}
    for curso in problema.cursos.values():
        encontros = por_curso[curso.codigo]
        recebidas = len(encontros)
        if recebidas != curso.aulas:
            raise ValueError(
                f"{curso.codigo}: {recebidas} encontros no TXT, esperados {curso.aulas}"
            )
        if problema.nome.startswith("ALG-") and len(curso.professores) > 1:
            informados = (e.professores[0] for e in encontros if len(e.professores) == 1)
            docente = docente_da_disciplina(curso, informados)
            docentes_por_disciplina[curso.codigo] = docente
            por_curso[curso.codigo] = [replace(e, professores=(docente,)) for e in encontros]

    por_aula: dict[str, Encontro] = {}
    for aula in ctx.aulas:
        fixa = ctx.cache.fixas_por_aula.get(aula.id_aula)
        if fixa is None:
            continue
        restantes = por_curso[aula.codigo_curso]
        for indice, encontro in enumerate(restantes):
            if encontro.periodo == fixa:
                por_aula[aula.id_aula] = restantes.pop(indice)
                break

    # Se uma fixa não encontrou sua linha, o avaliador precisa ver o período recebido.
    for encontros in por_curso.values():
        encontros.sort(key=lambda e: (e.periodo, e.linha), reverse=True)
    for aula in ctx.aulas:
        if aula.id_aula not in por_aula:
            por_aula[aula.id_aula] = por_curso[aula.codigo_curso].pop()
    return por_aula, docentes_por_disciplina


def avaliar_manual_txt(fonte: Path, ctx: ContextoPipeline) -> dict[str, Any]:
    """Avalia o TXT com o critério de docência do campus e as restrições da UFES."""
    encontros, docentes_por_disciplina = _ler_encontros(fonte, ctx)
    ambiguos = {a: e for a, e in encontros.items() if len(e.professores) > 1}
    atribuicoes = []
    for escolha in product(*(e.professores for e in encontros.values())):
        docentes = dict(zip(encontros, escolha, strict=True))
        # A checagem completa lê as alocações do TXT, inclusive as que conflitam.
        grade = Solucao(
            alocacoes={
                aula: Alocacao(e.periodo, e.recurso, docentes[aula])
                for aula, e in encontros.items()
            }
        )
        vincular_professores_fixos(grade, ctx.aulas)
        factivel, violacoes = ctx.avaliador.checar_hard(grade)
        fo, custos = None, None
        if factivel:
            fo, custos, _, _ = ctx.avaliador.avaliar_soft(grade)
        atribuicoes.append(
            {
                "docentes": {aula: docentes[aula] for aula in ambiguos},
                "factivel": factivel,
                "violacoes_hard": violacoes,
                "fo": fo,
                "custos_ponderados": custos,
            }
        )

    factiveis = [a for a in atribuicoes if a["factivel"]]
    return {
        "disciplinas": len(ctx.problema.cursos),
        "aulas_esperadas": len(ctx.aulas),
        "aulas_no_txt": len(encontros),
        "docentes_por_disciplina": docentes_por_disciplina,
        "docencia_a_confirmar": {
            aula: {
                "linha": e.linha,
                "dia": e.periodo.dia,
                "horario": e.periodo.horario,
                "professores_elegiveis": list(e.professores),
            }
            for aula, e in ambiguos.items()
        },
        "atribuicoes_factiveis": len(factiveis),
        "fo_manual": factiveis[0]["fo"] if factiveis and not ambiguos else None,
        "atribuicoes": atribuicoes,
    }
