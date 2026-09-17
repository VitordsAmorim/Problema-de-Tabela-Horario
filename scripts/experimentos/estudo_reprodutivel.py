"""Estudo pareado, com fontes congeladas e um JSON canônico por execução.

python scripts/experimentos/estudo_reprodutivel.py --modo perfil --saida outputs/campanhas/perfil_atual
python scripts/experimentos/estudo_reprodutivel.py --modo orcamentos --saida outputs/campanhas/estudo_atual
Não reutiliza nem sobrescreve diretórios. --config permite validar TOML do irace.
"""

from __future__ import annotations

import argparse
import cProfile
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import pstats
import statistics
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from zipfile import ZipFile, ZIP_DEFLATED

RAIZ = Path(os.environ.get("TIMETABLE_FONTES_ESTUDO", Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(RAIZ))

from timetable.experiments.artefatos import escrever_json, sha256_arquivo
from timetable.experiments.config_io import carregar_config_experimento
from timetable.experiments.construcao import CONSTRUTIVOS, preparar_construtivos
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.experiments.campanha import execucao_campanha

INSTANCIAS = ["ALG_20232", "VIX_20232", "ALG_20241", "VIX_20241"]


def entrada_instancia(nome):
    base = RAIZ / "data/instances/ufes"
    txt = base / (nome + ".txt")
    return txt if txt.is_file() else base / (nome + ".ctt")


def congelar(destino, args):
    fontes = sorted(
        set(
            list((RAIZ / "timetable").rglob("*.py"))
            + list((RAIZ / "config/ufes").glob("*.toml"))
            + list((RAIZ / "tests").rglob("*.py"))
            + list((RAIZ / "tuning" / "irace").rglob("*.py"))
            + [Path(__file__), RAIZ / "pyproject.toml", args.config]
        )
    )
    fontes += [entrada_instancia(n) for n in args.instancias]
    fontes += [p for p in (RAIZ / "requirements-lock.txt",) if p.exists()]
    hashes = {}
    with ZipFile(destino / "fontes.zip", "x", compression=ZIP_DEFLATED) as arquivo:
        for p in fontes:
            nome = p.relative_to(RAIZ).as_posix()
            hashes[nome] = sha256_arquivo(p)
            arquivo.write(p, nome)
    with ZipFile(destino / "fontes.zip") as arquivo:
        arquivo.extractall(destino / "fontes")
    manifesto = {
        "comando": subprocess.list2cmdline([sys.executable, *sys.argv]),
        "python": sys.version,
        "plataforma": platform.platform(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "sementes_alns": args.seeds,
        "semente_construcao": 42,
        "treino": INSTANCIAS[:2],
        "teste": INSTANCIAS[2:],
        "hashes": hashes,
        "fontes_zip_sha256": sha256_arquivo(destino / "fontes.zip"),
        "config": str(args.config),
        "perfil_pesos": carregar_perfil_pesos(destino / "fontes/config/ufes/pesos_soft.toml"),
        "modo": args.modo,
        "workers": args.workers,
        "rodadas_previstas": [
            {"instancia": n, "seed": seed, "iters": i,
             "run_id": f"seed{seed}_iters{i}_{'incremental' if inc else 'completo'}"}
            for n in args.instancias
            for seed in ([42] if args.modo == "perfil" else args.seeds)
            for i in ([20] if args.modo == "perfil" else args.iters)
            for inc in ([False, True] if args.modo == "perfil" else [True])
        ],
    }
    escrever_json(destino / "manifesto.json", manifesto, exclusivo=True)
    freeze = subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True)
    (destino / "dependencias.txt").write_text(freeze, encoding="utf-8")


def executar(tarefa):
    destino, nome, seed, iters, incremental, params, perfil = tarefa
    destino = Path(destino)
    run_id = f"seed{seed}_iters{iters}_{'incremental' if incremental else 'completo'}"
    pasta = destino / "logs"
    pasta.mkdir(exist_ok=True)
    with (pasta / f"{nome}_{run_id}.log").open("x", encoding="utf-8") as log:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            profiler = cProfile.Profile() if perfil else None
            if profiler:
                profiler.enable()
            resultado = run_instance(
                caminho_instancia=entrada_instancia(nome),
                run_id=run_id,
                args=argparse.Namespace(elite=0.5),
                raiz=destino,
                seed_utilizada=seed,
                construtivos_a_executar=list(CONSTRUTIVOS),
                config=ExperimentConfig(
                    dir_construtivos=str(destino / "construtivos"),
                    seed_construcao_esperada=42,
                    inicial_sha256_esperado=json.loads(
                        (destino / "manifesto.json").read_text(encoding="utf-8")
                    )["iniciais"][nome]["sha256"],
                    manifesto_iniciais_obrigatorio=True,
                    parametros_alns={
                        **params,
                        "iters": iters,
                        "max_iters_sem_melhoria": iters + 1,
                        "tempo_max_s": 2400,
                        "avaliacao_incremental": incremental,
                    },
                ),
            )
            if profiler:
                profiler.disable()
                profiler.dump_stats(str(pasta / f"{nome}_{run_id}.prof"))
                pstats.Stats(profiler, stream=log).sort_stats("cumtime").print_stats(25)
    return {
        "instancia": nome,
        "seed": seed,
        "iters": iters,
        "incremental": incremental,
        "run_id": run_id,
        "fo_inicial": resultado["antes"]["avaliacao"]["objetivo"],
        "fo": resultado["depois"]["avaliacao"]["objetivo"],
        "hard_ok": resultado["depois"]["avaliacao"]["hard_ok"],
        "tempo_s": resultado["tempos_s"]["alns"],
        "orcamento_completo": resultado["orcamento"]["orcamento_completo"],
    }


def resumir(destino, resultados):
    grupos = {}
    for r in resultados:
        grupos.setdefault((r["instancia"], r["iters"], r["incremental"]), []).append(r)
    resumo = []
    for (nome, iters, incremental), rs in sorted(grupos.items()):
        fos = [r["fo"] for r in rs]
        resumo.append(
            {
                "instancia": nome,
                "iters": iters,
                "incremental": incremental,
                "n": len(rs),
                "fo_inicial": rs[0]["fo_inicial"],
                "fo_min": min(fos),
                "fo_media": statistics.mean(fos),
                "fo_mediana": statistics.median(fos),
                "fo_desvio": statistics.stdev(fos) if len(fos) > 1 else None,
                "tempo_medio_s": statistics.mean(r["tempo_s"] for r in rs),
                "factiveis": sum(r["hard_ok"] for r in rs),
                "orcamentos_completos": sum(r["orcamento_completo"] for r in rs),
            }
        )
    escrever_json(
        destino / "resumo.json", {"grupos": resumo, "execucoes": resultados}, exclusivo=True
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--modo", choices=["perfil", "orcamentos"], required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--config", type=Path, default=RAIZ / "config" / "ufes" / "experimento.toml")
    ap.add_argument("--instancias", nargs="+", choices=[*INSTANCIAS, "toy_UFES"],
                    default=INSTANCIAS)
    ap.add_argument("--seeds", nargs="+", type=int, default=[42, 43, 44, 45, 46])
    ap.add_argument("--iters", nargs="+", type=int, default=[200, 740, 1500])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--fechar", action="store_true",
                    help="Fecha em ZIP e move originais para to_delete após a validação.")
    args = ap.parse_args()
    args.config = args.config.resolve()
    if os.environ.get("PYTHONHASHSEED") != "0":
        ap.error("Defina PYTHONHASHSEED=0 antes de iniciar o Python.")
    if args.workers < 1 or any(i < 1 for i in args.iters):
        ap.error("workers e iters devem ser positivos.")
    if len(set(args.seeds)) != len(args.seeds) or len(set(args.iters)) != len(args.iters):
        ap.error("Sementes e orçamentos não podem conter duplicatas.")
    destino = args.saida.resolve()
    destino.mkdir(parents=True, exist_ok=False)
    with execucao_campanha(destino):
        _rodar(args, destino)
    if args.fechar:
        from timetable.experiments.fechamento import fechar_campanha
        pacote, resumo = fechar_campanha(destino, mover_originais=True)
        print(f"Pacote: {pacote}\nResumo publicado: {resumo}")


def _rodar(args, destino):
    congelar(destino, args)
    # Os processos de busca importarão a cópia congelada; edições posteriores
    # no checkout não alteram uma campanha em andamento.
    os.environ["TIMETABLE_FONTES_ESTUDO"] = str(destino / "fontes")
    params = carregar_config_experimento(args.config)["parametros"]["alns"]
    for nome in args.instancias:
        path = entrada_instancia(nome)
        print(f"Preparando quatro construtivos: {nome}", flush=True)
        preparar_construtivos(
            montar_contexto(path, perfil_pesos=carregar_perfil_pesos(
                destino / "fontes/config/ufes/pesos_soft.toml")),
            path, destino / "construtivos" / nome / "melhor.json", seed=42
        )
    from timetable.experiments.iniciais import registrar_manifesto

    conjunto = registrar_manifesto(destino / "construtivos")
    path_manifesto = destino / "manifesto.json"
    manifesto = json.loads(path_manifesto.read_text(encoding="utf-8"))
    manifesto["iniciais"] = conjunto["iniciais"]
    escrever_json(path_manifesto, manifesto)
    perfil = args.modo == "perfil"
    tarefas = [
        (str(destino), nome, seed, iters, inc, params, perfil)
        for nome in args.instancias
        for seed in ([42] if perfil else args.seeds)
        for iters in ([20] if perfil else args.iters)
        for inc in ([False, True] if perfil else [True])
    ]
    resultados = []
    # Perfis sequenciais evitam confundir a medição com disputa de CPU.
    with ProcessPoolExecutor(max_workers=1 if perfil else args.workers) as pool:
        pendentes = [pool.submit(executar, tarefa) for tarefa in tarefas]
        for futuro in as_completed(pendentes):
            r = futuro.result()
            resultados.append(r)
            print(f"{len(resultados)}/{len(tarefas)} {r}", flush=True)
    resumir(destino, resultados)


if __name__ == "__main__":
    main()
