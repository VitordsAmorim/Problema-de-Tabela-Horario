"""Decodificação BRKGA UD2 por MRV e RCL, com uma ou duas chaves por aula."""

import hashlib
import heapq
import json
from collections import defaultdict, deque
from dataclasses import asdict

from timetable.problems.itc2007.cb_ctt import Alocacao, Instancia, avaliar
from timetable.problems.itc2007.cb_ctt.operacoes import Aula, Estado

from .motor import Decodificacao, DecodificacaoInterrompida, conferir_cromossomo


class DecodificadorITC:
    versao = 'itc_chave_compartilhada_mrv_rcl_v2'
    genes_por_aula = 1

    def __init__(self, instancia: Instancia, *, rcl_tamanho: int = 3):
        if type(rcl_tamanho) is not int or rcl_tamanho < 1:
            raise ValueError('rcl_tamanho deve ser inteiro positivo')
        self.instancia = instancia
        self.rcl_tamanho = rcl_tamanho
        self.aulas = tuple(sorted((c.codigo, i) for c in instancia.disciplinas.values()
                                  for i in range(c.aulas)))
        self.indice = {a: i for i, a in enumerate(self.aulas)}
        self.tamanho = self.genes_por_aula * len(self.aulas)
        self._inicio_chaves_rcl = self.tamanho - len(self.aulas)

    def decodificar(self, cromossomo: tuple[float, ...], *,
                    interromper=lambda: False) -> Decodificacao:
        conferir_cromossomo(cromossomo, self.tamanho)
        estado = Estado(self.instancia)
        pendentes: defaultdict[str, deque[Aula]] = defaultdict(deque)
        for aula in sorted(self.aulas, key=lambda a: (cromossomo[self.indice[a]], a)):
            pendentes[aula[0]].append(aula)
        # Todas as aulas de uma disciplina têm o mesmo domínio UD2. Manter uma
        # cópia por disciplina permite contar posições, incluindo todas as salas.
        salas = tuple(sorted(self.instancia.salas))
        opcoes = {c: {(d, p, sala) for d, p in estado.dominios[c] for sala in salas}
                  for c in pendentes}
        while pendentes:
            if interromper():
                raise DecodificacaoInterrompida
            # A primeira aula de cada fila já é a menor por (chave, identificador).
            c = min(pendentes, key=lambda c: (
                len(opcoes[c]), cromossomo[self.indice[pendentes[c][0]]], pendentes[c][0]))
            aula = pendentes[c].popleft()
            if not pendentes[c]:
                del pendentes[c]
            candidatos = []
            for d, p, sala in opcoes[c]:
                if interromper():
                    raise DecodificacaoInterrompida
                candidatos.append((estado.delta(c, sala, d, p), d, p, sala))
            if not candidatos:
                continue
            rcl = heapq.nsmallest(self.rcl_tamanho, candidatos)
            chave = cromossomo[self._inicio_chaves_rcl + self.indice[aula]]
            _, d, p, sala = rcl[int(chave * len(rcl))]
            estado.inserir(aula, Alocacao(c, sala, d, p))
            periodo = {(d, p, r) for r in salas}
            for outra in pendentes:
                if outra == c or outra in estado.conflitos[c]:
                    opcoes[outra].difference_update(periodo)
                else:
                    opcoes[outra].discard((d, p, sala))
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


class DecodificadorITCDuasChaves(DecodificadorITC):
    """O primeiro bloco desempata o MRV; o segundo escolhe a posição na RCL."""

    versao = 'itc_duas_chaves_mrv_posicoes_rcl_v2'
    genes_por_aula = 2


def decodificador_itc(genes_por_aula: int) -> type[DecodificadorITC]:
    if type(genes_por_aula) is not int or genes_por_aula not in (1, 2):
        raise ValueError('O BRKGA ITC exige um ou dois genes por aula')
    return DecodificadorITC if genes_por_aula == 1 else DecodificadorITCDuasChaves
