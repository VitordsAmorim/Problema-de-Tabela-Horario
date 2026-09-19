"""Campanhas irace executadas com fontes congelados, sem alterar registros ALNS."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from importlib.metadata import distributions
import io
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from timetable.experiments.armazenamento import nome_seguro
from timetable.experiments.artefatos import escrever_json, sha256_arquivo
from timetable.experiments.campanha import execucao_campanha
from timetable.experiments.fechamento import _fontes, inventario, ler
from timetable.experiments.iniciais import preparar_conjunto

RAIZ = Path(__file__).resolve().parents[2]


def ambiente(rscript: str) -> dict:
    r = subprocess.run([rscript, "--vanilla", "-e",
                        'cat(as.character(getRversion()), "\\n", '
                        'as.character(packageVersion("irace")), sep="")'],
                       capture_output=True, text=True, check=True)
    return {"python": platform.python_version(), "r_irace": r.stdout.strip(),
            "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
            "dependencias": sorted(f"{d.metadata['Name']}=={d.version}"
                                   for d in distributions())}


def fontes_projeto(raiz: Path) -> dict[str, str]:
    paths = list((raiz / "timetable").rglob("*.py"))
    paths += [p for p in (raiz / "tuning/irace").rglob("*")
              if p.is_file() and "__pycache__" not in p.parts
              and (p.suffix in {".py", ".R", ".txt", ".toml", ".ps1", ".sh", ".bat"}
                   or p.name == "target-runner")]
    paths += list((raiz / "data/instances").glob("*.txt"))
    paths += list((raiz / "data/instances").glob("*.ctt"))
    paths += [raiz / p for p in ("config/experimento.toml", "config/pesos_soft.toml",
                                "requirements-lock.txt", "pyproject.toml")]
    return {p.relative_to(raiz).as_posix(): sha256_arquivo(p) for p in sorted(set(paths))}


def preparar(destino: Path, cenario: str, protocolo: dict, runtime: dict,
             *, raiz: Path = RAIZ) -> dict:
    """Cria uma vez; código, ambiente e orçamento divergentes exigem outra campanha."""
    nome_seguro(cenario)
    if not (raiz / f"tuning/irace/scenarios/{cenario}/scenario.txt").is_file():
        raise ValueError("Cenário ativo inexistente.")
    if runtime["python"] != "3.11.9" or runtime["pythonhashseed"] != "0":
        raise ValueError("Use Python 3.11.9 e PYTHONHASHSEED=0.")
    hashes = fontes_projeto(raiz)
    if destino.exists():
        m = ler(destino / "manifesto.json")
        if (m.get("tipo") != "campanha_irace" or m["cenario"] != cenario
                or m["protocolo"] != protocolo or m["ambiente"] != runtime
                or m["hashes"] != hashes):
            raise ValueError("Campanha incompatível com fontes/ambiente/protocolo atuais.")
        _fontes(destino, m)
        preparar_conjunto(destino / "construtivos")
        if inventario(destino / "construtivos") != m["iniciais_hashes"]:
            raise ValueError("Iniciais da campanha alteradas.")
        return m
    destino.mkdir(parents=True, exist_ok=False)
    preparar_conjunto(destino / "construtivos")
    with ZipFile(destino / "fontes.zip", "x", compression=ZIP_DEFLATED) as z:
        for nome, sha in hashes.items():
            dados = (raiz / nome).read_bytes()
            from timetable.experiments.fechamento import digest
            if digest(dados) != sha:
                raise ValueError(f"Fonte mudou durante o congelamento: {nome}")
            z.writestr(nome, dados)
    with ZipFile(destino / "fontes.zip") as z:
        z.extractall(destino / "fontes")
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=raiz,
                         capture_output=True, text=True)
    m = {"versao": 1, "tipo": "campanha_irace", "cenario": cenario,
         "protocolo": protocolo, "ambiente": runtime, "hashes": hashes,
         "fontes_zip_sha256": sha256_arquivo(destino / "fontes.zip"),
         "iniciais_hashes": inventario(destino / "construtivos"),
         "commit": git.stdout.strip(), "criado": datetime.now(timezone.utc).isoformat()}
    escrever_json(destino / "manifesto.json", m, exclusivo=True)
    (destino / "dependencias.txt").write_text("\n".join(runtime["dependencias"]) + "\n")
    _fontes(destino, m)
    return m


def inspecionar_rdata(path: Path, rscript: str, script: Path | None = None) -> dict:
    script = script or RAIZ / "tuning/irace/bin/registro_campanha.R"
    p = subprocess.run([rscript, "--vanilla", str(script), "inspecionar", str(path)],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    rows = list(csv.DictReader(io.StringIO(p.stdout)))
    if len(rows) != 1:
        raise ValueError("Resposta inválida ao conferir Rdata.")
    return rows[0]


def executar(args: argparse.Namespace, destino: Path | None = None) -> int:
    destino = destino or (RAIZ / "outputs/campanhas" / nome_seguro(args.campanha)).resolve()
    if (RAIZ / "outputs/arquivo" / f"{destino.name}.zip").exists():
        raise ValueError("Campanha fechada; não acrescentar rodadas ao acervo publicado.")
    if not 1 <= args.rodada <= args.rodadas or args.iters < 1 or args.tempo <= 0:
        raise ValueError("Rodada ou orçamento inválido.")
    protocolo = {"rodadas": args.rodadas, "iters": args.iters, "tempo": args.tempo,
                 "parallel": args.parallel, "max_experiments": args.max_experiments,
                 "solver": os.environ.get("TT_IRACE_SOLVER", "alns_proposto"),
                 "selecao": os.environ.get("TT_IRACE_SELECAO", "selecao_reativa"),
                 "temperatura": os.environ.get("TT_IRACE_TEMPERATURA_MODO", "auto")}
    m = preparar(destino, args.cenario, protocolo, ambiente(args.rscript))
    if args.preparar:
        print(f"Campanha preparada: {destino}")
        return 0
    if args.seed <= 0:
        texto = (destino / f"fontes/tuning/irace/scenarios/{args.cenario}/scenario.txt"
                 ).read_text(encoding="utf-8-sig")
        match = re.search(r"(?m)^\s*seed\s*=\s*(\d+)\s*(?:#.*)?$", texto)
        if not match:
            raise ValueError("Informe uma semente positiva explícita.")
        args.seed = int(match[1]) + args.rodada - 1
    rodada_base = destino / f"rodada_{args.rodada:02d}"
    rodada = rodada_base
    if rodada.exists() and not args.recuperar:
        raise FileExistsError(f"Rodada preservada já existe: {rodada}")
    recuperacao = None
    if args.recuperar:
        if args.recuperar == "auto":
            raise ValueError("Retomada exige caminho explícito da rodada interrompida.")
        recuperacao = Path(args.recuperar).resolve()
        if recuperacao.is_dir():
            recuperacao /= "irace.Rdata"
        anterior = ler(recuperacao.parent / "rodada.json")
        if (not recuperacao.is_relative_to(rodada_base) or anterior["seed_irace"] != args.seed
                or anterior["manifesto_sha256"] != sha256_arquivo(destino / "manifesto.json")
                or ler(recuperacao.parent / "execucao.json")["estado"] != "falhou"):
            raise ValueError("Retomada exige tentativa falha da mesma rodada e semente.")
        tentativas = [rodada_base, *sorted(rodada_base.glob("tentativa_*"))]
        if recuperacao.parent != tentativas[-1]:
            raise ValueError("Retome somente a última tentativa da rodada.")
        rodada = rodada_base / f"tentativa_{len(tentativas) + 1:02d}"
    for path in destino.glob("rodada_*/rodada.json"):
        if ler(path)["seed_irace"] == args.seed and recuperacao is None:
            raise ValueError("Semente repetida entre corridas independentes.")
    rodada.mkdir()
    if recuperacao is None:
        reservas = destino / "sementes"
        reservas.mkdir(exist_ok=True)
        escrever_json(reservas / f"{args.seed}.json", {"rodada": args.rodada}, exclusivo=True)
    fontes = destino / "fontes"
    inicial = destino / "construtivos/manifesto.json"
    perfil = fontes / "config/pesos_soft.toml"
    env = {k: v for k, v in os.environ.items() if not k.startswith("TT_")}
    env.update(TT_PYTHON=sys.executable, PYTHONHASHSEED="0", PYTHONUTF8="1",
               PYTHONDONTWRITEBYTECODE="1", TT_IRACE_EXECDIR=str(rodada),
               TT_IRACE_ITERS=str(args.iters), TT_IRACE_TEMPO_MAX_S=str(args.tempo),
               TT_IRACE_SOLVER=protocolo["solver"], TT_IRACE_SELECAO=protocolo["selecao"],
               TT_IRACE_TEMPERATURA_MODO=protocolo["temperatura"],
               TT_IRACE_INICIAIS_MANIFESTO=str(inicial),
               TT_IRACE_INICIAIS_SHA256=sha256_arquivo(inicial),
               TT_IRACE_PESOS_SOFT=str(perfil), TT_IRACE_PESOS_SHA256=sha256_arquivo(perfil))
    proto = fontes / f"tuning/irace/scenarios/{args.cenario}/protocolo.toml"
    if proto.exists():
        env["TT_IRACE_PROTOCOLO"] = str(proto)
    runner = "tuning/irace/target-runner" + (".bat" if os.name == "nt" else "")
    if os.name != "nt":
        (fontes / runner).chmod(0o755)
    cmd = [args.rscript, "--vanilla", str(fontes / "tuning/irace/bin/registro_campanha.R"),
           "executar", "--scenario", f"tuning/irace/scenarios/{args.cenario}/scenario.txt",
           "--target-runner", runner, "--exec-dir", str(rodada),
           "--log-file", "irace.Rdata", "--seed", str(args.seed)]
    for flag, value in (("--parallel", args.parallel),
                        ("--max-experiments", args.max_experiments)):
        if value:
            cmd += [flag, str(value)]
    if recuperacao:
        shutil.copy2(recuperacao, rodada / "recuperacao.Rdata")
        cmd += ["--recovery-file", str(rodada / "recuperacao.Rdata")]
    meta = {"rodada": args.rodada, "seed_irace": args.seed,
            "manifesto_sha256": sha256_arquivo(destino / "manifesto.json"),
            "retomada_de": recuperacao.relative_to(destino).as_posix() if recuperacao else None,
            "recuperacao_sha256": sha256_arquivo(recuperacao) if recuperacao else None,
            "comando": cmd, "host": platform.node(), "plataforma": platform.platform(),
            "processador": platform.processor(), "cpus": os.cpu_count(), "ambiente": env}
    # Somente variáveis experimentais, nunca credenciais herdadas do processo.
    meta["ambiente"] = {k: v for k, v in env.items()
                        if k.startswith("TT_") or k in {"PYTHONHASHSEED", "PYTHONUTF8"}}
    escrever_json(rodada / "rodada.json", meta, exclusivo=True)
    with execucao_campanha(rodada):
        with (rodada / "irace.stdout.log").open("x", encoding="utf-8") as log:
            proc = subprocess.Popen(cmd, cwd=fontes, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True,
                                    encoding="utf-8", errors="replace",
                                    creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP
                                                   if os.name == "nt" else 0),
                                    start_new_session=os.name != "nt")
            try:
                for line in proc.stdout:
                    log.write(line)
                    log.flush()
                    if args.verboso or re.match(r"^(\||#.*(Iteration|Finished)|Error|Warning)", line):
                        print(line, end="", flush=True)
                rc = proc.wait()
            except BaseException:
                # Não deixar workers escrevendo depois de registrar a interrupção.
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                                   capture_output=True, check=False)
                else:
                    import signal
                    os.killpg(proc.pid, signal.SIGTERM)
                proc.wait()
                raise
        if rc:
            raise RuntimeError(f"irace terminou com código {rc}. Consulte {rodada}")
        _fontes(destino, m)
        registro = inspecionar_rdata(rodada / "irace.Rdata", args.rscript,
                                    fontes / "tuning/irace/bin/registro_campanha.R")
        registro["rdata_sha256"] = sha256_arquivo(rodada / "irace.Rdata")
        if int(registro["seed"]) != args.seed:
            raise ValueError("A semente efetiva do Rdata diverge da rodada planejada.")
        avisos = rodada / "avisos_orcamento.log"
        registro["avisos_orcamento"] = len(avisos.read_text().splitlines()) if avisos.exists() else 0
        escrever_json(rodada / "resultado_irace.json", registro, exclusivo=True)
    print(f"Rodada concluída: {rodada}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--campanha")
    p.add_argument("--teste", action="store_true",
                   help="Racing descartável; orçamento continua sendo o informado.")
    p.add_argument("--cenario", default="alns_reativo_740")
    p.add_argument("--rscript", default="Rscript")
    p.add_argument("--rodada", type=int, default=1)
    p.add_argument("--rodadas", type=int, default=10)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--iters", type=int, default=740)
    p.add_argument("--tempo", type=float, default=2400)
    p.add_argument("--parallel", type=int, default=0)
    p.add_argument("--max-experiments", type=int, default=0)
    p.add_argument("--recuperar")
    p.add_argument("--preparar", action="store_true")
    p.add_argument("--verboso", action="store_true")
    try:
        args = p.parse_args()
        if args.teste:
            if args.campanha or args.recuperar or args.preparar or args.rodada != 1:
                p.error("--teste executa uma corrida nova em área substituível.")
            from timetable.experiments.armazenamento import area_teste
            args.rodadas = 1
            with area_teste(RAIZ, "irace_campanha") as destino:
                return executar(args, destino / "campanha")
        if not args.campanha:
            p.error("Informe --campanha ou --teste.")
        return executar(args)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"Campanha recusada: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
