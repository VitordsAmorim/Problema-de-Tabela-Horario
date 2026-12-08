"""Gera a caracterização compartilhada pelo artigo e pela dissertação a partir das entradas."""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.problems.ufes.expansion.expandir_aulas import expandir_aulas  # noqa: E402
from timetable.problems.ufes.parsing.parser_ctt import load_ctt  # noqa: E402

DESTINO = RAIZ / "artigo_dissertacao/tabelas/instancias_ufes.tex"


def gerar_tabela() -> str:
    protocolo = tomllib.loads((RAIZ / "config/ufes/protocolo.toml").read_text(encoding="utf-8"))
    linhas = [
        "% Gerado por scripts/analises/gerar_tabela_instancias_ufes.py; não editar à mão.",
        r"\begin{table}[htbp]", r"\centering\small",
        r"\caption{Instâncias UFES atuais: disciplinas (D), aulas semanais (A),",
        r"currículos (C), salas (S), laboratórios (L) e aulas fixas (F).}",
        r"\label{tab:instancias-ufes}", r"\begin{tabular}{lrrrrrrl}", r"\hline",
        r"Instância & D & A & C & S & L & F & Partição \\", r"\hline",
    ]
    # Ordem alfabética por instância, sem separar treino e reservadas.
    entradas = sorted(
        ((nome, rotulo)
         for grupo, rotulo in (("treino", "Treino"), ("avaliacao_final", "Reservada"))
         for nome in protocolo[grupo]),
        key=lambda entrada: entrada[0],
    )
    for nome, rotulo in entradas:
        p = load_ctt(RAIZ / f"data/instances/ufes/{nome}.txt")
        valores = [len(p.cursos), len(expandir_aulas(p)), len(p.curriculos),
                   len(p.salas), len(p.laboratorios), len(p.aulas_fixas)]
        linhas.append(" & ".join([nome.replace("_", r"\_"),
                                  *map(str, valores), rotulo]) + r" \\")
    linhas.extend([r"\hline", r"\end{tabular}", r"\end{table}", ""])
    return "\n".join(linhas)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--conferir", action="store_true")
    args = ap.parse_args()
    texto = gerar_tabela()
    if args.conferir:
        if not DESTINO.is_file() or DESTINO.read_text(encoding="utf-8") != texto:
            print("Tabela UFES desatualizada; execute o gerador sem --conferir")
            return 1
    else:
        DESTINO.parent.mkdir(parents=True, exist_ok=True)
        DESTINO.write_text(texto, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
