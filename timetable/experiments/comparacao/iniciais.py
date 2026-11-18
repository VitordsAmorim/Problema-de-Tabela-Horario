"""Iniciais explícitas com comprovação da máquina e do custo de construção."""

import copy
from pathlib import Path

from timetable.experiments.iniciais import resolver_inicial
from timetable.experiments.persistencia import sha256_bytes
from timetable.experiments.revisoes import raiz_dados

from .campanha import codigo_atual, gravar, ler
from .protocolo import ambiente, conferir_fontes, conferir_origem, validar_plano


def preparar_iniciais(plano: dict, pasta: Path, saida: Path) -> dict:
    """Cria um conjunto novo e um plano com comprovação de custo, ambiente e identidade."""
    raiz = raiz_dados()
    pasta = pasta.resolve()
    codigo = codigo_atual()
    fontes = validar_plano(plano, raiz, preservado=True, conferir_iniciais=False)
    conferir_origem(plano, codigo)
    if pasta.exists() or saida.exists():
        raise FileExistsError("Use um novo conjunto de iniciais; não sobrescrever")
    if not pasta.resolve().is_relative_to((raiz / "outputs").resolve()):
        raise ValueError("Iniciais preservadas devem ficar em outputs")
    pasta.mkdir(parents=True)
    from .piloto import preparar_iniciais as construir

    entradas, custos = construir(plano, pasta, codigo, raiz=raiz)
    fontes_iniciais = {}
    for nome in plano["instancias"]:
        campo = "inicial" if plano["problema"] == "ufes" else "manifesto"
        relativo = entradas[nome][campo]
        fontes_iniciais[relativo] = sha256_bytes((raiz / relativo).read_bytes())
    conferir_fontes(fontes, raiz)
    prova = pasta / "medicao_construcao.json"
    gravar(prova, {
        "codigo": codigo, "ambiente": ambiente(), "entradas_sha256": fontes,
        "operacao": "reuso_iniciais_selecionadas" if plano.get("iniciais_fixas") else "construcao",
        "iniciais_sha256": fontes_iniciais, "custos_s": custos,
        "seeds_construcao": {n: entradas[n]["seed_construcao"] for n in plano["instancias"]},
    })
    novo = copy.deepcopy(plano)
    novo["entradas"] = entradas
    for nome in plano["instancias"]:
        novo["entradas"][nome]["medicao_construcao"] = prova.relative_to(raiz).as_posix()
    validar_plano(novo, raiz, preservado=True)
    gravar(saida, novo)
    return novo


def conferir_medicao(plano: dict, nome: str, raiz: Path) -> None:
    """Exige que custo e procedência da construção correspondam à inicial e à máquina atuais."""
    e = plano["entradas"][nome]
    if not e.get("medicao_construcao"):
        raise ValueError("Exigir comprovante de construção, não somente nome da máquina")
    prova = ler(raiz / e["medicao_construcao"])
    if prova["codigo"] != codigo_atual():
        raise ValueError("Construção usa outra revisão experimental")
    atual = ambiente()
    for k in ("python", "maquina", "processador", "cpu_logicas", "lock_sha256"):
        if prova["ambiente"][k] != atual[k]:
            raise ValueError("Construção foi medida em outra máquina ou ambiente")
    conferir_fontes(prova["entradas_sha256"], raiz)
    conferir_fontes(prova["iniciais_sha256"], raiz)
    if prova["seeds_construcao"][nome] != e["seed_construcao"]:
        raise ValueError("Semente da construção difere do comprovante")
    if plano["problema"] == "ufes":
        r = ler(resolver_inicial(raiz / e["inicial"]))
        custo = sum(x["tempo_s"] for x in r["resultados_construtivos"].values())
        if custo != prova["custos_s"][nome]:
            raise ValueError("Custo da inicial difere da medição")
