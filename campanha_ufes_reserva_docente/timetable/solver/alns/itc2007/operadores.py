"""Estratégias do portfólio base, com domínios e custos próprios CB-CTT/UD2."""

import heapq
import random
from collections import defaultdict
from collections.abc import Sequence

from timetable.problems.itc2007.cb_ctt import Alocacao
from timetable.problems.itc2007.cb_ctt.operacoes import Aula

from .estado import Estado

DESTRUTIVOS = (
    'random_destroy', 'worst_destroy', 'worst_curso_destroy', 'related_destroy',
    'random_penalty_destroy', 'random_period_destroy', 'room_day_destroy',
    'isolation_capacity_destroy', 'spread_stability_destroy', 'curriculum_destroy',
    'teacher_destroy', 'unassigned_focused_destroy',
)
REPAROS = ('greedy_repair', 'best_insertion_repair', 'regret_repair',
           'greedy_noise_repair', 'regret_noise_repair')

ChaveGrupo = str | tuple[str, int] | tuple[int, int]


def destruir(estado: Estado, nome: str, k: int, rng: random.Random,
             kappa: float = 5.0) -> list[tuple[str, int]]:
    if nome not in DESTRUTIVOS:
        raise ValueError(f'Destrutivo ITC desconhecido: {nome}')
    ids = sorted(estado.alocacoes)
    if not ids or k <= 0:
        return []
    grupos: defaultdict[ChaveGrupo, list[Aula]] = defaultdict(list)
    scores: dict[ChaveGrupo, float] = {}
    blocos = False
    if nome in {'random_period_destroy', 'room_day_destroy', 'teacher_destroy',
                'worst_curso_destroy', 'spread_stability_destroy', 'curriculum_destroy'}:
        blocos = True
        for i in ids:
            a = estado.alocacoes[i]
            chaves_por_operador: dict[str, Sequence[ChaveGrupo]] = {
                'random_period_destroy': [(a.dia, a.periodo)],
                'room_day_destroy': [(a.sala, a.dia)],
                'teacher_destroy': [estado.instancia.disciplinas[a.disciplina].professor],
                'worst_curso_destroy': [a.disciplina],
                'spread_stability_destroy': [a.disciplina],
                'curriculum_destroy': estado.curriculos[a.disciplina],
            }
            for chave in chaves_por_operador[nome]:
                grupos[chave].append(i)
        for chave, aulas in grupos.items():
            if nome == 'spread_stability_destroy':
                assert isinstance(chave, str)  # Agrupei por código de disciplina.
                scores[chave] = estado.dispersao_salas(chave)
            elif nome == 'curriculum_destroy':
                assert isinstance(chave, str)  # Agrupei por código de currículo.
                scores[chave] = sum(2 * estado.isolamento(estado.alocacoes[i], chave)
                                     for i in aulas)
            else:
                scores[chave] = sum(estado.contribuicao(estado.alocacoes[i]) for i in aulas)
    else:
        pendentes = estado.pendentes()
        ancora = estado.alocacoes[rng.choice(ids)] if nome == 'related_destroy' else None
        alvo = rng.choice(pendentes)[0] if pendentes else None
        for i in ids:
            grupos[i] = [i]
            a = estado.alocacoes[i]
            if nome == 'worst_destroy':
                antes = estado.objetivo
                estado.remover(i)
                scores[i] = antes - estado.objetivo
                estado.inserir(i, a)
            elif nome == 'isolation_capacity_destroy':
                scores[i] = (2 * estado.isolamento(a) + max(0,
                    estado.instancia.disciplinas[a.disciplina].alunos
                    - estado.instancia.salas[a.sala].capacidade))
            elif ancora is not None:  # Só sorteio uma âncora para related_destroy.
                scores[i] = (4 * (a.disciplina == ancora.disciplina)
                             + 2 * (a.disciplina in estado.conflitos[ancora.disciplina])
                             + (a.dia == ancora.dia) + (a.periodo == ancora.periodo)
                             + (a.sala == ancora.sala))
            elif nome == 'unassigned_focused_destroy':
                scores[i] = int(alvo is not None and (
                    a.disciplina == alvo or a.disciplina in estado.conflitos[alvo]))
            else:
                scores[i] = estado.contribuicao(a)
    fila = sorted(grupos, key=lambda i: (-scores[i], i))
    aleatorio = nome in {'random_destroy', 'random_period_destroy',
                        'room_day_destroy', 'teacher_destroy'} or not any(scores.values())
    if aleatorio:
        rng.shuffle(fila)
    removidas: list[Aula] = []
    while fila and len(removidas) < k:
        if aleatorio:
            indice = 0
        elif nome == 'random_penalty_destroy':
            escolhido = rng.choices(fila, weights=[max(0, scores[i]) + 1e-9 for i in fila])[0]
            indice = fila.index(escolhido)
        else:
            indice = min(len(fila) - 1, int(rng.random() ** kappa * len(fila)))
        grupo = fila.pop(indice)
        for i in grupos[grupo]:
            if i in estado.alocacoes and (blocos or len(removidas) < k):
                estado.remover(i)
                removidas.append(i)
    return removidas


def _opcoes(estado: Estado, c: str, rng: random.Random, ruido: float,
            limite: int) -> list[tuple[float, Alocacao]]:
    candidatos = []
    for d, p, salas in estado.periodos_livres(c):
        for r in salas:
            custo: float = estado.delta(c, r, d, p)
            if ruido:
                custo += rng.uniform(-ruido, ruido)
            candidatos.append((custo, Alocacao(c, r, d, p)))
    # Aleatorizar empates sem mudar o custo oficial ou descartar salas pequenas.
    rng.shuffle(candidatos)
    return heapq.nsmallest(limite, candidatos, key=lambda x: x[0])


def reparar(estado: Estado, nome: str, rng: random.Random, *, regret_k: int = 5,
            ruido: float = 0.1, interromper=lambda: False) -> int:
    if nome not in REPAROS:
        raise ValueError(f'Reparo ITC desconhecido: {nome}')
    escala = max(c.alunos for c in estado.instancia.disciplinas.values())
    amplitude = ruido * escala if 'noise' in nome else 0.0
    pendentes = estado.pendentes()
    inseridas = 0
    if nome.startswith('greedy'):
        rng.shuffle(pendentes)
        for i in pendentes:
            if interromper():
                break
            opcoes = _opcoes(estado, i[0], rng, amplitude, 1)
            if opcoes:
                estado.inserir(i, opcoes[0][1])
                inseridas += 1
        return inseridas
    while pendentes and not interromper():
        # Aulas da mesma disciplina têm os mesmos candidatos; avaliar uma por disciplina.
        cursos = sorted({i[0] for i in pendentes})
        ofertas = []
        for c in cursos:
            if interromper():
                return inseridas
            opcoes = _opcoes(estado, c, rng, amplitude, regret_k)
            if not opcoes:
                continue
            custo, a = opcoes[0]
            prioridade: tuple[float, ...]
            if nome.startswith('regret'):
                prioridade = (len(opcoes) < regret_k, regret_k - len(opcoes),
                               sum(v - custo for v, _ in opcoes[1:]), -custo)
            else:
                prioridade = (-custo,)
            ofertas.append((prioridade, a))
        if not ofertas:
            break
        prioridade = max(p for p, _ in ofertas)
        a = rng.choice([a for p, a in ofertas if p == prioridade])
        i = next(i for i in pendentes if i[0] == a.disciplina)
        estado.inserir(i, a)
        pendentes.remove(i)
        inseridas += 1
    return inseridas
