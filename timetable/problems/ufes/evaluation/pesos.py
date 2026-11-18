"""Perfil obrigatório de pesos; nenhuma complementação silenciosa."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

from timetable.core.caminhos import caminho_projeto

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 declarado pelo pacote
    import tomli as tomllib

PENALIDADES = {
    "estabilidade_sala", "estabilidade_horario", "janelas_professor",
    "compactacao_curriculo", "optativas_turno", "sobrecarga_professor",
}


def validar_pesos(pesos):
    """Exige exatamente seis pesos numéricos, finitos e não negativos e os converte para float."""
    if not isinstance(pesos, dict) or set(pesos) != PENALIDADES:
        presentes = set(pesos) if isinstance(pesos, dict) else set()
        raise ValueError(
            f"Pesos incompletos ou desconhecidos: ausentes={sorted(PENALIDADES - presentes)}, "
            f"desconhecidos={sorted(presentes - PENALIDADES)}"
        )
    for nome, valor in pesos.items():
        if (isinstance(valor, bool) or not isinstance(valor, (int, float))
                or not math.isfinite(valor) or valor < 0):
            raise ValueError(f"Peso {nome} deve ser numérico, finito e não negativo.")
    return {nome: float(valor) for nome, valor in pesos.items()}


def carregar_perfil_pesos(caminho=None):
    """Lê uma vez: conteúdo/hash/valores permanecem juntos durante a execução."""
    path = Path(caminho) if caminho is not None else (
        caminho_projeto("config/pesos_soft.toml")
    )
    raw = path.read_bytes()  # ausência é erro, nunca fallback
    conteudo = raw.decode("utf-8-sig")
    doc = tomllib.loads(conteudo)  # TOML rejeita chaves/tabelas duplicadas
    if set(doc) != {"pesos_soft"}:
        raise ValueError("O perfil deve conter somente a tabela [pesos_soft].")
    return {"arquivo": str(path.resolve()), "sha256": hashlib.sha256(raw).hexdigest(),
            "conteudo": conteudo, "pesos_soft": validar_pesos(doc["pesos_soft"])}


def congelar_perfil_pesos(destino, origem=None):
    """Preserva bytes exatos e devolve metadados da cópia exclusiva."""
    source = Path(origem) if origem is not None else (
        caminho_projeto("config/pesos_soft.toml")
    )
    raw = source.read_bytes()
    path = Path(destino)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as fh:
        fh.write(raw)
    return carregar_perfil_pesos(path)
