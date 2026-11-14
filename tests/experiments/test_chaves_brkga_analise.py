"""Análise da comparação de chaves com registros sintéticos, sem executar busca."""

from __future__ import annotations

import copy
import itertools
from pathlib import Path

import pytest

from timetable.experiments import chaves_brkga_analise as analise

pytestmark = pytest.mark.rapido


def _plano(sementes: tuple[int, ...] = (101,)) -> dict:
    return {
        "instancias": {"ALG_20232": {"fo_referencia": 100.0, "instancia_sha256": "instancia",
                                     "referencia_sha256": "referencia"}},
        "codigo": {"commit": "abc"}, "pesos_sha256": "pesos", "limite_total_s": 120,
        "sementes": list(sementes), "marcos_s": [30, 60, 120], "alvos_relativos": [1, 0.5],
        "tarefas": [{"id": f"ALG_20232_s{s}_{v}", "instancia": "ALG_20232", "seed": s,
                     "grupo": v, "par_id": f"ALG_20232_s{s}"}
                    for s in sementes for v in analise.VARIANTES],
        "estatistica": {"bootstrap_replicas": 200, "seed_bootstrap": 73, "alpha": 0.05},
    }


def _registro(variante: str, *, seed: int = 101, tentativa: int = 1,
              completo: bool = True, fo: float | None = 80.0) -> dict:
    return {
        "tipo": "execucao_brkga", "problema": "ufes", "instancia": "ALG_20232.txt",
        "instancia_sha256": "instancia", "seed_brkga": seed,
        "run_id": f"{variante}_s{seed}_p{tentativa}",
        "protocolo": {"tipo": "comparacao_chaves_ufes", "variante": variante,
                      "tarefa_id": f"ALG_20232_s{seed}_{variante}",
                      "par_id": f"ALG_20232_s{seed}", "tentativa_par": tentativa},
        "configuracao": {"codigo": {"commit": "abc"}},
        "entrada": {"referencia_fixas": {"sha256": "referencia"},
                    "perfil_pesos": {"sha256": "pesos"}},
        "contabilidade": {"limite_s": 120, "preparacao_s": 10, "deslocamento_curva_s": 10},
        "tempos_s": {"brkga": 110, "total_contabilizado": 121},
        "orcamento": {"orcamento_completo": completo, "avaliacoes": 60,
                      "geracoes_completas": 2, "motivo_parada": "tempo" if completo
                      else "interrompida"},
        "execucao_status": "concluida" if completo else "interrompida",
        "depois": {"avaliacao": {"hard_ok": True, "objetivo": fo},
                   "solucao": {"nao_alocadas": 0}} if fo is not None else None,
        "brkga": {"eventos_melhoria": [{"tempo_s": 25, "objetivo": 150},
                                       {"tempo_s": 60, "objetivo": fo}]
                  if fo is not None else []},
    }


def _p_bruto(diferencas: list[int]) -> float:
    nao_nulos = [d for d in diferencas if d]
    postos = [sum(abs(x) < abs(d) for x in nao_nulos)
              + (1 + sum(abs(x) == abs(d) for x in nao_nulos)) / 2 for d in nao_nulos]
    observado = abs(sum(p if d > 0 else -p for p, d in zip(postos, nao_nulos, strict=True)))
    somas = [abs(sum(p * sinal for p, sinal in zip(postos, sinais, strict=True)))
             for sinais in itertools.product((-1, 1), repeat=len(postos))]
    return sum(s >= observado for s in somas) / len(somas)


@pytest.mark.parametrize("diferencas", [[-1, -2, -3], [-1, 1, -2, 0],
                                      [-5, -5, 5, -10], [0, 0, 0], [3, -1, 1, -2]])
def test_wilcoxon_empates_zeros_confere_enumeracao(diferencas):
    assert analise.wilcoxon_exato(diferencas) == _p_bruto(diferencas)


def test_familia_holm_preserva_hipoteses_sem_amostra():
    assert analise.holm([0.01, 0.04, None, 0.03]) == pytest.approx([0.04, 0.09, None, 0.09])
    assert analise.wilcoxon_exato([]) is None
    assert analise.sinais_exato([]) is None
    assert analise.sinais_exato([0, 0]) == 1
    assert analise.sinais_exato([-1, -1, -1, -1]) == 0.125


def test_retomada_nunca_mistura_tentativas_e_escolhe_primeiro_par_integral():
    plano = _plano()
    registros = [_registro("duas_chaves"), _registro("compartilhada", completo=False),
                 _registro("compartilhada", tentativa=2),
                 _registro("duas_chaves", tentativa=3),
                 _registro("compartilhada", tentativa=3),
                 _registro("duas_chaves", tentativa=4),
                 _registro("compartilhada", tentativa=4)]
    selecionados, diagnostico = analise.selecionar_pares(registros, plano)
    assert [r["protocolo"]["tentativa_par"] for r in selecionados] == [3, 3]
    assert diagnostico["completo"]
    assert diagnostico["interrompidas"] == 1
    assert diagnostico["completas_fora_dos_pares_selecionados"] == 4


def test_par_ausente_nao_vira_insucesso_nem_habilita_inferencia():
    registros = [_registro("duas_chaves"), _registro("compartilhada"),
                 _registro("duas_chaves", seed=102, fo=None)]
    resumo = analise.resumir_registros(registros, _plano((101, 102)))
    assert not resumo["completo"]
    assert resumo["pares_completos"] == 1
    assert resumo["pares_pendentes"] == ["ALG_20232_s102"]
    assert all(r["taxa_factivel"] == 1 for r in resumo["grupos"])
    assert resumo["comparacoes"][0]["p_fo"] is None
    assert resumo["comparacoes"][0]["ic95_diferenca_fo_inferior"] is None


def test_censura_factivel_condicional_e_marcos_com_preparacao():
    registros = [_registro("duas_chaves"), _registro("compartilhada", fo=None)]
    registros[0]["protocolo"].update(inicio_utc="2026-11-14T20:00:00+00:00",
                                     maquina="VIXNBK235659")
    resumo = analise.resumir_registros(registros, _plano())
    assert resumo["completo"]
    duas, uma = resumo["execucoes"]
    assert duas["tempo_primeira_s"] == 35
    assert duas["inicio_utc"] == "2026-11-14T20:00:00+00:00"
    assert uma["inicio_utc"] is None
    assert resumo["eventos"][0]["maquina"] == "VIXNBK235659"
    assert duas["avaliacoes_por_s"] == pytest.approx(60 / 121)
    assert uma["fo"] is None and uma["primeira_censurada"]
    assert uma["tempo_primeira_limitado_s"] == 120
    marcos = [r for r in resumo["marcos"] if r["variante"] == "duas_chaves"]
    assert [r["fo"] for r in marcos] == [None, 150, 80]
    alvos = [r for r in resumo["alvos"] if r["variante"] == "duas_chaves"]
    assert alvos[0]["tempo_s"] == 70 and alvos[0]["atingiu"]
    assert alvos[1]["tempo_s"] is None and alvos[1]["tempo_limitado_s"] == 120
    comp = resumo["comparacoes"][0]
    assert comp["so_duas_factivel"] == 1
    assert comp["pares_ambos_factiveis"] == 0 and comp["p_fo"] is None


def test_resumo_alvos_inclui_censurados_na_media_limitada():
    registros = [_registro("duas_chaves"), _registro("compartilhada", fo=100),
                 _registro("duas_chaves", seed=102, fo=None),
                 _registro("compartilhada", seed=102, fo=100)]
    resumo = analise.resumir_registros(registros, _plano((101, 102)))
    alvo = next(a for a in resumo["alvos_resumo"] if a["variante"] == "duas_chaves"
                and a["alvo_relativo"] == 1)
    assert alvo["execucoes_em_pares"] == 2 and alvo["atingiram"] == 1
    assert alvo["taxa_alcance"] == 0.5 and alvo["censuradas"] == 1
    assert alvo["tempo_condicional_s_mediana"] == 70
    assert alvo["tempo_limitado_s_media"] == 95


def test_fo_depois_do_teto_nao_melhora_resultado_primario():
    registro = _registro("duas_chaves", fo=20)
    registro["brkga"]["eventos_melhoria"][-1]["tempo_s"] = 111
    linha, _ = analise.observacao(registro, _plano())
    assert linha["fo"] == 150
    assert linha["fo_final_registro"] == 20
    assert linha["eventos_apos_teto"] == 1


@pytest.mark.parametrize("alterar", [
    lambda r: r["protocolo"].update(tarefa_id="fora"),
    lambda r: r["protocolo"].update(tentativa_par=0),
    lambda r: r["configuracao"].update(codigo={"commit": "outro"}),
    lambda r: r.update(instancia_sha256="outro"),
    lambda r: r["entrada"]["referencia_fixas"].update(sha256="outro"),
    lambda r: r["entrada"]["perfil_pesos"].update(sha256="outro"),
])
def test_registro_fora_do_protocolo_recusado(alterar):
    registro = _registro("duas_chaves")
    alterar(registro)
    with pytest.raises(ValueError):
        analise.selecionar_pares([registro], _plano())


def test_duplicado_e_grade_divergente_recusados():
    registro = _registro("duas_chaves")
    with pytest.raises(ValueError, match="duplicado"):
        analise.selecionar_pares([registro, copy.deepcopy(registro)], _plano())
    registro["depois"]["solucao"]["nao_alocadas"] = 1
    with pytest.raises(ValueError, match="Grade final"):
        analise.observacao(registro, _plano())


def test_parametros_e_rcl_conferidos_com_tempo_debitado():
    plano = _plano()
    plano["parametros"] = {"populacao": 30, "tempo_max_s": 120, "criterio_parada": "tempo"}
    plano["rcl"] = 3
    registro = _registro("duas_chaves")
    registro["contabilidade"]["limite_busca_s"] = 110
    registro["parametros_brkga"] = {**plano["parametros"], "tempo_max_s": 110}
    registro["entrada"]["decodificador"] = {"rcl_tamanho": 3}
    analise.selecionar_pares([registro], plano)
    registro["parametros_brkga"]["tempo_max_s"] = 120
    with pytest.raises(ValueError, match="Parâmetros"):
        analise.selecionar_pares([registro], plano)
    registro["parametros_brkga"]["tempo_max_s"] = 110
    registro["entrada"]["decodificador"]["rcl_tamanho"] = 2
    with pytest.raises(ValueError, match="RCL"):
        analise.selecionar_pares([registro], plano)


def test_ic_reproduzivel_e_resumo_usa_leitores_canonicos(tmp_path, monkeypatch):
    dados = [_registro("duas_chaves"), _registro("compartilhada", fo=100),
             _registro("duas_chaves", seed=102, fo=70),
             _registro("compartilhada", seed=102, fo=100)]
    plano = _plano((101, 102))
    paths = [Path(str(i)) for i in range(len(dados))]
    monkeypatch.setattr(analise, "listar_registros", lambda p: paths)
    monkeypatch.setattr(analise, "ler_registro", lambda p: dados[int(str(p))])
    original = copy.deepcopy(dados)
    resumo = analise.resumir(tmp_path, plano)
    assert dados == original
    comp = resumo["comparacoes"][0]
    assert comp["diferenca_fo_media"] == -25
    assert comp["reducao_relativa_fo_pct"] == 25
    assert comp["ic95_diferenca_fo_inferior"] == -30
    assert comp["ic95_diferenca_fo_superior"] == -20
    assert (tmp_path / "analise/eventos.csv").is_file()
    assert (tmp_path / "analise/resumo.json").is_file()
    assert analise.resumir(tmp_path, plano) == resumo
