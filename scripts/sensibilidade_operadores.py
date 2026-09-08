#!/usr/bin/env python3
"""
Análise de sensibilidade dos operadores do ALNS proposto, por remoção um-a-um.

O QUE FAZ
---------
Roda o ALNS de produção (``timetable.solver.alns.alns_search``, via o registro
``SOLVERS``) em 1 + 16 + 11 = 28 configurações:

  * ``base``,           portfólio completo (16 destrutivos + 11 reparos);
  * ``sem_<destrutivo>``,   o mesmo, menos um destrutivo (16 configurações);
  * ``sem_<reparo>``:       o mesmo, menos um reparo (11 configurações).

Cada configuração é avaliada nas instâncias e sementes pedidas. Como o
``base`` e cada configuração reduzida compartilham o par (instância, semente),
a comparação é **pareada**: o efeito de remover um operador é medido pela
diferença de custo dentro do mesmo par, não pela diferença entre médias de
amostras independentes.

POR QUE ESTE SCRIPT EXISTE
--------------------------
A versão anterior desta análise (arquivada em ``legacy/analise_sensibilidade/``)
rodava sobre ``timetable/solver/alns_kiefer``, que é uma implementação
**paralela**, distinta da de produção. Medir a contribuição de operadores de um
algoritmo diferente do que gera os resultados principais é inconsistência
metodológica. Este script roda sobre o ALNS de produção.

USO
---
Triagem (decide corte de operador, então usa SÓ o treino):

    python scripts/sensibilidade_operadores.py --modo triagem --iters 200

O ``--iters`` é o orçamento por rodada e tem de ser o MESMO da campanha do irace
(``TT_IRACE_ITERS``). Sem ele o script cai no modo legado por tempo e avisa: sob
tempo, um operador caro entrega menos iterações e aparece pior por custo, não
por qualidade, e a campanha, contada em iterações, não penaliza esse custo. São
dois critérios diferentes decidindo a mesma coisa.

Medição definitiva (mede o algoritmo já sintonizado, cobre as 4 instâncias):

    python scripts/sensibilidade_operadores.py --modo definitiva \\
        --config config/experimento_tuned_alns_proposto.toml

A triagem usa apenas as instâncias de TREINO de propósito: ela *altera o
algoritmo*, e decidir a remoção olhando o desempenho no conjunto de teste faria
o teste influenciar o desenho do método. A medição definitiva é diferente: ela
mede um algoritmo já fechado e é reportada por instância.

SAÍDAS
------
``outputs/analises/sensibilidade/<carimbo>/``
  * ``manifesto.txt``,   commit, host, Python, parâmetros, sementes, orçamento;
  * ``rodadas.csv``,     uma linha por (configuração, instância, semente);
  * ``resumo.csv``:      uma linha por operador, com a estatística pareada.
"""
from __future__ import annotations

import argparse
import csv
import os
import platform
import random
import socket
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import median, pstdev
from typing import Any, Dict, List, Optional, Sequence

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from timetable.experiments.pipeline import montar_contexto  # noqa: E402
from timetable.solver.alns import (  # noqa: E402
    DESTROY_OPERATOR_STATES,
    REPAIR_OPERATOR_STATES,
)
from timetable.solver.base import SOLVERS  # noqa: E402
from timetable.solver.config import PARAMETROS_ALNS  # noqa: E402

# ── Constantes do protocolo ───────────────────────────────────────────────────
# DEVEM COINCIDIR com tuning/irace/target_runner.py. Se um dia divergirem, a
# sensibilidade e o tuning passam a ranquear por funções de custo diferentes.
PENALIDADE_NAO_ALOCADA_EXTERNA = 1_000_000.0
CUSTO_INVIAVEL = 1e12
CONSTRUTIVO_PADRAO = "fo_gulosa_cpp"
VARIANTE_JANELAS = "v3"
SELECAO_OPERADOR = "selecao_reativa"

INSTANCIAS_TREINO = ["data/instances/ALG_20232.txt", "data/instances/VIX_20232.txt"]
INSTANCIAS_TESTE = ["data/instances/ALG_20241.txt", "data/instances/VIX_20241.txt"]

NOMES_DESTROY = [op.nome_operador for op in DESTROY_OPERATOR_STATES]
NOMES_REPAIR = [op.nome_operador for op in REPAIR_OPERATOR_STATES]


@dataclass(frozen=True)
class Tarefa:
    configuracao: str          # "base" ou "sem_<operador>"
    tipo: str                  # "base" | "destroy" | "repair"
    operador_removido: str     # "" na linha de base
    instancia: str
    semente: int
    tempo_max_s: float
    iters: Optional[int]       # None = orcamento por TEMPO (modo legado)
    overrides: Dict[str, Any]


def _params_da_tarefa(t: Tarefa) -> Dict[str, Any]:
    """Parâmetros efetivos do ALNS para uma tarefa."""
    params = dict(PARAMETROS_ALNS)
    params.update(t.overrides)
    params["selecao_operador"] = SELECAO_OPERADOR
    params["tempo_max_s"] = t.tempo_max_s
    params["debug"] = False
    # ------------------------------------------------------------------
    # ORCAMENTO EM ITERACOES (2026-09-04).
    #
    # Motivo: a campanha do irace conta orcamento em ITERACOES desde
    # 2026-09-01, e esta triagem contava em TEMPO. As duas unidades nao sao
    # equivalentes e a diferenca tem direcao conhecida: sob tempo, um operador
    # caro entrega menos iteracoes e aparece pior; sob iteracoes, ele nao paga
    # pelo custo. Medido em 2026-09-02, o custo por avaliacao varia por um
    # fator de 13 entre os cantos do espaco de busca, entao o vies nao e
    # desprezivel: a triagem podia cortar um operador que era competitivo no
    # regime em que o ALNS de fato e sintonizado e avaliado.
    #
    # Com `iters` informado, `max_iters_sem_melhoria` PRECISA sair do caminho,
    # senao a parada por estagnacao dispara antes e a rodada executa menos
    # iteracoes que as outras, o que destroi a igualdade de orcamento que e
    # todo o motivo desta unidade. Mesmo tratamento do target_runner.py.
    # ------------------------------------------------------------------
    if t.iters is not None:
        params["iters"] = int(t.iters)
        params["max_iters_sem_melhoria"] = int(t.iters) + 1
    if t.tipo == "destroy":
        params["destroy_ops_ativos"] = [n for n in NOMES_DESTROY if n != t.operador_removido]
    elif t.tipo == "repair":
        params["repair_ops_ativos"] = [n for n in NOMES_REPAIR if n != t.operador_removido]
    return params


def executar(t: Tarefa) -> Dict[str, Any]:
    """Uma rodada: construtivo fixo + ALNS. Roda num processo próprio."""
    t0 = time.perf_counter()
    rng = random.Random(t.semente)
    ctx = montar_contexto(RAIZ / t.instancia, variante_janelas=VARIANTE_JANELAS)

    from timetable.experiments.construcao import caminho_inicial
    from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo
    inicial = caminho_inicial(RAIZ, RAIZ / t.instancia)
    sol, origem = carregar_inicial(inicial, RAIZ / t.instancia, ctx)
    res = SOLVERS["alns_proposto"](sol, ctx, params=_params_da_tarefa(t), rng=rng)

    nao_alocadas = len(ctx.aulas) - res.solucao_best.total_alocadas()
    hard_ok = bool(res.avaliacao_best.hard_ok)
    fo_best = float(res.avaliacao_best.objetivo)
    custo = (
        CUSTO_INVIAVEL
        if not hard_ok
        else fo_best + PENALIDADE_NAO_ALOCADA_EXTERNA * nao_alocadas
    )
    return {
        "configuracao": t.configuracao,
        "inicial_sha256": sha256_arquivo(inicial),
        "construtivo": origem["construtivo_escolhido"],
        "tipo": t.tipo,
        "operador_removido": t.operador_removido,
        "instancia": Path(t.instancia).stem,
        "semente": t.semente,
        "custo": custo,
        "fo_best": fo_best,
        "hard_ok": hard_ok,
        "nao_alocadas": nao_alocadas,
        "iteracoes": int(res.iteracoes),
        "tempo_s": round(time.perf_counter() - t0, 3),
        "tempo_max_s": t.tempo_max_s,
        "iters_orcamento": t.iters if t.iters is not None else "",
    }


def montar_tarefas(
    instancias: Sequence[str],
    sementes: Sequence[int],
    tempo_max_s: float,
    overrides: Dict[str, Any],
    iters: Optional[int] = None,
) -> List[Tarefa]:
    tarefas: List[Tarefa] = []
    for inst in instancias:
        for s in sementes:
            tarefas.append(
                Tarefa("base", "base", "", inst, s, tempo_max_s, iters, overrides)
            )
            for nome in NOMES_DESTROY:
                tarefas.append(
                    Tarefa(f"sem_{nome}", "destroy", nome, inst, s, tempo_max_s, iters, overrides)
                )
            for nome in NOMES_REPAIR:
                tarefas.append(
                    Tarefa(f"sem_{nome}", "repair", nome, inst, s, tempo_max_s, iters, overrides)
                )
    return tarefas


def resumir(linhas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Estatística PAREADA por operador.

    Para cada (instância, semente), compara o custo da configuração reduzida com
    o custo da linha de base **do mesmo par**. Delta positivo = remover o
    operador PIOROU a solução, ou seja, o operador contribui.
    """
    base = {
        (l["instancia"], l["semente"]): l["custo"]
        for l in linhas
        if l["tipo"] == "base"
    }
    por_operador: Dict[str, List[Dict[str, Any]]] = {}
    for l in linhas:
        if l["tipo"] == "base":
            continue
        por_operador.setdefault(l["operador_removido"], []).append(l)

    resumo: List[Dict[str, Any]] = []
    for operador, ls in sorted(por_operador.items()):
        deltas: List[float] = []
        for l in ls:
            chave = (l["instancia"], l["semente"])
            if chave in base:
                deltas.append(l["custo"] - base[chave])
        if not deltas:
            continue
        custos = [l["custo"] for l in ls]
        custo_base_medio = sum(base[(l["instancia"], l["semente"])] for l in ls) / len(ls)
        delta_medio = sum(deltas) / len(deltas)
        resumo.append(
            {
                "operador": operador,
                "tipo": ls[0]["tipo"],
                "n_pares": len(deltas),
                "delta_medio": round(delta_medio, 4),
                "delta_mediana": round(median(deltas), 4),
                "delta_desvio": round(pstdev(deltas), 4) if len(deltas) > 1 else 0.0,
                "delta_medio_pct": (
                    round(100.0 * delta_medio / custo_base_medio, 3)
                    if custo_base_medio
                    else None
                ),
                "pares_piorou": sum(1 for d in deltas if d > 0),
                "pares_melhorou": sum(1 for d in deltas if d < 0),
                "pares_igual": sum(1 for d in deltas if d == 0),
                "custo_medio_sem_operador": round(sum(custos) / len(custos), 4),
                "custo_medio_base": round(custo_base_medio, 4),
            }
        )
    # Ordena por contribuição decrescente: quem mais faz falta aparece primeiro.
    resumo.sort(key=lambda r: r["delta_medio"], reverse=True)
    return resumo


def _commit_atual() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, text=True
        ).strip()
    except Exception:
        return "desconhecido"


def _escrever_csv(caminho: Path, linhas: List[Dict[str, Any]]) -> None:
    if not linhas:
        return
    with caminho.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(
        description="Análise de sensibilidade por remoção um-a-um dos operadores do ALNS."
    )
    p.add_argument(
        "--modo",
        choices=["triagem", "definitiva"],
        default="triagem",
        help=(
            "triagem: 60 s, 3 sementes, SÓ as instâncias de treino (decide corte). "
            "definitiva: 300 s, 5 sementes, as 4 instâncias (vai para a dissertação)."
        ),
    )
    p.add_argument("--instancias", nargs="*", default=None, help="sobrepõe o modo")
    p.add_argument("--sementes", type=int, default=None, help="nº de sementes")
    p.add_argument(
        "--iters",
        type=int,
        default=None,
        help=(
            "ORÇAMENTO POR RODADA, EM ITERAÇÕES. É a unidade da campanha do irace desde "
            "2026-09-01 e deve ser a mesma aqui, senão a triagem decide o corte num regime "
            "diferente do que sintoniza. Sem este argumento, cai no valor de TT_IRACE_ITERS "
            "se a variável estiver definida; sem ela, volta ao modo legado por tempo e o "
            "script AVISA."
        ),
    )
    p.add_argument(
        "--tempo-max-s",
        type=float,
        default=None,
        help=(
            "Com --iters: TETO DE SEGURANÇA em segundos, não o orçamento (default 2400, o "
            "mesmo teto da campanha). Sem --iters: orçamento por rodada, em segundos."
        ),
    )
    p.add_argument("--processos", type=int, default=4, help="rodadas simultâneas")
    p.add_argument(
        "--semente-base",
        type=int,
        default=42,
        help="1ª semente; as demais são 7, 123, 2024, 31337 (fixas e registradas)",
    )
    p.add_argument("--saida", default=None, help="diretório de saída")
    args = p.parse_args(argv)

    if args.modo == "triagem":
        instancias = args.instancias or INSTANCIAS_TREINO
        n_sementes = args.sementes or 3
    else:
        instancias = args.instancias or (INSTANCIAS_TREINO + INSTANCIAS_TESTE)
        n_sementes = args.sementes or 5

    # ------------------------------------------------------------------
    # ORCAMENTO: iteracoes por default, tempo so no modo legado.
    #
    # A fonte de verdade do numero de iteracoes e a MESMA dos wrappers do irace
    # (TT_IRACE_ITERS), para que a triagem e a campanha nao divirjam sem que
    # ninguem perceba. Ver o comentario em _params_da_tarefa.
    # ------------------------------------------------------------------
    iters = args.iters
    if iters is None:
        _env = os.environ.get("TT_IRACE_ITERS", "").strip()
        if _env.isdigit() and int(_env) > 0:
            iters = int(_env)
            print(f"[orcamento] --iters nao informado; usando TT_IRACE_ITERS = {iters}")

    if iters is not None:
        tempo = args.tempo_max_s if args.tempo_max_s is not None else 2400.0
        unidade = f"{iters} iteracoes (teto de seguranca de {tempo:.0f} s)"
    else:
        tempo = args.tempo_max_s if args.tempo_max_s is not None else (
            60.0 if args.modo == "triagem" else 300.0
        )
        unidade = f"{tempo:.0f} s de tempo de parede (MODO LEGADO)"
        print(
            "\n[AVISO] Orcamento por TEMPO. A campanha do irace conta ITERACOES desde\n"
            "        2026-09-01, e as duas unidades nao sao equivalentes: sob tempo, um\n"
            "        operador caro entrega menos iteracoes e aparece pior; sob iteracoes,\n"
            "        ele nao paga pelo custo. O custo por avaliacao varia por um fator de\n"
            "        13 entre os cantos do espaco (medido em 2026-09-02), entao a triagem\n"
            "        pode cortar um operador que era competitivo no regime da campanha.\n"
            "        Passe --iters <N> com o mesmo N da campanha.\n"
        )

    pool_sementes = [args.semente_base, 7, 123, 2024, 31337]
    while len(pool_sementes) < n_sementes:
        pool_sementes.append(pool_sementes[-1] * 2 + 1)
    sementes = pool_sementes[:n_sementes]

    carimbo = datetime.now().strftime("%Y%m%d_%H%M%S")
    dir_saida = (
        Path(args.saida)
        if args.saida
        else RAIZ / "outputs" / "analises" / "sensibilidade" / f"{carimbo}_{args.modo}"
    )
    dir_saida.mkdir(parents=True, exist_ok=True)

    tarefas = montar_tarefas(instancias, sementes, tempo, overrides={}, iters=iters)
    n_config = 1 + len(NOMES_DESTROY) + len(NOMES_REPAIR)

    manifesto = [
        f"carimbo            = {carimbo}",
        f"modo               = {args.modo}",
        f"commit             = {_commit_atual()}",
        f"host               = {socket.gethostname()}",
        f"plataforma         = {platform.platform()}",
        f"python             = {platform.python_version()}",
        f"cpus               = {os.cpu_count()}",
        f"processos          = {args.processos}",
        f"instancias         = {', '.join(Path(i).stem for i in instancias)}",
        f"sementes           = {sementes}",
        f"orcamento          = {unidade}",
        f"iters              = {iters if iters is not None else 'n/a (modo tempo)'}",
        f"tempo_max_s        = {tempo}",
        f"pythonhashseed     = {os.environ.get('PYTHONHASHSEED', '<aleatorio>')}",
        f"construtivo        = {CONSTRUTIVO_PADRAO}",
        f"variante_janelas   = {VARIANTE_JANELAS}",
        f"selecao_operador   = {SELECAO_OPERADOR}",
        f"destrutivos        = {len(NOMES_DESTROY)}",
        f"reparos            = {len(NOMES_REPAIR)}",
        f"configuracoes      = {n_config}",
        f"rodadas            = {len(tarefas)}",
        f"custo_estimado_min = {(len(tarefas) * (iters * 2.15 if iters is not None else tempo)) / 60:.1f}"
        f" min de CPU"
        + ("  (2,15 s por iteracao, medido em 2026-09-04)" if iters is not None else ""),
    ]
    (dir_saida / "manifesto.txt").write_text("\n".join(manifesto) + "\n", encoding="utf-8")
    print("\n".join(manifesto))
    print(f"\nsaida: {dir_saida}\n")

    linhas: List[Dict[str, Any]] = []
    t_ini = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.processos) as ex:
        futuros = {ex.submit(executar, t): t for t in tarefas}
        for i, fut in enumerate(as_completed(futuros), start=1):
            t = futuros[fut]
            try:
                linhas.append(fut.result())
            except Exception as exc:  # uma rodada não derruba a campanha
                print(f"[ERRO] {t.configuracao} | {t.instancia} | seed={t.semente}: {exc}")
                continue
            if i % 10 == 0 or i == len(tarefas):
                decorrido = time.perf_counter() - t_ini
                print(
                    f"  {i}/{len(tarefas)} rodadas | {decorrido/60:.1f} min | "
                    f"restam ~{(decorrido/i)*(len(tarefas)-i)/60:.1f} min"
                )

    linhas.sort(key=lambda l: (l["instancia"], l["semente"], l["configuracao"]))
    _escrever_csv(dir_saida / "rodadas.csv", linhas)
    resumo = resumir(linhas)
    _escrever_csv(dir_saida / "resumo.csv", resumo)

    print(f"\n{'operador':<32} {'tipo':<8} {'delta médio':>13} {'%':>8} {'piorou':>7}")
    print("-" * 74)
    for r in resumo:
        pct = "-" if r["delta_medio_pct"] is None else f"{r['delta_medio_pct']:.2f}"
        print(
            f"{r['operador']:<32} {r['tipo']:<8} {r['delta_medio']:>13.2f} "
            f"{pct:>8} {r['pares_piorou']:>4}/{r['n_pares']:<3}"
        )
    print(
        "\nDelta positivo = remover o operador PIOROU a solução, ou seja, ele contribui.\n"
        "Delta ~0 com 'piorou' baixo = candidato a corte.\n"
        f"CSV: {dir_saida}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
