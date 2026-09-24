"""Migração de 18/09/2026: problema / método / estado, sem reescrever evidências."""

from pathlib import Path

from timetable.experiments.catalogo import (
    ALGORITMOS,
    CLASSES,
    _agora,
    _gravar,
    _ler,
    _mover,
    _nome,
    _sem_links,
    caminho_grupo,
    inventario,
    pasta_problema,
)

REGISTRO = "outputs/migracao_layout_20260918.json"


def _destino(raiz: Path, origem: str) -> Path:
    partes = Path(origem).parts
    if not partes:
        raise ValueError("Origem vazia.")
    _nome(partes[-1])
    if len(partes) == 4 and partes[:2] == ("outputs", "iniciais"):
        return raiz / "outputs" / pasta_problema(partes[2]) / "iniciais" / partes[3]
    if (len(partes) == 5 and partes[0] == "outputs"
            and partes[1] in (*CLASSES, "testes")):
        return caminho_grupo(raiz, partes[2], partes[3]) / partes[1] / partes[4]
    raise ValueError(f"Origem fora do layout anterior: {origem}")


def planejar(raiz: Path) -> dict:
    raiz = Path(raiz).resolve()
    registro = raiz / REGISTRO
    if registro.exists():
        return _ler(registro)
    fontes: list[Path] = []
    for problema, algoritmos in ALGORITMOS.items():
        fontes.extend((raiz / "outputs/iniciais" / problema).glob("*"))
        for algoritmo in sorted(algoritmos):
            for area in (*CLASSES, "testes"):
                fontes.extend((raiz / "outputs" / area / problema / algoritmo).glob("*"))
    movimentos = []
    destinos = set()
    for fonte in sorted(fontes):
        origem = fonte.relative_to(raiz).as_posix()
        alvo = _destino(raiz, origem)
        _sem_links(fonte, raiz / "outputs")
        _sem_links(alvo, raiz / "outputs")
        if not fonte.is_dir():
            raise ValueError(f"Arquivo avulso requer classificação: {fonte}")
        if alvo.exists() or alvo in destinos:
            raise FileExistsError(f"Destino ocupado ou duplicado: {alvo}")
        if list(fonte.rglob("em_uso.lock")):
            raise ValueError(f"Slot com lock de execução: {fonte}")
        destinos.add(alvo)
        movimentos.append({
            "origem": origem, "destino": alvo.relative_to(raiz).as_posix(),
            "arquivos": inventario(fonte, raiz=raiz), "estado": "planejado",
        })
    return {"versao": 1, "criado_em": _agora(), "movimentos": movimentos}


def executar(raiz: Path, plano: dict | None = None) -> dict:
    """Exige ausência de processos; valida todas as origens antes do primeiro movimento."""
    raiz = Path(raiz).resolve()
    plano = plano if plano is not None else planejar(raiz)
    if not plano["movimentos"]:
        raise ValueError("Nenhuma campanha antiga a migrar; inventário não será recriado.")
    for item in plano["movimentos"]:
        origem, destino = raiz / item["origem"], raiz / item["destino"]
        if destino != _destino(raiz, item["origem"]):
            raise ValueError("Destino não corresponde à hierarquia autorizada.")
        _sem_links(origem, raiz / "outputs")
        _sem_links(destino, raiz / "outputs")
        if origem.exists() and destino.exists():
            raise FileExistsError(f"Destino ocupado: {destino}")
        atual = origem if origem.exists() else destino
        if list(atual.rglob("em_uso.lock")):
            raise ValueError(f"Slot com lock de execução: {atual}")
        obtidos = inventario(atual, raiz=raiz)
        if (origem.exists() and obtidos != item["arquivos"]) or any(
            obtidos.get(nome) != dado for nome, dado in item["arquivos"].items()
        ):
            raise ValueError(f"Inventário diverge: {atual}")
    _gravar(raiz / REGISTRO, plano)
    for item in plano["movimentos"]:
        origem, destino = raiz / item["origem"], raiz / item["destino"]
        if origem.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            _mover(origem, destino)
        obtidos = inventario(destino, raiz=raiz)
        if any(obtidos.get(n) != d for n, d in item["arquivos"].items()):
            raise ValueError(f"Falha de integridade após mover: {destino}")
        item["estado"] = "verificado"
        _gravar(raiz / REGISTRO, plano)
    plano["concluido_em"] = plano.get("concluido_em") or _agora()
    _gravar(raiz / REGISTRO, plano)
    return plano
