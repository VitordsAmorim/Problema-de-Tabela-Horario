"""Diagnóstico descritivo dos operadores nas execuções UFES já preservadas.

Não executa ALNS nem altera o portfólio. Mantém configurações e instâncias separadas;
o crédito compartilhado pelo par não é interpretado como contribuição marginal.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from timetable.experiments.artefatos import sha256_arquivo  # noqa: E402
from timetable.experiments.derivados import gravar_origem  # noqa: E402
from timetable.experiments.registros import ler_registro  # noqa: E402
from timetable.experiments.selecao_elites import (  # noqa: E402
    ler_linhas,
    ler_plano,
    registro,
    tarefas,
)

SELECAO = RAIZ / "outputs/ufes/alns/irace/selecao_irace_10000_bloco01"


def validar_operadores(r: dict) -> None:
    """Confere exposições, crédito pareado e probabilidades contra seus q salvos."""
    ops = r["alns"]["operadores"]
    if len({(o["tipo_operador"], o["nome_operador"]) for o in ops}) != len(ops):
        raise ValueError("Operador repetido.")
    iters = r["orcamento"]["iteracoes_executadas"]
    ganhos = []
    melhorias = []
    for tipo, n in (("destroy", 16), ("repair", 11)):
        grupo = [o for o in ops if o["tipo_operador"] == tipo]
        if len(grupo) != n or sum(o["vezes_usado"] for o in grupo) != iters:
            raise ValueError("Portfólio ou quantidade de usos divergente.")
        if sum(o["aceitos"] for o in grupo) != r["alns"]["aceitos"]:
            raise ValueError("Aceites por operador divergem do total.")
        ps = [o["prob_selecao"] for o in grupo]
        if not all(math.isfinite(p) and p >= 0 for p in ps) or not math.isclose(
                sum(ps), 1.0, abs_tol=1e-9):
            raise ValueError("Distribuição de seleção inválida.")
        q_total = sum(o["ultima_atualizacao"]["q"] for o in grupo)
        for o in grupo:
            if not 0 <= o["melhorias"] <= o["aceitos"] <= o["vezes_usado"]:
                raise ValueError("Contadores incompatíveis.")
            if not math.isfinite(o["ganho_fo_total"]) or o["ganho_fo_total"] < 0:
                raise ValueError("Ganho positivo acumulado inválido.")
            if not math.isclose(o["prob_selecao"], o["ultima_atualizacao"]["q"] / q_total,
                                rel_tol=1e-9, abs_tol=1e-12):
                raise ValueError("Probabilidade diverge da última janela.")
        melhorias.append(sum(o["melhorias"] for o in grupo))
        ganhos.append(sum(o["ganho_fo_total"] for o in grupo))
    if melhorias[0] != melhorias[1] or not math.isclose(*ganhos, abs_tol=1e-4):
        raise ValueError("Crédito dos dois componentes do par diverge.")


def resumir_grupo(linhas: list[dict], iters: int) -> dict:
    """Agrega usos, aceitações e ganhos observados de um operador, sem atribuir efeito causal."""
    usos = sum(o["vezes_usado"] for o in linhas)
    aceitos = sum(o["aceitos"] for o in linhas)
    melhorias = sum(o["melhorias"] for o in linhas)
    ganho = sum(o["ganho_fo_total"] for o in linhas)
    return {
        "n_execucoes": len(linhas), "usos": usos, "aceitos": aceitos,
        "melhorias_corrente": melhorias, "ganho_fo_positivo_acumulado": ganho,
        "uso_pct": 100 * usos / (len(linhas) * iters),
        "aceitacao_pct": 100 * aceitos / usos if usos else None,
        "melhoria_corrente_pct": 100 * melhorias / usos if usos else None,
        "ganho_fo_positivo_por_uso": ganho / usos if usos else None,
        "probabilidade_final_media_pct": 100 * st.mean(o["prob_selecao"] for o in linhas),
        "execucoes_sem_melhoria": sum(o["melhorias"] == 0 for o in linhas),
        "usos_min": min(o["vezes_usado"] for o in linhas),
        "usos_max": max(o["vezes_usado"] for o in linhas),
    }


def resumir_execucoes(execus: list[dict], instancias: list[str], iters: int) -> dict:
    """Separa configuração e instância e calcula médias com peso igual entre instâncias."""
    grupos = defaultdict(list)
    distribuicoes = []
    for r in execus:
        for o in r["operadores"]:
            grupos[(r["config"], r["instancia"], o["tipo_operador"],
                    o["nome_operador"])].append(o)
        for tipo in {o["tipo_operador"] for o in r["operadores"]}:
            ps = [o["prob_selecao"] for o in r["operadores"] if o["tipo_operador"] == tipo]
            h = -sum(p * math.log(p) for p in ps if p) / math.log(len(ps)) if len(ps) > 1 else 0
            distribuicoes.append({"config": r["config"], "instancia": r["instancia"],
                                   "seed": r["seed"], "tipo": tipo,
                                   "entropia_normalizada_final": h})
    por_instancia = [
        {"config": c, "instancia": i, "tipo": t, "operador": o, **resumir_grupo(rs, iters)}
        for (c, i, t, o), rs in sorted(grupos.items())
    ]
    juntos = defaultdict(list)
    for r in por_instancia:
        juntos[(r["config"], r["tipo"], r["operador"])].append(r)
    equilibrado = []
    for (config, tipo, operador), rs in sorted(juntos.items()):
        if {r["instancia"] for r in rs} != set(instancias):
            raise ValueError("Instância ausente no resumo do operador.")
        linha = {"config": config, "tipo": tipo, "operador": operador,
                 "usos": sum(r["usos"] for r in rs),
                 "melhorias_corrente": sum(r["melhorias_corrente"] for r in rs)}
        for campo in ("uso_pct", "aceitacao_pct", "melhoria_corrente_pct",
                      "probabilidade_final_media_pct"):
            valores = [r[campo] for r in rs]
            linha[campo] = st.mean(valores) if all(v is not None for v in valores) else None
        equilibrado.append(linha)
    return {"por_instancia": por_instancia, "media_igual_instancias": equilibrado,
            "distribuicoes": distribuicoes}


def analisar(destino: Path) -> dict:
    """Valida a seleção completa e extrai o diagnóstico dos operadores da referência e escolhida."""
    plano = ler_plano(destino)
    linhas = ler_linhas(destino, plano)
    if len(linhas) != len(tarefas(plano)) or not all(r["valido"] for r in linhas):
        raise ValueError("Seleção incompleta ou inválida.")
    escolhido = json.loads((RAIZ / "config/ufes/alns_selecionado.json").read_bytes())
    if escolhido["plano_sha256"] != sha256_arquivo(destino / "plano.json"):
        raise ValueError("Configuração selecionada pertence a outro plano.")
    config = escolhido["configuracao"]
    execus = []
    cobertura = defaultdict(int)
    for tarefa in tarefas(plano):
        r = ler_registro(registro(destino, tarefa))
        validar_operadores(r)
        cobertura["com_estatisticas"] += 1
        cobertura["com_trajetoria"] += int("trajetoria" in r["alns"])
        if tarefa["config"] not in {config, "referencia"}:
            continue
        execus.append({**tarefa, "operadores": r["alns"]["operadores"],
                       "fo_inicial": r["antes"]["avaliacao"]["objetivo"],
                       "fo_final": r["depois"]["avaliacao"]["objetivo"],
                       "melhorias_best": r["alns"]["melhorias_best"]})
    resumo = resumir_execucoes(execus, plano["instancias"], plano["protocolo"]["iters"])
    return {"configuracao": config, "instancias": plano["instancias"],
            "sementes": plano["sementes_alns"], "iters": plano["protocolo"]["iters"],
            "cobertura": dict(cobertura), "execucoes": execus, **resumo,
            "nota": "Crédito descritivo compartilhado do par; não estima contribuição marginal "
                    "nem justifica remoção automática de operadores."}


def main() -> None:
    """Gera o relatório descritivo e registra sua procedência sem executar novas buscas."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selecao", type=Path, default=SELECAO)
    args = parser.parse_args()
    selecao = args.selecao.resolve()
    fontes = [selecao / "plano.json", selecao / "plano.sha256",
              selecao / "outputs/execucoes/colecao.sqlite3",
              RAIZ / "config/ufes/alns_selecionado.json"]
    hashes = {p.relative_to(RAIZ).as_posix(): sha256_arquivo(p) for p in fontes}
    dados = analisar(selecao)
    if any(sha256_arquivo(RAIZ / p) != h for p, h in hashes.items()):
        raise ValueError("Fonte científica mudou durante a leitura.")
    destino = selecao / "derivadas/operadores"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "dados.json").write_text(
        json.dumps(dados, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    from relatorio_operadores_ufes import renderizar
    arquivos = renderizar(dados, destino)
    for nome in ("analisar_operadores_ufes.py", "relatorio_operadores_ufes.py",
                 "relatorio_orcamento_irace.py"):
        path = Path(__file__).with_name(nome)
        hashes[path.relative_to(RAIZ).as_posix()] = sha256_arquivo(path)
    gravar_origem(destino, campanha={"id": selecao.name}, fontes=hashes,
                  parametros={"configuracao": dados["configuracao"],
                              "agregacao": "média com peso igual por instância",
                              "sem_novas_buscas": True},
                  arquivos=[destino / "dados.json", *arquivos])
    print(json.dumps({"destino": str(destino), "cobertura": dados["cobertura"],
                      "execucoes_analisadas": len(dados["execucoes"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
