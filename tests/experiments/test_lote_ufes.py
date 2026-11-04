"""Contrato do lote: térmico congelado, sementes, integridade e curvas por execução."""

import copy
import csv
import json

import pytest

from timetable.experiments import lote_ufes as lote
from timetable.solver.alns.mecanismos import preparar_cronograma, resfriar

pytestmark = pytest.mark.rapido


def test_tempo_preserva_taxa_e_piso_calculados_para_740():
    base = json.loads((lote.RAIZ / lote.CONFIGURACAO).read_bytes())["parametros"]
    original = copy.deepcopy(base)
    for fo in (0, 285, 1685, 17260):
        novos, esperado = lote.preparar_parametros(base, fo)
        temperatura, piso, taxa, _ = preparar_cronograma(
            score_atual=fo, temperatura_inicial_modo=novos["temperatura_inicial_modo"],
            temperatura_inicial=novos["temperatura_inicial"],
            fracao_piora_inicial=novos["fracao_piora_inicial"],
            temperatura_minima=novos["temperatura_minima"],
            taxa_resfriamento=novos["taxa_resfriamento"],
            razao_declinio=novos["razao_declinio"], iters=novos["iters"],
        )
        assert taxa == base["razao_declinio"] ** (1 / 740)
        assert taxa != base["razao_declinio"] ** (1 / 1480)
        assert (temperatura, piso, taxa) == (
            esperado["temperatura_inicial"], esperado["temperatura_minima"],
            esperado["taxa_resfriamento"],
        )
        for _ in range(1480):
            temperatura = resfriar(temperatura, piso, taxa)
        assert temperatura == piso
        assert novos["iters"] == 740 and novos["max_iters_sem_melhoria"] is None
        assert novos["tempo_max_s"] == 180
    assert base == original


def test_sementes_distintas_e_selecao_preservada():
    cfg = {"sementes_alns": [7, 8]}
    lote.conferir_sementes(lote.SEMENTES, cfg)
    for sementes in ([1] * 20, list(range(20)), list(range(1, 20)), list(range(1, 21))):
        with pytest.raises(ValueError):
            lote.conferir_sementes(sementes, cfg)


def test_plano_temporal_rejeita_limites_incompativeis(tmp_path):
    plano = {
        "versao": 2, "tipo": "lote_alns_ufes", "sementes": [101],
        "criterio_parada": "tempo", "tempo_busca_s": 180, "iteracoes": None,
        "limites": lote.LIMITES, "instancias": {"ALG": {
            "particao": "treino",
            "parametros": {"tempo_max_s": 180, "max_iters_sem_melhoria": None},
        }},
    }
    destino = tmp_path / "temporal"
    lote.preparar(destino, plano)
    assert lote.ler_plano(destino) == plano
    for campo, valor in (("criterio_parada", "iteracoes"), ("tempo_busca_s", 120),
                         ("iteracoes", 1480)):
        adulterado = {**plano, campo: valor}
        dados = lote.serializar_json(adulterado)
        (destino / "plano.json").write_bytes(dados)
        (destino / "plano.sha256").write_text(lote.sha256_bytes(dados))
        with pytest.raises(ValueError, match="somente 180 s"):
            lote.ler_plano(destino)
    adulterado = copy.deepcopy(plano)
    adulterado["instancias"]["ALG"]["parametros"]["max_iters_sem_melhoria"] = 500
    dados = lote.serializar_json(adulterado)
    (destino / "plano.json").write_bytes(dados)
    (destino / "plano.sha256").write_text(lote.sha256_bytes(dados))
    with pytest.raises(ValueError, match="Parâmetros divergem"):
        lote.ler_plano(destino)


def test_plano_e_fontes_adulterados_sao_recusados(tmp_path):
    fonte = tmp_path / "entrada.txt"
    fonte.write_bytes(b"entrada")
    plano = {"versao": 1, "tipo": "lote_alns_ufes", "sementes": [1],
             "instancias": {"ALG": {"particao": "treino"}},
             "entradas_sha256": {"entrada.txt": lote.sha256_arquivo(fonte)}}
    destino = tmp_path / "campanha"
    lote.preparar(destino, plano)
    assert lote.ler_plano(destino) == plano
    with pytest.raises(FileExistsError):
        lote.preparar(destino, plano)
    fonte.write_bytes(b"outra entrada")
    with pytest.raises(ValueError, match="Entrada alterada"):
        lote.conferir_fontes(plano, tmp_path)
    lote.gravar(destino / "plano.json", {**plano, "sementes": [2]})
    with pytest.raises(ValueError, match="Plano congelado"):
        lote.ler_plano(destino)


def test_resumo_nao_escolhe_melhor_tentativa_nem_conta_parcial(tmp_path):
    plano = {"instancias": {"ALG": {"particao": "treino"}}, "sementes": [1, 2],
             "limites": lote.LIMITES}
    comum = {"instancia": "ALG", "particao": "treino", "factivel": True,
             "fo_inicial": 100, "tempo_alns_s": 9, "ultima_melhoria_s": 3,
             "componentes": {"janelas": 10}, "historico": [
                 {"tipo": "inicial", "tempo_s": 0, "objetivo": 100},
                 {"tipo": "melhoria", "tempo_s": 3, "objetivo": 80},
                 {"tipo": "final", "tempo_s": 9, "objetivo": 80}]}
    parcial = {**comum, "seed_alns": 1, "run_id": "s1_t001", "fo_final": 10,
               "completa": False}
    a = {**comum, "seed_alns": 1, "run_id": "s1_t002", "fo_final": 80, "completa": True}
    b = {**comum, "seed_alns": 2, "run_id": "s2_t001", "fo_final": 90, "completa": True}
    assert not lote.exportar(tmp_path, plano, [parcial, b])["completo"]
    resumo = lote.exportar(tmp_path, plano, [parcial, a, b])
    assert resumo["completo"] and resumo["concluidas"] == 2
    assert resumo["grupos"][0]["fo_condicional_factivel"]["media"] == 85
    with (tmp_path / "eventos_fo.csv").open(encoding="utf-8-sig", newline="") as arq:
        eventos = list(csv.DictReader(arq))
    assert len(eventos) == 9
    assert eventos[1]["tempo_s"] == "3" and eventos[1]["completa"] == "False"
    with pytest.raises(ValueError, match="duplicada"):
        lote.exportar(tmp_path, plano, [a, b, {**a, "run_id": "s1_t003"}])
