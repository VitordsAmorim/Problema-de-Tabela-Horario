"""Executa um comando em uma área reutilizável, com log e saída {saida}."""

import argparse
import subprocess
import sys
from collections import deque
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.armazenamento import area_teste, caminho_teste  # noqa: E402


def main():
    from timetable.experiments.execucao_dedicada import vincular_worker

    vincular_worker()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--categoria", required=True)
    ap.add_argument("--problema", default="ufes", choices=["ufes", "itc", "itc2007_cbctt"])
    ap.add_argument("--algoritmo", default="alns", choices=["alns", "brkga", "cplex", "milp",
                                                          "construtivo"])
    ap.add_argument("--finalidade", choices=["sanidade", "desempenho", "diagnostico"])
    ap.add_argument("comando", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    comando = args.comando[1:] if args.comando[:1] == ["--"] else args.comando
    if not comando:
        ap.error("Informe o comando depois de --.")
    grupo = {"problema": args.problema, "algoritmo": args.algoritmo,
             "finalidade": args.finalidade, "interno": True}
    with area_teste(RAIZ, args.categoria, **grupo) as pasta, ExitStack() as temporarios:
        comando = [s.replace("{saida}", str(pasta)) for s in comando]
        if comando[0] == "python":
            comando[0] = sys.executable
        if "-m" in comando and comando[comando.index("-m") + 1:][:1] == ["pytest"]:
            # Fixtures contêm campanhas inteiras e não são evidência experimental.
            # Um diretório temporário curto também evita caminhos excessivos no Windows.
            temporario = temporarios.enter_context(TemporaryDirectory(prefix="tth_pytest_"))
            limpo = []
            indice = 0
            while indice < len(comando):
                arg = comando[indice]
                if arg == "--basetemp":
                    indice += 2
                    continue
                if not arg.startswith("--basetemp="):
                    limpo.append(arg)
                indice += 1
            comando = [*limpo, "--basetemp", str(Path(temporario) / "fixtures")]
        linhas, tamanho, truncado = deque(), 0, False
        limite = 1024 * 1024
        proc = subprocess.Popen(comando, cwd=RAIZ, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace")
        try:
            for linha in proc.stdout:
                print(linha, end="", flush=True)
                dados = linha.encode("utf-8")
                if len(dados) > limite:
                    dados, truncado = dados[-limite:], True
                linhas.append(dados)
                tamanho += len(dados)
                while tamanho > limite:
                    tamanho -= len(linhas.popleft())
                    truncado = True
            codigo = proc.wait()
        except BaseException:
            proc.terminate()
            proc.wait()
            raise
        finally:
            proc.stdout.close()
            cabecalho = b"[Log limitado: somente o trecho final.]\n" if truncado else b""
            (pasta / "execucao.log").write_bytes(cabecalho + b"".join(linhas))
        if codigo:
            raise SystemExit(codigo)
    print(f"Saída: {caminho_teste(RAIZ, args.categoria, **grupo) / 'atual'}")


if __name__ == "__main__":
    main()
