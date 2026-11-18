"""MRV, inserção pelo custo UD2 e ejeções limitadas; nunca filtra sala por capacidade."""

import math
import random
import time
from collections import Counter
from dataclasses import asdict, dataclass

from timetable.problems.itc2007.cb_ctt.avaliacao import Avaliacao, avaliar
from timetable.problems.itc2007.cb_ctt.modelo import Alocacao, Instancia, Solucao
from timetable.problems.itc2007.cb_ctt.operacoes import Aula, Estado


@dataclass(frozen=True)
class ParametrosConstrucao:
    """Limita reinícios, passos, ejeções e tempo da construção CB-CTT."""
    reinicios: int = 10
    max_passos: int = 5000
    max_ejecoes: int = 3
    tempo_max_s: float | None = 60.0

    def validar(self) -> None:
        """Rejeita contagens negativas, limites não inteiros e tempo não positivo ou não finito."""
        if (type(self.reinicios) is not int or self.reinicios < 0
                or type(self.max_passos) is not int or self.max_passos < 1
                or type(self.max_ejecoes) is not int or self.max_ejecoes < 0
                or (self.tempo_max_s is not None
                    and (not math.isfinite(self.tempo_max_s) or self.tempo_max_s <= 0))):
            raise ValueError("Orçamento de construção inválido")


@dataclass(frozen=True)
class ResultadoConstrucao:
    """Preserva a melhor construção, sua avaliação e o histórico das tentativas."""
    solucao: Solucao
    avaliacao: Avaliacao
    seed_construcao: int
    parametros: dict
    tentativas: tuple[dict, ...]
    tempo_s: float
    motivo_parada: str




def construir(instancia: Instancia, *, seed: int,
              parametros: ParametrosConstrucao | None = None) -> ResultadoConstrucao:
    """Constrói uma grade por MRV e custo UD2, recorrendo a ejeções e reinícios limitados."""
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
