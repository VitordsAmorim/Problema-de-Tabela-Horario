"""Avaliação completa CB-CTT/UD2, sem consultar índices mantidos pelo construtivo."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from types import MappingProxyType

from .modelo import Instancia, Solucao
from .solucao import validar_estrutura

PESOS = MappingProxyType({"room_capacity": 1, "minimum_working_days": 5,
                         "curriculum_compactness": 2, "room_stability": 1})


@dataclass(frozen=True)
class Avaliacao:
    """Separa violações duras, penalidades oficiais, custos e quantidade de aulas divergente."""
    violacoes_hard: dict[str, int]
    penalidades: dict[str, int]
    custos: dict[str, int]
    aulas_faltantes: int
    aulas_excedentes: int

    @property
    def hard_ok(self) -> bool:
        """Indica ausência de violações duras, incluindo aulas faltantes ou excedentes."""
        return not any(self.violacoes_hard.values())

    @property
    def objetivo(self) -> int:
        """FO oficial UD2: soma das quatro penalidades com pesos 1, 5, 2 e 1."""
        return sum(self.custos.values())


def avaliar(instancia: Instancia, solucao: Solucao) -> Avaliacao:
    """Recalcula restrições e custos oficiais diretamente das alocações, sem índices auxiliares."""
    validar_estrutura(instancia, solucao)
    aulas = Counter(a.disciplina for a in solucao.alocacoes)
    dias = defaultdict(set)
    salas = defaultdict(set)
    horarios = defaultdict(list)
    ocupacao = Counter()
    capacidade = indisponiveis = 0
    for a in solucao.alocacoes:
        dias[a.disciplina].add(a.dia)
        salas[a.disciplina].add(a.sala)
        horarios[a.dia, a.periodo].append(a.disciplina)
        ocupacao[a.sala, a.dia, a.periodo] += 1
        capacidade += max(0, instancia.disciplinas[a.disciplina].alunos
                           - instancia.salas[a.sala].capacidade)
        indisponiveis += (a.disciplina, a.dia, a.periodo) in instancia.indisponibilidades
    faltantes = sum(max(0, c.aulas - aulas[c.codigo]) for c in instancia.disciplinas.values())
    excedentes = sum(max(0, aulas[c.codigo] - c.aulas) for c in instancia.disciplinas.values())
    conflitos = instancia.conflitos()
    hard = {
        "lectures": faltantes + excedentes,
        "conflicts": sum(b in conflitos[a] for grupo in horarios.values()
                         for a, b in combinations(grupo, 2)),
        "availability": indisponiveis,
        "room_occupation": sum(max(0, n - 1) for n in ocupacao.values()),
    }
    isoladas = 0
    for membros in instancia.curriculos.values():
        ocupados = Counter((a.dia, a.periodo) for a in solucao.alocacoes
                          if a.disciplina in membros)
        for (dia, periodo), quantidade in ocupados.items():
            if not ocupados[dia, periodo - 1] and not ocupados[dia, periodo + 1]:
                isoladas += quantidade
    penalidades = {
        "room_capacity": capacidade,
        "minimum_working_days": sum(max(0, c.min_dias - len(dias[c.codigo]))
                                    for c in instancia.disciplinas.values()),
        "curriculum_compactness": isoladas,
        "room_stability": sum(max(0, len(salas[c]) - 1) for c in instancia.disciplinas),
    }
    return Avaliacao(hard, penalidades, {k: v * PESOS[k] for k, v in penalidades.items()},
                     faltantes, excedentes)
