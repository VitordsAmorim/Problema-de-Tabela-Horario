"""Pipeline real: arquivo inicial, ALNS e único registro comparativo."""

import argparse
import copy
import json

import pytest

from tests.apoio.caminhos import INSTANCIA_TOY, RAIZ
from timetable.experiments.artefatos import carregar_inicial, comparar_estados, restaurar_solucao
from timetable.experiments.construcao import CONSTRUTIVOS, caminho_inicial
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.integracao


def test_runner_nao_grava_resultado_solto_na_raiz():
    with pytest.raises(ValueError, match="área gerenciada"):
        run_instance(caminho_instancia=INSTANCIA_TOY, run_id="nao_gravar",
                     args=argparse.Namespace(), raiz=RAIZ, seed_utilizada=42,
                     construtivos_a_executar=[], config=ExperimentConfig())


def test_etapa_alns_nao_chama_construtivo_e_grava_um_registro(preparada, monkeypatch):
    raiz, base, inicial = preparada
    import timetable.experiments.construcao as construcao

    def proibido(*args, **kwargs):
        raise AssertionError("ALNS tentou reconstruir a solução inicial")

    monkeypatch.setattr(construcao, "construir_solucao", proibido)
    resultado = run_instance(
        **base,
        config=ExperimentConfig(
            parametros_alns={"iters": 3, "max_iters_sem_melhoria": 4, "tempo_max_s": None},
            perfil_armazenamento="diagnostico",
            codigo={"tipo": "checkout_descartavel", "commit_base": "referencia_teste"},
            protocolo={"etapa": "piloto", "seed_irace": 307, "configuracao": "referencia"},
        ),
    )
    arquivos = listar_registros(raiz / "outputs" / "execucoes")
    assert len(arquivos) == 1 and arquivos[0].suffix == ".json"
    salvo = ler_registro(arquivos[0])
    assert salvo["status"] == "admissivel"
    assert salvo["construcao"]["construtivo"] == inicial["construtivo_escolhido"]
    assert salvo["antes"]["avaliacao"]["objetivo"] == inicial["melhor"]["avaliacao"]["objetivo"]
    assert salvo["orcamento"]["iteracoes_executadas"] == 3
    assert salvo["configuracao"]["codigo"]["commit_base"] == "referencia_teste"
    assert salvo["protocolo"]["seed_irace"] == 307
    assert salvo["seed_alns"] == base["seed_utilizada"]
    assert salvo["construcao"]["seed"] == inicial["seed_construcao"]
    assert salvo["orcamento"]["cronograma_efetivo"]["parametrizacao"] == "absoluta"
    assert len(salvo["alns"]["trajetoria"]["pontuacao_candidata"]) == 3
    tempos = salvo["alns"]["tempos_operadores"]
    assert sum(linha["tentados"] for linha in tempos) == 6
    assert all(linha["tempo_total_s"] >= 0 for linha in tempos)
    assert any(linha["tempo_total_s"] > 0 for linha in tempos)
    assert salvo["comparacao"]["reducao_fo"] >= 0
    ctx = montar_contexto(INSTANCIA_TOY)
    sol = restaurar_solucao(salvo["depois"]["solucao"], ctx)
    assert ctx.avaliador.avaliar(sol).soft_custos == salvo["depois"]["avaliacao"]["soft_custos"]
    assert sum(
        x["reducao"] for x in salvo["comparacao"]["por_componente"].values()
    ) == pytest.approx(salvo["comparacao"]["reducao_fo"])
    assert resultado["comparacao"] == comparar_estados(resultado["antes"], resultado["depois"])
    with pytest.raises(FileExistsError):
        run_instance(**base, config=ExperimentConfig(parametros_alns={"iters": 1}))


def test_construcao_salva_o_melhor_dos_quatro(preparada):
    raiz, _, inicial = preparada
    resultados = inicial["resultados_construtivos"]
    assert len(resultados) == 4
    assert all(r["hard_ok"] for r in resultados.values())
    melhor = min(
        resultados,
        key=lambda n: (
            not resultados[n]["hard_ok"],
            resultados[n]["nao_alocadas"],
            resultados[n]["objetivo"],
        ),
    )
    assert inicial["construtivo_escolhido"] == melhor
    assert caminho_inicial(raiz, INSTANCIA_TOY).exists()


def test_ausencia_de_inicial_nao_dispara_construcao(tmp_path):
    with pytest.raises(FileNotFoundError, match="construir"):
        run_instance(
            caminho_instancia=INSTANCIA_TOY,
            run_id="sem_inicial",
            args=argparse.Namespace(elite=0.5),
            raiz=tmp_path,
            seed_utilizada=42,
            construtivos_a_executar=list(CONSTRUTIVOS),
            config=ExperimentConfig(),
        )


@pytest.mark.parametrize("campo", ["instancia_sha256", "modelo_sha256", "pesos_soft", "versao"])
def test_rejeita_arquivo_de_outra_instancia_ou_modelo(preparada, campo):
    raiz, _, inicial = preparada
    adulterado = copy.deepcopy(inicial)
    adulterado[campo] = "incompatível"
    path = caminho_inicial(raiz, INSTANCIA_TOY)
    path.write_text(json.dumps(adulterado), encoding="utf-8")
    with pytest.raises(ValueError):
        carregar_inicial(path, INSTANCIA_TOY, montar_contexto(INSTANCIA_TOY))


def test_rejeita_aula_duplicada_no_arquivo(preparada):
    _, _, inicial = preparada
    estado = copy.deepcopy(inicial["melhor"]["solucao"])
    estado["alocacoes"].append(estado["alocacoes"][0])
    with pytest.raises(ValueError, match="duplicada"):
        restaurar_solucao(estado, montar_contexto(INSTANCIA_TOY))
