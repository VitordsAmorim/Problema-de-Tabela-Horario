"""Estado incremental ITC; aprovação científica usa o avaliador completo independente."""

from collections import Counter, defaultdict
from copy import copy

from timetable.problems.itc2007.cb_ctt import Alocacao, Instancia, Solucao, avaliar
from timetable.problems.itc2007.cb_ctt.avaliacao import PESOS
from timetable.solver.construtivos.itc2007.cb_ctt import Aula
from timetable.solver.construtivos.itc2007.cb_ctt import Estado as EstadoConstrucao


class Estado(EstadoConstrucao):
    """Mantém a grade parcial e seus custos incrementais durante destruição e reparo ITC."""
    def __init__(self, instancia: Instancia, solucao: Solucao):
        """Reconstrói os índices e custos da inicial e os confere com a avaliação completa."""
        super().__init__(instancia)
        self.aulas = frozenset((c.codigo, i) for c in instancia.disciplinas.values()
                               for i in range(c.aulas))
        self.custos = dict.fromkeys(PESOS, 0)
        self.custos['minimum_working_days'] = sum(
            c.min_dias * PESOS['minimum_working_days'] for c in instancia.disciplinas.values())
        ids = Counter()
        for a in sorted(solucao.alocacoes):
            self.inserir((a.disciplina, ids[a.disciplina]), a)
            ids[a.disciplina] += 1
        self.conferir()

    @property
    def objetivo(self) -> int:
        """Soma ponderada das quatro penalidades oficiais, sem penalidade por aulas faltantes."""
        return sum(self.custos.values())

    @property
    def faltantes(self) -> int:
        """Quantidade de aulas exigidas que ainda não receberam uma alocação."""
        return len(self.aulas) - len(self.alocacoes)

    def pendentes(self) -> list[Aula]:
        """Lista as aulas ausentes em ordem estável para orientar o reparo."""
        return sorted(self.aulas.difference(self.alocacoes))

    def copiar(self) -> 'Estado':
        """Duplica as estruturas mutáveis para que alterações na candidata não afetem a corrente."""
        novo = copy(self)
        novo.alocacoes = self.alocacoes.copy()
        novo.ocupacao = defaultdict(dict, {k: v.copy() for k, v in self.ocupacao.items()})
        novo.recursos = self.recursos.copy()
        novo.dias = defaultdict(Counter, {k: v.copy() for k, v in self.dias.items()})
        novo.salas = defaultdict(Counter, {k: v.copy() for k, v in self.salas.items()})
        novo.curriculo_periodo = self.curriculo_periodo.copy()
        novo.custos = self.custos.copy()
        return novo

    def delta_componentes(self, c: str, r: str, d: int, p: int) -> dict[str, int]:
        """Calcula a variação ponderada de cada penalidade se a alocação for inserida."""
        curso = self.instancia.disciplinas[c]
        isoladas = 0
        for cur in self.curriculos[c]:
            anterior = self.curriculo_periodo[cur, d, p - 1]
            posterior = self.curriculo_periodo[cur, d, p + 1]
            isoladas += not anterior and not posterior
            isoladas -= bool(anterior and not self.curriculo_periodo[cur, d, p - 2])
            isoladas -= bool(posterior and not self.curriculo_periodo[cur, d, p + 2])
        brutos = {
            'room_capacity': max(0, curso.alunos - self.instancia.salas[r].capacidade),
            'minimum_working_days': -int(not self.dias[c][d]
                                         and len(self.dias[c]) < curso.min_dias),
            'curriculum_compactness': isoladas,
            'room_stability': int(bool(self.salas[c]) and not self.salas[c][r]),
        }
        return {k: v * PESOS[k] for k, v in brutos.items()}

    def inserir(self, aula: Aula, a: Alocacao) -> None:
        """Aloca uma aula identificada e incorpora seus deltas aos custos incrementais."""
        if aula not in self.aulas or aula[0] != a.disciplina:
            raise ValueError('Identidade de aula ITC inválida')
        delta = self.delta_componentes(a.disciplina, a.sala, a.dia, a.periodo)
        super().inserir(aula, a)
        for k, v in delta.items():
            self.custos[k] += v

    def remover(self, aula: Aula) -> Alocacao:
        """Retira uma aula e desconta seus custos, devolvendo a alocação removida."""
        a = super().remover(aula)
        delta = self.delta_componentes(a.disciplina, a.sala, a.dia, a.periodo)
        for k, v in delta.items():
            self.custos[k] -= v
        return a

    def conferir(self):
        """Reavalia a grade e rejeita divergências dos índices ou violações além de aulas
        faltantes.
        """
        av = avaliar(self.instancia, self.solucao())
        if (av.custos != self.custos or av.aulas_faltantes != self.faltantes
                or av.aulas_excedentes or any(v for k, v in av.violacoes_hard.items()
                                             if k != 'lectures')):
            raise ValueError('Estado incremental ITC diverge da avaliação completa')
        return av

    def isolamento(self, a: Alocacao, curriculo: str | None = None) -> int:
        """Conta currículos em que a aula não possui vizinha imediata no mesmo dia."""
        return sum(not self.curriculo_periodo[k, a.dia, a.periodo - 1]
                   and not self.curriculo_periodo[k, a.dia, a.periodo + 1]
                   for k in self.curriculos[a.disciplina] if curriculo in (None, k))

    def dispersao_salas(self, c: str) -> int:
        """Soma os custos de dias insuficientes e troca de salas de uma disciplina."""
        return (5 * max(0, self.instancia.disciplinas[c].min_dias - len(self.dias[c]))
                + max(0, len(self.salas[c]) - 1))

    def contribuicao(self, a: Alocacao) -> float:
        """Estima a parcela de custo atribuível à aula para orientar operadores de remoção."""
        curso = self.instancia.disciplinas[a.disciplina]
        return (max(0, curso.alunos - self.instancia.salas[a.sala].capacidade)
                + 2 * self.isolamento(a)
                + self.dispersao_salas(a.disciplina)
                / max(1, sum(self.dias[a.disciplina].values())))
