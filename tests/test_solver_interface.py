"""
Testes da interface comum de solver (SOLVERS) e da montagem canonica
do pipeline (montar_contexto).

Verifica que:
  1. O registro SOLVERS expoe os tres adaptadores esperados.
  2. O adaptador "alns_proposto" reproduz o oraculo de regressao
     (FO best 5.0 na toy_UFES, seed 42, sob PYTHONHASHSEED=0) — ou seja,
     a camada de adaptacao nao altera a trajetoria do solver real.
  3. montar_contexto produz o mesmo pipeline que a fixture ctx_toy
     (mesmo numero de aulas e mesma FO do construtivo guloso seed 7).
"""
from __future__ import annotations

import copy
import os
import random
from pathlib import Path

import pytest

# ---- Oraculo (mesmos valores de tests/test_regressao_fo.py) ----------------
FO_CONSTRUTIVO_TOY_SEED7 = 26.0
FO_ALNS_BEST_TOY_SEED42_HASHSEED0 = 5.0
ITERS_ALNS_TOY_SEED42_HASHSEED0 = 151  # atualizado 2026-08-12 (seleção reativa padrão + k por fração; ver CHANGELOG)

# Parametros curtos do ALNS de regressao (identicos aos de test_regressao_fo).
ALNS_ITERS = 200
ALNS_MAX_SEM_MELHORIA = 80

INSTANCIA_TOY = Path(__file__).resolve().parent.parent / "data" / "instances" / "toy_UFES.ctt"

HASHSEED_FIXA = os.environ.get("PYTHONHASHSEED") == "0"


def _params_alns_regressao() -> dict:
    """
    Dict de parametros do "modo regressao": mesmas chaves repassadas por
    tests/test_regressao_fo.py (subconjunto de PARAMETROS_ALNS) + overrides
    deterministicos (sem cooling por tempo, sem normalizacao por tempo).

    O resfriamento vem de PARAMETROS_ALNS["resfriamento_modo"] (padrao
    "geometrico" desde 2026-08-12). NAO fixe aqui: se o padrao do projeto
    mudar, o oraculo tem de acusar.
    """
    from timetable.solver.config import PARAMETROS_ALNS

    chaves = [
        "fracao_destroy", "minimo_destroy", "temperatura_inicial",
        "taxa_resfriamento", "temperatura_minima", "penalidade_nao_alocada",
        "reaction_factor", "reward_best", "reward_improve", "reward_accept",
        "reward_reject", "peso_minimo", "worst_sample_size",
        "checar_regras_de_dominio", "destroy_limit_decrescente",
        "destroy_pct_inicial", "destroy_delta", "penalidade_adaptativa",
        "penalidade_alpha", "penalidade_p_max", "operador_referencia_tempo",
        "reheat_ativo", "reheat_iters", "reheat_psi", "usar_scores_kiefer",
        "sigma1", "sigma2", "sigma3", "repair_k_regret",
        "repair_noise_insercao", "repair_p_max_noise",
        "repair_noise_prioridade",
        # Adicionados em 2026-08-12 (seleção reativa como padrão; resfriamento):
        "selecao_operador", "selecao_reativa_b", "selecao_reativa_delta",
        "resfriamento_modo",
    ]
    params = {k: PARAMETROS_ALNS[k] for k in chaves}
    params.update(
        iters=ALNS_ITERS,
        max_iters_sem_melhoria=ALNS_MAX_SEM_MELHORIA,
        tempo_max_s=None,                  # modo regressao: parada so por iters
        normalizar_pesos_por_tempo=False,  # modo regressao: sem pesos por tempo
        debug=False,
    )
    return params


def test_registro_solvers_contem_os_adaptadores_ativos():
    """
    O registro SOLVERS expoe os adaptadores ATIVOS em producao.

    Desvinculados em 2026-08-12: ``alns_sbpo`` e ``tabu`` sairam do registro
    enquanto a campanha de sintonia do ALNS proposto esta em andamento. Os
    adaptadores continuam definidos em solver/base.py — o teste seguinte
    garante que eles nao voltaram por acidente.
    """
    from timetable.solver.base import SOLVERS

    assert "alns_proposto" in SOLVERS, (
        f"registro SOLVERS incompleto; chaves presentes: {sorted(SOLVERS)}"
    )
    for nome, fn in SOLVERS.items():
        assert callable(fn), f"SOLVERS[{nome!r}] nao e chamavel"


def test_solvers_desvinculados_permanecem_fora_do_registro():
    """
    Guarda de regressao da decisao de 2026-08-12.

    Se este teste falhar, um solver desvinculado voltou ao registro: ou foi
    reativacao intencional (entao atualize/remova este teste) ou um merge o
    trouxe de volta sem querer.

    Verifica tambem que os adaptadores continuam DEFINIDOS — desvincular nao
    e o mesmo que apagar, e o codigo precisa seguir disponivel para reativacao.
    """
    from timetable.solver import base

    for chave, adaptador in (
        ("alns_sbpo", "solver_alns_sbpo"),
        ("tabu", "solver_tabu"),
    ):
        assert chave not in base.SOLVERS, (
            f"{chave!r} voltou ao registro SOLVERS; ver o bloco 'Solvers "
            "desvinculados da producao' em timetable/solver/base.py."
        )
        assert callable(getattr(base, adaptador)), (
            f"o adaptador {adaptador} deveria continuar definido (desvinculado "
            "nao e o mesmo que apagado)."
        )


def test_resfriamento_padrao_e_geometrico():
    """
    Guarda da decisao de 2026-08-12 (ver CHANGELOG).

    A versao-base da dissertacao usa resfriamento GEOMETRICO, fiel ao
    pseudocodigo aprovado com a orientacao. A cooling rate adaptativa de
    Kiefer/Lewis-Thompson continua implementada, mas so deve rodar sob
    ``resfriamento_modo="adaptativo"``.

    Se este teste falhar, o padrao mudou: ou foi decisao intencional (entao
    atualize o pseudocodigo e o CHANGELOG junto) ou e regressao.
    """
    import inspect

    from timetable.solver.alns import _cooling_rate_iteracao, alns_search
    from timetable.solver.config import PARAMETROS_ALNS

    assert PARAMETROS_ALNS["resfriamento_modo"] == "geometrico", (
        "o padrao do projeto deve ser 'geometrico' (pseudocodigo aprovado); "
        f"encontrado: {PARAMETROS_ALNS['resfriamento_modo']!r}"
    )
    assert inspect.signature(alns_search).parameters["resfriamento_modo"].default == (
        "geometrico"
    ), "o default da assinatura de alns_search divergiu de PARAMETROS_ALNS"

    # A alternativa continua disponivel para a etapa de melhorias.
    assert callable(_cooling_rate_iteracao), (
        "_cooling_rate_iteracao foi removida; ela e a melhoria futura "
        "documentada no CHANGELOG (2026-08-12)."
    )


def test_razao_declinio_deriva_cronograma_do_orcamento(ctx_toy, solucao_construtivo_toy):
    """
    Guarda da decisao D9 (2026-09-02, ver CHANGELOG).

    `razao_declinio` (rho = T_final/T_0) substitui `taxa_resfriamento` e
    `temperatura_minima` no espaco de busca do irace. Os dois passam a ser
    DERIVADOS de rho e do orcamento em iteracoes I:

        T_min = rho * T_0            beta = rho^(1/I)

    Este teste verifica a ARITMETICA da derivacao contra o cronograma
    efetivamente registrado na execucao, nao apenas a presenca do parametro.
    Se falhar, ou a formula mudou (atualize parameters.txt, o pseudocodigo e o
    CHANGELOG junto) ou e regressao.
    """
    import math
    import random

    from timetable.solver.alns import alns_search

    rho, iters = 0.02, 40

    res = alns_search(
        sol=solucao_construtivo_toy.solucao,
        problema=ctx_toy["problema"],
        aulas=ctx_toy["aulas"],
        doms=ctx_toy["doms"],
        avaliador=ctx_toy["avaliador"],
        cache=ctx_toy["cache"],
        rng=random.Random(42),
        iters=iters,
        temperatura_inicial_modo="auto",
        fracao_piora_inicial=0.05,
        razao_declinio=rho,
        # Valores absolutos que a derivacao DEVE ignorar: se algum deles
        # aparecer no cronograma efetivo, a derivacao nao esta sendo aplicada.
        taxa_resfriamento=0.5,
        temperatura_minima=999.0,
        max_iters_sem_melhoria=iters + 1,
    )

    cron = res.cronograma_efetivo
    assert cron["derivado"] is True
    assert cron["razao_declinio"] == pytest.approx(rho)
    assert cron["iters_orcamento"] == iters

    t0 = cron["temperatura_inicial"]
    assert cron["taxa_resfriamento"] == pytest.approx(rho ** (1.0 / iters))
    assert cron["temperatura_minima"] == pytest.approx(rho * t0)

    # O valor absoluto passado foi ignorado, e nao apenas coincidentemente
    # igual ao derivado.
    assert cron["taxa_resfriamento"] != pytest.approx(0.5)
    assert cron["temperatura_minima"] != pytest.approx(999.0)

    # T_0 confere com Kirkpatrick generalizado sobre a FO inicial.
    f0 = res.avaliacao_inicial.objetivo
    assert t0 == pytest.approx(-0.05 * f0 / math.log(0.5), rel=1e-6)

    # A propriedade que motivou a decisao: aplicada I vezes, a taxa leva a
    # temperatura EXATAMENTE ao piso ao fim do orcamento.
    assert t0 * cron["taxa_resfriamento"] ** iters == pytest.approx(
        cron["temperatura_minima"], rel=1e-9
    )


def test_razao_declinio_none_preserva_esquema_absoluto(ctx_toy, solucao_construtivo_toy):
    """
    Contrapartida do teste anterior: `razao_declinio=None` (o default de
    PARAMETROS_ALNS, porque em producao o corte pode vir de tempo_max_s antes
    de iters) NAO deriva nada e mantem os valores absolutos da configuracao.
    """
    import random

    from timetable.solver.alns import alns_search
    from timetable.solver.config import PARAMETROS_ALNS

    assert PARAMETROS_ALNS["razao_declinio"] is None, (
        "o default do projeto deve ser None: a derivacao pressupoe orcamento "
        "em iteracoes, e em producao o orcamento e tempo. Ver config.py."
    )

    res = alns_search(
        sol=solucao_construtivo_toy.solucao,
        problema=ctx_toy["problema"],
        aulas=ctx_toy["aulas"],
        doms=ctx_toy["doms"],
        avaliador=ctx_toy["avaliador"],
        cache=ctx_toy["cache"],
        rng=random.Random(42),
        iters=40,
        razao_declinio=None,
        taxa_resfriamento=0.93,
        temperatura_minima=0.07,
        max_iters_sem_melhoria=41,
    )

    cron = res.cronograma_efetivo
    assert cron["derivado"] is False
    assert cron["taxa_resfriamento"] == pytest.approx(0.93)
    assert cron["temperatura_minima"] == pytest.approx(0.07)


def test_razao_declinio_rejeita_dominio_invalido(ctx_toy, solucao_construtivo_toy):
    """
    rho e uma FRACAO de T_0, logo tem de estar em (0, 1), e a derivacao de beta
    exige orcamento em iteracoes. Falhar alto e melhor que sintonizar um
    cronograma silenciosamente sem sentido: rho >= 1 nunca esfria e rho <= 0 nao
    tem logaritmo.
    """
    import random

    from timetable.solver.alns import alns_search

    comum = dict(
        sol=solucao_construtivo_toy.solucao,
        problema=ctx_toy["problema"],
        aulas=ctx_toy["aulas"],
        doms=ctx_toy["doms"],
        avaliador=ctx_toy["avaliador"],
        cache=ctx_toy["cache"],
    )

    for invalido in (0.0, 1.0, 1.5, -0.1):
        with pytest.raises(ValueError, match="razao_declinio"):
            alns_search(rng=random.Random(1), iters=10, razao_declinio=invalido, **comum)

    with pytest.raises(ValueError, match=r"iters > 0"):
        alns_search(rng=random.Random(1), iters=0, razao_declinio=0.05, **comum)


def test_espaco_irace_nao_declara_cronograma_absoluto():
    """
    Guarda estrutural da D9 sobre o espaco de busca do irace.

    `taxa_resfriamento` e `temperatura_minima` NAO podem voltar ao
    parameters.txt: sao derivados em tempo de execucao, e declara-los ao irace
    faria o racing sintonizar valores que o alns.py sobrescreve, gastando
    orcamento em parametro inerte. O default.txt precisa ter exatamente as
    mesmas colunas (a checagem de ordem e de NA esta no
    tuning/irace/bin/smoke_test.py).
    """
    raiz = Path(__file__).resolve().parent.parent
    cenario = raiz / "tuning" / "irace" / "scenarios" / "alns_proposto"

    def declaracoes(caminho: Path) -> list[str]:
        nomes = []
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            if not linha.strip() or linha.lstrip().startswith(("#", "[")):
                continue
            if '"' not in linha:
                continue
            nomes.append(linha.split()[0])
        return nomes

    params = declaracoes(cenario / "parameters.txt")

    assert "razao_declinio" in params, (
        "razao_declinio saiu do espaco de busca; e o parametro do cronograma "
        "da campanha (decisao D9)."
    )
    for proibido in ("taxa_resfriamento", "temperatura_minima"):
        assert proibido not in params, (
            f"{proibido} voltou ao parameters.txt. Ele e DERIVADO de "
            "razao_declinio no alns.py; sintoniza-lo seria orcamento gasto em "
            "parametro que a execucao sobrescreve. Ver CHANGELOG (D9)."
        )

    linhas = [
        l
        for l in (cenario / "default.txt").read_text(encoding="utf-8").splitlines()
        if l.strip() and not l.lstrip().startswith("#")
    ]
    assert linhas, "default.txt sem linha de colunas"
    assert linhas[0].split() == params, (
        "as colunas do default.txt divergem das declaracoes do parameters.txt "
        "em nome ou ordem: o irace comecaria a corrida com uma baseline que "
        "nao existe no espaco."
    )


def test_selecao_reativa_registra_fo_penalizada():
    """
    Guarda da decisao de 2026-08-12 (item 4 da auditoria; ver CHANGELOG).

    A selecao reativa deve creditar aos operadores a MESMA f que o SA usa para
    aceitar/rejeitar: ``f(s') = softs + penalidade por aula nao alocada``.
    Registrar so a FO soft premiava o operador que FALHAVA — solucao com aulas
    fora tem menos violacoes soft e, portanto, FO soft menor.

    O oraculo de regressao NAO pega esta mudanca (na toy_UFES toda candidata e
    completa, entao f == FO soft e a trajetoria e identica). Por isso este
    teste verifica o contrato diretamente, numa situacao com aulas fora.
    """
    import inspect

    from timetable.solver import alns as A

    # A FO penalizada e sempre >= a FO soft; com aulas nao alocadas, e maior.
    # Verificamos que _pontuacao_aceitacao (o valor que passou a ser
    # registrado) de fato incorpora a penalidade.
    class _AvalFake:
        objetivo = 100.0

    class _SolFake:
        def total_alocadas(self):
            return 8  # 2 aulas fora de 10

    score = A._pontuacao_aceitacao(
        avaliacao=_AvalFake(),
        sol=_SolFake(),
        total_aulas=10,
        penalidade_nao_alocada=1000.0,
    )
    assert score == pytest.approx(100.0 + 2 * 1000.0), (
        "_pontuacao_aceitacao deve somar penalidade x nao_alocadas a FO soft"
    )
    assert score > _AvalFake.objetivo, (
        "com aulas nao alocadas, f(s') tem de ser maior que a FO soft — e f(s') "
        "e o que a selecao reativa registra desde 2026-08-12"
    )

    # E o laco deve registrar `score_candidata`, nao `aval_candidata.objetivo`.
    fonte = inspect.getsource(A.alns_search)
    assert "sel_reativa_d.registrar(operador_destroy.nome_operador, score_candidata)" in fonte, (
        "a selecao reativa voltou a registrar a FO soft pura; ver o bloco "
        "'Selecao reativa — Registrar' em timetable/solver/alns.py"
    )
    assert "registrar(operador_repair.nome_operador, aval_candidata.objetivo)" not in fonte, (
        "o reparo voltou a ser creditado com a FO soft pura"
    )


def test_penalidade_constante_e_domina_a_fo_soft():
    """
    Guarda da decisao de 2026-08-12 (item 5 da auditoria; ver CHANGELOG).

    A versao-base usa penalidade CONSTANTE por aula nao alocada, como no
    pseudocodigo. A penalidade adaptativa (Kiefer Sec. 3.1.5) continua
    implementada, mas desligada: no orcamento deste projeto ela nao se move
    (alpha=1.001 exige milhares de aceites inviaveis) e produzia solucoes
    finais INCOMPLETAS.

    O oraculo de regressao NAO pega esta mudanca (na toy_UFES nenhuma
    candidata tem aula fora, entao a penalidade nunca entra na conta).
    """
    from timetable.solver.alns_features import PenalidadeInviabAdaptativa
    from timetable.solver.config import PARAMETROS_ALNS

    assert PARAMETROS_ALNS["penalidade_adaptativa"] is False, (
        "a penalidade adaptativa voltou a ser o padrao; ver o bloco "
        "'penalidade_adaptativa' em timetable/solver/config.py"
    )

    # A penalidade constante tem de DOMINAR a FO soft, para garantir
    # ordenacao lexicografica: grade completa sempre vence grade incompleta.
    # FO soft observada nas instancias do projeto: ~5 (toy) a ~1600 (ALG).
    assert PARAMETROS_ALNS["penalidade_nao_alocada"] >= 1000.0, (
        "penalidade por aula nao alocada baixa demais: uma grade incompleta "
        "pode ficar com f menor que uma completa"
    )

    # A alternativa continua disponivel para a etapa de melhorias.
    assert PenalidadeInviabAdaptativa is not None


def test_features_kiefer_optin_desligadas_na_versao_base():
    """
    Guarda do conjunto de decisoes de 2026-08-12 (ver CHANGELOG).

    A versao-base da dissertacao segue o pseudocodigo aprovado, que NAO inclui
    as features adaptativas de Kiefer et al. (2017). Todas continuam
    implementadas e ativaveis — sao o material do capitulo de melhorias — mas
    nenhuma pode estar LIGADA por padrao.

    O reheat merece nota: mesmo quando estava `True`, nunca disparava
    (`reheat_iters=1500` > `max_iters_sem_melhoria=500`). Codigo e pseudocodigo
    concordavam por acidente; agora concordam por decisao.
    """
    from timetable.solver.config import PARAMETROS_ALNS

    desligadas = {
        "reheat_ativo": "reheat (Kiefer Sec. 3.1.4) — omitido no pseudocodigo",
        "penalidade_adaptativa": "penalidade adaptativa (Sec. 3.1.5) — f e fixa no pseudocodigo",
        "destroy_limit_decrescente": "destroy limit decrescente (Sec. 3.1.3) — k e fracao de |s|",
    }
    ligadas_indevidamente = [
        f"{chave} ({motivo})"
        for chave, motivo in desligadas.items()
        if PARAMETROS_ALNS[chave]
    ]
    assert not ligadas_indevidamente, (
        "features opt-in de Kiefer ligadas na versao-base: "
        + "; ".join(ligadas_indevidamente)
        + ". Ver docs/divergencias_codigo_vs_pseudocodigo.md."
    )

    assert PARAMETROS_ALNS["resfriamento_modo"] == "geometrico"

    # Se o reheat for reativado como melhoria, o gatilho precisa caber na
    # busca — senao ele nunca dispara (era o caso ate 2026-08-12).
    if PARAMETROS_ALNS["reheat_ativo"]:
        limite = PARAMETROS_ALNS["max_iters_sem_melhoria"]
        assert limite is None or PARAMETROS_ALNS["reheat_iters"] < limite, (
            f"reheat_iters={PARAMETROS_ALNS['reheat_iters']} >= "
            f"max_iters_sem_melhoria={limite}: a busca para antes do gatilho e "
            "o reheat nunca dispara"
        )


def test_adaptadores_desvinculados_ainda_importam():
    """
    Os imports tardios dos adaptadores desvinculados continuam resolviveis.

    Sem isto, um rename em tabu_search.py/alns_sbpo.py so quebraria na hora da
    reativacao — meses depois, sem contexto.
    """
    from timetable.solver.alns_sbpo import alns_sbpo_search
    from timetable.solver.ruin_recriate import RuinRecriateConfig
    from timetable.solver.tabu_search import tabu_search

    assert callable(alns_sbpo_search)
    assert callable(tabu_search)
    assert RuinRecriateConfig is not None


def test_montar_contexto_bate_com_fixture(ctx_toy):
    """montar_contexto reproduz a montagem manual da fixture ctx_toy."""
    from timetable.experiments.pipeline import montar_contexto
    from timetable.solver.construtivo import (
        construir_solucao_guloso_restricao_mrv_lcv,
    )

    ctx = montar_contexto(INSTANCIA_TOY, variante_janelas="v3")

    assert len(ctx.aulas) == len(ctx_toy["aulas"]), (
        "montar_contexto expandiu um numero de aulas diferente da fixture"
    )

    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=ctx.problema,
        aulas=ctx.aulas,
        doms=ctx.doms,
        cache=ctx.cache,
        avaliador=ctx.avaliador,
        rng=random.Random(7),
    )
    res = ctx.avaliador.avaliar(resc.solucao)
    assert res.objetivo == pytest.approx(FO_CONSTRUTIVO_TOY_SEED7)


@pytest.mark.skipif(
    not HASHSEED_FIXA,
    reason="regressao bit-a-bit exige PYTHONHASHSEED=0 (ex.: PYTHONHASHSEED=0 pytest)",
)
def test_adaptador_alns_proposto_reproduz_oraculo():
    """
    Rodar o ALNS proposto VIA ADAPTADOR (SOLVERS['alns_proposto']) com os
    parametros de regressao reproduz o oraculo bit-a-bit — a interface
    comum nao pode alterar a trajetoria do solver real.
    """
    from timetable.experiments.pipeline import montar_contexto
    from timetable.solver.base import SOLVERS
    from timetable.solver.construtivo import (
        construir_solucao_guloso_restricao_mrv_lcv,
    )

    ctx = montar_contexto(INSTANCIA_TOY, variante_janelas="v3")
    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=ctx.problema,
        aulas=ctx.aulas,
        doms=ctx.doms,
        cache=ctx.cache,
        avaliador=ctx.avaliador,
        rng=random.Random(7),
    )

    resultado = SOLVERS["alns_proposto"](
        copy.deepcopy(resc.solucao),
        ctx,
        params=_params_alns_regressao(),
        rng=random.Random(42),
    )

    assert resultado.nome_solver == "alns_proposto"
    assert resultado.avaliacao_best.objetivo == pytest.approx(
        FO_ALNS_BEST_TOY_SEED42_HASHSEED0
    )
    assert resultado.iteracoes == ITERS_ALNS_TOY_SEED42_HASHSEED0
    # O resultado bruto (ResultadoALNS) segue disponivel para exportadores.
    assert resultado.resultado_bruto is not None
    assert resultado.resultado_bruto.avaliacao_best_global.objetivo == pytest.approx(
        FO_ALNS_BEST_TOY_SEED42_HASHSEED0
    )
