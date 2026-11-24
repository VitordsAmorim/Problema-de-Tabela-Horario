"""A formulação DOcplex única nos três solvers, para testes de equivalência."""

import pytest

SOLVERS = ('cplex', 'highs', 'glpk')
OTIMO = {'cplex': 101, 'highs': 'kOptimal', 'glpk': 'GLP_OPT'}
INVIAVEL = {'cplex': 103, 'highs': 'kInfeasible', 'glpk': 'GLP_NOFEAS'}

MICRO = '''Nome: Micro_CPLEX
Disciplinas: 1
Salas: 1
Labs: 0
Dias: 1
Horarios_por_dia: 2
Turnos: 0
Curriculos: 0
Aulas_Fixas: 0
Indisponibilidades: 0
Pesos: 0
CURSOS:
A 1 P 1 99 10 S
SALAS:
R 20
LABS:
TURNOS:
CURRICULA:
AULAS_FIXAS:
INDISPONIBILIDADES:
FIM.
'''


def exigir(solver: str) -> None:
    modulo = {'cplex': 'cplex', 'highs': 'highspy', 'glpk': 'swiglpk'}[solver]
    pytest.importorskip(modulo, reason=f'Solver {solver} opcional não instalado')


def resolver(f, solver: str):
    """Devolve a solução DOcplex (ou None) e o estado final do solver escolhido."""
    exigir(solver)
    if solver == 'cplex':
        solucao = f.modelo.solve(log_output=False)
        return solucao, f.modelo.solve_details.status_code
    if solver == 'glpk':
        from timetable.solver.cplex.ufes.glpk import resolver as resolver_glpk
        return resolver_glpk(f.modelo)
    from timetable.solver.cplex.ufes.highs import resolver as resolver_highs

    return resolver_highs(f.modelo)
