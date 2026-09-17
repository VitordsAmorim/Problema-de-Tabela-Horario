"""Contraexemplos da auditoria: validade, explosões e atribuição de custos."""

import copy
import random
from types import SimpleNamespace

import pytest

from timetable.problems.ufes.constraints.hard_checks import violacoes_hard
from timetable.problems.ufes.constraints.hard_preprocess import construir_cache_hard
from timetable.problems.ufes.domain.dominio import Timeslot, dominios, filtrar_dominio
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.evaluation.atribuicao import custos_por_aula
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.evaluation.pesos import PENALIDADES
from timetable.problems.ufes.expansion.expandir_aulas import expandir_aulas
from timetable.problems.ufes.models.problema import (
    AulaFixa,
    Curso,
    Curriculo,
    Indisponibilidade,
    Laboratorio,
    Problema,
    Sala,
    Turno,
)
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.construtivos.ufes.construtivo import construir_solucao
from timetable.solver.construtivos.ufes.explosao import _slot_livre, tentar_explosao
from timetable.solver.alns.ufes.moves import tentar_swap_completo
from timetable.solver.alns.ufes.destrutivos import (
    DESTROY_OPS_DISPONIVEIS,
    aplicar_destroy,
    _coletar_escalar,
    _penalidades_soft_por_curso,
    optativas_turno_destroy,
)


def contexto(
    cursos=None, *, dias=2, horarios=6, turnos=None, curriculos=None, fixas=None, indisps=None
):
    cursos = cursos or {"A": Curso("A", 1, ["PA"], 1, 1, 20, "S")}
    p = Problema(
        "teste",
        dias,
        horarios,
        cursos,
        {"r": Sala("r", 50), "r2": Sala("r2", 50), "pequena": Sala("pequena", 5)},
        {"lab": Laboratorio("lab", 50)},
        turnos or {},
        curriculos or {},
        fixas or [],
        indisps or [],
        [],
    )
    aulas = expandir_aulas(p)
    cache = construir_cache_hard(p)
    return SimpleNamespace(
        problema=p,
        aulas=aulas,
        doms=dominios(p, aulas),
        cache=cache,
        avaliador=Avaliador(p, aulas, pesos_soft={k: 1.0 for k in PENALIDADES}),
        pesos_soft={k: 1.0 for k in PENALIDADES},
    )


def inserir(ctx, sol, aula=0, dia=0, h=0, sala="r", prof=None):
    a = ctx.aulas[aula]
    alocar(
        sol,
        ctx.problema,
        a,
        Periodo(dia, h),
        Recurso("SALA", sala, ctx.problema.salas[sala].capacidade),
        prof or a.professores[0],
    )


def conferir_indices(ctx, sol):
    outra = Solucao(professores_fixos=dict(sol.professores_fixos))
    for a in ctx.aulas:
        if a.id_aula in sol.alocacoes:
            x = sol.alocacoes[a.id_aula]
            alocar(outra, ctx.problema, a, x.periodo, x.recurso, x.professor)
    assert sol == outra


@pytest.mark.parametrize(
    "periodo,recurso,prof,regra",
    [
        (Periodo(-1, 0), Recurso("SALA", "r", 50), "PA", "horizonte"),
        (Periodo(0, 6), Recurso("SALA", "r", 50), "PA", "horizonte"),
        (Periodo(2, 0), Recurso("SALA", "r", 50), "PA", "horizonte"),
        (Periodo(0, 0), Recurso("SALA", "inventada", 50), "PA", "desconhecido"),
        (Periodo(0, 0), Recurso("SALA", "r", 999), "PA", "adulterada"),
        (Periodo(0, 0), Recurso("LAB", "lab", 50), "PA", "RFt6"),
        (Periodo(0, 0), Recurso("SALA", "pequena", 5), "PA", "RFt8"),
        (Periodo(0, 0), Recurso("SALA", "r", 50), "OUTRO", "inelegível"),
        (Periodo(0, 0), Recurso("SALA", "r", 50), "", "inelegível"),
    ],
)
def test_verificador_independente_e_incremental_rejeitam(periodo, recurso, prof, regra):
    ctx, sol = contexto(), Solucao()
    erros = violacoes_hard(
        sol, ctx.problema, ctx.aulas[0], periodo, recurso, prof, ctx.cache, False
    )
    assert any(regra in v for v in erros)
    alocar(sol, ctx.problema, ctx.aulas[0], periodo, recurso, prof)
    # Remove os índices para demonstrar independência da certificação final.
    sol.ocupado_recurso.clear()
    ok, erros = ctx.avaliador.checar_hard(sol)
    assert not ok and any(regra in v for v in erros)


def test_fixas_e_indisponibilidades_sao_verificadas_sem_cache_explicito():
    ctx = contexto(fixas=[AulaFixa("A", 0, 1, "r")], indisps=[Indisponibilidade("A", 1, 2)])
    sol = Solucao()
    inserir(ctx, sol, dia=1, h=2, sala="r2")
    ok, erros = ctx.avaliador.checar_hard(sol)
    assert not ok
    assert any("RFt4" in v for v in erros)
    assert any("Sala fixa" in v for v in erros)
    assert any("Fixa" in v for v in erros)


@pytest.mark.parametrize("fixar_sala", [True, False])
def test_swap_rejeita_sala_fixa_ou_turno_e_restaura_indices(fixar_sala):
    cursos = {c: Curso(c, 1, ["P" + c], 1, 1, 20, "S") for c in "AB"}
    ctx = contexto(
        cursos,
        turnos={"M": Turno("M", 0, 0), "N": Turno("N", 2, 2)},
        curriculos={}
        if fixar_sala
        else {"CM": Curriculo("CM", ["M"], ["A"], []), "CN": Curriculo("CN", ["N"], ["B"], [])},
        fixas=[AulaFixa("A", 0, 0, "r")] if fixar_sala else [],
    )
    sol = Solucao()
    inserir(ctx, sol)
    inserir(ctx, sol, aula=1, h=0 if fixar_sala else 2, sala="r2")
    original = copy.deepcopy(sol)
    assert ctx.avaliador.checar_hard(sol)[0]
    assert not tentar_swap_completo(sol, ctx.problema, *ctx.aulas, ctx.cache, False).ok
    assert sol == original
    conferir_indices(ctx, sol)


def test_filtro_de_realocacao_ignora_apenas_a_propria_aula():
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    op = Timeslot(Periodo(0, 0), Recurso("SALA", "r2", 50))
    assert filtrar_dominio(sol, ctx.problema, ctx.aulas[0], [op], "PA") == [op]


def test_explosao_considera_conflito_da_disciplina_com_professores_distintos():
    ctx = contexto({"A": Curso("A", 2, ["P1", "P2"], 2, 1, 20, "S")})
    sol = Solucao()
    inserir(ctx, sol, prof="P1")
    op = Timeslot(Periodo(0, 0), Recurso("SALA", "r2", 50))
    assert _slot_livre(ctx.aulas[1], sol, {ctx.aulas[1].id_aula: [op]}, set(), 6) is None
    anterior = copy.deepcopy(sol)
    assert not tentar_explosao(
        ctx.aulas[1],
        {a.id_aula: a for a in ctx.aulas},
        sol,
        ctx.doms,
        ctx.problema,
        random.Random(0),
        0,
    )
    assert sol == anterior


@pytest.mark.parametrize(
    "nome", ["aleatorio", "guloso_restricao_mrv_lcv", "fo_gulosa_cpp", "fo_elite"]
)
def test_construtivos_recalculam_dominios_apos_explosao(nome):
    permitidos = {
        "A": [1, 5],
        "B": [1, 4],
        "C": [0, 1, 4],
        "D": [0, 1, 2, 3, 5],
        "E": [0, 1, 2, 4],
        "F": [0, 2],
    }
    ctx = contexto(
        {c: Curso(c, 1, ["P" + c], 1, 1, 20, "S") for c in permitidos},
        dias=1,
        indisps=[
            Indisponibilidade(c, 0, h)
            for c in permitidos
            for h in range(6)
            if h not in permitidos[c]
        ],
    )
    ctx.problema.salas = {"r": Sala("r", 50)}
    ctx.doms = dominios(ctx.problema, ctx.aulas)
    res = construir_solucao(
        nome,
        ctx.problema,
        ctx.aulas,
        ctx.doms,
        cache=ctx.cache,
        avaliador=ctx.avaliador,
        rng=random.Random(56),
        explosao_config={"ativada": True, "max_profundidade": 20},
    )
    _, erros = ctx.avaliador.checar_hard(res.solucao)
    assert not [v for v in erros if not v.startswith("RF1: Aula não alocada:")]
    if nome == "aleatorio":
        assert res.n_explosoes_sucesso > 0
    conferir_indices(ctx, res.solucao)


def test_atribuicao_nao_soma_metadados():
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol, h=2)
    assert ctx.avaliador.avaliar(sol).objetivo == 0
    assert _coletar_escalar({"penalidade": 0, "periodos": [5], "quantidade": 100}) == 0
    assert _penalidades_soft_por_curso(sol, ctx.avaliador) == {"A": 0}


def test_atribuicao_reproduz_soma_ponderada(ctx_toy, solucao_construtivo_toy):
    av = ctx_toy["avaliador"]
    sol = solucao_construtivo_toy.solucao
    resultado = av.avaliar(sol)
    custos = custos_por_aula(sol, av.aula_por_id, resultado, av.pesos_soft)
    assert sum(custos.values()) == pytest.approx(resultado.objetivo)


def test_destrutivo_optativas_remove_violacao_real_antes_do_fallback():
    cursos = {c: Curso(c, 1, ["P" + c], 1, 1, 20, "S") for c in "AB"}
    ctx = contexto(
        cursos, turnos={"M": Turno("M", 0, 0)}, curriculos={"C": Curriculo("C", ["M"], [], ["A"])}
    )
    sol = Solucao()
    inserir(ctx, sol, h=2)
    inserir(ctx, sol, aula=1, h=3)
    assert not ctx.aulas[0].turnos_curriculos
    assert ctx.avaliador.avaliar(sol).soft_penalidades["optativas_turno"] == 1
    ids = optativas_turno_destroy(
        sol=sol,
        problema=ctx.problema,
        aula_por_id=ctx.avaliador.aula_por_id,
        avaliador=ctx.avaliador,
        k=2,
        rng=random.Random(0),
    )
    assert ids[0] == "A#1"
    assert len(set(ids)) == len(ids) == 2
    assert sol.total_alocadas() == 0


def test_sobrecarga_nao_inventa_turnos():
    ctx = contexto({"A": Curso("A", 1, ["P"], 2, 1, 20, "S")}, turnos={"U": Turno("U", 0, 5)})
    sol = Solucao()
    inserir(ctx, sol, h=0)
    inserir(ctx, sol, aula=1, h=5)
    assert ctx.avaliador.avaliar(sol).soft_penalidades["sobrecarga_professor"] == 0


def test_alocar_nao_sobrescreve_aula_sem_desalocar():
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    with pytest.raises(ValueError, match="já alocada"):
        inserir(ctx, sol, h=3)
    desalocar(sol, ctx.problema, ctx.aulas[0])
    conferir_indices(ctx, sol)


def test_componentes_soft_com_valores_calculados_manualmente():
    ctx = contexto(
        {"A": Curso("A", 1, ["P"], 3, 1, 20, "S")},
        dias=3,
        turnos={"U": Turno("U", 0, 5)},
        curriculos={"C": Curriculo("C", ["U"], ["A"], [])},
    )
    ctx.avaliador.pesos_soft = {
        "janelas_professor": 1, "optativas_turno": 1, "sobrecarga_professor": 1,
        "estabilidade_sala": 2,
        "estabilidade_horario": 3,
        "compactacao_curriculo": 5,
    }
    sol = Solucao()
    inserir(ctx, sol, aula=0, dia=0, h=0)
    inserir(ctx, sol, aula=1, dia=1, h=0, sala="r2")
    inserir(ctx, sol, aula=2, dia=2, h=2)
    av = ctx.avaliador.avaliar(sol)
    assert av.hard_ok
    assert av.soft_penalidades == {
        "estabilidade_sala": 1,
        "estabilidade_horario": 1,
        "compactacao_curriculo": 3,
        "janelas_professor": 0,
        "optativas_turno": 0,
        "sobrecarga_professor": 0,
    }
    assert av.objetivo == 20
    assert sum(
        custos_por_aula(sol, ctx.avaliador.aula_por_id, av, ctx.avaliador.pesos_soft).values()
    ) == pytest.approx(20)


def test_periodo_vago_e_sobrecarga_usam_unidades_distintas():
    ctx = contexto(
        {"A": Curso("A", 1, ["P"], 2, 1, 20, "S")},
        horarios=3,
        turnos={"M": Turno("M", 0, 0), "N": Turno("N", 2, 2)},
        curriculos={"C": Curriculo("C", ["M", "N"], ["A"], [])},
    )
    sol = Solucao()
    inserir(ctx, sol, h=0)
    inserir(ctx, sol, aula=1, h=2)
    av = ctx.avaliador.avaliar(sol)
    # Vago h=1 + duas isoladas curriculares + horário + sobrecarga = 5.
    assert av.hard_ok and av.objetivo == 5
    assert av.soft_penalidades["janelas_professor"] == 1
    assert av.soft_penalidades["sobrecarga_professor"] == 1
    assert sum(custos_por_aula(sol, ctx.avaliador.aula_por_id, av, ctx.pesos_soft).values()) == pytest.approx(5)


@pytest.mark.parametrize("profundidade,sucesso", [(1, False), (2, True)])
def test_explosao_cadeia_restaura_todo_estado_quando_nao_termina(profundidade, sucesso):
    ctx = contexto({c: Curso(c, 1, ["P"+c], 1, 1, 20, "S") for c in "ABC"})
    sol = Solucao()
    inserir(ctx, sol, aula=1, h=0)
    inserir(ctx, sol, aula=2, h=1)
    antigo = copy.deepcopy(sol)
    doms = {c+"#1": [Timeslot(Periodo(0, h), Recurso("SALA", "r", 50)) for h in hs]
            for c, hs in {"A": [0], "B": [0, 1], "C": [1, 2]}.items()}
    ok = tentar_explosao(ctx.aulas[0], ctx.avaliador.aula_por_id, sol, doms,
                         ctx.problema, random.Random(0), profundidade)
    assert ok is sucesso
    if sucesso:
        assert ctx.avaliador.checar_hard(sol)[0]
    else:
        assert sol == antigo
    conferir_indices(ctx, sol)


@pytest.mark.parametrize("nome", DESTROY_OPS_DISPONIVEIS)
def test_todos_destrutivos_preservam_fixas_e_indices(nome, ctx_toy, solucao_construtivo_toy):
    c, sol = ctx_toy, solucao_construtivo_toy.solucao
    original = copy.deepcopy(sol)
    ids = aplicar_destroy(nome, sol=sol, problema=c["problema"], aulas=c["aulas"],
                          aula_por_id=c["avaliador"].aula_por_id, doms=c["doms"],
                          avaliador=c["avaliador"], k=3, rng=random.Random(42))
    assert len(ids) == len(set(ids))
    assert set(ids) == original.alocacoes.keys() - sol.alocacoes.keys()
    for aula in c["aulas"]:
        if aula.eh_fixa:
            assert sol.alocacoes[aula.id_aula] == original.alocacoes[aula.id_aula]
    conferir_indices(SimpleNamespace(**c), sol)
    assert not [v for v in c["avaliador"].checar_hard(sol)[1]
                if not v.startswith("RF1: Aula não alocada:")]


def test_prioridade_random_do_reparo_dois_estagios_embaralha(monkeypatch):
    import timetable.solver.alns.ufes.algoritmo as modulo
    ctx = contexto({c: Curso(c, 1, ["P"+c], 1, 1, 20, "S") for c in "ABC"})
    visitadas = []
    class Rng:
        def choice(self, opcoes):
            return "random"
        def shuffle(self, aulas):
            aulas.reverse()
    def candidatos(**kwargs):
        visitadas.append(kwargs["aula"].id_aula)
        return []
    monkeypatch.setattr(modulo, "_listar_candidatos_viaveis", candidatos)
    modulo._repair_2stage(sol=Solucao(), problema=ctx.problema,
                          ids_aulas_a_reinserir=["A#1", "B#1", "C#1"],
                          aula_por_id=ctx.avaliador.aula_por_id, doms=ctx.doms,
                          avaliador=ctx.avaliador, cache=ctx.cache,
                          checar_regras_de_dominio=True, rng=Rng())
    assert visitadas == ["C#1", "B#1", "A#1"]
