"""Contratos pequenos, sem sorteio: esperado conceitual não vem do solver.

Inclui regressões vermelhas da auditoria, sem xfail. O custo de inserção atual
reavalia a FO completa; o teste de delta verifica esse contrato e seu rollback,
não afirma existir um avaliador soft incremental especializado.
"""

import copy
from pathlib import Path

import pytest

from tests.ufes.test_corretude import contexto, inserir, conferir_indices
from timetable.problems.ufes.constraints.hard_checks import violacoes_hard
from timetable.problems.ufes.domain.dominio import Timeslot
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.expansion.expandir_aulas import expandir_aulas
from timetable.problems.ufes.models.problema import AulaFixa, Curso, Curriculo, Indisponibilidade, Turno
from timetable.problems.ufes.parsing.parser_ctt import load_ctt
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Alocacao, Solucao
from timetable.solver.alns.ufes.algoritmo import _custo_insercao_alns, _listar_candidatos_viaveis
from timetable.solver.alns.ufes.moves import tentar_swap_completo


HARDS = (
    "professor", "curriculo", "recurso", "disciplina", "capacidade", "tipo",
    "indisponibilidade", "fixa_periodo", "fixa_sala", "turno", "horizonte", "elegibilidade",
)
SOFTS = (
    "estabilidade_sala", "estabilidade_horario", "janelas_professor",
    "compactacao_curriculo", "optativas_turno", "sobrecarga_professor",
)


def caso_hard(regra):
    """A#1 pendente, demais aulas presentes; candidato viola só uma regra."""
    cursos = {c: Curso(c, 1, ["P" + c], 1, 1, 20, "S") for c in "AB"}
    if regra == "professor":
        cursos["B"] = Curso("B", 1, ["PA"], 1, 1, 20, "S")
    if regra == "disciplina":
        cursos = {"A": Curso("A", 2, ["PA", "PB"], 2, 1, 20, "S")}
    currs = {"C": Curriculo("C", ["U"], ["A"], ["B"])} if regra == "curriculo" else {}
    if regra == "turno":
        currs = {"C": Curriculo("C", ["M"], ["A"], [])}
    ctx = contexto(
        cursos, turnos={"U": Turno("U", 0, 5), "M": Turno("M", 0, 1)},
        curriculos=currs,
        fixas=[AulaFixa("A", 0, 0, "r" if regra == "fixa_sala" else None)]
        if regra in ("fixa_periodo", "fixa_sala") else [],
        indisps=[Indisponibilidade("A", 0, 2)] if regra == "indisponibilidade" else [],
    )
    s = Solucao()
    inserir(ctx, s, aula=1, h=1, sala="r2", prof="PA" if regra == "professor" else "PB")
    valido = (Periodo(0, 0), Recurso("SALA", "r", 50), "PA")
    invalidos = {
        "professor": (Periodo(0, 1), valido[1], "PA"),
        "curriculo": (Periodo(0, 1), valido[1], "PA"),
        "disciplina": (Periodo(0, 1), valido[1], "PA"),
        "recurso": (Periodo(0, 1), Recurso("SALA", "r2", 50), "PA"),
        "capacidade": (Periodo(0, 0), Recurso("SALA", "pequena", 5), "PA"),
        "tipo": (Periodo(0, 0), Recurso("LAB", "lab", 50), "PA"),
        "indisponibilidade": (Periodo(0, 2), valido[1], "PA"),
        "fixa_periodo": (Periodo(0, 2), valido[1], "PA"),
        "fixa_sala": (Periodo(0, 0), Recurso("SALA", "r2", 50), "PA"),
        "turno": (Periodo(0, 2), valido[1], "PA"),
        "horizonte": (Periodo(-1, 0), valido[1], "PA"),
        "elegibilidade": (Periodo(0, 0), valido[1], "OUTRO"),
    }
    return ctx, s, valido, invalidos[regra]


@pytest.mark.parametrize("regra", HARDS)
@pytest.mark.parametrize("violar", [False, True], ids=["satisfeita", "uma_violacao"])
def test_hard_incremental_concorda_com_completo(regra, violar):
    ctx, sol, valido, invalido = caso_hard(regra)
    periodo, recurso, prof = invalido if violar else valido
    antes = copy.deepcopy(sol)
    incremental = violacoes_hard(sol, ctx.problema, ctx.aulas[0], periodo, recurso, prof, ctx.cache, False)
    assert sol == antes
    assert len(incremental) == int(violar), incremental
    # Injeta inclusive estados inválidos fora da API defensiva de mutação.
    # O objetivo aqui é certificar a grade independentemente dos índices.
    sol.alocacoes[ctx.aulas[0].id_aula] = Alocacao(periodo, recurso, prof)
    # O certificado completo não pode depender dos índices da busca.
    for campo in ("ocupado_recurso", "ocupado_professor", "ocupado_curriculo", "ocupado_curso"):
        getattr(sol, campo).clear()
    ok, completo = Avaliador(ctx.problema, ctx.aulas).checar_hard(sol)
    assert len(completo) == int(violar), completo
    assert ok is (not violar)


@pytest.mark.parametrize("regra", HARDS)
def test_relocate_invalido_excluido_pela_geracao_real_de_candidatos(regra):
    ctx, sol, valido, invalido = caso_hard(regra)
    aula = ctx.aulas[0]
    alocar(sol, ctx.problema, aula, *valido)
    original = copy.deepcopy(sol)
    assert ctx.avaliador.checar_hard(sol)[0]
    # A produção não expõe tentar_relocate: usa remover + gerar candidatos
    # + inserir. Exercitamos o filtro real, sem inventar um novo operador.
    desalocar(sol, ctx.problema, aula)
    parcial = copy.deepcopy(sol)
    periodo, recurso, prof = invalido
    op = Timeslot(periodo, recurso)
    candidatos = _listar_candidatos_viaveis(
        sol=sol, problema=ctx.problema, aula=aula,
        doms={aula.id_aula: [op]}, cache=ctx.cache, checar_regras_de_dominio=False,
    )
    assert (op, prof) not in candidatos
    assert sol == parcial
    alocar(sol, ctx.problema, aula, *valido)
    assert sol == original
    conferir_indices(ctx, sol)


@pytest.mark.parametrize("alunos,ok", [(49, True), (50, True), (51, False)])
def test_capacidade_fronteira(alunos, ok):
    ctx = contexto({"A": Curso("A", 1, ["PA"], 1, 1, alunos, "S")})
    sol = Solucao(); inserir(ctx, sol)
    assert ctx.avaliador.checar_hard(sol)[0] is ok
    assert any(op.recurso.codigo == "r" for op in ctx.doms["A#1"]) is ok


@pytest.mark.parametrize("d,h,ok", [(0, 0, True), (1, 5, True), (-1, 0, False),
                                   (2, 0, False), (0, -1, False), (0, 6, False)])
def test_horizonte_fronteiras(d, h, ok):
    ctx = contexto(); sol = Solucao(); inserir(ctx, sol, dia=d, h=h)
    valido, erros = ctx.avaliador.checar_hard(sol)
    assert valido is ok
    assert len(erros) == int(not ok)


@pytest.mark.parametrize("h,ok", [(0, True), (1, True), (2, False), (3, False), (4, True), (5, True)])
def test_turnos_uniao_sem_liberar_intervalo(h, ok):
    ctx = contexto(turnos={"M": Turno("M", 0, 1), "N": Turno("N", 4, 5)},
                   curriculos={c: Curriculo(c, [c], ["A"], []) for c in ("M", "N")})
    sol = Solucao(); inserir(ctx, sol, h=h)
    assert ctx.avaliador.checar_hard(sol)[0] is ok
    assert any(op.periodo.horario == h for op in ctx.doms["A#1"]) is ok


def test_mesmo_professor_e_recurso_em_dias_distintos_nao_conflitam():
    ctx = contexto({"A": Curso("A", 1, ["PA"], 2, 1, 20, "S")})
    sol = Solucao(); inserir(ctx, sol); inserir(ctx, sol, aula=1, dia=1)
    assert ctx.avaliador.checar_hard(sol) == (True, [])


def test_professores_alternativos_podem_variar_entre_encontros():
    ctx = contexto({"A": Curso("A", 2, ["PA", "PB"], 2, 1, 20, "S")})
    sol = Solucao(); inserir(ctx, sol, prof="PA")
    inserir(ctx, sol, aula=1, h=1, prof="PB")
    assert ctx.avaliador.checar_hard(sol) == (True, [])


def test_completude_uma_aula_faltante_e_duplicacao_proibida():
    ctx = contexto(); sol = Solucao()
    assert ctx.avaliador.checar_hard(sol) == (False, ["RF1: Aula não alocada: A#1"])
    inserir(ctx, sol)
    assert ctx.avaliador.checar_hard(sol) == (True, [])
    original = copy.deepcopy(sol)
    with pytest.raises(ValueError, match="já alocada"):
        inserir(ctx, sol, h=1)
    assert sol == original


def test_fixa_sem_sala_admite_outro_recurso_no_mesmo_periodo():
    ctx = contexto(fixas=[AulaFixa("A", 0, 1)])
    sol = Solucao(); inserir(ctx, sol, h=1, sala="r2")
    assert ctx.avaliador.checar_hard(sol) == (True, [])
    assert {op.periodo for op in ctx.doms["A#1"]} == {Periodo(0, 1)}


def test_fixa_indisponivel_nao_recebe_dominio():
    ctx = contexto(fixas=[AulaFixa("A", 0, 1)], indisps=[Indisponibilidade("A", 0, 1)])
    assert ctx.doms["A#1"] == []


def montar_soft(nome, posicoes, salas=None, *, unico_turno=False, obrigatoria=False):
    cursos = {"A": Curso("A", 1, ["PA"], len(posicoes), 1, 1, "S")}
    turnos = {"M": Turno("M", 0, 1), "N": Turno("N", 4, 5)}
    if unico_turno:
        turnos = {"M": Turno("M", 0, 5)}
    currs = {}
    if nome == "compactacao_curriculo":
        turnos["U"] = Turno("U", 0, 5)
        currs = {"C": Curriculo("C", ["U"], ["A"], [])}
    elif nome == "optativas_turno":
        currs = {"C": Curriculo("C", ["M"], [], ["A"])}
        if obrigatoria:
            currs["O"] = Curriculo("O", ["N"], ["A"], [])
    ctx = contexto(cursos, dias=3, turnos=turnos, curriculos=currs)
    # Peso distinto de 1 para detectar omissão e aplicação em dobro.
    ctx.avaliador.pesos_soft = {k: 7 if k == nome else 0 for k in SOFTS}
    sol = Solucao()
    for i, (d, h) in enumerate(posicoes):
        inserir(ctx, sol, aula=i, dia=d, h=h, sala=salas[i] if salas else "r")
    return ctx, sol


# Esperados enumerados manualmente; nenhum oráculo chama o solver.
CASOS_SOFT = [
    ("estabilidade_sala", [(0, 0)], ["r"], 0),
    ("estabilidade_sala", [(0, 0), (1, 0)], ["r", "r"], 0),
    ("estabilidade_sala", [(0, 0), (1, 0)], ["r", "r2"], 1),
    ("estabilidade_sala", [(0, 0), (1, 0), (2, 0)], ["r", "r2", "pequena"], 2),
    ("estabilidade_horario", [(0, 0)], None, 0),
    ("estabilidade_horario", [(0, 0), (1, 0)], None, 0),
    ("estabilidade_horario", [(0, 0), (1, 1)], None, 1),
    ("estabilidade_horario", [(0, 0), (1, 0), (0, 1), (1, 1)], None, 2),
    ("janelas_professor", [(0, 0)], None, 0),
    ("janelas_professor", [(0, 0), (0, 1)], None, 0),
    ("janelas_professor", [(0, 0), (0, 1), (0, 3)], None, 1),
    ("janelas_professor", [(0, 0), (0, 2)], None, 1),
    ("janelas_professor", [(0, 0), (0, 5)], None, 4),
    ("janelas_professor", [(0, 0), (0, 1), (0, 4), (0, 5)], None, 2),
    ("janelas_professor", [(0, 5), (1, 0)], None, 0),
    ("compactacao_curriculo", [(0, 0), (0, 1)], None, 0),
    ("compactacao_curriculo", [(0, 0)], None, 1),
    ("compactacao_curriculo", [(0, 5)], None, 1),
    ("compactacao_curriculo", [(0, 0), (0, 1), (0, 3)], None, 1),
    ("compactacao_curriculo", [(0, 5), (1, 0)], None, 2),
    ("optativas_turno", [(0, 0)], None, 0),
    ("optativas_turno", [(0, 1)], None, 0),
    ("optativas_turno", [(0, 2)], None, 1),
    ("optativas_turno", [(0, 5)], None, 1),
    ("sobrecarga_professor", [(0, 0), (0, 1)], None, 0),
    ("sobrecarga_professor", [(0, 0), (0, 5)], None, 1),
    ("sobrecarga_professor", [(0, 5), (1, 0)], None, 1),
    ("sobrecarga_professor", [(2, 5), (0, 0)], None, 0),
    ("sobrecarga_professor", [(0, 5), (2, 0)], None, 0),
    ("sobrecarga_professor", [(0, 0), (0, 1), (0, 4), (0, 5)], None, 1),
]


@pytest.mark.parametrize("nome,posicoes,salas,esperado", CASOS_SOFT)
def test_soft_satisfeita_violada_e_fronteiras(nome, posicoes, salas, esperado):
    ctx, sol = montar_soft(nome, posicoes, salas)
    av = ctx.avaliador.avaliar(sol)
    assert av.hard_ok, av.violacoes_hard
    assert av.soft_penalidades[nome] == esperado
    assert av.soft_custos[nome] == 7 * esperado
    assert av.objetivo == 7 * esperado


@pytest.mark.parametrize("nome", SOFTS)
def test_soft_solucao_vazia_custa_zero_mas_nao_e_admissivel(nome):
    ctx, sol = montar_soft(nome, [(0, 0)])
    desalocar(sol, ctx.problema, ctx.aulas[0])
    av = ctx.avaliador.avaliar(sol)
    assert av.soft_penalidades[nome] == av.objetivo == 0
    assert len(av.violacoes_hard) == 1 and not av.hard_ok


def test_optativa_obrigatoria_em_outro_curriculo_e_isenta():
    ctx, sol = montar_soft("optativas_turno", [(0, 5)], obrigatoria=True)
    assert ctx.avaliador.avaliar(sol).hard_ok
    assert ctx.avaliador.avaliar(sol).soft_penalidades["optativas_turno"] == 0


def test_sobrecarga_turno_unico_nao_inventa_dupla_jornada():
    ctx, sol = montar_soft("sobrecarga_professor", [(0, 0), (0, 5)], unico_turno=True)
    assert ctx.avaliador.avaliar(sol).soft_penalidades["sobrecarga_professor"] == 0


def test_optativa_conta_uma_ocorrencia_por_curriculo():
    ctx = contexto(turnos={"M": Turno("M", 0, 1)},
                   curriculos={c: Curriculo(c, ["M"], [], ["A"]) for c in ("C1", "C2")})
    sol = Solucao(); inserir(ctx, sol, h=2)
    av = ctx.avaliador.avaliar(sol)
    assert av.hard_ok
    assert av.soft_penalidades["optativas_turno"] == 2
    assert len(av.soft_detalhes["optativas_turno"]["violacoes"]) == 2


def test_seis_componentes_com_pesos_distintos_e_delta_misto():
    ctx = contexto(
        {"A": Curso("A", 1, ["PA"], 3, 1, 20, "S")},
        turnos={"M": Turno("M", 0, 1), "N": Turno("N", 4, 5)},
        curriculos={"C": Curriculo("C", ["M"], [], ["A"])},
    )
    pesos = dict(zip(SOFTS, (2, 3, 5, 7, 11, 13)))
    ctx.avaliador.pesos_soft = pesos
    sol = Solucao(); inserir(ctx, sol)
    inserir(ctx, sol, aula=1, h=2, sala="r2")
    # Antes: sala=1, horário=1, período vago=1 (h=1), compactação=2,
    # optativa=1, sobrecarga=0 -> 2+3+5+14+11 = 35.
    base = ctx.avaliador.avaliar(sol)
    assert base.objetivo == 35
    original = copy.deepcopy(sol)
    op = Timeslot(Periodo(0, 5), Recurso("SALA", "r2", 50))
    delta = _custo_insercao_alns(
        sol=sol, problema=ctx.problema, aula=ctx.aulas[2], op=op,
        professor="PA", avaliador=ctx.avaliador, objetivo_base=35,
    )
    assert delta == 44
    assert sol == original
    inserir(ctx, sol, aula=2, h=5, sala="r2")
    final = ctx.avaliador.avaliar(sol)
    # Depois: 2 salas, 3 horários distintos, 3 vagos (1, 3, 4), 2 optativas
    # fora do turno e uma dupla jornada -> 2+6+15+21+22+13 = 79.
    assert final.hard_ok
    assert final.soft_penalidades == dict(zip(SOFTS, (1, 2, 3, 3, 2, 1)))
    assert final.soft_custos == dict(zip(SOFTS, (2, 6, 15, 21, 22, 13)))
    assert final.objetivo == base.objetivo + delta == 79
    conferir_indices(ctx, sol)


@pytest.mark.parametrize("nome,posicoes,salas,antes,depois", [
    ("estabilidade_sala", [(0, 0), (1, 0)], ["r", "r2"], 0, 1),
    ("estabilidade_horario", [(0, 0), (1, 1)], None, 0, 1),
    ("janelas_professor", [(0, 0), (0, 1), (0, 3)], None, 0, 1),
    ("janelas_professor", [(0, 0), (0, 2), (0, 1)], None, 1, 0),
    ("compactacao_curriculo", [(0, 0), (0, 1)], None, 1, 0),
    ("optativas_turno", [(0, 2)], None, 0, 1),
    ("sobrecarga_professor", [(0, 0), (0, 5)], None, 0, 1),
])
def test_delta_de_insercao_coincide_com_fo_manual_e_completa(nome, posicoes, salas, antes, depois):
    ctx, sol = montar_soft(nome, posicoes, salas)
    completa = ctx.avaliador.avaliar(sol)
    assert completa.hard_ok and completa.objetivo == depois * 7
    aula = ctx.aulas[-1]
    al = sol.alocacoes[aula.id_aula]
    desalocar(sol, ctx.problema, aula)
    original = copy.deepcopy(sol)
    base = ctx.avaliador.avaliar(sol)
    assert base.objetivo == antes * 7
    # Repetir a sondagem detecta efeitos residuais da inserção temporária.
    for _ in range(2):
        delta = _custo_insercao_alns(
            sol=sol, problema=ctx.problema, aula=aula,
            op=Timeslot(al.periodo, al.recurso), professor=al.professor,
            avaliador=ctx.avaliador, objetivo_base=base.objetivo,
        )
        assert delta == (depois - antes) * 7
        assert sol == original
        conferir_indices(ctx, sol)
        assert ctx.avaliador.avaliar(sol) == base
    alocar(sol, ctx.problema, aula, al.periodo, al.recurso, al.professor)
    assert ctx.avaliador.avaliar(sol) == completa
    assert base.objetivo + delta == completa.objetivo


@pytest.mark.parametrize("regra", ["capacidade", "tipo", "indisponibilidade", "fixa_periodo", "fixa_sala", "turno", "professor", "curriculo"])
@pytest.mark.parametrize("inverter", [False, True], ids=["ordem_AB", "ordem_BA"])
def test_swap_rejeitado_preserva_solucao_e_indices(regra, inverter):
    cursos = {c: Curso(c, 1, ["P" + c], 1, 1, 20, "S") for c in "ABC"}
    if regra == "capacidade":
        cursos["B"] = Curso("B", 1, ["PB"], 1, 1, 1, "S")
    if regra == "tipo":
        cursos["B"] = Curso("B", 1, ["PB"], 1, 1, 20, "L")
    if regra == "professor":
        cursos["C"] = Curso("C", 1, ["PA"], 1, 1, 20, "S")
    currs = {"C": Curriculo("C", ["U"], ["A", "C"], [])} if regra == "curriculo" else {}
    if regra == "turno":
        currs = {"C": Curriculo("C", ["M"], ["A"], [])}
    ctx = contexto(cursos, turnos={"M": Turno("M", 0, 0), "U": Turno("U", 0, 5)},
                   curriculos=currs,
                   fixas=[AulaFixa("A", 0, 0, "r" if regra == "fixa_sala" else None)]
                   if regra in ("fixa_periodo", "fixa_sala") else [],
                   indisps=[Indisponibilidade("A", 0, 1)] if regra == "indisponibilidade" else [])
    sol = Solucao(); inserir(ctx, sol)
    if regra == "tipo":
        alocar(sol, ctx.problema, ctx.aulas[1], Periodo(0, 1), Recurso("LAB", "lab", 50), "PB")
    else:
        inserir(ctx, sol, aula=1, h=0 if regra == "fixa_sala" else 1,
                sala="pequena" if regra == "capacidade" else "r2")
    inserir(ctx, sol, aula=2, dia=0 if regra in ("professor", "curriculo") else 1, h=1)
    assert ctx.avaliador.checar_hard(sol)[0]
    original = copy.deepcopy(sol)
    a, b = ctx.aulas[:2]
    res = tentar_swap_completo(sol, ctx.problema, b if inverter else a, a if inverter else b, ctx.cache, False)
    assert not res.ok
    assert sol == original
    conferir_indices(ctx, sol)
    assert ctx.avaliador.checar_hard(sol) == (True, [])


def test_swap_valido_e_relocate_valido_conservam_avaliacao_e_indices():
    ctx = contexto({c: Curso(c, 1, ["P" + c], 1, 1, 20, "S") for c in "AB"})
    sol = Solucao(); inserir(ctx, sol); inserir(ctx, sol, aula=1, h=1, sala="r2")
    original = copy.deepcopy(sol)
    a, b = ctx.aulas
    assert tentar_swap_completo(sol, ctx.problema, a, b, ctx.cache).ok
    assert sol.alocacoes[a.id_aula].periodo == Periodo(0, 1)
    assert sol.alocacoes[b.id_aula].periodo == Periodo(0, 0)
    assert ctx.avaliador.checar_hard(sol) == (True, [])
    conferir_indices(ctx, sol)
    assert tentar_swap_completo(sol, ctx.problema, a, b, ctx.cache).ok
    assert sol == original
    desalocar(sol, ctx.problema, a)
    op = Timeslot(Periodo(1, 5), Recurso("SALA", "r", 50))
    candidatos = _listar_candidatos_viaveis(sol=sol, problema=ctx.problema, aula=a,
        doms={a.id_aula: [op]}, cache=ctx.cache, checar_regras_de_dominio=True)
    assert candidatos == [(op, "PA")]
    alocar(sol, ctx.problema, a, op.periodo, op.recurso, "PA")
    assert ctx.avaliador.checar_hard(sol) == (True, [])
    conferir_indices(ctx, sol)


@pytest.mark.parametrize("ausente", [False, True])
def test_swap_mesma_aula_ou_aula_ausente_rejeitado(ausente):
    ctx = contexto({"A": Curso("A", 1, ["PA"], 2, 1, 20, "S")})
    sol = Solucao(); inserir(ctx, sol)
    original = copy.deepcopy(sol)
    assert not tentar_swap_completo(sol, ctx.problema, ctx.aulas[0], ctx.aulas[int(ausente)], ctx.cache).ok
    assert sol == original


ENTRADA_MINIMA = """Nome: Sintetica
Dias: 1
Horarios_por_dia: 4
CURSOS:
A 1 PA 1 1 10 S
B 1 PB 1 1 10 L
SALAS:
r 20
LABS:
lab 20
TURNOS:
U 0 3
CURRICULA:
CA 1 U 1 A 0
CB 1 U 1 B 0
FIM.
"""


@pytest.mark.parametrize("defeito", [None, "vinculo_repetido", "identidade_recurso"])
def test_parser_nao_admite_entrada_que_cria_falso_conflito(monkeypatch, defeito):
    texto = ENTRADA_MINIMA
    if defeito == "vinculo_repetido":
        texto = texto.replace("CA 1 U 1 A 0", "CA 1 U 1 A 1 A")
    if defeito == "identidade_recurso":
        texto = texto.replace("lab 20", "r 20")
    monkeypatch.setattr(Path, "read_text", lambda *args, **kwargs: texto)
    try:
        p = load_ctt("somente_memoria.ctt")
    except ValueError as erro:
        # Rejeitar explicitamente uma entrada ambígua também satisfaz o contrato.
        assert defeito is not None, str(erro)
        assert any(s in str(erro).lower() for s in ("duplic", "repet", "recurso", "curr", "código", "codigo"))
        return
    aulas = expandir_aulas(p)
    sol = Solucao()
    alocar(sol, p, aulas[0], Periodo(0, 0), Recurso("SALA", "r", 20), "PA")
    alocar(sol, p, aulas[1], Periodo(0, 0),
           Recurso("LAB", "r" if defeito == "identidade_recurso" else "lab", 20), "PB")
    ok, erros = Avaliador(p, aulas).checar_hard(sol)
    assert ok, f"Entrada aceita gera falso conflito ({defeito}): {erros}"
