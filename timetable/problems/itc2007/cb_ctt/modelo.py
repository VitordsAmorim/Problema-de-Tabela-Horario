"""Entidades do CB-CTT. Professor é dado; a decisão é somente período e sala."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Disciplina:
    """Descreve demanda, professor fixo, alunos e mínimo de dias de uma disciplina ITC."""
    codigo: str
    professor: str
    aulas: int
    min_dias: int
    alunos: int


@dataclass(frozen=True)
class Sala:
    """Representa a capacidade da sala, cuja insuficiência é penalidade soft no ITC."""
    codigo: str
    capacidade: int


@dataclass(frozen=True)
class Instancia:
    """Reúne os dados do CB-CTT sem incorporar regras de elegibilidade docente da UFES."""
    nome: str
    dias: int
    periodos_por_dia: int
    disciplinas: dict[str, Disciplina]
    salas: dict[str, Sala]
    curriculos: dict[str, tuple[str, ...]]
    indisponibilidades: frozenset[tuple[str, int, int]]

    @property
    def total_aulas(self) -> int:
        """Quantidade de encontros exigida pela soma das demandas das disciplinas."""
        return sum(c.aulas for c in self.disciplinas.values())

    def conflitos(self) -> dict[str, frozenset[str]]:
        """União de vínculos: um par conflitante conta uma vez, mesmo em vários currículos."""
        grupos = list(self.curriculos.values())
        professores: dict[str, list[str]] = {}
        for c in self.disciplinas.values():
            professores.setdefault(c.professor, []).append(c.codigo)
        adj = {c: set() for c in self.disciplinas}
        for grupo in [*grupos, *professores.values()]:
            for c in grupo:
                adj[c].update(outro for outro in grupo if outro != c)
        return {c: frozenset(v) for c, v in adj.items()}


@dataclass(frozen=True, order=True)
class Alocacao:
    """Associa uma aula da disciplina a sala, dia e período."""
    disciplina: str
    sala: str
    dia: int
    periodo: int


@dataclass(frozen=True)
class Solucao:
    """Agrupa as alocações da grade ITC em uma sequência imutável."""
    alocacoes: tuple[Alocacao, ...] = ()
