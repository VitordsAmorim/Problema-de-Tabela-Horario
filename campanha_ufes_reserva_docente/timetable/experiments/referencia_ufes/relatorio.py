"""Relatório auditável da referência UFES comparada com uma solução ALNS salva."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable

from timetable.experiments.artefatos import sha256_arquivo
from timetable.problems.ufes.referencia_institucional import (
    COMPONENTES,
    NOMES_COMPONENTES,
    construir_solucao_referencia,
    detalhar_penalidades,
    rotulo_dia,
    rotulo_horario,
)

from .registros import carregar_solucao_alns


def _linhas_alocacoes(solucao, ctx, metadados: dict[str, dict[str, Any]], origem: str):
    linhas = []
    for aula in sorted(ctx.aulas, key=lambda a: (a.codigo_curso, a.indice)):
        alocacao = solucao.alocacoes[aula.id_aula]
        meta = metadados[aula.codigo_curso]
        linhas.append(
            {
                "origem": origem,
                "id_aula": aula.id_aula,
                "curso": aula.codigo_curso,
                "disciplina": meta["disciplina"],
                "turma": meta["turma"],
                "professor": alocacao.professor,
                "alunos": aula.alunos,
                "curriculos": "+".join(aula.curriculos),
                "tipo": aula.tipo,
                "fixa": aula.eh_fixa,
                "dia_indice": alocacao.periodo.dia,
                "dia": rotulo_dia(alocacao.periodo.dia),
                "horario_indice": alocacao.periodo.horario,
                "horario": rotulo_horario(alocacao.periodo.horario),
                "recurso": alocacao.recurso.codigo,
            }
        )
    return linhas


def _grades(alocacoes: list[dict[str, Any]], curriculos: Iterable[str]):
    saida = []
    for curriculo in sorted(curriculos):
        celulas: dict[tuple[int, int], list[str]] = defaultdict(list)
        for item in alocacoes:
            if curriculo not in item["curriculos"].split("+"):
                continue
            texto = (
                f"{item['curso']} · {item['disciplina']}\n{item['professor']} · {item['recurso']}"
            )
            celulas[(item["horario_indice"], item["dia_indice"])].append(texto)
        matriz = []
        for horario in range(6):
            matriz.append(
                [rotulo_horario(horario)]
                + ["\n".join(celulas.get((horario, dia), [])) for dia in range(5)]
            )
        saida.append({"curriculo": curriculo, "matriz": matriz})
    return saida


def montar_relatorio(
    *,
    instancia: Path,
    referencia: Path,
    resultado_alns: Path,
    ctx,
) -> dict[str, Any]:
    sol_ref, linhas_ref = construir_solucao_referencia(referencia, ctx)
    sol_alns, execucao = carregar_solucao_alns(resultado_alns, instancia, ctx)
    aval_ref = ctx.avaliador.avaliar(sol_ref)
    aval_alns = ctx.avaliador.avaliar(sol_alns)
    metadados = {
        linha["curso"]: {"disciplina": linha["disciplina"], "turma": linha["turma"]}
        for linha in linhas_ref
    }
    aloc_ref = _linhas_alocacoes(sol_ref, ctx, metadados, "Referência UFES projetada")
    aloc_alns = _linhas_alocacoes(sol_alns, ctx, metadados, "Solução ALNS")

    componentes = []
    for nome in COMPONENTES:
        componentes.append(
            {
                "componente": nome,
                "nome": NOMES_COMPONENTES[nome],
                "peso": float(ctx.pesos_soft[nome]),
                "penalidade_ufes": float(aval_ref.soft_penalidades[nome]),
                "custo_ufes": float(aval_ref.soft_custos[nome]),
                "penalidade_alns": float(aval_alns.soft_penalidades[nome]),
                "custo_alns": float(aval_alns.soft_custos[nome]),
                "delta_custo": float(aval_alns.soft_custos[nome] - aval_ref.soft_custos[nome]),
            }
        )

    def resumo_curso(curso: str, linhas: list[dict[str, Any]]) -> dict[str, str]:
        itens = [item for item in linhas if item["curso"] == curso]
        return {
            "horarios": "; ".join(
                f"{item['dia'][:3]} {item['horario']}"
                for item in sorted(itens, key=lambda x: (x["dia_indice"], x["horario_indice"]))
            ),
            "recursos": ", ".join(sorted({item["recurso"] for item in itens})),
            "professores": ", ".join(sorted({item["professor"] for item in itens})),
        }

    comparacao_cursos = []
    for curso in sorted(metadados):
        u = resumo_curso(curso, aloc_ref)
        a = resumo_curso(curso, aloc_alns)
        comparacao_cursos.append(
            {
                "curso": curso,
                **metadados[curso],
                "horarios_ufes": u["horarios"],
                "horarios_alns": a["horarios"],
                "mudou_horario": u["horarios"] != a["horarios"],
                "recursos_ufes": u["recursos"],
                "recursos_alns": a["recursos"],
                "mudou_recurso": u["recursos"] != a["recursos"],
                "professores_ufes": u["professores"],
                "professores_alns": a["professores"],
            }
        )

    reducao = aval_ref.objetivo - aval_alns.objetivo
    return {
        "metadados": {
            "instancia": str(instancia.resolve()),
            "instancia_sha256": sha256_arquivo(instancia),
            "referencia": str(referencia.resolve()),
            "referencia_sha256": sha256_arquivo(referencia),
            "resultado_alns": str(resultado_alns.resolve()),
            "resultado_alns_sha256": sha256_arquivo(resultado_alns),
            "run_id_alns": execucao["run_id"],
            "seed_alns": execucao["seed_alns"],
            "pythonhashseed": execucao.get("pythonhashseed"),
            "variante_janelas": ctx.avaliador.variante_janelas,
            "perfil_pesos": ctx.perfil_pesos,
            "observacao_salas": (
                "A referência não contém as salas reais. Foi atribuída uma sala/laboratório "
                "admissível e estável por curso, sem conflitos, de modo que estabilidade de "
                "sala vale zero. A FO da UFES é, portanto, favorável à referência nesse componente."
            ),
            "observacao_projecao": (
                "Intervalos oficiais são avaliados nos blocos de 2 horas usados pela instância; "
                "intervalos ímpares ocupam todos os blocos interceptados."
            ),
        },
        "resumo": {
            "fo_ufes": float(aval_ref.objetivo),
            "fo_alns": float(aval_alns.objetivo),
            "reducao": float(reducao),
            "reducao_percentual": 100 * reducao / aval_ref.objetivo if aval_ref.objetivo else None,
            "hard_ufes": aval_ref.hard_ok,
            "hard_alns": aval_alns.hard_ok,
            "aulas_ufes": aval_ref.stats["alocadas"],
            "aulas_alns": aval_alns.stats["alocadas"],
        },
        "componentes": componentes,
        "penalidades_ufes": detalhar_penalidades(aval_ref, ctx.pesos_soft),
        "penalidades_alns": detalhar_penalidades(aval_alns, ctx.pesos_soft),
        "comparacao_cursos": comparacao_cursos,
        "alocacoes": aloc_ref + aloc_alns,
        "grades_ufes": _grades(aloc_ref, ctx.problema.curriculos),
        "grades_alns": _grades(aloc_alns, ctx.problema.curriculos),
        "avaliacao_ufes": asdict(aval_ref),
        "avaliacao_alns": asdict(aval_alns),
    }
