"""Referência clássica, ausência de sorteios no decoder e separação UFES/UD2."""

import random
from copy import deepcopy
from dataclasses import replace

import pytest

from tests.apoio.itc import DADOS, TOY, conferir_oficial
from tests.apoio.ufes import cenario, contexto
from timetable.problems.itc2007.cb_ctt import escrever_solucao, ler_instancia
from timetable.problems.ufes.models.problema import Curso
from timetable.solver.brkga.itc2007 import DecodificadorITC, decodificador_itc
from timetable.solver.brkga.motor import (
    Decodificacao,
    DecodificacaoInterrompida,
    ParametrosBRKGA,
    buscar,
    cruzar,
)
from timetable.solver.brkga.ufes import DecodificadorUFES

pytestmark = pytest.mark.integracao


class Decoder:
    tamanho = 4

    def __init__(self, interromper_em=None, parcial=False):
        self.chamadas = []
        self.interromper_em = interromper_em
        self.parcial = parcial

    def decodificar(self, cromossomo, *, interromper):
        if len(self.chamadas) == self.interromper_em:
            raise DecodificacaoInterrompida
        self.chamadas.append(cromossomo)
        return Decodificacao(cromossomo, sum(cromossomo), sum(cromossomo),
                              int(self.parcial), 0, not self.parcial, str(cromossomo))

    def validar(self, r):
        assert r.objetivo == sum(r.solucao)


def test_motor_classico_contra_evolucao_manual_e_sem_reavaliar_elites():
    p = ParametrosBRKGA(populacao=10, geracoes=4, tempo_max_s=None)
    d = Decoder()
    r = buscar(d, seed=71, parametros=p)
    rng = random.Random(71)
    pop = [tuple(rng.random() for _ in range(4)) for _ in range(10)]
    avaliados = list(pop)
    for _ in range(4):
        pop.sort(key=lambda c: (sum(c), c))
        proxima = pop[:2] + [tuple(rng.random() for _ in range(4))]
        avaliados.append(proxima[-1])
        for _ in range(7):
            a, b = rng.choice(pop[:2]), rng.choice(pop[2:])
            filho = tuple(x if rng.random() < .7 else y for x, y in zip(a, b, strict=False))
            proxima.append(filho)
            avaliados.append(filho)
        pop = proxima
    assert d.chamadas == avaliados
    assert r.avaliacoes == 42 and r.geracoes == 4
    assert r.melhor.resultado.objetivo == min(map(sum, avaliados))
    assert all(a['melhor_fo'] >= b['melhor_fo'] for a, b in
               zip(r.trajetoria, r.trajetoria[1:], strict=False))


def test_cruzamento_so_herda_alelos_e_tem_vies_elite():
    filho = cruzar((0.,) * 10000, (.9,) * 10000, .7, random.Random(7))
    assert set(filho) == {0., .9}
    assert .68 < filho.count(0.) / len(filho) < .72


@pytest.mark.parametrize('limite', [0, 3, 8])
def test_interrupcao_conta_apenas_avaliacoes_completas_e_preserva_melhor(limite):
    d = Decoder(interromper_em=limite)
    r = buscar(d, seed=1, parametros=ParametrosBRKGA(populacao=6, geracoes=2))
    assert r.avaliacoes == limite and r.avaliacoes_iniciadas == limite + 1
    assert r.geracoes == 0 and r.motivo_parada == 'tempo'
    assert (r.melhor is None) == (limite == 0)
    if limite:
        assert r.melhor.resultado.objetivo == min(map(sum, d.chamadas))


def test_parciais_tem_fo_separada_mas_nunca_grade_final():
    r = buscar(Decoder(parcial=True), seed=2,
               parametros=ParametrosBRKGA(populacao=3, geracoes=2, tempo_max_s=None))
    assert r.melhor is None and r.inicial.faltantes == 1
    assert r.avaliacoes_factiveis == 0 and r.avaliacoes == 7
    parcial = r.inicial
    factivel = replace(parcial, factivel=True, faltantes=0, objetivo=10000)
    assert factivel.chave < parcial.chave


def test_tempo_inclui_populacao_inicial():
    class Relogio:
        t = 0
        def __call__(self):
            self.t += 1
            return self.t
    r = buscar(Decoder(), seed=1, relogio=Relogio(), parametros=ParametrosBRKGA(
        populacao=30, criterio_parada='tempo', tempo_max_s=5))
    assert r.motivo_parada == 'tempo' and r.populacao_inicial_avaliada < 30
    assert r.geracoes == 0


def test_ctrl_c_preserva_incumbente_validada():
    class Interrompido(Decoder):
        def decodificar(self, c, *, interromper):
            if len(self.chamadas) == 8:
                raise KeyboardInterrupt
            return super().decodificar(c, interromper=interromper)
    d = Interrompido()
    r = buscar(d, seed=7, parametros=ParametrosBRKGA(populacao=6, geracoes=3))
    assert r.motivo_parada == 'interrompida' and r.geracoes == 0
    assert r.melhor.resultado.objetivo == min(map(sum, d.chamadas))


def test_inconsistencia_do_decoder_nao_vira_fitness():
    class Inconsistente(Decoder):
        def decodificar(self, c, *, interromper):
            return replace(super().decodificar(c, interromper=interromper), faltantes=1)
    with pytest.raises(ValueError, match='inconsistente'):
        buscar(Inconsistente(), seed=7, parametros=ParametrosBRKGA())


@pytest.mark.parametrize('kw', [{'populacao': 2}, {'geracoes': -1},
    {'fracao_elite': .9, 'fracao_mutantes': .5}, {'probabilidade_elite': .5},
    {'tempo_max_s': float('nan')}, {'criterio_parada': 'tempo', 'tempo_max_s': None}])
def test_parametros_invalidos(kw):
    with pytest.raises(ValueError):
        ParametrosBRKGA(**kw).validar()


def sem_sorteios(*args, **kwargs):
    raise AssertionError('Decodificador não pode sortear')


@pytest.mark.parametrize('problema', ['ufes', 'itc'])
def test_decodificacao_repetida_diversa_e_sem_sorteios(problema, tmp_path, monkeypatch):
    if problema == 'itc':
        path = tmp_path / 'toy.ctt'
        path.write_text(TOY)
        dec = DecodificadorITC(ler_instancia(path))
    else:
        dec = DecodificadorUFES(contexto())
    rng = random.Random(72)
    cromossomos = [tuple(rng.random() for _ in range(dec.tamanho)) for _ in range(20)]
    monkeypatch.setattr(random, 'Random', sem_sorteios)
    monkeypatch.setattr(random, 'random', sem_sorteios)
    identidades = set()
    for c in cromossomos:
        a, b = dec.decodificar(c), dec.decodificar(c)
        assert a == b and a.factivel
        dec.validar(a)
        identidades.add(a.identidade)
    assert len(identidades) > 1


def test_chave_compartilhada_equivale_a_dois_blocos_identicos():
    ctx = contexto()
    atual = DecodificadorUFES(ctx, chave_compartilhada=False)
    piloto = DecodificadorUFES(ctx)
    assert piloto.tamanho == len(ctx.aulas) == atual.tamanho // 2
    rng = random.Random(7)
    for _ in range(10):
        genes = tuple(rng.random() for _ in range(piloto.tamanho))
        resultado = piloto.decodificar(genes)
        assert resultado == atual.decodificar(genes + genes)
        piloto.validar(resultado)


def test_itc_capacidade_e_minimo_dias_sao_soft(tmp_path):
    path = tmp_path / 'toy.ctt'
    path.write_text(TOY.replace('A t1 2 2 30', 'A t1 2 9 100'))
    dec = DecodificadorITC(ler_instancia(path))
    r = dec.decodificar((0.,) * dec.tamanho)
    assert r.factivel and r.avaliacao.custos['room_capacity'] >= 120
    assert r.avaliacao.custos['minimum_working_days'] >= 35
    assert len(r.avaliacao.custos) == 4


@pytest.mark.parametrize('genes_por_aula', [1, 2])
def test_itc_escolhe_menor_dominio_e_posicao_na_rcl(tmp_path, monkeypatch, genes_por_aula):
    from timetable.problems.itc2007.cb_ctt.operacoes import Estado

    entrada = tmp_path / 'teste.ctt'
    entrada.write_text(TOY)
    dec = decodificador_itc(genes_por_aula)(ler_instancia(entrada))
    genes = (.8, .1, .3, .9)
    escolhas = (.05, .95, .88, .1) if genes_por_aula == 2 else genes
    cromossomo = genes + escolhas if genes_por_aula == 2 else genes
    assert dec.tamanho == dec.instancia.total_aulas * genes_por_aula == len(cromossomo)
    inserir = Estado.inserir
    pendentes = set(dec.aulas)

    def conferir(estado, aula, alocacao):
        def opcoes(a):
            return [(d, p, r) for d, p, salas in estado.periodos_livres(a[0]) for r in salas]

        assert aula == min(pendentes, key=lambda a: (len(opcoes(a)), genes[dec.indice[a]], a))
        pendentes.remove(aula)
        lista = sorted((estado.delta(aula[0], r, d, p), d, p, r) for d, p, r in opcoes(aula))
        rcl = lista[:dec.rcl_tamanho]
        _, d, p, r = rcl[int(escolhas[dec.indice[aula]] * len(rcl))]
        assert (d, p, r) == (alocacao.dia, alocacao.periodo, alocacao.sala)
        inserir(estado, aula, alocacao)

    monkeypatch.setattr(Estado, 'inserir', conferir)
    assert dec.decodificar(cromossomo).factivel and not pendentes
    with pytest.raises(ValueError):
        dec.decodificar(cromossomo[:-1])


def test_itc_duplicar_prioridades_reproduz_a_grade_de_uma_chave(tmp_path):
    entrada = tmp_path / 'teste.ctt'
    entrada.write_text(TOY)
    inst = ler_instancia(entrada)
    simples, duplo = DecodificadorITC(inst), decodificador_itc(2)(inst)
    rng = random.Random(7)
    for _ in range(10):
        genes = tuple(rng.random() for _ in range(simples.tamanho))
        assert duplo.decodificar(genes + genes) == simples.decodificar(genes)


def test_ufes_capacidade_hard_e_minimo_dias_so_metadado():
    for alunos, factivel in [(20, True), (100, False)]:
        ctx = contexto({'A': Curso('A', 1, ['PA'], 1, 99, alunos, 'S')})
        dec = DecodificadorUFES(ctx)
        r = dec.decodificar((0.,) * dec.tamanho)
        dec.validar(r)
        assert r.factivel == factivel
        assert r.faltantes == int(not factivel)
        assert len(r.avaliacao.soft_custos) == 6
        assert r.objetivo == 0


@pytest.mark.parametrize('explicita', [False, True])
def test_fixas_preservam_referencia_e_docente_e_permite_sala_admissivel(explicita):
    ctx, ref = cenario('r' if explicita else None)
    antes = deepcopy(ref)
    with pytest.raises(ValueError, match='referência'):
        DecodificadorUFES(ctx)
    dec = DecodificadorUFES(ctx, referencia=ref)
    salas = set()
    rng = random.Random(3)
    for _ in range(20):
        r = dec.decodificar(tuple(rng.random() for _ in range(dec.tamanho)))
        dec.validar(r)
        assert r.factivel and ref == antes
        fixa = r.solucao.alocacoes['A#1']
        assert fixa.professor == 'PB' and fixa.periodo == ref.alocacoes['A#1'].periodo
        salas.add(fixa.recurso.codigo)
    assert salas == ({'r'} if explicita else {'r', 'r2'})


@pytest.mark.parametrize('numero', range(1, 22))
@pytest.mark.parametrize('genes_por_aula', [1, 2])
def test_itc_decodificador_confere_oito_parcelas_oficiais(
        numero, genes_por_aula, oficial, tmp_path):
    path = DADOS / f'comp{numero:02}.ctt'
    dec = decodificador_itc(genes_por_aula)(ler_instancia(path))
    rng = random.Random(7)
    r = dec.decodificar(tuple(rng.random() for _ in range(dec.tamanho)))
    dec.validar(r)
    # Teste de correção nas 21 entradas, não seleção por FO no conjunto final.
    saida = tmp_path / 'oficial.out'
    escrever_solucao(saida, dec.instancia, r.solucao)
    conferir_oficial(oficial, path, saida, r.avaliacao)
