"""Executa um comando em uma área reutilizável, com log e saída {saida}."""

import argparse
from pathlib import Path
import subprocess
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.armazenamento import area_teste


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--categoria", required=True)
    ap.add_argument("comando", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    comando = args.comando[1:] if args.comando[:1] == ["--"] else args.comando
    if not comando:
        ap.error("Informe o comando depois de --.")
    with area_teste(RAIZ, args.categoria) as pasta:
        comando = [s.replace("{saida}", str(pasta)) for s in comando]
        if comando[0] == "python":
            comando[0] = sys.executable
        with (pasta / "execucao.log").open("w", encoding="utf-8") as log:
            proc = subprocess.Popen(comando, cwd=RAIZ, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True,
                                    encoding="utf-8", errors="replace")
            try:
                for linha in proc.stdout:
                    print(linha, end="", flush=True)
                    log.write(linha)
                codigo = proc.wait()
            except BaseException:
                proc.terminate()
                proc.wait()
                raise
        if codigo:
            raise SystemExit(codigo)
    print(f"Saída: {RAIZ / 'outputs/testes' / args.categoria / 'atual'}")


if __name__ == "__main__":
    main()
