"""Procedência de exportações: fontes, campanha, parâmetros e bytes publicados."""

from pathlib import Path

try:
    from .persistencia import caminho_interno, desserializar_json, serializar_json, sha256_bytes
except ImportError:  # Exportador atual operando com um modelo histórico isolado.
    import runpy

    _bytes = runpy.run_path(str(Path(__file__).with_name("persistencia.py")))
    caminho_interno = _bytes["caminho_interno"]
    desserializar_json = _bytes["desserializar_json"]
    serializar_json = _bytes["serializar_json"]
    sha256_bytes = _bytes["sha256_bytes"]


def identificar_campanha(registro: Path) -> dict:
    for pasta in registro.parents:
        for nome in ("catalogo.json", "manifesto.json", "fechamento.json"):
            fonte = pasta / nome
            if fonte.is_file():
                dados = fonte.read_bytes()
                meta = desserializar_json(dados)
                return {
                    "id": meta.get("id") or meta.get("campanha") or pasta.name,
                    "documento": nome, "sha256": sha256_bytes(dados),
                }
    return {"id": None, "situacao": "registro_avulso"}


def gravar_origem(destino: Path, *, campanha: dict, fontes: dict, parametros: dict,
                  arquivos: list[Path], extras: dict | None = None) -> dict:
    """Registra somente os derivados selecionados, nunca outros arquivos da pasta."""
    hashes = {}
    for path in arquivos:
        nome = path.relative_to(destino).as_posix()
        hashes[nome] = sha256_bytes(caminho_interno(destino, nome).read_bytes())
    meta = {
        **(extras or {}), "tipo": "derivado", "versao": 2,
        "campanha": campanha, "fontes": fontes, "parametros_exportacao": parametros,
        "arquivos": hashes,
    }
    (destino / "origem.json").write_bytes(serializar_json(meta) + b"\n")
    return meta


def conferir_derivados(destino: Path) -> dict:
    """Confere arquivos publicados; não confunde isso com revalidar a pesquisa."""
    meta = desserializar_json((destino / "origem.json").read_bytes())
    for nome, esperado in meta["arquivos"].items():
        if sha256_bytes(caminho_interno(destino, nome).read_bytes()) != esperado:
            raise ValueError(f"Derivado alterado: {nome}")
    return meta
