"""Compara a grade oficial projetada com uma solução ALNS salva."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from timetable.experiments.artefatos import escrever_json  # noqa: E402
from timetable.experiments.comparacao_referencia import (  # noqa: E402
    localizar_resultado_alns,
    montar_relatorio,
)
from timetable.experiments.pipeline import montar_contexto  # noqa: E402


def _node_artifact_tool() -> tuple[Path, Path]:
    node_padrao = (
        Path.home()
        / ".cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe"
    )
    modulos_padrao = (
        Path.home()
        / ".cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules"
    )
    node = Path(os.environ.get("CODEX_NODE", node_padrao))
    modulos = Path(os.environ.get("CODEX_NODE_MODULES", modulos_padrao))
    if not node.is_file():
        encontrado = shutil.which("node")
        if encontrado:
            node = Path(encontrado)
    if not node.is_file() or not modulos.is_dir():
        raise RuntimeError(
            "Runtime de planilhas não encontrado. Defina CODEX_NODE e "
            "CODEX_NODE_MODULES para o Node e os módulos do Codex."
        )
    return node, modulos


def _gerar_excel(payload: Path, saida: Path, previews: Path) -> None:
    node, modulos = _node_artifact_tool()
    ambiente = os.environ.copy()
    ambiente["NODE_PATH"] = str(modulos)
    comando = [
        str(node),
        str(ROOT / "scripts/gerar_comparacao_ufes_alns.mjs"),
        str(payload),
        str(saida),
        str(previews),
    ]
    processo = subprocess.run(comando, cwd=ROOT, env=ambiente, check=False)
    if processo.returncode:
        # O runtime nativo de planilhas 2.8.58 pode encerrar com access violation
        # no Windows depois de salvar. Só aceitamos o artefato se o ZIP/XLSX e
        # todas as nove prévias já tiverem sido materializados corretamente.
        previews_geradas = list(previews.glob("*.png"))
        if not saida.is_file() or not zipfile.is_zipfile(saida) or len(previews_geradas) < 9:
            raise subprocess.CalledProcessError(processo.returncode, comando)


def main() -> int:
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
    args = parser.parse_args()

    instancia = args.instancia.resolve()
    referencia = args.referencia.resolve()
    resultado_alns = (
        args.resultado_alns.resolve()
        if args.resultado_alns
        else localizar_resultado_alns(instancia, ROOT / "outputs/execucoes" / instancia.stem)
    )
    saida = (
        args.saida.resolve()
        if args.saida
        else ROOT / "outputs/comparacoes" / instancia.stem / "comparacao_ufes_alns.xlsx"
    )
    if saida.suffix.lower() != ".xlsx":
        parser.error("--saida deve terminar em .xlsx")

    ctx = montar_contexto(instancia)
    relatorio = montar_relatorio(
        instancia=instancia,
        referencia=referencia,
        resultado_alns=resultado_alns,
        ctx=ctx,
    )
    saida.parent.mkdir(parents=True, exist_ok=True)
    caminho_json = saida.with_suffix(".json")
    escrever_json(caminho_json, relatorio)
    previews = saida.parent / f"{saida.stem}_previews"
    _gerar_excel(caminho_json, saida, previews)

    resumo = relatorio["resumo"]
    print(f"Referência UFES projetada: FO={resumo['fo_ufes']:.0f}")
    print(f"Solução ALNS:             FO={resumo['fo_alns']:.0f}")
    print(
        f"Redução do ALNS:          {resumo['reducao']:.0f} "
        f"({resumo['reducao_percentual']:.1f}%)"
    )
    print(f"Auditoria JSON: {caminho_json}")
    print(f"Comparação Excel: {saida}")
    print(f"Pré-visualizações: {previews}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
