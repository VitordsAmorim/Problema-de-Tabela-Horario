"""Certificado reproduzível do bloqueio na representação compartilhada com RCL 2."""

from collections import Counter
from itertools import combinations_with_replacement, permutations, product

import numpy as np
import pytest

from tests.apoio.itc import DADOS, conferir_oficial
from timetable.problems.itc2007.cb_ctt import ler_instancia
from timetable.problems.itc2007.cb_ctt.operacoes import Estado
from timetable.problems.itc2007.cb_ctt.solucao import escrever_solucao
from timetable.solver.brkga import itc2007

pytestmark = pytest.mark.integracao
ENTRADA = DADOS / "comp05.ctt"
INICIO = ("Bibgra", "BibgraCS")


def test_nenhum_prefixo_de_uma_chave_rcl2_cobre_os_dois_periodos(monkeypatch):
    inst = ler_instancia(ENTRADA)
    estado = Estado(inst)
    grupo = ("LetIta1", "LinLetLat1", "StoCon", "StoMod1", "StoArtMod1")
    assert all(b in estado.conflitos[a] for a, b in permutations((*grupo, "Bibgra"), 2))
    assert sum(inst.disciplinas[c].aulas for c in grupo) == 13
    assert all(inst.disciplinas[c].aulas == 3 for c in INICIO)
    comuns = set().union(*(estado.dominios[c] for c in grupo))
    exclusivos = set(estado.dominios["Bibgra"]) - comuns
    assert len(comuns) == 14 and exclusivos == {(2, 4), (2, 5)}

    class SeisAulas(Exception):
        pass

    class Observador(Estado):
        def inserir(self, aula, a):
            # A primeira escolha é o único empate entre disciplinas no prefixo.
            restantes = Counter(c for c, _ in self.alocacoes)
            opcoes = sorted(
                (sum(len(salas) for _, _, salas in self.periodos_livres(c)), c)
                for c, disc in inst.disciplinas.items() if restantes[c] < disc.aulas
            )
            if not self.alocacoes:
                assert opcoes[:2] == [(54, c) for c in INICIO] and opcoes[2][0] > 54
            else:
                assert opcoes[0][1] == aula[0] and 2 <= opcoes[0][0] < opcoes[1][0]
            super().inserir(aula, a)
            prefixo.append(a)
            if len(prefixo) == 6:
                raise SeisAulas

    monkeypatch.setattr(itc2007, "Estado", Observador)
    decoder = itc2007.DecodificadorITC(inst, rcl_tamanho=2)
    sequencias = list(combinations_with_replacement((0, 1), 3))
    coberturas = Counter()
    for ordem in permutations(INICIO):
        for primeira, segunda in product(sequencias, repeat=2):
            # As chaves são crescentes em cada fila. O menor gene vence o empate inicial.
            if primeira[0] > segunda[0]:
                continue
            genes = [0.99] * decoder.tamanho
            for c, seq, ajuste in zip(ordem, (primeira, segunda), (0.1, 0.3), strict=True):
                for i, pos in enumerate(seq):
                    genes[decoder.indice[c, i]] = 0.5 * pos + ajuste + i * 0.001
            prefixo = []
            with pytest.raises(SeisAulas):
                decoder.decodificar(tuple(genes))
            assert [a.disciplina for a in prefixo] == [c for c in ordem for _ in range(3)]
            usados = {(a.dia, a.periodo) for a in prefixo if a.disciplina == "Bibgra"}
            coberturas[len(usados & exclusivos)] += 1
    assert coberturas == {0: 25, 1: 1}


def test_testemunhas_comp05_conferidas_pelo_validador_oficial(oficial, tmp_path):
    inst = ler_instancia(ENTRADA)
    n = itc2007.DecodificadorITC(inst).tamanho
    rng = np.random.RandomState(864001)
    x = rng.random_sample((30, n))
    y = rng.random_sample((30, n))

    def conferir(decoder, genes, nome):
        resultado = decoder.decodificar(tuple(genes.tolist()))
        decoder.validar(resultado)
        grade = tmp_path / nome
        escrever_solucao(grade, inst, resultado.solucao)
        conferir_oficial(oficial, ENTRADA, grade, resultado.avaliacao)
        return resultado

    parcial = conferir(itc2007.DecodificadorITC(inst, rcl_tamanho=2), x[3], "rcl2.out")
    assert parcial.faltantes == 2 and not parcial.factivel
    for k in range(3, 9):
        # Para k > 3, preservar a ordem e a escolha entre as três primeiras posições.
        decoder = itc2007.DecodificadorITC(inst, rcl_tamanho=k)
        genes = x[3] if k == 3 else x[3] * 3 / k
        assert conferir(decoder, genes, f"rcl{k}.out").factivel
    dupla = itc2007.DecodificadorITCDuasChaves(inst, rcl_tamanho=2)
    assert conferir(dupla, np.concatenate((x[4], y[4])), "duas.out").factivel
