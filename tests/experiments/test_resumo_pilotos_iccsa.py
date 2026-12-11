"""Regressões para prefixos temporais, denominadores e isolamento das partições."""

from pathlib import Path

import pytest

from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.protocolo import PROTOCOLO_ITC_ICCSA, validar_plano
from timetable.experiments.resumo_pilotos_iccsa import resumir

pytestmark = pytest.mark.rapido
RAIZ = Path(__file__).resolve().parents[2]


def test_marcos_inclusivos_com_ausencia_fo_zero_e_evento_fora_do_prazo():
    base = {"problema": "ufes", "instancia": "Toy", "braco": "alns", "configuracao": "elite"}
    def busca(seed, eventos):
        return {**base, "seed": seed,
                "eventos_melhoria": [{"tempo_total_s": t, "fo": fo} for t, fo in eventos]}

    r = resumir([busca(1, [(180, 10), (360, 9), (480, 8), (480.1, 7)]),
                 busca(2, [(361, 6)]), busca(3, [(50, 0)])])
    assert [m["fo_480s"] for m in r["marcos_ufes"]] == [8, 6, 0]
    g = r["ganhos_ufes"][1]
    assert (g["novas_factiveis"], g["pares_com_fo"], g["pares_com_percentual"]) == (1, 2, 1)
    assert g["mediana_ganho_fo"] == 0.5
    assert g["mediana_ganho_pct"] == pytest.approx(100 / 9)
    assert r["bracos_com_ganho_em_duas_instancias"] == []
    with pytest.raises(ValueError, match="repetida"):
        resumir([busca(1, []), busca(1, [])])


def test_marco_do_piso_distingue_ausencia_de_medicao_e_prazo():
    base = {"problema": "ufes", "instancia": "Toy", "braco": "alns", "configuracao": "elite",
            "eventos_melhoria": []}
    medicoes = [
        {**base, "seed": 1},
        {**base, "seed": 2, "primeiro_piso": None},
        {**base, "seed": 3, "primeiro_piso": {
            "iteracao": 0, "tempo_total_s": 7, "no_prazo": True}},
        {**base, "seed": 4, "primeiro_piso": {
            "iteracao": 4758, "tempo_total_s": 480.01, "no_prazo": False}},
        {**base, "seed": 1, "braco": "brkga_1chave"},
    ]
    marcos = resumir(medicoes)["marcos_ufes"]
    assert [(m["situacao_piso"], m["iteracao_piso"], m["tempo_total_piso_s"]) for m in marcos] == [
        ("sem_medicao", None, None), ("nao_atingido", None, None),
        ("atingido_no_prazo", 0, 7), ("atingido_fora_do_prazo", 4758, 480.01),
        ("nao_se_aplica", None, None),
    ]


def test_selecao_iccsa_no_treino_sem_abrir_o_teste():
    p = modelo("itc2007_cbctt", "alns", iccsa=True)
    assert p["particoes"]["validacao"] == [] and p["escopo_selecao"] == "treino"
    assert p["particoes"]["treino"] == [f"comp{i:02}" for i in range(1, 15)]
    assert p["particoes"]["avaliacao_final"] == [f"comp{i:02}" for i in range(15, 22)]
    p["etapa"] = "selecao"
    assert PROTOCOLO_ITC_ICCSA in validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)
    p["instancias"] = p["particoes"]["avaliacao_final"][:1]
    with pytest.raises(ValueError, match="só admite a partição treino"):
        validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)
    p["tempo_total_s"] = 180
    with pytest.raises(ValueError, match="prazo do ITC"):
        validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)
