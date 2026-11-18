"""Compara a grade oficial projetada com uma solução ALNS salva."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from timetable.experiments.artefatos import escrever_json  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.problems.ufes.referencia_institucional import (  # noqa: E402
    localizar_resultado_alns,
    montar_relatorio,
)
from timetable.visualization.comparacao_excel import gerar_comparacao_excel  # noqa: E402


def _gerar_excel(payload: Path, saida: Path, previews: Path | None = None) -> None:
    relatorio = json.loads(payload.read_text(encoding="utf-8"))
    gerar_comparacao_excel(relatorio, saida, previews)


def main() -> int:
    """Compara a referência institucional com o resultado salvo e exporta as diferenças."""
    parser = argparse.ArgumentParser(
        description=(
            "Reavalia a grade oficial da UFES e a última solução ALNS compatível, "
            "detalhando toda a função objetivo."
        )
    )
    parser.add_argument("instancia", type=Path)
    parser.add_argument("referencia", type=Path)
    parser.add_argument(
        "--resultado-alns",
        type=Path,
        help="JSON de uma execução ALNS; por padrão usa a mais recente compatível.",
    )
    parser.add_argument(
        "--saida",
        type=Path,
        help="Arquivo .xlsx de saída.",
    )
    parser.add_argument(
        "--diagnosticos",
        action="store_true",
        help="Gera nove prévias tabulares PNG e uma inspeção JSON das abas.",
    )
    args = parser.parse_args()
    if args.saida:
        return comparar(args, args.saida.resolve())
    from timetable.experiments.armazenamento import area_teste

    with area_teste(ROOT, "comparacao_ufes") as destino:
        return comparar(args, destino / "comparacao_ufes_alns.xlsx")


def comparar(args: argparse.Namespace, saida: Path) -> int:
    instancia = args.instancia.resolve()
    referencia = args.referencia.resolve()
    resultado_alns = (
        args.resultado_alns.resolve()
        if args.resultado_alns
        else localizar_resultado_alns(instancia)
    )
    if saida.suffix.lower() != ".xlsx":
        raise ValueError("--saida deve terminar em .xlsx")
    if saida.exists() or saida.with_suffix(".json").exists():
        raise FileExistsError("Comparação já existe; use outro destino.")

    ctx = montar_contexto(instancia)
    relatorio = montar_relatorio(
        instancia=instancia,
        referencia=referencia,
        resultado_alns=resultado_alns,
        ctx=ctx,
    )
    saida.parent.mkdir(parents=True, exist_ok=True)
    caminho_json = saida.with_suffix(".json")
    escrever_json(caminho_json, relatorio, exclusivo=True)
    previews = saida.parent / f"{saida.stem}_previews" if args.diagnosticos else None
    _gerar_excel(caminho_json, saida, previews)

    resumo = relatorio["resumo"]
    print(f"Referência UFES projetada: FO={resumo['fo_ufes']:.0f}")
    print(f"Solução ALNS:             FO={resumo['fo_alns']:.0f}")
    percentual = resumo["reducao_percentual"]
    texto_percentual = f"{percentual:.1f}%" if percentual is not None else "base UFES zero"
    print(f"Redução do ALNS:          {resumo['reducao']:.0f} " f"({texto_percentual})")
    print(f"Auditoria JSON: {caminho_json}")
    print(f"Comparação Excel: {saida}")
    if previews:
        print(f"Pré-visualizações: {previews}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
