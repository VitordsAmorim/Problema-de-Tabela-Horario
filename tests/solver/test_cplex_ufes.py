"""Equivalência MILP nos três solvers: contas manuais, avaliação canônica e enumeração."""

from contextlib import contextmanager
from copy import deepcopy
from itertools import product

import pytest

pytest.importorskip('docplex', reason='Extensão MILP opcional (DOcplex) não instalada')

from tests.apoio.milp import INVIAVEL, OTIMO, SOLVERS, exigir, resolver
from tests.apoio.ufes import cenario, contexto, inserir
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.models.problema import Curriculo, Curso, Indisponibilidade, Turno
from timetable.problems.ufes.solution.operacoes import alocar
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.cplex.ufes import glpk, highs
from timetable.solver.cplex.ufes.busca import ParametrosCPLEX, buscar, classificar
from timetable.solver.cplex.ufes.modelo import construir

pytestmark = pytest.mark.integracao


@pytest.fixture(params=SOLVERS)
def solver(request):
    exigir(request.param)
    return request.param


def buscar_com(solver, ctx, **kwargs):
    return {'cplex': buscar, 'highs': highs.buscar, 'glpk': glpk.buscar}[solver](ctx, **kwargs)


def grade_conhecida(ctx, posicoes):
    sol = Solucao()
    for i, (dia, h, sala) in enumerate(posicoes):
        inserir(ctx, sol, aula=i, dia=dia, h=h, sala=sala)
    return sol


def extrair_resolvido(f, solver):
    solucao, _ = resolver(f, solver)
    return f.extrair(solucao)


@pytest.mark.parametrize('peso', [0., 1., 7.5])
def test_seis_componentes_exatos_independentes_do_peso(peso, solver):
    ctx = contexto({'A': Curso('A', 1, ['PA'], 2, 99, 20, 'S')}, dias=1, horarios=3,
        turnos={'Mat': Turno('Mat', 0, 0), 'Not': Turno('Not', 2, 2)},
        curriculos={'K': Curriculo('K', ['Mat'], [], ['A'])})
    ctx.pesos_soft = {k: peso for k in ctx.pesos_soft}
    ctx.avaliador = Avaliador(ctx.problema, ctx.aulas, pesos_soft=ctx.pesos_soft)
    sol = grade_conhecida(ctx, [(0, 0, 'r'), (0, 2, 'r2')])
    expected = {'estabilidade_sala': 1., 'estabilidade_horario': 1.,
                'janelas_professor': 1., 'compactacao_curriculo': 2.,
                'optativas_turno': 1., 'sobrecarga_professor': 1.}
    assert ctx.avaliador.avaliar(sol).soft_penalidades == expected
    f = construir(ctx)
    try:
        f.fixar_grade(sol)
        extraida, av = extrair_resolvido(f, solver)
        assert av.soft_penalidades == expected and av.objetivo == 7 * peso
        assert extraida.alocacoes == sol.alocacoes
    finally:
        f.modelo.end()


@pytest.mark.parametrize('componente', ['estabilidade_sala', 'estabilidade_horario',
    'janelas_professor', 'compactacao_curriculo', 'optativas_turno', 'sobrecarga_professor'])
def test_cada_penalidade_isolada(componente, solver):
    cursos = {'A': Curso('A', 1, ['PA'], 1, 99, 20, 'S')}
    turnos, curriculos = {}, {}
    posicoes = [(0, 0, 'r')]
    if componente in {'estabilidade_sala', 'estabilidade_horario'}:
        cursos['A'] = Curso('A', 1, ['PA'], 2, 99, 20, 'S')
        posicoes += [(1, 0, 'r2') if componente == 'estabilidade_sala' else (0, 1, 'r')]
    elif componente == 'compactacao_curriculo':
        curriculos = {'K': Curriculo('K', [], ['A'], [])}
    elif componente == 'optativas_turno':
        cursos['B'] = Curso('B', 1, ['PB'], 1, 99, 20, 'S')
        turnos = {'M': Turno('M', 1, 1)}
        curriculos = {'K': Curriculo('K', ['M'], ['B'], ['A'])}
        posicoes += [(0, 1, 'r')]
    else:
        cursos['B'] = Curso('B', 1, ['PA'], 1, 99, 20, 'S')
        posicoes += [(0, 2, 'r')]
        if componente == 'sobrecarga_professor':
            cursos['C'] = Curso('C', 1, ['PA'], 1, 99, 20, 'S')
            posicoes += [(0, 1, 'r')]
            turnos = {'M': Turno('M', 0, 0), 'N': Turno('N', 2, 2)}
    ctx = contexto(cursos, dias=2, horarios=3, turnos=turnos, curriculos=curriculos)
    f = construir(ctx)
    try:
        f.fixar_grade(grade_conhecida(ctx, posicoes))
        _, av = extrair_resolvido(f, solver)
        assert av.soft_penalidades == {k: float(k == componente) for k in ctx.pesos_soft}
    finally:
        f.modelo.end()


@pytest.mark.parametrize('obrigatoria', [False, True])
def test_optativas_por_vinculo_com_excecao_obrigatoria(obrigatoria, solver):
    curriculos = {k: Curriculo(k, ['M'], [], ['A']) for k in ('K1', 'K2')}
    if obrigatoria:
        curriculos['K3'] = Curriculo('K3', ['N'], ['A'], [])
    ctx = contexto(dias=1, horarios=2, curriculos=curriculos,
                   turnos={'M': Turno('M', 0, 0), 'N': Turno('N', 1, 1)})
    f = construir(ctx)
    try:
        f.fixar_grade(grade_conhecida(ctx, [(0, 1, 'r')]))
        _, av = extrair_resolvido(f, solver)
        assert av.soft_penalidades['optativas_turno'] == (0 if obrigatoria else 2)
    finally:
        f.modelo.end()


@pytest.mark.parametrize('posicoes,janelas,modal,sobrecarga', [
    ([(0, 0, 'r'), (0, 5, 'r')], 4, 1, 1),
    ([(0, 5, 'r'), (1, 0, 'r')], 0, 1, 1),
    ([(0, 0, 'r'), (1, 5, 'r')], 0, 1, 0),  # Sem fechamento circular.
    ([(0, 1, 'r'), (1, 1, 'r')], 0, 0, 0),
])
def test_janelas_turnos_e_dias_sem_aproximacoes(posicoes, janelas, modal, sobrecarga, solver):
    ctx = contexto({'A': Curso('A', 1, ['PA'], 2, 99, 20, 'S')},
        turnos={'M': Turno('M', 0, 1), 'N': Turno('N', 4, 5)})
    sol = grade_conhecida(ctx, posicoes)
    f = construir(ctx)
    try:
        f.fixar_grade(sol)
        _, av = extrair_resolvido(f, solver)
        assert av.soft_penalidades['janelas_professor'] == janelas
        assert av.soft_penalidades['estabilidade_horario'] == modal
        assert av.soft_penalidades['sobrecarga_professor'] == sobrecarga
    finally:
        f.modelo.end()


def test_maximo_modal_exato_e_nao_um_horario_escolhido_arbitrariamente(solver):
    ctx = contexto({'A': Curso('A', 1, ['PA'], 3, 99, 20, 'S')}, horarios=2)
    sol = grade_conhecida(ctx, [(0, 0, 'r'), (0, 1, 'r'), (1, 0, 'r')])
    f = construir(ctx)
    try:
        f.fixar_grade(sol)
        _, av = extrair_resolvido(f, solver)
        assert av.soft_penalidades['estabilidade_horario'] == 1
    finally:
        f.modelo.end()


def test_otimo_contra_enumeracao_completa_sem_exigir_professor_unico(solver):
    ctx = contexto({'A': Curso('A', 2, ['PA', 'PB'], 2, 99, 20, 'S'),
                    'B': Curso('B', 1, ['PA'], 1, 99, 20, 'S')}, dias=1, horarios=2)
    f = construir(ctx)
    melhor, grades, mista = float('inf'), 0, None
    try:
        for escolhas in product(*(f.candidatos[a.id_aula] for a in ctx.aulas)):
            sol = Solucao()
            try:
                for aula, candidato in zip(ctx.aulas, escolhas, strict=False):
                    alocar(sol, ctx.problema, aula, *candidato)
            except ValueError:
                continue
            av = ctx.avaliador.avaliar(sol)
            assert av.hard_ok
            melhor = min(melhor, av.objetivo)
            grades += 1
            if sol.alocacoes['A#1'].professor != sol.alocacoes['A#2'].professor:
                mista = sol
        s, estado = resolver(f, solver)
        assert grades > 0 and estado == OTIMO[solver]
        assert f.extrair(s)[1].objetivo == melhor
        assert mista is not None
        f.fixar_grade(mista)
        assert extrair_resolvido(f, solver)[1].hard_ok
    finally:
        f.modelo.end()


@pytest.mark.parametrize('explicita', [False, True])
def test_fixas_e_mip_start_sao_contratos_distintos(explicita, solver):
    ctx, ref = cenario('r' if explicita else None)
    original = deepcopy(ref)
    with pytest.raises(ValueError, match='referência'):
        construir(ctx)
    f = construir(ctx, referencia=ref)
    try:
        assert f.modelo.number_of_mip_starts == 0
        f.inicio_mip(ref)
        assert f.modelo.number_of_mip_starts == 1
        if solver == 'glpk':
            with pytest.raises(ValueError, match='início MIP'):
                resolver(f, solver)
            f.modelo.clear_mip_starts()
        sol, _ = extrair_resolvido(f, solver)
        assert ref == original
        assert sol.alocacoes['A#1'].professor == 'PB'
        assert sol.alocacoes['A#1'].periodo == ref.alocacoes['A#1'].periodo
        if explicita:
            assert sol.alocacoes['A#1'].recurso.codigo == 'r'
    finally:
        f.modelo.end()


@pytest.mark.parametrize('causa', ['capacidade', 'conflito_curriculo', 'indisponibilidade'])
def test_inviabilidade_e_provada_sem_relaxar_aulas(causa, solver):
    cursos = {'A': Curso('A', 1, ['PA'], 1, 0, 100 if causa == 'capacidade' else 20, 'S')}
    curr, indisp = {}, []
    if causa == 'conflito_curriculo':
        cursos['B'] = Curso('B', 1, ['PB'], 1, 0, 20, 'S')
        curr = {'K': Curriculo('K', [], ['A'], ['B'])}
    if causa == 'indisponibilidade':
        indisp = [Indisponibilidade('A', 0, 0)]
    r = buscar_com(solver, contexto(cursos, dias=1, horarios=1, curriculos=curr,
                                    indisps=indisp))
    assert r['status'] == 'inviavel_comprovado' and r['solucao'] is None
    assert r['gap_relativo'] is None and r['limite_inferior'] is None


@pytest.mark.parametrize('codigo,texto,factivel,status', [
    (101, 'optimal', True, 'otimo_comprovado'),
    (102, 'optimal tolerance', True, 'otimo_por_tolerancia'),
    (103, 'infeasible', False, 'inviavel_comprovado'),
    (107, 'time limit exceeded', True, 'factivel_sem_prova'),
    (108, 'time limit exceeded', False, 'sem_solucao_encontrada'),
    (119, 'infeasible or unbounded', False, 'sem_solucao_encontrada'),
])
def test_estados_nao_inventam_certificados(codigo, texto, factivel, status):
    assert classificar(codigo, texto, factivel)[0] == status


@pytest.mark.parametrize('nome,factivel,exata,esperado', [
    ('kOptimal', True, True, ('otimo_comprovado', 'otimalidade')),
    ('kOptimal', True, False, ('otimo_por_tolerancia', 'tolerancia_gap')),
    ('kInfeasible', False, False, ('inviavel_comprovado', 'inviabilidade')),
    ('kTimeLimit', True, False, ('factivel_sem_prova', 'tempo')),
    ('kTimeLimit', False, False, ('sem_solucao_encontrada', 'tempo')),
    ('kInterrupt', True, False, ('factivel_sem_prova', 'interrupcao')),
    ('kUnboundedOrInfeasible', False, False, ('sem_solucao_encontrada', 'outro')),
    ('kMemoryLimit', False, False, ('sem_solucao_encontrada', 'memoria')),
])
def test_estados_highs_espelham_os_do_cplex(nome, factivel, exata, esperado):
    assert highs.classificar(nome, factivel, exata) == esperado


def test_gap_nulo_exige_limite_igual_a_fo():
    assert highs.gap_nulo(125.0, 125.0) and highs.gap_nulo(125.0, 124.9999999)
    assert not highs.gap_nulo(125.0, 120.0) and not highs.gap_nulo(125.0, None)


@pytest.mark.parametrize('valores', [{'tempo_max_s': 0}, {'threads': 0},
                                   {'gap_relativo': -1}, {'seed': -1}])
def test_configuracao_invalida(valores):
    with pytest.raises(ValueError):
        ParametrosCPLEX(**valores).validar()


@pytest.mark.parametrize('grupo', ['professor', 'sala', 'disciplina', 'curriculo'])
def test_cada_conflito_simultaneo_impedido_pelo_modelo(grupo, solver):
    if grupo == 'disciplina':
        cursos = {'A': Curso('A', 2, ['PA', 'PB'], 2, 1, 20, 'S')}
    else:
        cursos = {'A': Curso('A', 1, ['PA'], 1, 1, 20, 'S'),
                  'B': Curso('B', 1, ['PA' if grupo == 'professor' else 'PB'], 1, 1, 20, 'S')}
    cur = {'K': Curriculo('K', [], ['A'], ['B'])} if grupo == 'curriculo' else {}
    ctx = contexto(cursos, dias=1, horarios=2, curriculos=cur)
    f = construir(ctx)
    try:
        for j, aula in enumerate(ctx.aulas):
            for i, (p, r, prof) in enumerate(f.candidatos[aula.id_aula]):
                sala = 'r' if grupo == 'sala' or j == 0 else 'r2'
                docente = 'PA' if grupo == 'professor' or j == 0 else 'PB'
                if p.horario == 0 and r.codigo == sala and prof == docente:
                    f.modelo.add_constraint(f.variaveis[aula.id_aula, i] == 1)
                    break
            else:
                pytest.fail('Candidato esperado ausente no cenário de teste')
        solucao, estado = resolver(f, solver)
        assert solucao is None and estado == INVIAVEL[solver]
    finally:
        f.modelo.end()


def test_uniao_de_turnos_disjuntos_capacidade_tipo_e_elegibilidade(solver):
    ctx = contexto(dias=1, horarios=5,
        turnos={'M': Turno('M', 0, 0), 'N': Turno('N', 4, 4)},
        curriculos={'K1': Curriculo('K1', ['M'], ['A'], []),
                    'K2': Curriculo('K2', ['N'], ['A'], [])})
    f = construir(ctx)
    try:
        candidatos = f.candidatos['A#1']
        assert {p.horario for p, _, _ in candidatos} == {0, 4}
        assert {r.codigo for _, r, _ in candidatos} == {'r', 'r2'}
        assert {prof for _, _, prof in candidatos} == {'PA'}
        assert extrair_resolvido(f, solver)[1].hard_ok
    finally:
        f.modelo.end()


def test_busca_registra_prova_tempo_e_evolucao(solver):
    r = buscar_com(solver, contexto(dias=1, horarios=2),
                   parametros=ParametrosCPLEX(tempo_max_s=30))
    assert r['status'] == 'otimo_comprovado' and r['avaliacao'].hard_ok
    assert r['gap_relativo'] == pytest.approx(0, abs=1e-9)
    assert r['gap_absoluto'] == pytest.approx(0, abs=1e-9)
    assert r['limite_inferior'] == pytest.approx(r['avaliacao'].objetivo)
    assert r['tempo_solver_s'] is not None and r['tempo_solver_s'] >= 0
    assert set(r['tamanho']) == {'variaveis', 'restricoes', 'variaveis_alocacao'}
    if solver == 'highs':
        assert r['parametros_sem_equivalente'] == ['memoria_arvore_mb']
        assert r['tempos_s']['conversao_highs'] >= 0
    if solver == 'glpk':
        assert not r['capacidades']['seed_aplicada']
        assert r['capacidades']['eventos_incumbente'] and r['nos_processados'] is None
        primeiro, ultimo = r['eventos_melhoria'][0], r['eventos_melhoria'][-1]
        assert r['tempo_relaxacao_lp_s'] <= primeiro['tempo_s'] <= ultimo['tempo_s']
        assert ultimo['tempo_s'] <= r['tempo_solver_s']
        assert ultimo['fo_solver'] == pytest.approx(r['avaliacao'].objetivo)
        assert r['fonte_limite_inferior'] == 'certificado_mip'
        assert r['tempos_s']['conversao_glpk'] >= 0
    assert len(r['diagnostico_formulacao']['linear_sha256']) == 64


@pytest.mark.parametrize('valores,mensagem', [({'threads': 2}, 'uma thread'),
                                              ({'gap_absoluto': 1}, 'gap absoluto')])
def test_glpk_rejeita_recursos_sem_equivalente(valores, mensagem):
    with pytest.raises(ValueError, match=mensagem):
        glpk.validar_parametros(ParametrosCPLEX(**valores))


def test_glpk_supervisiona_lp_e_mip_e_libera_antes_de_copiar_a_grade(monkeypatch):
    exigir('glpk')
    g = glpk.dependencia_glpk()
    etapas = []

    @contextmanager
    def medir():
        etapas.append('inicio')
        try:
            yield
        finally:
            etapas.append('fim')

    def acompanhar(modulo, nome):
        funcao = getattr(modulo, nome)

        def executar(*args):
            etapas.append(nome)
            return funcao(*args)

        monkeypatch.setattr(modulo, nome, executar)

    acompanhar(g, 'glp_simplex')
    acompanhar(g, 'glp_intopt')
    acompanhar(glpk, 'solucao_docplex')
    r = glpk.buscar(contexto(dias=1, horarios=2), medir_resolucao=medir)
    assert r['avaliacao'].hard_ok
    assert etapas == ['inicio', 'glp_simplex', 'glp_intopt', 'fim', 'solucao_docplex']


@pytest.mark.parametrize('heuristica', [False, True])
def test_glpk_cronometra_anuncios_nativos_de_incumbente(heuristica, monkeypatch):
    exigir('glpk')
    from docplex.mp.model import Model
    g = glpk.dependencia_glpk()
    with Model() as modelo:
        xs = modelo.binary_var_list(3)
        if heuristica:
            modelo.add_constraint(modelo.sum(xs) >= .5)
            modelo.minimize(modelo.sum(j * x for j, x in enumerate(xs, start=1)))
        else:
            modelo.add_constraint(modelo.sum(xs) <= 2.5)
            modelo.minimize(-modelo.sum(xs))
        avisos = []
        hook = g.glp_term_hook

        def observar(mensagem):
            avisos.append(mensagem)
            callback(mensagem)

        def instalar(funcao):
            nonlocal callback
            callback = funcao
            hook(observar if funcao else None)

        callback = None
        monkeypatch.setattr(g, 'glp_term_hook', instalar)
        conv = glpk.converter(modelo, g)
        try:
            r = glpk.resolver_convertido(modelo, conv, g, ParametrosCPLEX())
        finally:
            g.glp_delete_prob(conv.problema)
        assert callback is None
        assert any(('Solution found by heuristic:' if heuristica else '>>>>>') in mensagem
                   for mensagem in avisos)
        assert r['status'] == 'otimo_comprovado'
        assert len(r['eventos_melhoria']) == 1
        evento = r['eventos_melhoria'][0]
        assert evento['fo_solver'] == r['solucao_docplex'].objective_value
        assert r['tempo_relaxacao_lp_s'] <= evento['tempo_s']


def test_glpk_limite_de_tempo_sem_incumbente_nao_inventa_certificado(monkeypatch):
    exigir('glpk')
    from docplex.mp.model import Model
    g = glpk.dependencia_glpk()
    modelo = Model()
    x = modelo.integer_var(lb=0, ub=2)
    modelo.add_constraint(x >= .5)
    modelo.minimize(x)
    conv = glpk.converter(modelo, g)
    try:
        monkeypatch.setattr(g, 'glp_intopt', lambda *args: g.GLP_ETMLIM)
        r = glpk.resolver_convertido(modelo, conv, g, ParametrosCPLEX())
        assert r['status'] == 'sem_solucao_encontrada' and r['motivo_parada'] == 'tempo'
        assert r['solucao_docplex'] is None
        assert r['eventos_melhoria'] == []
        assert r['limite_inferior'] == .5
        assert r['fonte_limite_inferior'] == 'relaxacao_lp'
    finally:
        g.glp_delete_prob(conv.problema)
        modelo.end()


def test_glpk_interrupcao_preserva_grade_sem_prova(monkeypatch):
    exigir('glpk')
    resolver_original = glpk.resolver_convertido

    def interromper(*args, **kwargs):
        assert resolver_original(*args, **kwargs)['solucao_docplex'] is not None
        raise KeyboardInterrupt

    monkeypatch.setattr(glpk, 'resolver_convertido', interromper)
    r = glpk.buscar(contexto(dias=1, horarios=2))
    assert r['status'] == 'factivel_sem_prova' and r['motivo_parada'] == 'interrupcao'
    assert r['avaliacao'].hard_ok and r['limite_inferior'] is None
    assert r['eventos_melhoria'][-1]['fo_solver'] == pytest.approx(r['avaliacao'].objetivo)


def test_mesma_matriz_e_limite_nos_tres_solvers():
    for solver in SOLVERS:
        exigir(solver)
    ctx = contexto({'A': Curso('A', 1, ['PA'], 2, 0, 20, 'S')}, dias=1, horarios=2)
    registros = [buscar_com(s, ctx) for s in SOLVERS]
    assert len({r['diagnostico_formulacao']['linear_sha256'] for r in registros}) == 1
    assert len({r['avaliacao'].objetivo for r in registros}) == 1
    assert all(r['status'] == 'otimo_comprovado' for r in registros)
    assert all(r['avaliacao'].hard_ok for r in registros)
    assert all(r['limite_inferior'] == pytest.approx(r['avaliacao'].objetivo)
               for r in registros)


def test_conversao_highs_copia_o_modelo_e_recusa_restricao_nao_linear():
    exigir('highs')
    highspy = highs.dependencia_highs()
    ctx = contexto(dias=1, horarios=2)
    f = construir(ctx)
    try:
        conv = highs.converter(f.modelo, highspy)
        assert conv.highs.getNumCol() == f.modelo.number_of_variables
        assert conv.highs.getNumRow() == f.modelo.number_of_constraints
        assert sum(conv.inteiras) == sum(1 for v in f.modelo.iter_variables()
                                         if not v.is_continuous())
        x = next(iter(f.variaveis.values()))
        f.modelo.add_indicator(x, x == 1)
        with pytest.raises(ValueError, match='não linear'):
            highs.converter(f.modelo, highspy)
    finally:
        f.modelo.end()


def test_interrupcao_preserva_incumbente_validada_sem_inventar_prova(monkeypatch):
    exigir('cplex')
    from docplex.mp.model import Model
    resolver_original = Model.solve

    def interromper(modelo, **kwargs):
        assert resolver_original(modelo, **kwargs) is not None
        raise KeyboardInterrupt

    monkeypatch.setattr(Model, 'solve', interromper)
    r = buscar(contexto(dias=1, horarios=2))
    assert r['status'] == 'factivel_sem_prova' and r['motivo_parada'] == 'interrupcao'
    assert r['avaliacao'].hard_ok and r['solucao'] is not None
    assert r['limite_inferior'] is None and r['gap_relativo'] is None
