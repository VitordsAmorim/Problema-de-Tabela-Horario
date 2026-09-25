"""Migração explícita para caminhos estáveis, sem reescrever resultados ou manifestos."""

import json
from pathlib import Path

from .catalogo import (
    CLASSES,
    FINALIDADES_CAMPANHA,
    _mover,
    _sem_links,
    caminho_grupo,
    inventario,
    pasta_finalidade,
)


def planejar(raiz: Path) -> list[dict]:
    raiz = Path(raiz).resolve()
    pares: list[tuple[Path, Path]] = []
    for problema in ("ufes", "itc"):
        for metodo in ("alns", "brkga", "cplex", "iniciais"):
            if problema == "itc" and metodo == "cplex":
                continue
            algoritmo = "construtivo" if metodo == "iniciais" else metodo
            antigo = raiz / "outputs" / problema / metodo
            novo = caminho_grupo(raiz, problema, algoritmo)
            for classe in CLASSES:
                for finalidade in (antigo / classe).glob("*"):
                    _sem_links(finalidade, raiz / "outputs")
                    if (not finalidade.is_dir() or (any(finalidade.iterdir())
                            and finalidade.name not in {
                                pasta_finalidade(f) for f in FINALIDADES_CAMPANHA})):
                        raise ValueError(f"Layout anterior requer migração histórica: {finalidade}")
                for origem in sorted((antigo / classe).glob("*/*")):
                    if not origem.is_dir():
                        raise ValueError(f"Arquivo avulso requer classificação: {origem}")
                    area = "irace" if origem.parent.name == "sintonia" else "campanhas"
                    pares.append((origem, novo / area / origem.name))
            if metodo == "iniciais":
                pares.extend((p, novo / p.name) for p in antigo.glob("*")
                             if p.name not in CLASSES)
            slot = raiz / ".tmp/testes" / problema / metodo / "sanidade"
            if slot.is_dir():
                pares.append((slot, novo / "testes"))
    pares.extend((p, raiz / "outputs/acervo/ufes" / p.name)
                 for p in (raiz / "outputs/arquivo").glob("*"))
    for p in (raiz / "outputs/results").glob("*"):
        alvo = (raiz / "outputs/acervo/indice.json" if p.name == "indice_acervo.json"
                else raiz / "outputs/acervo/ufes/derivados" / p.name)
        pares.append((p, alvo))
    plano = []
    for origem, destino in pares:
        _sem_links(origem, raiz)
        _sem_links(destino, raiz / "outputs")
        _inativa(origem)
        if destino.exists() or any(i["destino"] == destino.relative_to(raiz).as_posix()
                                   for i in plano):
            raise FileExistsError(f"Destino ocupado ou duplicado: {destino}")
        plano.append({"origem": origem.relative_to(raiz).as_posix(),
                      "destino": destino.relative_to(raiz).as_posix(),
                      "arquivos": _conteudo(origem, raiz)})
    return plano


def _conteudo(path: Path, raiz: Path) -> dict:
    if path.is_dir():
        return inventario(path, raiz=raiz)
    import hashlib

    return {".": {"bytes": path.stat().st_size,
                  "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}}


def _inativa(path: Path) -> None:
    estado = path / "estado.json"
    if estado.is_file():
        dados = json.loads(estado.read_bytes())
        if (dados.get("estado") in {"em_execucao", "em_andamento"}
                or any(t.get("estado") == "em_execucao"
                       for t in dados.get("tarefas", {}).values())):
            raise ValueError(f"Campanha ainda ativa: {path}")
    if path.is_dir() and (list(path.rglob("em_uso.lock"))
                          or list(path.rglob("em_execucao"))):
        raise ValueError(f"Área com lock ou execução pendente: {path}")


def executar(raiz: Path, plano: list[dict]) -> None:
    """Confere todo o plano antes de mover; recusa alterações, links e sobrescrita."""
    raiz = Path(raiz).resolve()
    if plano != planejar(raiz):
        raise ValueError("O inventário ou os destinos mudaram desde o planejamento")
    for item in plano:
        origem, destino = raiz / item["origem"], raiz / item["destino"]
        _sem_links(origem, raiz)
        _sem_links(destino, raiz / "outputs")
        _inativa(origem)
        if _conteudo(origem, raiz) != item["arquivos"]:
            raise ValueError(f"Origem mudou: {origem}")
        if destino.exists():
            raise FileExistsError(destino)
        destino.parent.mkdir(parents=True, exist_ok=True)
        _mover(origem, destino)
        if _conteudo(destino, raiz) != item["arquivos"]:
            raise ValueError(f"Hash divergente após mover: {destino}")
