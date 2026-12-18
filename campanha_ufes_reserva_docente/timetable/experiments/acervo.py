"""Índice, publicação e transferência de pacotes científicos; sem exclusão automática."""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile

from timetable.experiments.artefatos import escrever_json, sha256_arquivo
from timetable.experiments.fechamento import conferir_pacote, inventario, ler

RAIZ = Path(__file__).resolve().parents[2]


def restaurar(pacote: Path, destino: Path) -> dict:
    """Restaura sem executar código; reconstrói fontes/ quando removidos no fechamento."""
    meta = conferir_pacote(pacote)
    destino.mkdir(parents=True, exist_ok=False)
    with ZipFile(pacote) as z:
        z.extractall(destino)
    fontes = destino / "fontes.zip"
    if fontes.exists() and meta.get("tipo") != "historico":
        from pathlib import PurePosixPath
        with ZipFile(fontes) as z:
            nomes = z.namelist()
            if len(nomes) != len(set(nomes)):
                raise ValueError("Fontes com entradas duplicadas.")
            for nome in nomes:
                rel = PurePosixPath(nome)
                if rel.is_absolute() or ".." in rel.parts or "\\" in nome or ":" in nome:
                    raise ValueError("Caminho inseguro em fontes.zip.")
            z.extractall(destino / "fontes")
    obtidos = inventario(destino)
    if any(obtidos.get(n) != h for n, h in meta["originais"].items()):
        raise ValueError("Restauração diverge dos originais inventariados.")
    return meta


def copiar(pacote: Path, destino: Path) -> Path:
    conferir_pacote(pacote)
    destino.mkdir(parents=True, exist_ok=True)
    alvo = destino / pacote.name
    if alvo.resolve() == pacote.resolve():
        raise ValueError("A cópia precisa de outro destino.")
    if alvo.exists():
        if sha256_arquivo(alvo) != sha256_arquivo(pacote):
            raise FileExistsError("Já existe pacote diferente no destino.")
    else:
        with pacote.open("rb") as src, alvo.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    if sha256_arquivo(alvo) != sha256_arquivo(pacote):
        raise ValueError("Cópia divergente.")
    conferir_pacote(alvo)
    return alvo


def publicar(pacote: Path, membros: list[str], *, raiz: Path = RAIZ) -> Path:
    meta = conferir_pacote(pacote)
    from .catalogo import pasta_problema

    problema = pasta_problema(meta.get("problema",
        pacote.parent.name if pacote.parent.name in {"ufes", "itc"} else "ufes"))
    destino = raiz / "outputs/acervo" / problema / "derivados" / pacote.stem
    origem = destino / "origem.json"
    sha = sha256_arquivo(pacote)
    anterior = ler(origem) if origem.exists() else {
        "pacote": str(pacote.resolve()), "pacote_sha256": sha,
        "estado": meta.get("estado", "concluida"), "arquivos": {}}
    if anterior["pacote_sha256"] != sha:
        raise ValueError("Resultados já vinculados a outro pacote.")
    with ZipFile(pacote) as z:
        for nome in membros:
            if nome not in meta["arquivos"]:
                raise ValueError(f"Arquivo não consta do pacote: {nome}")
            if Path(nome).suffix.lower() not in {".csv", ".json", ".tex", ".pdf", ".png", ".xlsx", ".toml"}:
                raise ValueError("Publicar somente resultados selecionados.")
            # Conservar caminho interno evita colisões de nomes entre rodadas.
            alvo = destino / "selecionados" / nome
            dados = z.read(nome)
            if alvo.exists() and alvo.read_bytes() != dados:
                raise FileExistsError(f"Resultado já existe com outro conteúdo: {alvo}")
        for nome in membros:
            alvo = destino / "selecionados" / nome
            alvo.parent.mkdir(parents=True, exist_ok=True)
            if not alvo.exists():
                with alvo.open("xb") as f:
                    f.write(z.read(nome))
            anterior["arquivos"][alvo.relative_to(destino).as_posix()] = meta["arquivos"][nome]
    destino.mkdir(parents=True, exist_ok=True)
    resumo = destino / "resumo.csv"
    if resumo.exists():
        if sha256_arquivo(resumo) != meta["resumo_sha256"]:
            raise ValueError("Resumo publicado diverge do pacote.")
        anterior["arquivos"]["resumo.csv"] = meta["resumo_sha256"]
    escrever_json(origem, anterior)
    return destino


def indexar(*, raiz: Path = RAIZ) -> Path:
    itens = []
    for path in sorted((raiz / "outputs/acervo").glob("*/*.zip")):
        with ZipFile(path) as z:
            verificavel = "fechamento.json" in z.namelist()
        meta = conferir_pacote(path) if verificavel else {}
        itens.append({"pacote": path.relative_to(raiz).as_posix(),
                      "sha256": sha256_arquivo(path), "bytes": path.stat().st_size,
                      "tipo": meta.get("tipo", "estudo" if verificavel else "historico"),
                      "estado": meta.get("estado", "concluida" if verificavel else "historico"),
                      "verificacao": "hashes internos" if verificavel else "hash do ZIP",
                      "origem": meta.get("origem"),
                      "arquivos_originais": len(meta.get("originais", {})),
                      "motivo": meta.get("motivo"),
                      "reavaliacao": meta.get("reavaliacao"),
                      "divergencias_fontes": meta.get("divergencias_fontes", []),
                      "resultados": f"outputs/acervo/{path.parent.name}/derivados/{path.stem}"})
    destino = raiz / "outputs/acervo/indice.json"
    escrever_json(destino, {"versao": 1, "pacotes": itens})
    return destino


def planejar_limpeza(pacote: Path, backup: Path, *, raiz: Path = RAIZ) -> dict:
    meta = conferir_pacote(pacote)
    conferir_pacote(backup)
    if (pacote.resolve() == backup.resolve()
            or sha256_arquivo(pacote) != sha256_arquivo(backup)):
        raise ValueError("É necessária outra cópia idêntica e íntegra.")
    # A independência física do dispositivo precisa ser decidida pelo usuário.
    quarentena = (raiz / "to_delete/campanhas" / pacote.stem).resolve()
    if not quarentena.is_relative_to((raiz / "to_delete/campanhas").resolve()):
        raise ValueError("Quarentena fora do projeto.")
    if inventario(quarentena) != meta["originais"]:
        raise ValueError("Quarentena não corresponde aos originais do pacote.")
    with tempfile.TemporaryDirectory(prefix="timetable-restauracao-") as tmp:
        restaurar(backup, Path(tmp) / "verificacao")
    return {"acao": "somente_plano", "quarentena": str(quarentena),
            "pacote": str(pacote.resolve()), "backup": str(backup.resolve()),
            "sha256": sha256_arquivo(pacote), "restauracao": "conferida",
            "observacao": "Conferir consumidores e independência da cópia antes de remover."}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="acao", required=True)
    sub.add_parser("indexar")
    for nome in ("copiar", "restaurar", "publicar", "planejar-limpeza"):
        s = sub.add_parser(nome)
        s.add_argument("pacote", type=Path)
        if nome in {"copiar", "restaurar"}:
            s.add_argument("destino", type=Path, nargs="?" if nome == "restaurar" else None)
        if nome == "publicar":
            s.add_argument("--arquivos", nargs="*", default=[])
        if nome == "planejar-limpeza":
            s.add_argument("--backup", type=Path, required=True)
    args = p.parse_args()
    try:
        if args.acao == "indexar":
            print(indexar())
        elif args.acao == "copiar":
            print(copiar(args.pacote, args.destino))
        elif args.acao == "restaurar":
            if args.destino:
                restaurar(args.pacote, args.destino)
                print(f"Restauração conferida: {args.destino}")
            else:
                from timetable.experiments.armazenamento import area_teste, caminho_teste
                with area_teste(RAIZ, "restauracao") as destino:
                    restaurar(args.pacote, destino / "pacote")
                print(f"Restauração conferida: {caminho_teste(RAIZ, 'restauracao') / 'atual/pacote'}")
        elif args.acao == "publicar":
            print(publicar(args.pacote, args.arquivos))
        else:
            print(json.dumps(planejar_limpeza(args.pacote, args.backup), ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        p.exit(2, f"Operação recusada: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
