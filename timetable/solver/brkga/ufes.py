"""Decodificação UFES usando os domínios, hard checks e as seis softs canônicas."""

import hashlib
import heapq
import json
from copy import deepcopy

from timetable.problems.ufes.constraints.hard_checks import violacoes_hard
from timetable.problems.ufes.evaluation.incremental import InsercaoIncremental
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.operacoes import alocar, pode_alocar
from timetable.problems.ufes.solution.solucao import Solucao

from .motor import Decodificacao, DecodificacaoInterrompida, conferir_cromossomo


class DecodificadorUFES:
    """Transforma chaves em grades UFES sem sorteios, preservando as fixações da referência."""
    versao = 'ufes_prioridades_mrv_rcl_v1'

    def __init__(self, contexto, *, referencia: Solucao | None = None,
                 rcl_tamanho: int = 3, chave_compartilhada: bool = False):
        """Prepara candidatos estáticos e índices dos genes; a referência fornece apenas
        fixações.
        """
        if type(rcl_tamanho) is not int or rcl_tamanho < 1:
            raise ValueError('rcl_tamanho deve ser inteiro positivo')
        self.ctx = contexto
        self.rcl_tamanho = rcl_tamanho
        self.aulas = tuple(sorted(contexto.aulas, key=lambda a: a.id_aula))
        self.indice = {a.id_aula: i for i, a in enumerate(self.aulas)}
        self.inicio_escolhas = 0 if chave_compartilhada else len(self.aulas)
        self.tamanho = len(self.aulas) + self.inicio_escolhas
        if chave_compartilhada:
            self.versao = 'ufes_chave_compartilhada_mrv_rcl_v1'
        if any(a.eh_fixa for a in self.aulas) and referencia is None:
            raise ValueError('UFES com aulas fixas exige a referência inicial salva')
        if referencia is not None:
            referencia = deepcopy(referencia)
            vincular_professores_fixos(referencia, self.aulas)
            if not contexto.avaliador.avaliar(referencia).hard_ok:
                raise ValueError('Referência UFES não é completamente factível')
        self.professores_fixos = dict(referencia.professores_fixos) if referencia else {}
        vazia = Solucao(professores_fixos=dict(self.professores_fixos))
        self.candidatos = {}
        for a in self.aulas:
            candidatos = [(op.periodo, op.recurso, prof)
                          for op in contexto.doms[a.id_aula] for prof in sorted(a.professores)
                          if not violacoes_hard(vazia, contexto.problema, a, op.periodo,
                                                op.recurso, prof, contexto.cache)]
            self.candidatos[a.id_aula] = tuple(sorted(candidatos, key=self._chave))

    @staticmethod
    def _chave(candidato) -> tuple:
        """Ordena candidatos por período, recurso e professor para desempates reproduzíveis."""
        p, r, prof = candidato
        return p.dia, p.horario, r.codigo, prof

    def decodificar(self, cromossomo: tuple[float, ...], *,
                    interromper=lambda: False) -> Decodificacao:
        """Prioriza aulas por fixação e MRV e usa o gene de escolha para selecionar uma opção da
        RCL.
        """
        conferir_cromossomo(cromossomo, self.tamanho)
        n, ctx = len(self.aulas), self.ctx
        sol = Solucao(professores_fixos=dict(self.professores_fixos))
        incremental = InsercaoIncremental(ctx.avaliador)
        pendentes = {a.id_aula: a for a in self.aulas}
        opcoes = dict(self.candidatos)
        while pendentes:
            if interromper():
                raise DecodificacaoInterrompida
            # As regras estáticas já passaram pelo verificador canônico; só a ocupação muda.
            for aid, aula in pendentes.items():
                if interromper():
                    raise DecodificacaoInterrompida
                opcoes[aid] = tuple(c for c in opcoes[aid]
                                    if pode_alocar(sol, ctx.problema, aula, *c))
            aid = min(pendentes, key=lambda i: (
                not pendentes[i].eh_fixa, len(opcoes[i]), cromossomo[self.indice[i]], i))
            aula = pendentes.pop(aid)
            if not opcoes[aid]:
                continue
            ofertas = []
            for candidato in opcoes[aid]:
                if interromper():
                    raise DecodificacaoInterrompida
                custo = incremental.objetivo_insercao(sol, aula, *candidato)
                ofertas.append((custo, self._chave(candidato), candidato))
            rcl = heapq.nsmallest(self.rcl_tamanho, ofertas, key=lambda v: (v[0], v[1]))
            escolha = cromossomo[self.inicio_escolhas + self.indice[aid]]
            candidato = rcl[int(escolha * len(rcl))][2]
            alocar(sol, ctx.problema, aula, *candidato)
        av = ctx.avaliador.avaliar(sol)
        faltantes = n - len(sol.alocacoes)
        violacoes = sum(not v.startswith('RF1: Aula não alocada:') for v in av.violacoes_hard)
        grade = [(i, a.periodo.dia, a.periodo.horario, a.recurso.codigo, a.professor)
                 for i, a in sorted(sol.alocacoes.items())]
        identidade = hashlib.sha256(json.dumps(grade).encode()).hexdigest()
        return Decodificacao(sol, av, av.objetivo, faltantes, violacoes, av.hard_ok, identidade)

    def validar(self, resultado: Decodificacao) -> None:
        """Reavalia a grade e rejeita divergências de métricas, restrições ou professores
        fixados.
        """
        av = self.ctx.avaliador.avaliar(resultado.solucao)
        if (av != resultado.avaliacao or av.objetivo != resultado.objetivo
                or resultado.faltantes != len(self.aulas) - len(resultado.solucao.alocacoes)
                or resultado.violacoes or av.hard_ok != resultado.factivel
                or resultado.solucao.professores_fixos != self.professores_fixos):
            raise ValueError('Decodificação UFES diverge da avaliação completa ou das fixações')
