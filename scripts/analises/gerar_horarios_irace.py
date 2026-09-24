"""Lê uma campanha irace concluída e exporta seus mínimos observados por instância."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.artefatos import sha256_arquivo  # noqa: E402
from timetable.experiments.catalogo import caminho_output  # noqa: E402
from timetable.experiments.horarios_irace import preparar_registros  # noqa: E402
from timetable.visualization.horarios_irace import exportar_horarios_irace  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campanha", type=Path)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--rscript", default=shutil.which("Rscript") or "Rscript")
    parser.add_argument("--sobrescrever", action="store_true",
                        help="Atualiza apenas as grades de uma planilha com as mesmas alocações.")
    args = parser.parse_args()
    campanha, saida = caminho_output(args.campanha), caminho_output(args.saida)
    if (saida.suffix.lower() != ".xlsx" or (
            saida.is_relative_to(campanha) and not saida.is_relative_to(campanha / "derivadas"))):
        parser.error("Use .xlsx fora da campanha ou exclusivamente em sua pasta derivadas/.")
    if saida.exists() and not args.sobrescrever:
        parser.error("A saída existe. Use --sobrescrever para atualizar o layout ou outro destino.")
    evidencias = saida.parent / "evidencias"
    registros, origem = preparar_registros(campanha, args.rscript, evidencias)
    evidencias.mkdir(parents=True, exist_ok=True)
    backup = None
    if saida.exists():
        backup = evidencias / "historico" / f"{saida.stem}_{sha256_arquivo(saida)[:12]}.xlsx"
        backup.parent.mkdir(parents=True, exist_ok=True)
        if backup.exists():
            if sha256_arquivo(backup) != sha256_arquivo(saida):
                raise ValueError("Backup existente tem outro conteúdo.")
        else:
            shutil.copyfile(saida, backup)
    exportar_horarios_irace(registros, saida, base=backup)
    origem["xlsx_sha256"] = sha256_arquivo(saida)
    origem["backup_anterior"] = str(backup) if backup else None
    origem["gerador_sha256"] = {
        nome: sha256_arquivo(RAIZ / nome) for nome in (
            "scripts/analises/gerar_horarios_irace.py", "scripts/analises/exportar_execucoes_irace.R",
            "scripts/analises/reproduzir_horario_irace.py", "timetable/experiments/horarios_irace.py",
            "timetable/visualization/horarios_irace.py", "timetable/visualization/export_pipeline.py",
        )
    }
    (evidencias / "exportacao_horarios.json").write_text(
        json.dumps(origem, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(f"Excel salvo: {saida}")
    print("Critério: menor custo observado por instância no treino, com desempate determinístico.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
