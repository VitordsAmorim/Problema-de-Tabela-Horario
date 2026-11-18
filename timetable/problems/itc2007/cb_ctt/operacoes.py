"""Estado de alocação CB-CTT compartilhado por construtivo, ALNS e BRKGA."""

from collections import Counter, defaultdict

from .modelo import Alocacao, Instancia, Solucao

Aula = tuple[str, int]


class Estado:
    """Índices de alocação; a aprovação final usa avaliação independente."""

    def __init__(self, instancia: Instancia):
        """Prepara conflitos, domínios temporais e contadores vazios para a construção da grade."""
        self.instancia = instancia
        self.conflitos = instancia.conflitos()
        self.curriculos = {
            c: tuple(k for k, membros in instancia.curriculos.items() if c in membros)
            for c in instancia.disciplinas
        }
        self.dominios = {c: tuple((d, p) for d in range(instancia.dias)
                                 for p in range(instancia.periodos_por_dia)
                                 if (c, d, p) not in instancia.indisponibilidades)
                         for c in instancia.disciplinas}
        self.alocacoes: dict[Aula, Alocacao] = {}
        self.ocupacao: dict[tuple[int, int], dict[str, Aula]] = defaultdict(dict)
        self.recursos: dict[tuple[str, int, int], Aula] = {}
        self.dias: dict[str, Counter] = defaultdict(Counter)
        self.salas: dict[str, Counter] = defaultdict(Counter)
        self.curriculo_periodo: Counter = Counter()

    def bloquear(self, c: str, r: str, d: int, p: int) -> set[Aula]:
        """Identifica aulas que impedem a inserção por sala, professor ou currículo."""
        ocupados = self.ocupacao[d, p]
        bloqueios = {a for outro, a in ocupados.items()
                     if outro == c or outro in self.conflitos[c]}
        sala = self.recursos.get((r, d, p))
        if sala is not None:
            bloqueios.add(sala)
        return bloqueios

    def periodos_livres(self, c: str) -> list[tuple[int, int, tuple[str, ...]]]:
        """Lista períodos admissíveis e salas livres, sem filtrar a capacidade soft."""
        livres = []
        for d, p in self.dominios[c]:
            ocupados = self.ocupacao[d, p]
            if c in ocupados or self.conflitos[c].intersection(ocupados):
                continue
            salas = tuple(r for r in self.instancia.salas if (r, d, p) not in self.recursos)
            if salas:
                livres.append((d, p, salas))
        return livres

    def delta(self, c: str, r: str, d: int, p: int) -> int:
        """Variação exata das quatro softs para uma inserção sem conflitos."""
        curso = self.instancia.disciplinas[c]
        custo = max(0, curso.alunos - self.instancia.salas[r].capacidade)
        if not self.dias[c][d] and len(self.dias[c]) < curso.min_dias:
            custo -= 5
        if self.salas[c] and not self.salas[c][r]:
            custo += 1
        for cur in self.curriculos[c]:
            anterior = self.curriculo_periodo[cur, d, p - 1]
            posterior = self.curriculo_periodo[cur, d, p + 1]
            if not anterior and not posterior:
                custo += 2
            if anterior and not self.curriculo_periodo[cur, d, p - 2]:
                custo -= 2
            if posterior and not self.curriculo_periodo[cur, d, p + 2]:
                custo -= 2
        return custo

    def inserir(self, aula: Aula, a: Alocacao) -> None:
        """Valida a inserção e atualiza conjuntamente a grade e os índices de ocupação."""
        c, d, p, r = a.disciplina, a.dia, a.periodo, a.sala
        if (aula in self.alocacoes or aula[0] != c or (d, p) not in self.dominios[c]
                or r not in self.instancia.salas or self.bloquear(c, r, d, p)):
            raise ValueError("Inserção incompatível com o estado ITC")
        self.alocacoes[aula] = a
        self.ocupacao[d, p][c] = aula
        self.recursos[r, d, p] = aula
        self.dias[c][d] += 1
        self.salas[c][r] += 1
        for cur in self.curriculos[c]:
            self.curriculo_periodo[cur, d, p] += 1

    def remover(self, aula: Aula) -> Alocacao:
        """Desfaz a alocação e seus contadores, devolvendo o encontro retirado."""
        a = self.alocacoes.pop(aula)
        del self.ocupacao[a.dia, a.periodo][a.disciplina]
        del self.recursos[a.sala, a.dia, a.periodo]
        for contador, chave in ((self.dias[a.disciplina], a.dia),
                                (self.salas[a.disciplina], a.sala)):
            contador[chave] -= 1
            if not contador[chave]:
                del contador[chave]
        for cur in self.curriculos[a.disciplina]:
            self.curriculo_periodo[cur, a.dia, a.periodo] -= 1
        return a

    def solucao(self) -> Solucao:
        """Exporta uma grade ordenada sem expor os índices mutáveis do estado."""
        return Solucao(tuple(sorted(self.alocacoes.values())))

