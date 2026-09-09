"""Ablação pareada do ALNS de produção, com fontes e iniciais congeladas.

Triagem usa exclusivamente ALG_20232/VIX_20232. Cada rodada tem JSON canônico,
log e o mesmo orçamento em iterações. Não elimina operadores automaticamente.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
from dataclasses import asdict, dataclass
from datetime import datetime
import json
import math
import os
from pathlib import Path
import platform
import socket
import statistics
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from zipfile import ZIP_DEFLATED, ZipFile

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.artefatos import carregar_inicial, escrever_json, sha256_arquivo
from timetable.experiments.config_io import carregar_config_experimento
from timetable.experiments.construcao import caminho_inicial
from timetable.experiments.pipeline import montar_contexto
from timetable.evaluation.pesos import carregar_perfil_pesos
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.experiments.campanha import execucao_campanha
from timetable.solver.alns import DESTROY_OPERATOR_STATES, REPAIR_OPERATOR_STATES

INSTANCIAS_TREINO = ["data/instances/ALG_20232.txt", "data/instances/VIX_20232.txt"]
INSTANCIAS_TESTE = ["data/instances/ALG_20241.txt", "data/instances/VIX_20241.txt"]
INSTANCIA_VERIFICACAO = "data/instances/toy_UFES.ctt"
NOMES_DESTROY = [op.nome_operador for op in DESTROY_OPERATOR_STATES]
NOMES_REPAIR = [op.nome_operador for op in REPAIR_OPERATOR_STATES]


@dataclass(frozen=True)
class Tarefa:
    configuracao: str
    tipo: str
    operador_removido: str
    instancia: str
    semente: int
    tempo_max_s: float
    iters: int
    overrides: dict
    inicial: str = ""
    saida: str = ""


def portfolio(params, chave, catalogo):
    selecionados = params.get(chave)
    if selecionados is None:
        return list(catalogo)
    if len(set(selecionados)) != len(selecionados) or set(selecionados) - set(catalogo):
        raise ValueError(f"Portfólio inválido: {chave}")
    if len(selecionados) < 2:
        raise ValueError(f"Ablação exige pelo menos dois operadores em {chave}")
    return [n for n in catalogo if n in selecionados]


def _params_da_tarefa(t):
    params = dict(t.overrides)
    params.update(iters=t.iters, max_iters_sem_melhoria=t.iters + 1,
                  tempo_max_s=t.tempo_max_s, selecao_operador="selecao_reativa")
    if t.tipo != "base":
        chave = "destroy_ops_ativos" if t.tipo == "destroy" else "repair_ops_ativos"
        catalogo = NOMES_DESTROY if t.tipo == "destroy" else NOMES_REPAIR
        params[chave] = [n for n in portfolio(params, chave, catalogo)
                         if n != t.operador_removido]
    return params


def montar_tarefas(instancias, sementes, tempo_max_s, overrides, iters):
    ds = portfolio(overrides, "destroy_ops_ativos", NOMES_DESTROY)
    rs = portfolio(overrides, "repair_ops_ativos", NOMES_REPAIR)
    variantes = [("base", "base", "")]
    variantes += [(f"sem_{n}", "destroy", n) for n in ds]
    variantes += [(f"sem_{n}", "repair", n) for n in rs]
    return [Tarefa(nome, tipo, op, inst, seed, tempo_max_s, iters, overrides)
            for inst in instancias for seed in sementes for nome, tipo, op in variantes]


def executar(t):
    nome = Path(t.instancia).stem
    run_id = f"{t.configuracao}_seed{t.semente}"
    log = Path(t.saida) / "logs" / f"{nome}_{run_id}.log"
    with log.open("x", encoding="utf-8") as fh:
        with contextlib.redirect_stdout(fh), contextlib.redirect_stderr(fh):
            r = run_instance(
                caminho_instancia=RAIZ / t.instancia, run_id=run_id,
                args=argparse.Namespace(elite=0.5), raiz=Path(t.saida),
                seed_utilizada=t.semente, construtivos_a_executar=[],
                config=ExperimentConfig(solucao_inicial=t.inicial,
                                        parametros_alns=_params_da_tarefa(t)),
            )
    av = r["depois"]["avaliacao"]
    completa = r["orcamento"]["orcamento_completo"] and r["execucao_status"] == "concluida"
    return {
        "configuracao": t.configuracao, "tipo": t.tipo,
        "operador_removido": t.operador_removido, "instancia": nome, "semente": t.semente,
        "inicial_sha256": r["construcao"]["arquivo_sha256"],
        "construtivo": r["construcao"]["construtivo"],
        "fo_inicial": r["antes"]["avaliacao"]["objetivo"], "fo_best": av["objetivo"],
        "hard_ok": av["hard_ok"], "violacoes_duras": len(av["violacoes_hard"]),
        "iteracoes": r["orcamento"]["iteracoes_executadas"], "iters_orcamento": t.iters,
        "orcamento_completo": completa, "tempo_s": r["tempos_s"]["alns"],
        "status": "concluida" if completa and av["hard_ok"] else "incomparavel",
        "arquivo": f"outputs/execucoes/{nome}/{run_id}.json", "erro": "",
    }


def par_valido(linha, base):
    return bool(base and all(
        r.get("status") == "concluida" and r.get("hard_ok")
        and r.get("orcamento_completo") and math.isfinite(r["fo_best"])
        and r["iteracoes"] == r["iters_orcamento"]
        for r in (linha, base)
    ) and linha["inicial_sha256"] == base["inicial_sha256"]
        and linha["iters_orcamento"] == base["iters_orcamento"])


def resumir(linhas):
    """Delta = FO sem operador - FO base; separa instâncias e pares inválidos."""
    base = {(r["instancia"], r["semente"]): r for r in linhas if r["tipo"] == "base"}
    grupos = {}
    for r in linhas:
        if r["tipo"] != "base":
            grupos.setdefault((r["instancia"], r["tipo"], r["operador_removido"]), []).append(r)
    resumo = []
    for (inst, tipo, op), rs in sorted(grupos.items()):
        pares = [(r, base.get((inst, r["semente"]))) for r in rs]
        validos = [(r, b) for r, b in pares if par_valido(r, b)]
        ds = [r["fo_best"] - b["fo_best"] for r, b in validos]
        resumo.append({
            "instancia": inst, "tipo": tipo, "operador": op,
            "n_pares_previstos": len(rs), "n_pares_validos": len(ds),
            "n_pares_invalidos": len(rs) - len(ds), "comparacao_completa": len(ds) == len(rs),
            "delta_medio": statistics.mean(ds) if ds else None,
            "delta_mediana": statistics.median(ds) if ds else None,
            "delta_desvio_amostral": statistics.stdev(ds) if len(ds) > 1 else None,
            "pares_piorou": sum(d > 0 for d in ds), "pares_melhorou": sum(d < 0 for d in ds),
            "pares_igual": sum(d == 0 for d in ds),
            "tempo_medio_sem_s": statistics.mean(r["tempo_s"] for r, _ in validos) if ds else None,
            "tempo_medio_base_s": statistics.mean(b["tempo_s"] for _, b in validos) if ds else None,
        })
    return resumo


def _escrever_csv(path, linhas):
    if not linhas:
        return
    campos = list(dict.fromkeys(k for r in linhas for k in r))
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)


def rodar_campanha(manifesto):
    with execucao_campanha(Path(manifesto).parent):
        return _rodar_campanha(manifesto)


def _rodar_campanha(manifesto):
    m = json.loads(Path(manifesto).read_text(encoding="utf-8"))
    destino = Path(manifesto).parent
    tarefas = [Tarefa(**t) for t in m["tarefas"]]
    linhas = []
    inicio = time.perf_counter()
    with ProcessPoolExecutor(max_workers=m["processos"]) as pool:
        futuros = {pool.submit(executar, t): t for t in tarefas}
        for n, futuro in enumerate(as_completed(futuros), 1):
            t = futuros[futuro]
            try:
                r = futuro.result()
            except Exception as exc:
                r = {"configuracao": t.configuracao, "tipo": t.tipo,
                     "operador_removido": t.operador_removido,
                     "instancia": Path(t.instancia).stem, "semente": t.semente,
                     "status": "erro", "erro": repr(exc)}
            linhas.append(r)
            # Checkpoint após CADA rodada, inclusive erros; não espera toda a campanha.
            escrever_json(destino / "rodadas.json", {"rodadas": linhas})
            print(f"[{n}/{len(tarefas)}] {r['instancia']} | {t.configuracao} | "
                  f"seed={t.semente} | {r['status']} | FO={r.get('fo_best', '-')} | "
                  f"{(time.perf_counter()-inicio)/60:.1f} min", flush=True)
    linhas.sort(key=lambda r: (r["instancia"], r["semente"], r["configuracao"]))
    resumo = resumir(linhas)
    if m.get("exportar_csv", False):
        _escrever_csv(destino / "rodadas.csv", linhas)
        _escrever_csv(destino / "resumo.csv", resumo)
    ok = all(r["status"] == "concluida" for r in linhas) and all(
        r["comparacao_completa"] for r in resumo
    )
    escrever_json(destino / "resumo.json", {
        "campanha_completa": ok, "rodadas_previstas": len(tarefas),
        "rodadas_concluidas": sum(r["status"] == "concluida" for r in linhas),
        "grupos": resumo,
        "interpretacao": "Delta positivo: retirar piorou; negativo: retirar melhorou; zero: empate.",
    })
    print(f"Resultados: {destino}. Sem remoção automática de operadores.", flush=True)
    return 0 if ok else 2


def preparar_campanha(args, config, instancias, sementes, iters, tempo):
    destino = args.saida.resolve()
    iniciais = args.dir_construtivos or Path(config["execucao"]["dir_construtivos"])
    if not iniciais.is_absolute():
        iniciais = RAIZ / iniciais
    params = config["parametros"]["alns"]
    if params["selecao_operador"] != "selecao_reativa":
        raise ValueError("A ablação utiliza a seleção reativa de produção.")
    tarefas = montar_tarefas(instancias, sementes, tempo, params, iters)
    origens = {}
    for inst in instancias:
        path = caminho_inicial(RAIZ, inst, iniciais)
        _, origem = carregar_inicial(path, RAIZ / inst, montar_contexto(RAIZ / inst))
        origens[inst] = {"arquivo": str(path), "sha256": sha256_arquivo(path),
                         "construtivo": origem["construtivo_escolhido"],
                         "seed_construcao": origem["seed_construcao"]}
    # Nunca reutilizar uma campanha ou sobrescrever iniciais usadas por outra.
    destino.mkdir(parents=True, exist_ok=False)
    (destino / "logs").mkdir()
    fontes = destino / "fontes"
    paths = sorted(set((RAIZ / "timetable").rglob("*.py")) |
                   set((RAIZ / "config").glob("*.toml")) |
                   {Path(__file__).resolve(), RAIZ / "requirements-lock.txt",
                    RAIZ / "pyproject.toml", args.config.resolve()} |
                   {RAIZ / i for i in instancias})
    hashes = {}
    with ZipFile(destino / "fontes.zip", "x", compression=ZIP_DEFLATED) as z:
        for p in paths:
            relativo = p.relative_to(RAIZ).as_posix()
            hashes[relativo] = sha256_arquivo(p)
            z.write(p, relativo)
        for inst, origem in origens.items():
            relativo = f"iniciais/{Path(inst).stem}/melhor.json"
            hashes[relativo] = origem["sha256"]
            z.write(origem["arquivo"], relativo)
    with ZipFile(destino / "fontes.zip") as z:
        z.extractall(fontes)
    registros = []
    for t in tarefas:
        d = asdict(t)
        d.update(inicial=str(fontes / "iniciais" / Path(t.instancia).stem / "melhor.json"),
                 saida=str(destino))
        registros.append(d)
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip()
        sujo = subprocess.check_output(["git", "status", "--porcelain"], cwd=RAIZ, text=True)
    except (OSError, subprocess.CalledProcessError):
        commit, sujo = "indisponivel", "indisponivel"
    escrever_json(destino / "manifesto.json", {
        "exportar_csv": args.exportar_csv,
        "modo": args.modo, "comando": subprocess.list2cmdline([sys.executable, *sys.argv]),
        "commit": commit, "git_status": sujo, "host": socket.gethostname(),
        "python": sys.version, "plataforma": platform.platform(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"), "processos": args.processos,
        "sementes": sementes, "iters": iters, "teto_tempo_s": tempo,
        "config": str(args.config.resolve()), "iniciais": origens,
        "hashes": hashes, "fontes_zip_sha256": sha256_arquivo(destino / "fontes.zip"),
        "perfil_pesos": carregar_perfil_pesos(fontes / "config/pesos_soft.toml"),
        "tarefas": registros,
    }, exclusivo=True)
    (destino / "dependencias.txt").write_text(subprocess.check_output(
        [sys.executable, "-m", "pip", "freeze"], text=True), encoding="utf-8")
    print(f"Campanha: {len(tarefas)} rodadas; {iters} iterações; sementes {sementes}.\n"
          f"Fontes e iniciais congeladas em {destino}", flush=True)
    return destino


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modo", choices=["triagem", "definitiva", "verificacao"], default="triagem")
    p.add_argument("--config", type=Path, default=RAIZ / "config" / "experimento.toml")
    p.add_argument("--instancias", nargs="+")
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--seeds", nargs="+", type=int)
    grupo.add_argument("--sementes", type=int, help="Quantidade de sementes consecutivas")
    p.add_argument("--semente-base", type=int, default=42)
    p.add_argument("--iters", type=int, help="Default: orçamento do TOML")
    p.add_argument("--tempo-max-s", type=float, default=2400.0)
    p.add_argument("--processos", type=int, default=4)
    p.add_argument("--dir-construtivos", type=Path)
    p.add_argument("--saida", type=Path)
    p.add_argument("--exportar-csv", action="store_true",
                   help="Gera também CSVs derivados ao terminar (opcional).")
    p.add_argument("--fechar", action="store_true",
                   help="Fecha em ZIP e move originais para to_delete após a validação.")
    p.add_argument("--executar-manifesto", type=Path, help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    if args.executar_manifesto:
        return rodar_campanha(args.executar_manifesto)
    if os.environ.get("PYTHONHASHSEED") != "0":
        p.error("Defina PYTHONHASHSEED=0 antes de iniciar o Python.")
    if args.processos < 1 or not math.isfinite(args.tempo_max_s) or args.tempo_max_s <= 0:
        p.error("processos e tempo-max-s devem ser positivos e finitos.")
    if args.sementes is not None and args.sementes < 1:
        p.error("sementes deve ser positivo.")
    sementes = args.seeds or list(range(args.semente_base, args.semente_base + (args.sementes or 3)))
    if len(set(sementes)) != len(sementes):
        p.error("Sementes duplicadas não são réplicas independentes.")
    permitidas = (INSTANCIAS_TREINO if args.modo == "triagem" else
                  [INSTANCIA_VERIFICACAO] if args.modo == "verificacao" else
                  INSTANCIAS_TREINO + INSTANCIAS_TESTE)
    instancias = args.instancias or permitidas
    if not set(instancias) <= set(permitidas) or len(set(instancias)) != len(instancias):
        p.error(f"Instâncias permitidas neste modo, sem duplicatas: {permitidas}")
    try:
        config = carregar_config_experimento(args.config)
        iters = args.iters if args.iters is not None else config["parametros"]["alns"]["iters"]
        if iters < 1:
            p.error("iters deve ser positivo.")
        args.saida = args.saida or RAIZ / "outputs" / "analises" / "sensibilidade" / (
            f"{datetime.now():%Y%m%d_%H%M%S_%f}_{args.modo}"
        )
        destino = preparar_campanha(args, config, instancias, sementes, iters, args.tempo_max_s)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    # Novo interpretador e seus workers importam exclusivamente a cópia congelada.
    retorno = subprocess.call([
        sys.executable, str(destino / "fontes" / "scripts" / Path(__file__).name),
        "--executar-manifesto", str(destino / "manifesto.json"),
    ])
    if retorno == 0 and args.fechar:
        from timetable.experiments.fechamento import fechar_campanha
        pacote, resumo = fechar_campanha(destino, mover_originais=True)
        print(f"Pacote: {pacote}\nResumo publicado: {resumo}")
    return retorno


if __name__ == "__main__":
    raise SystemExit(main())
