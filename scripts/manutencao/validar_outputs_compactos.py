"""Dez testes Toy reais: grades/FO revalidadas e tamanho V1 versus coleção V3."""

import argparse
import json
import os
import platform
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
# Imports após selecionar a raiz usada pela execução direta do script.
from scripts.manutencao.controle_toy import entrada_controle  # noqa: E402
from timetable.experiments.armazenamento import area_teste  # noqa: E402
from timetable.experiments.artefatos import escrever_json, restaurar_solucao  # noqa: E402
from timetable.experiments.catalogo import caminho_output  # noqa: E402
from timetable.experiments.registros import (  # noqa: E402
    consolidar_registros,
    ler_registro,
    salvar_registro,
)
from timetable.experiments.runner import ExperimentConfig, run_instance  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402


def main() -> None:
    """Confere grades e avaliações Toy após persistência e compara os tamanhos dos formatos."""
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Use Python 3.11.9 e PYTHONHASHSEED=0.")
    fixture = RAIZ / "tests/fixtures/regressao_toy_740/referencia.json"
    referencia = json.loads(fixture.read_bytes())
    instancia = entrada_controle(RAIZ, referencia)
    inicial = caminho_output("outputs/campanhas/iniciais_producao_20260909/"
                             "construtivos/toy_UFES/melhor.json")
    ctx = montar_contexto(instancia)
    with area_teste(RAIZ, "desempenho") as destino:
        base = destino / "resultados"
        originais, bytes_v1, linhas = {}, 0, []
        for seed in range(42, 52):
            run_id = f"seed{seed}"
            payload = run_instance(
                caminho_instancia=instancia, run_id=run_id, args=argparse.Namespace(),
                raiz=RAIZ, seed_utilizada=seed, construtivos_a_executar=[],
                config=ExperimentConfig(
                    solucao_inicial=str(inicial), parametros_alns=referencia["parametros_alns"],
                    diretorio_resultados=str(base), seed_construcao_esperada=42,
                    manifesto_iniciais_obrigatorio=True,
                ),
            )
            payload = json.loads(json.dumps(payload))
            bytes_v1 += len((json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode())
            originais[run_id] = payload
            if seed == 42:
                assert payload["depois"] == referencia["depois"]
                assert payload["alns"]["trajetoria"] == referencia["alns"]["trajetoria"]
                diagnostico = destino / "diagnostico/toy_UFES/seed42.json"
                salvar_registro(diagnostico, payload, perfil="diagnostico")
                assert ler_registro(diagnostico, detalhar=True)["alns"]["trajetoria"] == (
                    referencia["alns"]["trajetoria"])
        consolidar_registros(base)
        for run_id, original in originais.items():
            lido = ler_registro(base / f"toy_UFES/{run_id}.json", detalhar=True)
            assert lido["depois"] == original["depois"]
            assert lido["comparacao"] == original["comparacao"]
            avaliacao = ctx.avaliador.avaliar(restaurar_solucao(lido["depois"]["solucao"], ctx))
            assert avaliacao.hard_ok
            assert avaliacao.soft_custos == lido["depois"]["avaliacao"]["soft_custos"]
            assert lido["orcamento"]["iteracoes_executadas"] == 740
            linhas.append({
                "seed": lido["seed_alns"], "fo": avaliacao.objetivo,
                "componentes": avaliacao.soft_custos, "hard_ok": avaliacao.hard_ok,
                "aulas_alteradas": lido["comparacao"]["aulas_alteradas"],
                "tempos_s": lido["tempos_s"], "orcamento": lido["orcamento"],
            })
        bytes_v2 = sum(p.stat().st_size for p in base.rglob("*") if p.is_file())
        resumo = {
            "tipo": "teste_armazenamento_nao_campanha_cientifica", "execucoes_reais": 10,
            "python": platform.python_version(), "seed_construcao": 42, "sementes": [42, 51],
            "controle_seed42_identico": True, "grades_revalidadas": 10,
            "bytes_equivalentes_v1": bytes_v1, "bytes_colecao_v3": bytes_v2,
            "arquivos_colecao": len([p for p in base.rglob("*") if p.is_file()]),
            "instancia_controle": str(instancia),
            "reducao_percentual": round(100 * (1 - bytes_v2 / bytes_v1), 2),
            "execucoes": linhas,
        }
        escrever_json(destino / "validacao_outputs.json", resumo)
        print(json.dumps({k: v for k, v in resumo.items() if k != "execucoes"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
