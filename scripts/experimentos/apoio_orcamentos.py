"""Tabelas e Excel de orçamentos; consome registros canônicos de UFES ou ITC."""

from __future__ import annotations

import csv
import io
import statistics
from collections.abc import Sequence
from itertools import combinations
from pathlib import Path

from timetable.experiments.persistencia import escrever_atomico, serializar_json, sha256_bytes
from timetable.experiments.registros import exportar_tabela, ler_registro, listar_registros


def orcamento_solicitado(registro: dict) -> tuple[str, float | int]:
    """Identifica a unidade de cada coleta conforme seu registro canônico."""
    orcamento = registro["orcamento"]
    if (registro.get("problema") == "itc2007_cbctt" and orcamento.get("criterio") == "tempo"
            and "iters_solicitadas" not in orcamento):
        return "tempo_s", orcamento["tempo_max_s"]
    chave = ("iters_solicitadas" if registro.get("problema") == "itc2007_cbctt"
             else "iteracoes_solicitadas")
    return "iteracoes", orcamento[chave]


def resumir_registros(
    registros: list[dict], instancias: list[str], sementes: list[int],
    orcamentos: Sequence[int | float],
) -> dict:
    """Média por instância; diferenças pareadas por semente. Matriz parcial não é ranqueada."""
    esperadas = {(i, s, n) for i in instancias for s in sementes for n in orcamentos}
    observadas = {}
    unidades = {orcamento_solicitado(r)[0] for r in registros}
    if len(unidades) > 1:
        raise ValueError("A matriz exige a mesma unidade de orçamento")
    unidade = next(iter(unidades), "iteracoes")
    for r in registros:
        chave = (Path(r["instancia"]).stem, r["seed_alns"], orcamento_solicitado(r)[1])
        if chave in observadas or chave not in esperadas:
            raise ValueError("Registro duplicado ou fora da matriz prevista")
        observadas[chave] = r
    validas = all(
        r["execucao_status"] == "concluida" and r["orcamento"]["orcamento_completo"]
        and r["depois"]["avaliacao"]["hard_ok"]
        and r["depois"]["solucao"]["nao_alocadas"] == 0 for r in registros
    )
    resumo = {"completo": set(observadas) == esperadas and validas,
              "previstas": len(esperadas), "registradas": len(registros),
              "por_instancia": [], "comparacoes_pareadas": []}
    if not resumo["completo"]:
        return resumo
    for nome in instancias:
        refs = [observadas[nome, s, n] for s in sementes for n in orcamentos]
        iniciais = {(r["construcao"]["arquivo_sha256"],
                     r["antes"]["avaliacao"]["objetivo"]) for r in refs}
        if len(iniciais) != 1:
            raise ValueError("Comparação exige a mesma inicial salva por instância")
        fo_inicial = refs[0]["antes"]["avaliacao"]["objetivo"]
        for n in sorted(orcamentos):
            rs = [observadas[nome, s, n] for s in sementes]
            fos = [r["depois"]["avaliacao"]["objetivo"] for r in rs]
            tempos = [r["tempos_s"]["alns"] for r in rs]
            resumo["por_instancia"].append({
                "instancia": nome, unidade: n, "n_sementes": len(sementes),
                "fo_inicial": fo_inicial, "fo_media": statistics.mean(fos),
                "fo_desvio_amostral": statistics.stdev(fos) if len(fos) > 1 else None,
                "fo_melhor": min(fos), "fo_pior": max(fos),
                "tempo_alns_medio_s": statistics.mean(tempos),
                "ganho_medio_desde_inicial": fo_inicial - statistics.mean(fos),
            })
        for menor, maior in combinations(sorted(orcamentos), 2):
            diferencas, tempos = [], []
            for seed in sementes:
                a, b = observadas[nome, seed, menor], observadas[nome, seed, maior]
                diferencas.append(b["depois"]["avaliacao"]["objetivo"]
                                  - a["depois"]["avaliacao"]["objetivo"])
                tempos.append(b["tempos_s"]["alns"] - a["tempos_s"]["alns"])
            resumo["comparacoes_pareadas"].append({
                "instancia": nome, f"{unidade}_menor": menor, f"{unidade}_maior": maior,
                "n_pares": len(sementes), "diferenca_fo_media": statistics.mean(diferencas),
                "diferenca_fo_desvio_amostral": (
                    statistics.stdev(diferencas) if len(diferencas) > 1 else None),
                "tempo_adicional_medio_s": statistics.mean(tempos),
                "melhoras": sum(d < 0 for d in diferencas),
                "empates": sum(d == 0 for d in diferencas),
                "pioras": sum(d > 0 for d in diferencas),
            })
    return resumo


def escrever_tabelas(destino: Path, instancias: list[str], sementes: list[int],
                     orcamentos: Sequence[int | float]) -> dict:
    registros = [ler_registro(p) for p in listar_registros(destino / "resultados")]
    exportar_tabela(registros, destino / "execucoes.csv")
    resumo = resumir_registros(registros, instancias, sementes, orcamentos)
    escrever_atomico(destino / "resumo.json", serializar_json(resumo))
    for chave, nome in (("por_instancia", "resumo.csv"),
                        ("comparacoes_pareadas", "comparacoes_pareadas.csv")):
        linhas = resumo[chave]
        if linhas:
            buffer = io.StringIO(newline="")
            writer = csv.DictWriter(buffer, fieldnames=list(linhas[0]))
            writer.writeheader()
            writer.writerows(linhas)
            escrever_atomico(destino / nome, buffer.getvalue().encode("utf-8-sig"))
    return resumo


def selecionar_melhores(registros: list[dict], instancias: list[str]) -> dict[str, dict]:
    """Menor FO factível por instância; empates usam menor orçamento e menor semente."""
    melhores = {}
    for nome in instancias:
        candidatas = [
            r for r in registros if Path(r["instancia"]).stem == nome
            and r["execucao_status"] == "concluida"
            and r["orcamento"]["orcamento_completo"]
            and r["depois"]["avaliacao"]["hard_ok"]
            and r["depois"]["solucao"]["nao_alocadas"] == 0
        ]
        if not candidatas:
            raise ValueError(f"Sem resultado completo e factível para Excel: {nome}")
        melhores[nome] = min(candidatas, key=lambda r: (
            r["depois"]["avaliacao"]["objetivo"],
            orcamento_solicitado(r)[1], r["seed_alns"],
        ))
    return melhores


def exportar_melhores_excel(destino: Path, instancias: list[str]) -> None:
    """Revalida a grade salva de cada vencedora; não executa uma nova busca."""
    from timetable.visualization.resultado_excel import exportar_resultado_excel

    registros = [ler_registro(p) for p in listar_registros(destino / "resultados")]
    melhores = selecionar_melhores(registros, instancias)
    linhas = []
    for nome, r in melhores.items():
        unidade, n = orcamento_solicitado(r)
        seed = r["seed_alns"]
        excel = exportar_resultado_excel(r, destino / "excel")
        prefixo = "tempo" if unidade == "tempo_s" else "i"
        rotulado = excel.with_name(f"ALNS_{nome}_{prefixo}{n}_s{seed}.xlsx")
        if rotulado.exists():
            raise FileExistsError(rotulado)
        excel.rename(rotulado)
        linhas.append({
            "instancia": nome, unidade: n, "seed_alns": seed,
            "run_id": r["run_id"], "fo": r["depois"]["avaliacao"]["objetivo"],
            "tempo_alns_s": r["tempos_s"]["alns"],
            "inicial_sha256": r["construcao"]["arquivo_sha256"],
            "excel": rotulado.relative_to(destino).as_posix(),
            "excel_sha256": sha256_bytes(rotulado.read_bytes()),
        })
        print(f"Excel {nome}: FO {linhas[-1]['fo']}; {unidade}={n}; semente {seed}",
              flush=True)
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(linhas[0]))
    writer.writeheader()
    writer.writerows(linhas)
    escrever_atomico(destino / "melhores_por_instancia.csv", buffer.getvalue().encode("utf-8-sig"))
