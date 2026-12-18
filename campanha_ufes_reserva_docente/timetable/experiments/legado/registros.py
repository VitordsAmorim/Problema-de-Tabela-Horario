"""Leitura dos objetos e ponteiros históricos V1/V2, sem migração."""
import gzip
import re
from pathlib import Path
from typing import Any

from timetable.experiments.persistencia import (
    caminho_interno,
    desserializar_json,
    serializar_json,
    sha256_bytes,
)

VERSAO_REGISTRO = 2

def carregar_objeto(base: Path, sha: str) -> Any:
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("Hash de objeto compartilhado inválido")
    dados = gzip.decompress(caminho_interno(base, f"_compartilhados/{sha}.json.gz").read_bytes())
    if sha256_bytes(dados) != sha:
        raise ValueError("Hash divergente no objeto compartilhado")
    return desserializar_json(dados)


def ler_bruto(path: Path) -> dict:
    if not path.exists():
        from timetable.experiments.colecao import ler_item

        base = path.parent.parent
        return ler_item(base, "registros", path.relative_to(base).as_posix())
    registro = desserializar_json(path.read_bytes())
    if registro.get("tipo") != "referencia_execucao":
        return registro
    if registro.get("versao") != VERSAO_REGISTRO:
        raise ValueError("Versão de referência incompatível")
    base = path.parent.parent
    if registro.get("arquivo") != "registros.jsonl.gz":
        raise ValueError("Arquivo de registros consolidado inválido")
    chave = path.relative_to(base).as_posix()
    if registro.get("chave") != chave:
        raise ValueError("Referência foi deslocada para outra execução")
    encontrados = []
    with gzip.open(caminho_interno(base, registro["arquivo"]), "rb") as arquivo:
        for linha in arquivo:
            item = desserializar_json(linha)
            if item["caminho"] == chave:
                encontrados.append(item["registro"])
    if len(encontrados) != 1 or sha256_bytes(serializar_json(encontrados[0])) != registro.get(
        "sha256"
    ):
        raise ValueError("Registro ausente, duplicado ou adulterado no consolidado")
    return encontrados[0]
