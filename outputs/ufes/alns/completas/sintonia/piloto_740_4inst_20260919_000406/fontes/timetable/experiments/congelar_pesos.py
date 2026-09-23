"""Congela o perfil por campanha irace antes de lançar qualquer avaliação."""
import argparse
import json
from pathlib import Path

from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos, congelar_perfil_pesos


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destino", type=Path)
    p.add_argument("--comparar", type=Path)
    args = p.parse_args()
    if args.comparar:
        anterior = carregar_perfil_pesos(args.comparar)
        atual = carregar_perfil_pesos()
        if anterior["sha256"] != atual["sha256"]:
            p.error("Retomada incompatível: o perfil de pesos mudou.")
    perfil = congelar_perfil_pesos(args.destino)
    args.destino.with_suffix(".json").write_text(
        json.dumps(perfil, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(perfil["sha256"])


if __name__ == "__main__":
    main()
