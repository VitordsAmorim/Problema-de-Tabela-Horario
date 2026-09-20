"""Equivalência do MILP UFES: contas manuais, avaliador canônico e enumeração."""

from copy import deepcopy
from itertools import product

import pytest

pytest.importorskip('docplex', reason='Extensão CPLEX opcional não instalada')
pytest.importorskip('cplex', reason='Runtime CPLEX opcional não instalado')

from timetable.solver.cplex.ufes.modelo import construir
from timetable.solver.cplex.ufes.busca import buscar, classificar, ParametrosCPLEX
from timetable.problems.ufes.models.problema import Curso, Curriculo, Turno, Indisponibilidade
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.problems.ufes.solution.operacoes import alocar
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from tests.ufes.test_corretude import contexto, inserir
from tests.ufes.test_fixas_mobilidade_sala import cenario


def grade_conhecida(ctx, posicoes):
    sol = Solucao()
    for i, (dia, h, sala) in enumerate(posicoes):
        inserir(ctx, sol, aula=i, dia=dia, h=h, sala=sala)
    return sol


@pytest.mark.parametrize('peso', [0., 1., 7.5])
def test_seis_componentes_exatos_independentes_do_peso(peso):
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
        s = f.modelo.solve(log_output=False)
        extraida, av = f.extrair(s)
        assert av.soft_penalidades == expected and av.objetivo == 7 * peso
        assert extraida.alocacoes == sol.alocacoes
    finally:
        f.modelo.end()


@pytest.mark.parametrize('componente', ['estabilidade_sala', 'estabilidade_horario',
    'janelas_professor', 'compactacao_curriculo', 'optativas_turno', 'sobrecarga_professor'])
def test_cada_penalidade_isolada(componente):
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
        _, av = f.extrair(f.modelo.solve(log_output=False))
        assert av.soft_penalidades == {k: float(k == componente) for k in ctx.pesos_soft}
    finally:
        f.modelo.end()


@pytest.mark.parametrize('obrigatoria', [False, True])
def test_optativas_por_vinculo_com_excecao_obrigatoria(obrigatoria):
    curriculos = {k: Curriculo(k, ['M'], [], ['A']) for k in ('K1', 'K2')}
    if obrigatoria:
        curriculos['K3'] = Curriculo('K3', ['N'], ['A'], [])
    ctx = contexto(dias=1, horarios=2, curriculos=curriculos,
                   turnos={'M': Turno('M', 0, 0), 'N': Turno('N', 1, 1)})
    f = construir(ctx)
    try:
        f.fixar_grade(grade_conhecida(ctx, [(0, 1, 'r')]))
        _, av = f.extrair(f.modelo.solve(log_output=False))
        assert av.soft_penalidades['optativas_turno'] == (0 if obrigatoria else 2)
    finally:
        f.modelo.end()


@pytest.mark.parametrize('posicoes,janelas,modal,sobrecarga', [
    ([(0, 0, 'r'), (0, 5, 'r')], 4, 1, 1),
    ([(0, 5, 'r'), (1, 0, 'r')], 0, 1, 1),
    ([(0, 0, 'r'), (1, 5, 'r')], 0, 1, 0),  # Sem fechamento circular.
    ([(0, 1, 'r'), (1, 1, 'r')], 0, 0, 0),
])
def test_janelas_turnos_e_dias_sem_aproximacoes(posicoes, janelas, modal, sobrecarga):
    ctx = contexto({'A': Curso('A', 1, ['PA'], 2, 99, 20, 'S')},
        turnos={'M': Turno('M', 0, 1), 'N': Turno('N', 4, 5)})
    sol = grade_conhecida(ctx, posicoes)
    f = construir(ctx)
    try:
        f.fixar_grade(sol)
        _, av = f.extrair(f.modelo.solve(log_output=False))
        assert av.soft_penalidades['janelas_professor'] == janelas
        assert av.soft_penalidades['estabilidade_horario'] == modal
        assert av.soft_penalidades['sobrecarga_professor'] == sobrecarga
    finally:
        f.modelo.end()


def test_maximo_modal_exato_e_nao_um_horario_escolhido_arbitrariamente():
    ctx = contexto({'A': Curso('A', 1, ['PA'], 3, 99, 20, 'S')}, horarios=2)
    sol = grade_conhecida(ctx, [(0, 0, 'r'), (0, 1, 'r'), (1, 0, 'r')])
    f = construir(ctx)
    try:
        f.fixar_grade(sol)
        _, av = f.extrair(f.modelo.solve(log_output=False))
        assert av.soft_penalidades['estabilidade_horario'] == 1
    finally:
        f.modelo.end()


def test_otimo_contra_enumeracao_completa_sem_exigir_professor_unico():
    ctx = contexto({'A': Curso('A', 2, ['PA', 'PB'], 2, 99, 20, 'S'),
                    'B': Curso('B', 1, ['PA'], 1, 99, 20, 'S')}, dias=1, horarios=2)
    f = construir(ctx)
    melhor, grades, mista = float('inf'), 0, None
    try:
        for escolhas in product(*(f.candidatos[a.id_aula] for a in ctx.aulas)):
            sol = Solucao()
            try:
                for aula, candidato in zip(ctx.aulas, escolhas):
                    alocar(sol, ctx.problema, aula, *candidato)
            except ValueError:
                continue
            av = ctx.avaliador.avaliar(sol)
            assert av.hard_ok
            melhor = min(melhor, av.objetivo)
            grades += 1
            if sol.alocacoes['A#1'].professor != sol.alocacoes['A#2'].professor:
                mista = sol
        s = f.modelo.solve(log_output=False)
        assert grades > 0 and f.modelo.solve_details.status_code == 101
        assert f.extrair(s)[1].objetivo == melhor
        assert mista is not None
        f.fixar_grade(mista)
        assert f.extrair(f.modelo.solve(log_output=False))[1].hard_ok
    finally:
        f.modelo.end()


@pytest.mark.parametrize('explicita', [False, True])
def test_fixas_e_mip_start_sao_contratos_distintos(explicita):
    ctx, ref = cenario('r' if explicita else None)
    original = deepcopy(ref)
    with pytest.raises(ValueError, match='referência'):
        construir(ctx)
    f = construir(ctx, referencia=ref)
    try:
        assert f.modelo.number_of_mip_starts == 0
        f.inicio_mip(ref)
        assert f.modelo.number_of_mip_starts == 1
        sol, _ = f.extrair(f.modelo.solve(log_output=False))
        assert ref == original
        assert sol.alocacoes['A#1'].professor == 'PB'
        assert sol.alocacoes['A#1'].periodo == ref.alocacoes['A#1'].periodo
        if explicita:
            assert sol.alocacoes['A#1'].recurso.codigo == 'r'
    finally:
        f.modelo.end()


@pytest.mark.parametrize('causa', ['capacidade', 'conflito_curriculo', 'indisponibilidade'])
def test_inviabilidade_e_provada_sem_relaxar_aulas(causa):
    cursos = {'A': Curso('A', 1, ['PA'], 1, 0, 100 if causa == 'capacidade' else 20, 'S')}
    curr, indisp = {}, []
    if causa == 'conflito_curriculo':
        cursos['B'] = Curso('B', 1, ['PB'], 1, 0, 20, 'S')
        curr = {'K': Curriculo('K', [], ['A'], ['B'])}
    if causa == 'indisponibilidade':
        indisp = [Indisponibilidade('A', 0, 0)]
    r = buscar(contexto(cursos, dias=1, horarios=1, curriculos=curr, indisps=indisp))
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


@pytest.mark.parametrize('valores', [{'tempo_max_s': 0}, {'threads': 0},
                                   {'gap_relativo': -1}, {'seed': -1}])
def test_configuracao_invalida(valores):
    with pytest.raises(ValueError):
        ParametrosCPLEX(**valores).validar()


@pytest.mark.parametrize('grupo', ['professor', 'sala', 'disciplina', 'curriculo'])
def test_cada_conflito_simultaneo_impedido_pelo_modelo(grupo):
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
        assert f.modelo.solve(log_output=False) is None
        assert f.modelo.solve_details.status_code == 103
    finally:
        f.modelo.end()


def test_uniao_de_turnos_disjuntos_capacidade_tipo_e_elegibilidade():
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
        assert f.extrair(f.modelo.solve(log_output=False))[1].hard_ok
    finally:
        f.modelo.end()


def test_interrupcao_preserva_incumbente_validada_sem_inventar_prova(monkeypatch):
    from docplex.mp.model import Model
    resolver = Model.solve

    def interromper(modelo, **kwargs):
        assert resolver(modelo, **kwargs) is not None
        raise KeyboardInterrupt

    monkeypatch.setattr(Model, 'solve', interromper)
    r = buscar(contexto(dias=1, horarios=2))
    assert r['status'] == 'factivel_sem_prova' and r['motivo_parada'] == 'interrupcao'
    assert r['avaliacao'].hard_ok and r['solucao'] is not None
    assert r['limite_inferior'] is None and r['gap_relativo'] is None
