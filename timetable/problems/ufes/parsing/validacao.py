"""Validação estrutural da entrada, sem inventar dados ou restrições da oferta."""

import math
from collections import Counter

from timetable.problems.ufes.models.problema import Problema

PENALIDADES = {
    "estabilidade_sala",
    "estabilidade_horario",
    "janelas_professor",
    "compactacao_curriculo",
    "optativas_turno",
    "sobrecarga_professor",
}


def validar_instancia(p: Problema) -> None:
    """Confere integridade, horizonte e referências da entrada sem completar dados ausentes."""
    if p.dias <= 0 or p.horarios_por_dia <= 0:
        raise ValueError("Dias e Horarios_por_dia devem ser positivos.")
    if not p.cursos:
        raise ValueError("Instância sem disciplinas em CURSOS.")
    repetidos = p.salas.keys() & p.laboratorios.keys()
    if repetidos:
        raise ValueError(f"Código de recurso duplicado entre SALAS e LABS: {sorted(repetidos)}")
    for r in (*p.salas.values(), *p.laboratorios.values()):
        if r.capacidade <= 0:
            raise ValueError(f"Recurso {r.codigo}: capacidade deve ser positiva.")
    for c in p.cursos.values():
        if c.aulas <= 0 or c.alunos < 0 or c.min_dias_trabalho < 0:
            raise ValueError(
                f"Curso {c.codigo}: aulas devem ser positivas; alunos/min_dias não negativos."
            )
        if len(c.professores) != len(set(c.professores)):
            raise ValueError(f"Curso {c.codigo}: professor repetido na lista de elegíveis.")
    for t in p.turnos.values():
        if not 0 <= t.periodo_inicio <= t.periodo_fim < p.horarios_por_dia:
            raise ValueError(f"Turno {t.nome}: intervalo inválido ou fora do horizonte.")
    turnos = sorted(p.turnos.values(), key=lambda t: (t.periodo_inicio, t.nome))
    for anterior, atual in zip(turnos, turnos[1:]):
        if atual.periodo_inicio <= anterior.periodo_fim:
            raise ValueError(
                f"Turnos sobrepostos: {anterior.nome} e {atual.nome}, "
                f"períodos {atual.periodo_inicio}.."
                f"{min(anterior.periodo_fim, atual.periodo_fim)}."
            )
    for c in p.curriculos.values():
        duplicados = [cod for cod, n in Counter(c.codigos_cursos).items() if n > 1]
        if duplicados:
            raise ValueError(f"Currículo {c.codigo}: vínculo curricular duplicado: {duplicados}")
        if len(c.turnos) != len(set(c.turnos)):
            raise ValueError(f"Currículo {c.codigo}: turno repetido.")
    fixas = Counter(f.codigo_curso for f in p.aulas_fixas)
    periodos = set()
    for f in p.aulas_fixas:
        c = p.cursos[f.codigo_curso]
        if fixas[c.codigo] > c.aulas:
            raise ValueError(f"Curso {c.codigo}: mais aulas fixas que aulas declaradas.")
        chave = (c.codigo, f.dia, f.horario)
        if chave in periodos:
            raise ValueError(f"Aula fixa duplicada no mesmo período: {chave}")
        periodos.add(chave)
        if f.sala is not None:
            cadastro = p.salas if c.tipo == "S" else p.laboratorios
            r = cadastro.get(f.sala)
            if r is None or r.capacidade < c.alunos:
                raise ValueError(
                    f"Aula fixa de {c.codigo}: recurso {f.sala!r} inexistente, incompatível ou insuficiente."
                )
    for nome, peso in p.pesos_soft.items():
        if nome not in PENALIDADES:
            raise ValueError(f"PESOS_SOFT: restrição desconhecida: {nome!r}")
        if not math.isfinite(peso) or peso < 0:
            raise ValueError(f"PESOS_SOFT: peso de {nome} deve ser finito e não negativo.")
