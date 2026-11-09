"""Executa o notebook didático na .venv e salva suas saídas, sem exigir Jupyter."""

from __future__ import annotations

import ast
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import traceback


def main() -> int:
    raiz = Path(__file__).resolve().parents[2]
    if (platform.python_version() != "3.11.9"
            or Path(sys.prefix).resolve() != (raiz / ".venv").resolve()):
        raise SystemExit("Execute com .venv/Scripts/python.exe (Python 3.11.9).")
    if os.environ.get("PYTHONHASHSEED") != "0" or os.environ.get("PYTHONUTF8") != "1":
        ambiente = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONUTF8": "1"}
        return subprocess.run([sys.executable, __file__], cwd=raiz, env=ambiente).returncode

    caminho = Path(__file__).with_name("brkga_toy_passo_a_passo.ipynb")
    original = caminho.read_bytes()
    notebook = json.loads(original)
    celulas = [c for c in notebook["cells"] if c["cell_type"] == "code"]
    for celula in celulas:
        celula["outputs"] = []
        celula["execution_count"] = None
    ambiente_execucao = {"__name__": "__main__"}
    os.chdir(raiz)
    falhou = False
    for numero, celula in enumerate(celulas, 1):
        fonte = celula["source"]
        fonte = fonte if isinstance(fonte, str) else "".join(fonte)
        # O auxiliar é deliberadamente limitado às células Python deste notebook.
        arvore = ast.parse(fonte)
        if not any(isinstance(no, ast.Call) and isinstance(no.func, ast.Name)
                   and no.func.id == "print" for no in ast.walk(arvore)):
            raise ValueError(f"Célula {numero} não contém o print didático obrigatório.")
        saida = io.StringIO()
        print(f"Executando célula {numero}/{len(celulas)}...", flush=True)
        erro = None
        with redirect_stdout(saida), redirect_stderr(saida):
            try:
                exec(compile(fonte, f"{caminho.name}:celula_{numero}", "exec"), ambiente_execucao)
            except Exception as exc:
                erro = {"output_type": "error", "ename": type(exc).__name__,
                        "evalue": str(exc), "traceback": traceback.format_exc().splitlines()}
        celula["execution_count"] = numero
        celula["outputs"] = [{"output_type": "stream", "name": "stdout",
                              "text": saida.getvalue()}]
        print(saida.getvalue(), end="", flush=True)
        if erro is not None:
            celula["outputs"].append(erro)
            print("\n".join(erro["traceback"]), file=sys.stderr)
            falhou = True
            break
    if caminho.read_bytes() != original:
        raise RuntimeError("Notebook alterado durante a execução; saídas não sobrescritas.")
    caminho.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("Notebook salvo:", caminho)
    print("Validação:", "FALHOU; veja a célula com erro." if falhou else "todas as células passaram.")
    return int(falhou)


if __name__ == "__main__":
    raise SystemExit(main())
