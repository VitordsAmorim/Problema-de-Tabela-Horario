"""Estado incremental ITC; aprovação científica usa o avaliador completo independente."""

from collections import Counter, defaultdict
from copy import copy

from timetable.problems.itc2007.cb_ctt import Alocacao, Instancia, Solucao, avaliar
from timetable.problems.itc2007.cb_ctt.avaliacao import PESOS
from timetable.solver.construtivos.itc2007.cb_ctt import Aula
from timetable.solver.construtivos.itc2007.cb_ctt import Estado as EstadoConstrucao


class Estado(EstadoConstrucao):
    def __init__(self, instancia: Instancia, solucao: Solucao):
        super().__init__(instancia)
        self.aulas = frozenset((c.codigo, i) for c in instancia.disciplinas.values()
                               for i in range(c.aulas))
        self.custos = dict.fromkeys(PESOS, 0)
        # Começo com a grade vazia. Nesse ponto todos os dias mínimos ainda faltam.
        # À medida que insiro as aulas, desconto os dias que a disciplina passa a cumprir.
        self.custos['minimum_working_days'] = sum(
            c.min_dias * PESOS['minimum_working_days'] for c in instancia.disciplinas.values())
        ids: Counter[str] = Counter()
        for a in sorted(solucao.alocacoes):
            self.inserir((a.disciplina, ids[a.disciplina]), a)
            ids[a.disciplina] += 1
        self.conferir()

    @property
    def objetivo(self) -> int:
        # Somo os quatro custos já ponderados segundo o modelo UD2.
        return sum(self.custos.values())

    @property
    def faltantes(self) -> int:
        return len(self.aulas) - len(self.alocacoes)

    def pendentes(self) -> list[Aula]:
        return sorted(self.aulas.difference(self.alocacoes))

    def copiar(self) -> 'Estado':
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
        curso = self.instancia.disciplinas[c]
        isoladas = 0
        # Verifico os dois lados da nova aula no mesmo dia. Posso criar uma isolada
        # ou ligar a nova aula a vizinhas que, até então, contavam como isoladas.
        for cur in self.curriculos[c]:
            anterior = self.curriculo_periodo[cur, d, p - 1]
            posterior = self.curriculo_periodo[cur, d, p + 1]
            isoladas += not anterior and not posterior
            isoladas -= bool(anterior and not self.curriculo_periodo[cur, d, p - 2])
            isoladas -= bool(posterior and not self.curriculo_periodo[cur, d, p + 2])
        # Conto cada aluno sem lugar, desconto um dia faltante ao abrir um novo dia
        # abaixo do mínimo e conto uma sala extra quando já usava outra sala.
        brutos = {
            'room_capacity': max(0, curso.alunos - self.instancia.salas[r].capacidade),
            'minimum_working_days': -int(not self.dias[c][d]
                                         and len(self.dias[c]) < curso.min_dias),
            'curriculum_compactness': isoladas,
            'room_stability': int(bool(self.salas[c]) and not self.salas[c][r]),
        }
        return {k: v * PESOS[k] for k, v in brutos.items()}

    def inserir(self, aula: Aula, a: Alocacao) -> None:
        if aula not in self.aulas or aula[0] != a.disciplina:
            raise ValueError('Identidade de aula ITC inválida')
        delta = self.delta_componentes(a.disciplina, a.sala, a.dia, a.periodo)
        super().inserir(aula, a)
        for k, v in delta.items():
            self.custos[k] += v

    def remover(self, aula: Aula) -> Alocacao:
        a = super().remover(aula)
        # Depois de retirar a aula, calculo quanto custaria recolocá-la. Subtraio
        # esse valor do total anterior para recuperar as parcelas da grade menor.
        delta = self.delta_componentes(a.disciplina, a.sala, a.dia, a.periodo)
        for k, v in delta.items():
            self.custos[k] -= v
        return a

    def conferir(self):
        # Reconto os custos na grade inteira e comparo cada parcela com as minhas
        # contagens incrementais. Confiro também as faltantes e os conflitos.
        av = avaliar(self.instancia, self.solucao())
        if (av.custos != self.custos or av.aulas_faltantes != self.faltantes
                or av.aulas_excedentes or any(v for k, v in av.violacoes_hard.items()
                                             if k != 'lectures')):
            raise ValueError('Estado incremental ITC diverge da avaliação completa')
        return av

    def isolamento(self, a: Alocacao, curriculo: str | None = None) -> int:
        return sum(not self.curriculo_periodo[k, a.dia, a.periodo - 1]
                   and not self.curriculo_periodo[k, a.dia, a.periodo + 1]
                   for k in self.curriculos[a.disciplina] if curriculo in (None, k))

    def dispersao_salas(self, c: str) -> int:
        return (5 * max(0, self.instancia.disciplinas[c].min_dias - len(self.dias[c]))
                + max(0, len(self.salas[c]) - 1))

    def contribuicao(self, a: Alocacao) -> float:
        # Para escolher o que remover, atribuo à aula uma parte dos custos da
        # disciplina. Para a FO efetiva, somo os quatro custos na propriedade objetivo.
        curso = self.instancia.disciplinas[a.disciplina]
        return (max(0, curso.alunos - self.instancia.salas[a.sala].capacidade)
                + 2 * self.isolamento(a)
                + self.dispersao_salas(a.disciplina)
                / max(1, sum(self.dias[a.disciplina].values())))
