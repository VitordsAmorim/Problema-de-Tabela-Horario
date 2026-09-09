"""Regressões determinísticas: turnos, sobrecarga, moda e mutações atômicas."""

import copy
from pathlib import Path

import pytest

from tests.test_corretude import contexto, conferir_indices, inserir
from tests.test_restricoes_contratos import ENTRADA_MINIMA, caso_hard
from timetable.constraints.hard_checks import pode_alocar
from timetable.domain.recursos import Recurso
from timetable.domain.slots import Periodo
from timetable.evaluation.estabilidade_horario import estabilidade_horario
from timetable.evaluation.incremental import InsercaoIncremental
from timetable.evaluation.sobrecarga_professor import _identificar_turnos
from timetable.models.problema import Curso, Curriculo, Turno
from timetable.parsing.parser_ctt import load_ctt
from timetable.parsing.validacao import validar_instancia
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Alocacao, Solucao


@pytest.mark.parametrize("faixas,erro", [
    ([(0, 1), (2, 5)], False),
    ([(0, 1), (4, 5)], False),
    ([(0, 2), (2, 5)], True),
    ([(0, 3), (2, 5)], True),
    ([(0, 5), (2, 3)], True),
    ([(0, 5), (0, 5)], True),
    ([(0, 0), (2, 4), (3, 5)], True),
])
@pytest.mark.parametrize("inverter", [False, True])
def test_turnos_disjuntos_inclusive_fronteiras(faixas, erro, inverter):
    turnos = [Turno(str(i), *faixa) for i, faixa in enumerate(faixas)]
    if inverter:
        turnos.reverse()
    p = contexto(turnos={t.nome: t for t in turnos}).problema
    if erro:
        with pytest.raises(ValueError, match="Turnos sobrepostos"):
            validar_instancia(p)
    else:
        validar_instancia(p)


def test_parser_rejeita_turnos_sobrepostos(monkeypatch):
    texto = ENTRADA_MINIMA.replace("U 0 3", "U 0 3\nB 2 3")
    monkeypatch.setattr(Path, "read_text", lambda *args, **kwargs: texto)
    with pytest.raises(ValueError, match="Turnos sobrepostos: U e B"):
        load_ctt("somente_memoria.ctt")


@pytest.mark.parametrize("arquivo", sorted(Path("data/instances").glob("*")))
def test_entradas_atuais_tem_turnos_disjuntos(arquivo):
    if arquivo.suffix.lower() in {".ctt", ".txt"}:
        validar_instancia(load_ctt(arquivo))


@pytest.mark.parametrize("mat,noturno", [
    ("Mat", "Not"), ("M", "N"), ("Matutino", "Noturno"),
    ("MANHÃ", "NOITE"), (" manhã ", "noturno"),
])
def test_natureza_turno_nao_depende_da_ordem(mat, noturno):
    p = contexto(turnos={
        "n": Turno(noturno, 4, 5), "v": Turno("Vesp", 2, 3), "m": Turno(mat, 0, 1),
    }).problema
    assert _identificar_turnos(p) == (frozenset({0, 1}), frozenset({4, 5}))


@pytest.mark.parametrize("nomes", [("Mat", "Vesp"), ("Vesp", "Not"), ("A", "B")])
def test_nao_inferir_manha_noite_pelos_extremos(nomes):
    p = contexto(turnos={n: Turno(n, *faixa)
                        for n, faixa in zip(nomes, [(0, 1), (4, 5)])}).problema
    assert _identificar_turnos(p) == (None, None)


def test_sobrecarga_exige_nomes_e_rejeita_intersecao_manha_noite():
    with pytest.raises(ValueError, match="nomes dos turnos"):
        _identificar_turnos(None)
    p = contexto(turnos={"Mat": Turno("Mat", 0, 3), "Not": Turno("Not", 2, 5)}).problema
    with pytest.raises(ValueError, match="sobrepostos"):
        _identificar_turnos(p)


@pytest.mark.parametrize("noite,posicoes,esperado", [
    (False, [(0, 0), (0, 5)], 0),  # manhã e tarde
    (False, [(0, 5), (1, 0)], 0),  # tarde e manhã seguinte
    (True, [(0, 0)], 0),
    (True, [(0, 0), (0, 5)], 1),
    (True, [(0, 5), (1, 0)], 1),
    (True, [(0, 0), (0, 1), (0, 4), (0, 5)], 1),
    (True, [(0, 0), (0, 5), (1, 0)], 2),  # ambos os padrões, uma unidade cada
    (True, [(0, 5), (1, 0), (1, 5)], 2),
    (True, [(0, 5), (2, 0)], 0),  # dias não consecutivos
    (True, [(2, 5), (0, 0)], 0),  # sem fechamento circular
    (True, [(0, 2), (0, 5)], 0),  # tarde e noite
    (True, [(0, 0), (0, 2)], 0),  # manhã e tarde
])
def test_sobrecarga_conceitual_e_incremental(noite, posicoes, esperado):
    turnos = {"Mat": Turno("Mat", 0, 1), "Vesp": Turno("Vesp", 2, 3 if noite else 5)}
    if noite:
        turnos["Not"] = Turno("Not", 4, 5)
    ctx = contexto({"A": Curso("A", 1, ["PA"], len(posicoes), 0, 20, "S")},
                   dias=3, turnos=turnos)
    ctx.avaliador.pesos_soft["sobrecarga_professor"] = 1000
    inc = InsercaoIncremental(ctx.avaliador)
    sol = Solucao()
    for i, (d, h) in enumerate(posicoes):
        aula = ctx.aulas[i]
        periodo, recurso = Periodo(d, h), Recurso("SALA", "r", 50)
        antes = copy.deepcopy(sol)
        pred = inc.penalidades_insercao(sol, aula, periodo, recurso, "PA")
        custo = inc.objetivo_insercao(sol, aula, periodo, recurso, "PA")
        assert sol == antes
        inserir(ctx, sol, aula=i, dia=d, h=h)
        completa = ctx.avaliador.avaliar(sol)
        assert pred == completa.soft_penalidades
        assert custo == completa.objetivo
    assert completa.hard_ok
    assert completa.soft_penalidades["sobrecarga_professor"] == esperado
    assert completa.soft_custos["sobrecarga_professor"] == 1000 * esperado
    # Remoções também invalidam o snapshot; repetir todos os deltas após remoção.
    for aula in ctx.aulas:
        al = sol.alocacoes[aula.id_aula]
        desalocar(sol, ctx.problema, aula)
        pred = inc.penalidades_insercao(sol, aula, al.periodo, al.recurso, al.professor)
        alocar(sol, ctx.problema, aula, al.periodo, al.recurso, al.professor)
        assert pred == ctx.avaliador.avaliar(sol).soft_penalidades


def test_sobrecarga_nao_mistura_professores():
    ctx = contexto({c: Curso(c, 1, [c], 1, 0, 20, "S") for c in "AB"},
                   turnos={"Mat": Turno("Mat", 0, 1), "Not": Turno("Not", 4, 5)})
    sol = Solucao()
    inserir(ctx, sol)
    inserir(ctx, sol, aula=1, h=5)
    assert ctx.avaliador.avaliar(sol).soft_penalidades["sobrecarga_professor"] == 0


@pytest.mark.parametrize("horarios,modal,penalidade", [([5, 1], 1, 1), ([5, 1, 5], 5, 1)])
def test_horario_modal_independe_da_ordem_da_mesma_grade(horarios, modal, penalidade):
    ctx = contexto({"A": Curso("A", 1, ["PA"], len(horarios), 0, 20, "S")}, dias=3)
    sol = Solucao()
    for i, h in enumerate(horarios):
        inserir(ctx, sol, aula=i, dia=i, h=h)
    invertida = copy.deepcopy(sol)
    invertida.alocacoes = dict(reversed(list(sol.alocacoes.items())))
    assert sol == invertida
    antes = estabilidade_horario(sol, ctx.avaliador.aula_por_id)
    depois = estabilidade_horario(invertida, ctx.avaliador.aula_por_id)
    assert antes == depois
    assert antes.penalidade == penalidade
    assert antes.breakdown["por_curso"]["A"]["periodo_modal"] == modal


@pytest.mark.parametrize("regra", ["professor", "curriculo", "disciplina", "recurso"])
def test_alocar_rejeita_ocupacao_sem_alteracao_parcial(regra):
    ctx, sol, _, invalido = caso_hard(regra)
    antes = copy.deepcopy(sol)
    with pytest.raises(ValueError, match="Conflito em ocupado_"):
        alocar(sol, ctx.problema, ctx.aulas[0], *invalido)
    assert sol == antes
    conferir_indices(ctx, sol)


@pytest.mark.parametrize("campo", [
    "ocupado_recurso", "ocupado_professor", "ocupado_curso", "ocupado_curriculo",
])
@pytest.mark.parametrize("ausente", [False, True])
def test_desalocar_verifica_dono_antes_de_qualquer_mutacao(campo, ausente):
    ctx = contexto(curriculos={c: Curriculo(c, [], ["A"], []) for c in ["C1", "C2"]})
    sol = Solucao()
    inserir(ctx, sol)
    indice = getattr(sol, campo)
    chave = list(indice)[-1]  # exercita também falha na última chave de currículo
    if ausente:
        del indice[chave]
    else:
        indice[chave] = "OUTRA#1"
    antes = copy.deepcopy(sol)
    with pytest.raises(ValueError, match="Índice inconsistente"):
        desalocar(sol, ctx.problema, ctx.aulas[0])
    assert sol == antes


def test_rejeicao_nao_libera_sala_que_continua_ocupada():
    ctx = contexto({c: Curso(c, 1, [c], 1, 0, 20, "S") for c in "ABC"})
    sol = Solucao()
    inserir(ctx, sol)
    with pytest.raises(ValueError, match="ocupado_recurso"):
        inserir(ctx, sol, aula=1)
    desalocar(sol, ctx.problema, ctx.aulas[1])  # rejeitada, não há nada a remover
    assert not pode_alocar(sol, ctx.problema, ctx.aulas[2], Periodo(0, 0),
                           Recurso("SALA", "r", 50), "C", ctx.cache, True)
    conferir_indices(ctx, sol)


def test_certificado_continua_independente_de_indices_corrompidos():
    ctx = contexto({c: Curso(c, 1, [c], 1, 0, 20, "S") for c in "AB"})
    # Corrupção deliberada fora da API: testa a certificação, não alocar().
    sol = Solucao(alocacoes={a.id_aula: Alocacao(Periodo(0, 0), Recurso("SALA", "r", 50),
                                               a.professores[0]) for a in ctx.aulas})
    ok, erros = ctx.avaliador.checar_hard(sol)
    assert not ok and len(erros) == 1 and "RFt3" in erros[0]


def test_nomes_descritivos_preservam_metricas_e_aliases_historicos():
    from legacy.evaluation_janelas.janelas_professor_v3 import (
        aulas_isoladas_professor, janelas_professor_v3,
    )
    from legacy.evaluation_janelas.janelas_professor import (
        periodos_vagos_professor, janelas_professor,
    )

    assert aulas_isoladas_professor is janelas_professor_v3
    assert periodos_vagos_professor is janelas_professor
    ctx = contexto({"A": Curso("A", 1, ["PA"], 4, 0, 20, "S")})
    sol = Solucao()
    for i, h in enumerate([0, 1, 4, 5]):
        inserir(ctx, sol, aula=i, h=h)
    assert aulas_isoladas_professor(sol, {}, 2).penalidade == 0
    assert periodos_vagos_professor(sol, {}, 2).penalidade == 2
    # Produção passou a contar os dois períodos vazios (2 e 3).
    assert ctx.avaliador.avaliar(sol).soft_penalidades["janelas_professor"] == 2


@pytest.mark.parametrize("variante,titulo,coluna", [
    ("v1", "Períodos vagos entre aulas do professor", "Períodos vagos"),
    ("v3", "Aulas isoladas do professor (dia com aula única isento)", "Aulas isoladas"),
])
def test_excel_identifica_a_unidade_da_metrica(variante, titulo, coluna):
    from openpyxl import Workbook
    from timetable.visualization.analise_fo_xlsx import _tabela_janelas_professor

    wb = Workbook()
    detalhe = {"por_professor": {"P": {"penalidade": 2, "dias": {
        0: {"periodos": [0, 5], "gaps": 2},
    }}}}
    _tabela_janelas_professor(wb.active, 1, detalhe, variante)
    assert wb.active.cell(1, 1).value == titulo
    assert wb.active.cell(3, 4).value == coluna
    wb.close()
