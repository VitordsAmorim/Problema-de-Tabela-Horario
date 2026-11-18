"""Exporta operadores ativos e pesos UFES a partir das fontes canônicas."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos  # noqa: E402
from timetable.solver.alns.ufes.catalogo import (  # noqa: E402
    DESTROY_OPERATOR_STATES,
    REPAIR_OPERATOR_STATES,
)


def gerar_catalogo(saida: Path) -> None:
    """Gera três abas; descrições dos operadores e pesos não são duplicados no script."""
    perfil = carregar_perfil_pesos()
    wb = Workbook()
    wb.remove(wb.active)
    for nome, operadores in (
        ("Destrutivos", DESTROY_OPERATOR_STATES),
        ("Reparos", REPAIR_OPERATOR_STATES),
    ):
        ws = wb.create_sheet(nome)
        ws.append(["Operador", "Descrição"])
        for operador in operadores:
            ws.append([operador.nome_operador, operador.descricao_curta])
    ws = wb.create_sheet("Pesos")
    ws.append(["Componente", "Peso"])
    for nome, peso in sorted(perfil["pesos_soft"].items()):
        ws.append([nome, peso])
    ws.append(["SHA-256 do perfil", perfil["sha256"]])
    ws.append(["Formulação", "docs/MODELO_E_ALGORITMO.md"])
    ws.append(["Parâmetros", "docs/espaco_de_busca.md"])
    for ws in wb:
        ws.freeze_panes = "A2"
        ws.column_dimensions["A"].width = 38
        ws.column_dimensions["B"].width = 85
        for celula in ws[1]:
            celula.font = Font(bold=True)
        for linha in ws.iter_rows(min_row=2):
            for celula in linha:
                celula.alignment = Alignment(vertical="top", wrap_text=True)
            ws.row_dimensions[linha[0].row].height = 42
    saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(saida)
    wb.close()


def main() -> None:
    """Exporta o catálogo de operadores e pesos a partir das definições canônicas."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, required=True, help="Destino .xlsx sob demanda.")
    args = parser.parse_args()
    if args.saida.suffix.lower() != ".xlsx":
        parser.error("Use uma saída .xlsx.")
    gerar_catalogo(args.saida)
    print(f"Catálogo salvo: {args.saida}")


if __name__ == "__main__":
    main()
