"""Conjuntos citáveis de iniciais: conteúdo imutável e identidade explícita."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def identidade_inicial(path: Path) -> dict:
    dados = path.read_bytes()
    registro = json.loads(dados)
    return {
        "arquivo": f"{path.parent.name}/melhor.json",
        "sha256": hashlib.sha256(dados).hexdigest(),
        "seed_construcao": registro["seed_construcao"],
        "instancia_sha256": registro["instancia_sha256"],
        "modelo_sha256": registro["modelo_sha256"],
        "pesos_sha256": registro["perfil_pesos"]["sha256"],
    }


def registrar_manifesto(diretorio: Path) -> dict:
    from timetable.experiments.artefatos import escrever_json

    itens = {p.parent.name: identidade_inicial(p)
             for p in sorted(diretorio.glob("*/melhor.json"))}
    if not itens:
        raise ValueError("Conjunto de iniciais vazio.")
    manifesto = {"versao": 1, "tipo": "iniciais_citaveis", "iniciais": itens}
    path = diretorio / "manifesto.json"
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != manifesto:
            raise ValueError("Conjunto citável alterado; o manifesto não será sobrescrito.")
    else:
        escrever_json(path, manifesto, exclusivo=True)
    return manifesto


def conferir_identidade(path: Path, dados: bytes, *, seed_esperada: int | None = None,
                       sha256_esperado: str | None = None,
                       manifesto_obrigatorio: bool = False) -> None:
    registro = json.loads(dados)
    digest = hashlib.sha256(dados).hexdigest()
    if seed_esperada is not None and registro.get("seed_construcao") != seed_esperada:
        raise ValueError(f"Semente da construção diferente da esperada ({seed_esperada}): {path}")
    if sha256_esperado is not None and digest != sha256_esperado:
        raise ValueError(f"Hash da inicial diferente do esperado: {path}")
    manifesto = path.parent.parent / "manifesto.json"
    if manifesto_obrigatorio and not manifesto.is_file():
        raise FileNotFoundError(f"Manifesto citável ausente: {manifesto}")
    if manifesto.exists():
        m = json.loads(manifesto.read_text(encoding="utf-8"))
        if m.get("versao") != 1 or m.get("tipo") != "iniciais_citaveis":
            raise ValueError(f"Manifesto de iniciais inválido: {manifesto}")
        esperado = m["iniciais"].get(path.parent.name)
        if (not esperado or esperado["arquivo"] != f"{path.parent.name}/{path.name}"
                or esperado["sha256"] != digest
                or esperado["seed_construcao"] != registro.get("seed_construcao")):
            raise ValueError(f"Inicial diverge do manifesto citável: {path}")


def congelar_iniciais(fontes: dict[Path, Path], destino: Path,
                     *, seed_esperada: int | None = None) -> dict:
    """Valida todas as origens e copia uma vez, antes de qualquer rodada ALNS."""
    from timetable.experiments.artefatos import carregar_inicial
    from timetable.problems.ufes.contexto import montar_contexto

    copias = {}
    for instancia, fonte in fontes.items():
        dados = fonte.read_bytes()
        ctx = montar_contexto(instancia)
        sol, _ = carregar_inicial(fonte, instancia, ctx,
                                 seed_esperada=seed_esperada)
        if not ctx.avaliador.avaliar(sol).hard_ok:
            raise ValueError(f"Inicial não factível: {fonte}")
        if fonte.read_bytes() != dados:
            raise ValueError(f"Inicial alterada durante a cópia: {fonte}")
        if instancia.stem in copias:
            raise ValueError("Instâncias com o mesmo nome no conjunto de iniciais.")
        copias[instancia.stem] = dados
    destino.mkdir(parents=True, exist_ok=False)
    for nome, dados in copias.items():
        path = destino / nome / "melhor.json"
        path.parent.mkdir()
        with path.open("xb") as arquivo:
            arquivo.write(dados)
        if path.read_bytes() != dados:
            raise ValueError(f"Cópia divergente: {path}")
    return registrar_manifesto(destino)


def preparar_conjunto(
    destino: Path, origem: Path | None = None, *, instancias: list[Path] | None = None,
) -> dict:
    """Prepara uma vez; rodadas seguintes exigem exatamente o mesmo conjunto."""
    from timetable.experiments.artefatos import carregar_inicial, diretorio_iniciais_padrao
    from timetable.experiments.config_io import carregar_config_experimento
    from timetable.problems.ufes.contexto import montar_contexto

    raiz = Path(__file__).resolve().parents[2]
    config = carregar_config_experimento(raiz / "config/ufes/experimento.toml")
    origem = origem or diretorio_iniciais_padrao()
    entradas = instancias if instancias is not None else config["execucao"]["instancias"]
    fontes = {raiz / i: origem / Path(i).stem / "melhor.json" for i in entradas}
    seed = config["execucao"]["seed_construcao"]
    if not destino.exists():
        return congelar_iniciais(fontes, destino, seed_esperada=seed)
    esperado = {}
    for instancia, path in fontes.items():
        carregar_inicial(path, instancia, montar_contexto(instancia), seed_esperada=seed)
        esperado[instancia.stem] = identidade_inicial(path)
    manifesto = json.loads((destino / "manifesto.json").read_text(encoding="utf-8"))
    if manifesto["iniciais"] != esperado:
        raise ValueError("A campanha já usa outro conjunto de iniciais. Use uma nova campanha.")
    for instancia in fontes:
        path = destino / instancia.stem / "melhor.json"
        conferir_identidade(path, path.read_bytes(), seed_esperada=seed,
                            sha256_esperado=esperado[instancia.stem]["sha256"],
                            manifesto_obrigatorio=True)
    return manifesto


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destino", type=Path, required=True)
    parser.add_argument("--origem", type=Path)
    args = parser.parse_args()
    preparar_conjunto(args.destino.resolve(), args.origem.resolve() if args.origem else None)
    print(hashlib.sha256((args.destino / "manifesto.json").read_bytes()).hexdigest())
