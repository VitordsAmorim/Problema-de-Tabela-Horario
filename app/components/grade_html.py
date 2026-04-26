"""
app/components/grade_html.py
============================
Renderiza uma grade de horários como HTML inline no Streamlit.

Uso:
    from app.components.grade_html import renderizar_grade
    st.components.v1.html(renderizar_grade(df, titulo="Currículo CC"), height=400)

O DataFrame esperado tem:
    - índice  : rótulos de período (ex: "P0", "P1", ...)
    - colunas : rótulos de dia     (ex: "D0", "D1", ...)
    - células : id_aula ou "" para vazio
"""
from __future__ import annotations

from typing import Optional
import pandas as pd


# Paleta de cores por disciplina (mesma do PDF/Excel)
_PALETA = [
    "#DCEEFF", "#D8F5E2", "#FFF3CC", "#FAD9E3",
    "#E8D4F8", "#CFF0F0", "#FFE2C0", "#E5E5E5",
]


def _cor_disciplina(nome: str, mapa: dict[str, str]) -> str:
    if nome not in mapa:
        idx = len(mapa) % len(_PALETA)
        mapa[nome] = _PALETA[idx]
    return mapa[nome]


def _extrair_disciplina(texto: str) -> str:
    """'ArcTec#3' → 'ArcTec'"""
    s = str(texto).strip()
    return s.split("#", 1)[0].strip() if "#" in s else s


def renderizar_grade(
    df: pd.DataFrame,
    titulo: str = "",
    info_extra: Optional[dict[str, str]] = None,
) -> str:
    """
    Retorna HTML de uma grade de horários.

    Parâmetros
    ----------
    df         : DataFrame com períodos nas linhas e dias nas colunas.
    titulo     : Título exibido acima da grade.
    info_extra : Mapa id_aula → texto extra exibido na célula (ex: sala, professor).
    """
    info_extra = info_extra or {}
    cores: dict[str, str] = {}

    dias = list(df.columns)
    periodos = list(df.index)

    # Cabeçalho de colunas
    cabecalho = "".join(
        f'<th style="{_estilo_th()}">{d}</th>' for d in dias
    )

    # Linhas
    linhas_html = ""
    for per in periodos:
        celulas = ""
        for dia in dias:
            val = df.loc[per, dia]
            texto = str(val).strip() if val else ""
            if texto:
                disc = _extrair_disciplina(texto)
                cor  = _cor_disciplina(disc, cores)
                extra = info_extra.get(texto, "")
                conteudo = f"<strong>{texto}</strong>"
                if extra:
                    conteudo += f"<br><small style='color:#555'>{extra}</small>"
                celulas += f'<td style="{_estilo_td(cor)}">{conteudo}</td>'
            else:
                celulas += f'<td style="{_estilo_td_vazio()}"></td>'

        linhas_html += f"""
        <tr>
            <td style="{_estilo_th_per()}">{per}</td>
            {celulas}
        </tr>"""

    titulo_html = (
        f'<div style="font-weight:bold;font-size:14px;'
        f'background:#2F5496;color:white;padding:8px 12px;'
        f'border-radius:4px 4px 0 0;margin-bottom:0">{titulo}</div>'
        if titulo else ""
    )

    html = f"""
    <div style="font-family:sans-serif;font-size:12px;overflow-x:auto">
      {titulo_html}
      <table style="border-collapse:collapse;width:100%;min-width:400px">
        <thead>
          <tr>
            <th style="{_estilo_th()}">Per\\Dia</th>
            {cabecalho}
          </tr>
        </thead>
        <tbody>
          {linhas_html}
        </tbody>
      </table>
    </div>
    """
    return html


# ---------------------------------------------------------------------------
# Estilos internos
# ---------------------------------------------------------------------------

def _estilo_th() -> str:
    return (
        "background:#D6E4F0;font-weight:bold;text-align:center;"
        "padding:6px 10px;border:1px solid #b0c4de;"
    )

def _estilo_th_per() -> str:
    return (
        "background:#D6E4F0;font-weight:bold;text-align:center;"
        "padding:6px 10px;border:1px solid #b0c4de;white-space:nowrap;"
    )

def _estilo_td(cor: str) -> str:
    return (
        f"background:{cor};text-align:center;padding:6px 8px;"
        "border:1px solid #ccc;vertical-align:middle;min-width:90px;"
    )

def _estilo_td_vazio() -> str:
    return (
        "background:#FAFAFA;text-align:center;padding:6px 8px;"
        "border:1px solid #e0e0e0;min-width:90px;"
    )
