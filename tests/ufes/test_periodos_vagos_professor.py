"""Contrato aprovado: uma unidade por período vazio interno, por professor/dia."""

import copy
import random

import pytest

from tests.apoio.ufes import contexto, inserir
from timetable.experiments.artefatos import comparar_estados, estado_solucao
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.evaluation.atribuicao import custos_por_aula
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.evaluation.incremental import InsercaoIncremental
from timetable.problems.ufes.evaluation.periodos_vagos_professor import periodos_vagos_professor
from timetable.problems.ufes.models.problema import AulaFixa, Curso
from timetable.problems.ufes.referencia_institucional import detalhar_penalidades
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.alns.ufes.destrutivos import janelas_professor_destroy

pytestmark = pytest.mark.rapido


def montar(horarios):
    ctx = contexto({"A": Curso("A", 1, ["PA"], max(1, len(horarios)), 0, 20, "S")},
                   horarios=7)
    ctx.avaliador.pesos_soft = {k: 50 if k == "janelas_professor" else 0
                               for k in ctx.avaliador.pesos_soft}
    sol = Solucao()
    for i, h in enumerate(horarios):
        inserir(ctx, sol, aula=i, h=h)
    return ctx, sol


@pytest.mark.parametrize("horarios,vazios", [
    ([], []), ([3], []), ([0, 1], []), ([0, 2], [1]),
    ([0, 1, 3, 5], [2, 4]), ([0, 3, 4, 6], [1, 2, 5]),
    ([0, 1, 4, 5], [2, 3]), ([0, 5], [1, 2, 3, 4]),
    ([0, 6], [1, 2, 3, 4, 5]), ([1, 2, 3], []),
])
def test_exemplos_institucionais_e_detalhes(horarios, vazios):
    ctx, sol = montar(horarios)
    av = ctx.avaliador.avaliar(sol)
    assert av.soft_penalidades["janelas_professor"] == len(vazios)
    assert av.objetivo == 50 * len(vazios)
    if horarios:
        det = av.soft_detalhes["janelas_professor"]["por_professor"]["PA"]["dias"][0]
        assert det["periodos_vagos"] == vazios
        assert det["gaps"] == len(vazios)
        assert sum(i["quantidade"] for i in det["intervalos"]) == len(vazios)
        assert "isoladas" not in det
    assert av.soft_detalhes["janelas_professor"]["metrica"] == "periodos_vagos"


@pytest.mark.parametrize("mascara", range(128))
def test_todos_subconjuntos_do_dia_e_deltas(mascara):
    hs = [h for h in range(7) if mascara & (1 << h)]
    # Define aulas ainda pendentes para sondar cada posição vazia.
    ctx = contexto({"A": Curso("A", 1, ["PA"], 8, 0, 20, "S")}, horarios=7)
    sol = Solucao()
    for i, h in enumerate(hs):
        inserir(ctx, sol, aula=i, h=h)
    vazios = set(range(min(hs), max(hs) + 1)) - set(hs) if hs else set()
    assert periodos_vagos_professor(sol, {}, 2).penalidade == len(vazios)
    inc = InsercaoIncremental(ctx.avaliador)
    aula = ctx.aulas[len(hs)]
    for d in range(2):
        for h in range(7):
            if d == 0 and h in hs:
                continue
            periodo, recurso = Periodo(d, h), Recurso("SALA", "r", 50)
            antes = copy.deepcopy(sol)
            previsto = inc.penalidades_insercao(sol, aula, periodo, recurso, "PA")
            fo = inc.objetivo_insercao(sol, aula, periodo, recurso, "PA")
            assert sol == antes
            alocar(sol, ctx.problema, aula, periodo, recurso, "PA")
            av = ctx.avaliador.avaliar(sol)
            assert previsto == av.soft_penalidades and fo == av.objetivo
            desalocar(sol, ctx.problema, aula)
            assert sol == antes


def test_contagem_nao_mistura_dias_professores_e_ordem():
    ctx = contexto({c: Curso(c, 1, [c], 1, 0, 20, "S") for c in "AB"}, horarios=7)
    sol = Solucao()
    inserir(ctx, sol, aula=0)
    inserir(ctx, sol, aula=1, h=6)
    assert periodos_vagos_professor(sol, {}, 2).penalidade == 0
    ctx, sol = montar([0, 6])
    al = sol.alocacoes["A#2"]
    desalocar(sol, ctx.problema, ctx.aulas[1])
    alocar(sol, ctx.problema, ctx.aulas[1], Periodo(1, 6), al.recurso, al.professor)
    assert periodos_vagos_professor(sol, {}, 2).penalidade == 0
    ctx, sol = montar([0, 1, 3, 5])
    outra = copy.deepcopy(sol)
    outra.alocacoes = dict(reversed(list(sol.alocacoes.items())))
    assert ctx.avaliador.avaliar(sol) == ctx.avaliador.avaliar(outra)


def test_atribuicao_intervalos_eventos_e_resolucao():
    ctx, sol = montar([0, 3, 4, 6])
    antes = estado_solucao(sol, ctx)
    av = ctx.avaliador.avaliar(sol)
    assert custos_por_aula(sol, ctx.avaliador.aula_por_id, av, ctx.avaliador.pesos_soft) == {
        "A#1": 50, "A#2": 50, "A#3": 25, "A#4": 25,
    }
    eventos = [e for e in detalhar_penalidades(av, ctx.avaliador.pesos_soft)
               if e["componente"] == "janelas_professor"]
    assert sum(e["penalidade"] for e in eventos) == 3
    for aula in ctx.aulas:
        desalocar(sol, ctx.problema, aula)
    for i, h in enumerate([0, 1, 2, 3]):
        inserir(ctx, sol, aula=i, h=h)
    depois = estado_solucao(sol, ctx)
    comp = comparar_estados(antes, depois)
    assert comp["reducao_fo"] == 150
    assert depois["avaliacao"]["objetivo"] == 0
    resolvidas = [e for e in comp["ocorrencias_resolvidas"]
                  if e["componente"] == "janelas_professor"]
    assert {e["horario"] for e in resolvidas} == {1, 2, 5}
    assert all(e["tipo"] == "periodos_vagos" for e in resolvidas)


def test_configuracao_e_excel_descrevem_nova_metrica(tmp_path):
    from openpyxl import Workbook

    from timetable.experiments.config_io import carregar_config_experimento
    from timetable.visualization.analise_fo_xlsx import escrever_aba_analise_fo

    assert carregar_config_experimento(None)["execucao"]["variantes_janelas"] == ["periodos_vagos"]
    config = tmp_path / "antiga.toml"
    config.write_text('[execucao]\nvariantes_janelas = ["v3"]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="periodos_vagos"):
        carregar_config_experimento(config)
    ctx, sol = montar([0, 3, 4, 6])
    wb = Workbook()
    escrever_aba_analise_fo(wb.active, res=ctx.avaliador.avaliar(sol),
                          pesos_soft=ctx.avaliador.pesos_soft, nome_construtivo="teste")
    rows = list(wb.active.values)
    assert any(row[0] == "Períodos vagos entre aulas do professor" for row in rows)
    assert any(row[0] == "PA" and row[3] == "1, 2, 5" and row[4] == "3" for row in rows)
    wb.close()


def test_v3_nao_e_reinterpretada_como_formula_nova():
    ctx, _ = montar([0])
    with pytest.raises(ValueError, match="desconhecida"):
        Avaliador(ctx.problema, ctx.aulas, variante_janelas="v3")


def test_destroy_prioriza_dia_com_lacuna_e_preserva_extrema_fixa():
    ctx = contexto({"A": Curso("A", 1, ["PA"], 4, 0, 20, "S")}, horarios=7,
                   fixas=[AulaFixa("A", 1, 0, "r")])
    sol = Solucao()
    for i, (d, h) in enumerate([(1, 0), (0, 0), (0, 1), (1, 6)]):
        inserir(ctx, sol, aula=i, dia=d, h=h)
    ids = janelas_professor_destroy(sol=sol, problema=ctx.problema,
                                   aula_por_id=ctx.avaliador.aula_por_id,
                                   avaliador=ctx.avaliador, k=1, rng=random.Random(42))
    assert ids == ["A#4"]
    assert "A#1" in sol.alocacoes
