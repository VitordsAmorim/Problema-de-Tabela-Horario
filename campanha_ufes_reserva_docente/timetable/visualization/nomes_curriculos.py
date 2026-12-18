"""Nomes por extenso dos currículos UFES nas planilhas.

Os códigos das instâncias (``CC_2``, ``EC_4``, ``SI_7``) continuam sendo os identificadores
nos dados e nas tabelas de alocação; este módulo só produz o rótulo legível dos títulos e das
tabelas de análise. Código sem padrão conhecido (toy, ITC) mantém ``Currículo <código>``.
"""

from __future__ import annotations

import re

CURSOS = {
    "CC": "Ciência da Computação",
    "EC": "Engenharia de Computação",
    "SI": "Sistemas de Informação",
}
# Alegre: disciplinas do DCOMP ofertadas a outros cursos, agrupadas por turno na instância.
OUTROS_CURSOS = {"OC_D": "Outros cursos, diurno", "OC_N": "Outros cursos, noturno"}

_PADRAO = re.compile(r"^(?P<curso>[A-Z]{2})_(?P<periodo>\d+|OPT)(?P<perfil>[A-Z]?)$")


def nome_curriculo(codigo: str) -> str:
    """``CC_2`` vira ``Ciência da Computação, 2º período``.

    ``EC_OPT`` vira ``Engenharia de Computação, optativas``; um perfil sintético (``CC_3A``)
    acrescenta ``, perfil A``.
    """
    codigo = str(codigo)
    if codigo in OUTROS_CURSOS:
        return OUTROS_CURSOS[codigo]
    if codigo.startswith("OC_"):
        return "Outros cursos"
    m = _PADRAO.match(codigo)
    if not m or m["curso"] not in CURSOS:
        return f"Currículo {codigo}"
    periodo = "optativas" if m["periodo"] == "OPT" else f"{int(m['periodo'])}º período"
    nome = f"{CURSOS[m['curso']]}, {periodo}"
    return f"{nome}, perfil {m['perfil']}" if m["perfil"] else nome
