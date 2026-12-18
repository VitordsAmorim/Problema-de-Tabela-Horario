"""Reconstrução das grades recebidas de Alegre com os ajustes adotados pelo autor."""

from __future__ import annotations

import csv
from pathlib import Path

from timetable.problems.ufes.contexto import ContextoPipeline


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
        prof = ajuste.get("professor_adotado")
        if not prof:
            if len(cadastro.professores) != 1:
                raise ValueError(f"{instancia}, linha {numero}: definir o docente de {curso}")
            prof = cadastro.professores[0]
        if prof not in cadastro.professores or sala not in recursos:
            raise ValueError(f"{instancia}, linha {numero}: docente ou recurso fora do cadastro")
        capacidade = recursos[sala].capacidade
        tipo = "S" if sala in problema.salas else "L"
        linhas.append({
            "curso": curso, "disciplina": curso, "professor": prof, "alunos": cadastro.alunos,
            "tipo": cadastro.tipo, "fixa": int((curso, d, h) in fixas), "dia": d, "horario": h,
            "bloco": h, "recurso": sala, "capacidade_recurso": capacidade,
            "origem_sala": "publicada" if sala == recebido else "reatribuida",
            "viola_tipo_ou_capacidade": int(cadastro.tipo != tipo or cadastro.alunos > capacidade),
            "publicadas": [recebido], "externos": [],
            "situacao_fonte": "com ajuste adotado" if ajuste else "grade recebida",
            "evidencia": f"{fonte.name}, linha {numero}: {' '.join(campos)}",
        })
    if por_encontro:
        raise ValueError(f"{instancia}: ajustes sem encontro correspondente: {list(por_encontro)}")
    return linhas
