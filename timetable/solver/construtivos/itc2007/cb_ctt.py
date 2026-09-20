"""MRV, inserção pelo custo UD2 e ejeções limitadas; nunca filtra sala por capacidade."""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
import math
import random
import time

from timetable.problems.itc2007.cb_ctt.avaliacao import Avaliacao, avaliar
from timetable.problems.itc2007.cb_ctt.modelo import Alocacao, Instancia, Solucao

Aula = tuple[str, int]


@dataclass(frozen=True)
class ParametrosConstrucao:
    reinicios: int = 10
    max_passos: int = 5000
    max_ejecoes: int = 3
    tempo_max_s: float | None = 60.0

    def validar(self) -> None:
        if (type(self.reinicios) is not int or self.reinicios < 0
                or type(self.max_passos) is not int or self.max_passos < 1
                or type(self.max_ejecoes) is not int or self.max_ejecoes < 0
                or (self.tempo_max_s is not None
                    and (not math.isfinite(self.tempo_max_s) or self.tempo_max_s <= 0))):
            raise ValueError("Orçamento de construção inválido")


@dataclass(frozen=True)
class ResultadoConstrucao:
    solucao: Solucao
    avaliacao: Avaliacao
    seed_construcao: int
    parametros: dict
    tentativas: tuple[dict, ...]
    tempo_s: float
    motivo_parada: str


class Estado:
    """Índices privados à construção; a aprovação final usa avaliação independente."""

    def __init__(self, instancia: Instancia):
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
        ocupados = self.ocupacao[d, p]
        bloqueios = {a for outro, a in ocupados.items()
                     if outro == c or outro in self.conflitos[c]}
        sala = self.recursos.get((r, d, p))
        if sala is not None:
            bloqueios.add(sala)
        return bloqueios

    def periodos_livres(self, c: str) -> list[tuple[int, int, tuple[str, ...]]]:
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
        return Solucao(tuple(sorted(self.alocacoes.values())))


def construir(instancia: Instancia, *, seed: int,
              parametros: ParametrosConstrucao | None = None) -> ResultadoConstrucao:
    parametros = parametros or ParametrosConstrucao()
    parametros.validar()
    rng = random.Random(seed)
    inicio = time.perf_counter()
    melhor = Solucao()
    tentativas = []
    motivo = "reinicios"
    for tentativa in range(parametros.reinicios + 1):
        estado = Estado(instancia)
        pendentes = {c: set(range(v.aulas)) for c, v in instancia.disciplinas.items()}
        usos: Counter = Counter()
        tabu: dict[tuple[Aula, Alocacao], int] = {}
        reparos = removidas = passos = 0
        for passo in range(parametros.max_passos):
            if (parametros.tempo_max_s is not None
                    and time.perf_counter() - inicio >= parametros.tempo_max_s):
                motivo = "tempo"
                break
            passos += 1
            opcoes = {c: estado.periodos_livres(c) for c, ids in pendentes.items() if ids}
            if not opcoes:
                break
            # Folga em períodos, grau de conflito e reincidências; empate por RNG local.
            prioridade = {c: (len(v) - len(pendentes[c]), -len(estado.conflitos[c]),
                               -max(usos[c, i] for i in pendentes[c])) for c, v in opcoes.items()}
            minimo = min(prioridade.values())
            c = rng.choice(sorted(c for c in opcoes if prioridade[c] == minimo))
            aula = c, min(pendentes[c])
            candidatos = [(estado.delta(c, r, d, p), Alocacao(c, r, d, p))
                          for d, p, salas in opcoes[c] for r in salas]
            if candidatos:
                menor = min(custo for custo, _ in candidatos)
                a = rng.choice([a for custo, a in candidatos if custo == menor])
            else:
                # Ejeção controlada: indisponibilidades nunca são relaxadas.
                alternativas = []
                for d, p in estado.dominios[c]:
                    for r in instancia.salas:
                        a = Alocacao(c, r, d, p)
                        bloqueios = estado.bloquear(c, r, d, p)
                        if (len(bloqueios) > parametros.max_ejecoes
                                or tabu.get((aula, a), -1) > passo):
                            continue
                        custo = (len(bloqueios), sum(usos[b] for b in bloqueios))
                        alternativas.append((custo, a, bloqueios))
                if not alternativas:
                    break
                menor = min(custo for custo, _, _ in alternativas)
                _, a, bloqueios = rng.choice([v for v in alternativas if v[0] == menor])
                for b in sorted(bloqueios):
                    velha = estado.remover(b)
                    tabu[b, velha] = passo + 7
                    pendentes[b[0]].add(b[1])
                reparos += 1
                removidas += len(bloqueios)
            estado.inserir(aula, a)
            usos[aula] += 1
            pendentes[c].remove(aula[1])
            if len(estado.alocacoes) > len(melhor.alocacoes):
                melhor = estado.solucao()
            if len(estado.alocacoes) == instancia.total_aulas:
                motivo = "factivel"
                break
        tentativas.append({"tentativa": tentativa + 1, "passos": passos,
                           "reparos": reparos, "aulas_removidas": removidas,
                           "alocadas_ao_terminar": len(estado.alocacoes)})
        if motivo in {"tempo", "factivel"}:
            break
    av = avaliar(instancia, melhor)
    if any(v for k, v in av.violacoes_hard.items() if k != "lectures") or av.aulas_excedentes:
        raise RuntimeError("Construção produziu uma solução inconsistente")
    if motivo == "factivel" and not av.hard_ok:
        raise RuntimeError("Índices divergem da validação completa")
    return ResultadoConstrucao(melhor, av, seed, asdict(parametros), tuple(tentativas),
                                time.perf_counter() - inicio, motivo)
