"""Estudo dos construtivos UFES: execução retomável, equivalência com a etapa de construção e estatística."""

import csv
import json

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import estudo_construtivos as estudo
from timetable.experiments.construcao import CONSTRUTIVOS, preparar_construtivos
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.integracao

CODIGO = {"tipo": "teste", "commit": "0" * 40}
AMBIENTE = {"maquina": "teste", "python": "3.11", "processador": "x", "cpu_logicas": 1}


def _linhas(pasta):
    with (pasta / estudo.NOME_CSV).open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def test_estudo_retoma_sem_duplicar_e_reproduz_a_etapa_de_construcao(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    pasta = tmp_path / "estudo"
    args = (pasta, RAIZ, ["toy_UFES"], [1001, 1002], 42, CODIGO, AMBIENTE)
    estudo.executar(*args, progresso=lambda m: None)
    primeira = _linhas(pasta)
    assert len(primeira) == 3 * len(CONSTRUTIVOS)
    assert {(r["semente"], r["construtivo"]) for r in primeira} == {
        (str(s), c) for s in (42, 1001, 1002) for c in CONSTRUTIVOS}
    # A posição gira com a semente.
    assert {r["posicao"] for r in primeira if r["construtivo"] == "aleatorio"} != {"2"}
    assert len(listar_registros(pasta / "resultados")) == 12
    registro = ler_registro(pasta / primeira[0]["registro"])
    assert registro["depois"]["avaliacao"]["objetivo"] == float(primeira[0]["fo"])
    assert registro["depois"]["solucao"]["alocacoes"]

    # Retomada: interrupção no meio de uma linha é descartada e refeita, sem duplicar.
    conteudo = (pasta / estudo.NOME_CSV).read_bytes()
    corte = conteudo.rstrip(b"\n").rfind(b"\n") + 10
    (pasta / estudo.NOME_CSV).write_bytes(conteudo[:corte])
    with monkeypatch.context() as m:
        m.setattr(estudo, "_uma_execucao", lambda *a: pytest.fail("Reexecutou o cache"))
        estudo.executar(*args, progresso=lambda m: None)
    segunda = _linhas(pasta)
    assert len(segunda) == len(primeira)

    def sem_tempo(linhas):
        return sorted(str({k: v for k, v in r.items() if not k.startswith("tempo_")})
                      for r in linhas)

    assert sem_tempo(segunda) == sem_tempo(primeira)

    # A semente 42 dá o mesmo resultado da etapa oficial de construção.
    ctx = montar_contexto(str(RAIZ / "data/instances/ufes/toy_UFES.ctt"))
    oficial = preparar_construtivos(ctx, RAIZ / "data/instances/ufes/toy_UFES.ctt",
                                    tmp_path / "melhor.json", seed=42)
    for r in segunda:
        if r["semente"] == "42":
            esperado = oficial["resultados_construtivos"][r["construtivo"]]
            assert float(r["fo"]) == pytest.approx(esperado["objetivo"])
            assert (r["factivel"] == "True") == esperado["hard_ok"]

    resultado = estudo.resumir(pasta)
    assert len(resultado["resumo"]) == len(CONSTRUTIVOS)
    assert all(r["execucoes"] == 2 for r in resultado["resumo"])
    assert resultado["completo"]
    assert all(r["n_pares"] == 2 for r in resultado["comparacoes"])
    assert all(1 <= r["posto_medio"] <= 4 for r in resultado["resumo"])
    assert (pasta / "resumo.md").read_text(encoding="utf-8").startswith("# Estudo dos construtivos")

    # Uma matriz incompleta tem estatísticas descritivas, mas não testes de escolha.
    dados = (pasta / estudo.NOME_CSV).read_text(encoding="utf-8").splitlines()
    (pasta / estudo.NOME_CSV).write_text("\n".join(dados[:-1]) + "\n", encoding="utf-8")
    parcial = estudo.resumir(pasta)
    assert not parcial["completo"] and parcial["comparacoes"] == []
    assert parcial["friedman"] == {}
    assert "PARCIAL" in (pasta / "resumo.md").read_text(encoding="utf-8")

    # Duplicatas não podem passar por uma matriz completa.
    (pasta / estudo.NOME_CSV).write_text(
        "\n".join(dados[:-1] + [dados[-2]]) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicada"):
        estudo.resumir(pasta)


def test_retomada_recusa_outra_configuracao(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    pasta = tmp_path / "estudo"
    estudo.executar(pasta, RAIZ, ["toy_UFES"], [1001], None, CODIGO, AMBIENTE,
                    progresso=lambda m: None)
    with pytest.raises(ValueError, match="Retomada recusada"):
        estudo.executar(pasta, RAIZ, ["toy_UFES"], [1001, 1002], None, CODIGO, AMBIENTE,
                        progresso=lambda m: None)
    with pytest.raises(ValueError, match="ambiente.maquina"):
        estudo.executar(pasta, RAIZ, ["toy_UFES"], [1001], None, CODIGO,
                        {**AMBIENTE, "maquina": "outra"}, progresso=lambda m: None)


def test_exige_pythonhashseed(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTHONHASHSEED", "1")
    with pytest.raises(RuntimeError, match="PYTHONHASHSEED"):
        estudo.executar(tmp_path, RAIZ, ["toy_UFES"], [1], None, CODIGO, AMBIENTE)


@pytest.mark.parametrize("valores, esperado", [
    ([3, 1, 2], [3.0, 1.0, 2.0]),
    ([1, 1, 2], [1.5, 1.5, 3.0]),
    ([(0, 0, 5.0), (1, 2, 1.0), (0, 0, 5.0)], [1.5, 3.0, 1.5]),
])
def test_postos_com_empates(valores, esperado):
    assert estudo.postos(valores) == esperado


def test_mann_whitney_a12_e_simetria():
    melhor, pior = [1, 2, 3, 4], [5, 6, 7, 8]
    ab, ba = estudo.mann_whitney(melhor, pior), estudo.mann_whitney(pior, melhor)
    assert ab["a12"] == 1.0 and ba["a12"] == 0.0
    assert ab["p"] == pytest.approx(ba["p"])
    assert estudo.mann_whitney([1, 1], [1, 1]) == {"u": 2.0, "z": 0.0, "p": 1.0, "a12": 0.5}


def test_holm():
    assert estudo.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_friedman_exato_em_caso_extremo():
    # Quatro blocos com a mesma ordem total: p exato = 4!/4!^4 = 1/13824 para a estatística máxima.
    blocos = [[1, 2, 3, 4]] * 4
    f = estudo.friedman(blocos)
    assert f["metodo"].startswith("exato")
    assert f["estatistica"] == pytest.approx(12.0)
    assert f["p"] == pytest.approx(24 / 24 ** 4)
    assert f["posto_medio"] == [1.0, 2.0, 3.0, 4.0]


def test_conferir_padrao_sem_executar(capsys, monkeypatch):
    monkeypatch.setattr(estudo, "executar", lambda *a, **k: pytest.fail("Executou construção"))
    estudo.main(["--conferir"])
    plano = json.loads(capsys.readouterr().out)
    assert plano["execucoes"] == 2400
    assert plano["sementes"] == list(range(1001, 1101))
    assert plano["semente_referencia"] is None
    assert plano["instancias"] == [n for n, p in estudo.particoes(RAIZ).items() if p == "treino"]
    # 100 sementes consecutivas equilibram as quatro posições de execução.
    for c in CONSTRUTIVOS:
        assert [sum(estudo.ordem_construtivos(s).index(c) == i for s in plano["sementes"])
                for i in range(4)] == [25, 25, 25, 25]


def test_cli_recusa_instancia_reservada(capsys):
    with pytest.raises(SystemExit):
        estudo.main(["--conferir", "--instancias", "VIX_20261"])
    assert "somente instâncias únicas de treino" in capsys.readouterr().err


def test_referencia_nao_se_sobrepoe_a_amostra():
    with pytest.raises(ValueError, match="referência"):
        estudo.validar_amostra(RAIZ, ["ALG_20232"], [42, 43], 42)


def test_sinais_pareados_por_semente_e_empates():
    a = {s: (0, 0, 1) for s in range(7)}
    b = {s: (0, 0, 2) for s in reversed(range(7))}
    b[0] = a[0]
    r = estudo.sinais_pareados(a, b)
    assert r["vitorias_a"] == 6 and r["vitorias_b"] == 0 and r["empates"] == 1
    assert r["p"] == pytest.approx(2 / 2**6)
    assert estudo.sinais_pareados(b, a)["p"] == r["p"]
    assert estudo.sinais_pareados(a, a)["p"] == 1
    with pytest.raises(ValueError, match="mesmas sementes"):
        estudo.sinais_pareados(a, {1: (0, 0, 2)})


def test_wilcoxon_fo_exato_com_empates_zeros_e_faltantes():
    a = {s: {"fo": 10.0, "factivel": True} for s in range(8)}
    b = {s: {"fo": 15.0, "factivel": True} for s in reversed(range(8))}
    b[0] = {"fo": 10.0, "factivel": True}  # zero
    b[1] = {"fo": 0.0, "factivel": False}  # FO parcial não é ganho de qualidade
    r = estudo.wilcoxon_fo(a, b)
    assert r["n_pares_factiveis"] == 7 and r["n_diferencas_nao_zero"] == 6
    assert r["p"] == pytest.approx(2 / 2**6) and r["w"] == 0
    assert estudo.wilcoxon_fo(b, a)["p"] == r["p"]
    assert estudo.wilcoxon_fo(a, a)["p"] == 1
    assert estudo.wilcoxon_fo({1: a[1]}, {1: b[1]})["p"] is None


def test_wilcoxon_contra_enumeracao_de_sinais():
    import itertools

    ds = [1, -1, 2, -3, 4]
    a = {i: {"fo": 10.0, "factivel": True} for i in range(len(ds))}
    b = {i: {"fo": 10.0 + d, "factivel": True} for i, d in enumerate(ds)}
    ranks = estudo.postos([abs(d) for d in ds])
    w = min(sum(r for r, d in zip(ranks, ds, strict=True) if d > 0),
            sum(r for r, d in zip(ranks, ds, strict=True) if d < 0))
    extremos = sum(min(sum(r for r, sinal in zip(ranks, sinais, strict=True) if sinal),
                       sum(r for r, sinal in zip(ranks, sinais, strict=True) if not sinal)) <= w
                   for sinais in itertools.product([False, True], repeat=len(ds)))
    assert estudo.wilcoxon_fo(a, b)["p"] == pytest.approx(extremos / 2**len(ds))


@pytest.mark.parametrize("campo", ["perfil_pesos", "protocolo_sha256", "codigo", "ambiente"])
def test_retomada_confere_metadados(campo):
    original = estudo._manifesto(RAIZ, ["ALG_20232"], [1001], None, CODIGO, AMBIENTE)
    alterado = json.loads(json.dumps(original))
    if isinstance(alterado[campo], dict):
        alterado[campo]["alteracao"] = True
    else:
        alterado[campo] = "diferente"
    with pytest.raises(ValueError, match="Retomada recusada"):
        estudo._conferir_retomada(original, alterado)
