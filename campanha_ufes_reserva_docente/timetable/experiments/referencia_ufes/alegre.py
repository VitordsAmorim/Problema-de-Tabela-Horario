"""Reconstrução das grades recebidas de Alegre com os ajustes adotados pelo autor."""

from __future__ import annotations

import csv
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

from timetable.problems.ufes.contexto import ContextoPipeline
from timetable.problems.ufes.models.problema import Curso


def docente_da_disciplina(curso: Curso, informados: Iterable[str]) -> str:
    """No Manual de Alegre, um docente cobre a disciplina. Sem nome, usa o primeiro elegível."""
    nomes = set(informados)
    if len(nomes) > 1:
        raise ValueError(f"{curso.codigo}: docentes distintos para a mesma disciplina")
    professor = next(iter(nomes), curso.professores[0])
    if professor not in curso.professores:
        raise ValueError(f"{curso.codigo}: professor inelegível: {professor}")
    return professor


def reconstruir_alegre(
    instancia: str, fonte: Path, ajustes: Path, ctx: ContextoPipeline,
) -> list[dict]:
    problema = ctx.problema
    with ajustes.open(encoding="utf-8-sig", newline="") as arquivo:
        decisoes = [r for r in csv.DictReader(arquivo) if r["instancia"] == instancia]
    por_encontro = {
        (r["curso"], r["recurso_recebido"], r["dia_recebido"], r["horario_recebido"]): r
        for r in decisoes
    }
    if len(por_encontro) != len(decisoes):
        raise ValueError(f"{instancia}: ajuste duplicado para o mesmo encontro")
    informados: dict[str, set[str]] = defaultdict(set)
    for decisao in decisoes:
        if professor := decisao.get("professor_adotado"):
            informados[decisao["curso"]].add(professor)
    docentes = {
        c.codigo: docente_da_disciplina(c, informados.get(c.codigo, ()))
        for c in problema.cursos.values()
    }
    recursos = {**problema.salas, **problema.laboratorios}
    fixas = {(f.codigo_curso, f.dia, f.horario) for f in problema.aulas_fixas}
    linhas = []
    for numero, texto in enumerate(fonte.read_text(encoding="utf-8-sig").splitlines(), 1):
        campos = texto.split()
        if not campos:
            continue
        curso, recebido, dia, horario = campos
        cadastro = problema.cursos[curso]
        ajuste = por_encontro.pop((curso, recebido, dia, horario), {})
        sala = ajuste.get("recurso_adotado", recebido)
        d = int(ajuste.get("dia_adotado", dia))
        h = int(ajuste.get("horario_adotado", horario))
        if sala not in recursos:
            raise ValueError(f"{instancia}, linha {numero}: recurso fora do cadastro: {sala}")
        capacidade = recursos[sala].capacidade
        tipo = "S" if sala in problema.salas else "L"
        situacao = "com ajuste adotado" if ajuste else "grade recebida"
        if len(cadastro.professores) > 1:
            origem = "docente informado" if curso in informados else "primeiro docente listado"
            situacao = f"{situacao}, {origem}"
        linhas.append({
            "curso": curso, "disciplina": curso, "professor": docentes[curso],
            "alunos": cadastro.alunos,
            "tipo": cadastro.tipo, "fixa": int((curso, d, h) in fixas), "dia": d, "horario": h,
            "bloco": h, "recurso": sala, "capacidade_recurso": capacidade,
            "origem_sala": "publicada" if sala == recebido else "reatribuida",
            "viola_tipo_ou_capacidade": int(cadastro.tipo != tipo or cadastro.alunos > capacidade),
            "publicadas": [recebido], "externos": [],
            "situacao_fonte": situacao,
            "evidencia": f"{fonte.name}, linha {numero}: {' '.join(campos)}",
        })
    if por_encontro:
        raise ValueError(f"{instancia}: ajustes sem encontro correspondente: {list(por_encontro)}")
    return linhas
