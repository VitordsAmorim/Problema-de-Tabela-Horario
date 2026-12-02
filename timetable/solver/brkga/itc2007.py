"""Decodificação determinística CB-CTT: prioridades, MRV e escolha em RCL por custo UD2."""

import hashlib
import heapq
import json
from collections import defaultdict
from dataclasses import asdict

from timetable.problems.itc2007.cb_ctt import Alocacao, Instancia, avaliar
from timetable.problems.itc2007.cb_ctt.operacoes import Estado

from .motor import Decodificacao, DecodificacaoInterrompida, conferir_cromossomo


class DecodificadorITC:
    versao = 'itc_prioridades_mrv_rcl_v1'

    def __init__(self, instancia: Instancia, *, rcl_tamanho: int = 3):
        if type(rcl_tamanho) is not int or rcl_tamanho < 1:
            raise ValueError('rcl_tamanho deve ser inteiro positivo')
        self.instancia = instancia
        self.rcl_tamanho = rcl_tamanho
        self.aulas = tuple(sorted((c.codigo, i) for c in instancia.disciplinas.values()
                                  for i in range(c.aulas)))
        self.indice = {a: i for i, a in enumerate(self.aulas)}
        # Uso a primeira chave para ordenar aulas e a segunda para escolher onde alocar.
        self.tamanho = 2 * len(self.aulas)

    def decodificar(self, cromossomo: tuple[float, ...], *,
                    interromper=lambda: False) -> Decodificacao:
        conferir_cromossomo(cromossomo, self.tamanho)
        n = len(self.aulas)
        estado = Estado(self.instancia)
        pendentes = defaultdict(list)
        for aula in sorted(self.aulas, key=lambda a: (cromossomo[self.indice[a]], a)):
            pendentes[aula[0]].append(aula)
        while pendentes:
            if interromper():
                raise DecodificacaoInterrompida
            opcoes = {}
            for c in sorted(pendentes):
                if interromper():
                    raise DecodificacaoInterrompida
                opcoes[c] = estado.periodos_livres(c)
            c = min(pendentes, key=lambda c: (
                len(opcoes[c]) - len(pendentes[c]), -len(estado.conflitos[c]),
                cromossomo[self.indice[pendentes[c][0]]], c))
            aula = pendentes[c].pop(0)
            if not pendentes[c]:
                del pendentes[c]
            candidatos: list[tuple[int, Alocacao]] = []
            # Para cada período livre, comparo as salas pelo quanto a inserção muda
            # a FO do ITC. Posso usar uma sala pequena pagando pelos alunos excedentes.
            for d, p, salas in opcoes[c]:
                if interromper():
                    raise DecodificacaoInterrompida
                candidatos.extend((estado.delta(c, r, d, p), Alocacao(c, r, d, p))
                                   for r in salas)
            if candidatos:
                rcl = heapq.nsmallest(self.rcl_tamanho, candidatos)
                pos = int(cromossomo[n + self.indice[aula]] * len(rcl))
                estado.inserir(aula, rcl[pos][1])
        sol = estado.solucao()
        # Reconto as quatro parcelas UD2 na grade: alunos excedentes, dias faltantes,
        # aulas isoladas por currículo e salas extras por disciplina (pesos 1, 5, 2, 1).
        # Informo as aulas que faltam e as demais violações separadamente ao motor.
        av = avaliar(self.instancia, sol)
        violacoes = sum(v for k, v in av.violacoes_hard.items() if k != 'lectures')
        identidade = hashlib.sha256(json.dumps(asdict(sol), sort_keys=True).encode()).hexdigest()
        return Decodificacao(sol, av, av.objetivo, av.aulas_faltantes,
                              violacoes + av.aulas_excedentes, av.hard_ok, identidade)

    def validar(self, resultado: Decodificacao) -> None:
        av = avaliar(self.instancia, resultado.solucao)
        if (av != resultado.avaliacao or av.objetivo != resultado.objetivo
                or av.aulas_faltantes != resultado.faltantes or resultado.violacoes
                or av.hard_ok != resultado.factivel):
            raise ValueError('Decodificação ITC diverge da avaliação completa')
