"""Migração preservadora para problema/método/estado/finalidade/campanha."""

from __future__ import annotations

from pathlib import Path

from timetable.experiments.catalogo import (
    ALGORITMOS,
    CLASSES,
    _agora,
    _gravar,
    _ler,
    _mover,
    _sem_links,
    caminho_grupo,
    inventario,
    pasta_finalidade,
)

REGISTRO = "outputs/migracao_finalidades_20260922.json"
PILOTOS_BRKGA = frozenset(
    f"brkga_20260922_{nome}" for nome in (
        "ALG_20232", "ALG_20241", "ALG_20261", "ALG_20262", "toy_UFES",
        "VIX_20232", "VIX_20241", "VIX_20251", "VIX_20252", "VIX_20261", "VIX_20262",
    )
)


def planejar(raiz: Path) -> dict:
    raiz = Path(raiz).resolve()
    registro = raiz / REGISTRO
    if registro.exists():
        return _ler(registro)
    movimentos = []
    for problema, algoritmos in ALGORITMOS.items():
        if problema == "itc2007_cbctt":
            continue  # Alias de itc; não é uma pasta física separada.
        for algoritmo in sorted(algoritmos):
            grupo = caminho_grupo(raiz, problema, algoritmo)
            if algoritmo == "construtivo":
                grupo = grupo.with_name("iniciais")  # Layout de entrada desta migração histórica.
            for classe in CLASSES:
                for origem in sorted((grupo / classe).glob("*/catalogo.json")):
                    pasta = origem.parent
                    dados = _ler(origem)
                    if (dados["problema"] not in {problema, "itc2007_cbctt"}
                            or dados["algoritmo"] != algoritmo or dados["nome"] != pasta.name):
                        raise ValueError(f"Catálogo divergente da pasta: {pasta}")
                    finalidade = pasta_finalidade(dados["finalidade"])
                    motivo = None
                    if problema == "ufes" and algoritmo == "brkga" and pasta.name in PILOTOS_BRKGA:
                        finalidade = "pilotos"
                        motivo = "BRKGA com parâmetros iniciais não sintonizados; decisão do autor"
                    destino = grupo / classe / finalidade / pasta.name
                    _sem_links(pasta, raiz / "outputs")
                    _sem_links(destino, raiz / "outputs")
                    if destino.exists() or list(pasta.rglob("em_uso.lock")):
                        raise ValueError(f"Destino ocupado ou execução ativa: {pasta}")
                    movimentos.append({
                        "origem": pasta.relative_to(raiz).as_posix(),
                        "destino": destino.relative_to(raiz).as_posix(),
                        "finalidade_catalogo": dados["finalidade"],
                        "classificacao": finalidade,
                        "motivo_reclassificacao": motivo,
                        "arquivos": inventario(pasta, raiz=raiz),
                        "estado": "planejado",
                    })
    return {"versao": 1, "criado_em": _agora(), "movimentos": movimentos}


def executar(raiz: Path, plano: dict | None = None) -> dict:
    raiz = Path(raiz).resolve()
    plano = plano or planejar(raiz)
    if not plano["movimentos"]:
        raise ValueError("Nenhuma campanha antiga a migrar; inventário não será recriado.")
    registro = raiz / REGISTRO
    for item in plano["movimentos"]:
        origem, destino = raiz / item["origem"], raiz / item["destino"]
        partes = Path(item["origem"]).parts
        if (len(partes) != 5 or partes[0] != "outputs" or partes[3] not in CLASSES
                or destino != origem.parent / item["classificacao"] / origem.name):
            raise ValueError(f"Movimento fora do layout autorizado: {origem}")
        _sem_links(origem, raiz / "outputs")
        _sem_links(destino, raiz / "outputs")
        if origem.exists() and destino.exists():
            raise FileExistsError(f"Origem e destino presentes: {origem}")
        atual = origem if origem.exists() else destino
        if not atual.is_dir() or list(atual.rglob("em_uso.lock")):
            raise ValueError(f"Campanha ausente ou em execução: {atual}")
        if inventario(atual, raiz=raiz) != item["arquivos"]:
            raise ValueError(f"Inventário diverge: {atual}")
    _gravar(registro, plano)
    bloqueados = []
    for item in plano["movimentos"]:
        origem, destino = raiz / item["origem"], raiz / item["destino"]
        if origem.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            try:
                _mover(origem, destino)
            except PermissionError:
                # Um Excel aberto pode bloquear somente uma campanha. O registro
                # permite retomar depois sem deixar as demais paradas.
                item["estado"] = "bloqueado"
                bloqueados.append(item["origem"])
                _gravar(registro, plano)
                continue
        if inventario(destino, raiz=raiz) != item["arquivos"]:
            raise ValueError(f"Falha de integridade após mover: {destino}")
        item["estado"] = "verificado"
        _gravar(registro, plano)
    if bloqueados:
        raise PermissionError("Campanhas bloqueadas por outro processo: " + ", ".join(bloqueados))
    plano["concluido_em"] = plano.get("concluido_em") or _agora()
    _gravar(registro, plano)
    return plano
