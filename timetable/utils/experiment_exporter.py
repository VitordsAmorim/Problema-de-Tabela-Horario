from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd
from openpyxl.utils import get_column_letter

from timetable.utils.experiment_logger import ExperimentLogger


def _criar_dataframe(linhas: List[dict], colunas: List[str]) -> pd.DataFrame:
    if not linhas:
        return pd.DataFrame(columns=colunas)
    return pd.DataFrame(linhas, columns=colunas)


def _ajustar_larguras(writer: pd.ExcelWriter) -> None:
    for worksheet in writer.book.worksheets:
        worksheet.freeze_panes = "A2"
        worksheet.sheet_view.showGridLines = False

        for indice_coluna, coluna in enumerate(
            worksheet.iter_cols(min_row=1, max_row=worksheet.max_row), start=1
        ):
            largura = max(
                len(str(celula.value)) if celula.value is not None else 0 for celula in coluna
            )
            worksheet.column_dimensions[get_column_letter(indice_coluna)].width = min(
                max(largura + 2, 12), 60
            )


def _aplicar_retencao_xlsx(dir_saida: Path, max_arquivos: int) -> None:
    """
    Mantém apenas os max_arquivos .xlsx mais recentes (por mtime).
    Remove os mais antigos quando o limite é excedido.
    """
    if max_arquivos <= 0:
        return

    arquivos = list(dir_saida.glob("*.xlsx"))

    if len(arquivos) <= max_arquivos:
        return

    arquivos.sort(key=lambda p: p.stat().st_mtime)

    excesso = len(arquivos) - max_arquivos
    for p in arquivos[:excesso]:
        try:
            p.unlink()
        except OSError:
            pass


def exportar_experimento_xlsx(
    experimento: ExperimentLogger,
    dir_saida: Path,
    *,
    caminho_arquivo: Path | None = None,
    max_arquivos: int = 3,
) -> Path:
    """
    Exporta o experimento para um arquivo XLSX com múltiplas abas.
    Mantém apenas os max_arquivos mais recentes na pasta de saída.
    """
    dir_saida.mkdir(parents=True, exist_ok=True)
    caminho = caminho_arquivo or (dir_saida / f"{experimento.run_id}.xlsx")

    dados_planilhas = experimento.dados_planilhas()
    colunas_por_aba: Dict[str, List[str]] = experimento.colunas_por_aba()

    with pd.ExcelWriter(caminho, engine="openpyxl") as writer:
        for nome_aba, linhas in dados_planilhas.items():
            df = _criar_dataframe(linhas, colunas_por_aba[nome_aba])
            df.to_excel(writer, sheet_name=nome_aba, index=False)

        _ajustar_larguras(writer)

    _aplicar_retencao_xlsx(dir_saida, max_arquivos=max_arquivos)

    return caminho
