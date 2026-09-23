"""irace --check em uma pasta reutilizável; nunca inicia uma campanha de racing."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from timetable.experiments.armazenamento import area_teste
from timetable.problems.ufes.evaluation.pesos import congelar_perfil_pesos


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cenario", required=True)
    ap.add_argument("--runner", required=True)
    ap.add_argument("--rscript")
    ap.add_argument("--parallel", type=int, default=0)
    args = ap.parse_args(argv)
    raiz = Path(__file__).resolve().parents[2]
    with area_teste(raiz, "irace_check") as destino:
        from timetable.experiments.iniciais import preparar_conjunto
        from timetable.experiments.artefatos import sha256_arquivo

        from timetable.experiments.protocolo_irace import instancias_treino

        preparar_conjunto(destino / "construtivos",
                          instancias=instancias_treino(raiz / args.cenario, raiz))
        manifesto = destino / "construtivos/manifesto.json"
        perfil = destino / "pesos_soft.toml"
        sha = congelar_perfil_pesos(perfil)["sha256"]
        env = {**os.environ, "TT_IRACE_PESOS_SOFT": str(perfil),
               "TT_IRACE_PESOS_SHA256": sha,
               "TT_IRACE_INICIAIS_MANIFESTO": str(manifesto),
               "TT_IRACE_INICIAIS_SHA256": sha256_arquivo(manifesto)}
        argumentos = ["--scenario", args.cenario, "--target-runner", args.runner,
                      "--exec-dir", destino.relative_to(raiz).as_posix(),
                      "--log-file", "irace.Rdata", "--check"]
        if args.parallel:
            argumentos += ["--parallel", str(args.parallel)]
        comando = ([args.rscript, "-e", "library(irace); irace_cmdline(commandArgs(TRUE))"]
                   if args.rscript else ["irace"])
        with (destino / "irace.stdout.log").open("w", encoding="utf-8") as log:
            proc = subprocess.Popen(comando + argumentos, cwd=raiz, env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding="utf-8", errors="replace")
            for linha in proc.stdout:
                print(linha, end="", flush=True)
                log.write(linha)
            codigo = proc.wait()
        if codigo:
            raise SystemExit(codigo)
    from timetable.experiments.armazenamento import caminho_teste
    print(f"Verificação salva em {caminho_teste(raiz, 'irace_check') / 'atual'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
