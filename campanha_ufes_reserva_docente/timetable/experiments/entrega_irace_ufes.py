"""Entrega portátil das campanhas UFES do professor, com as duas pastas originais."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import sqlite3
import subprocess
import tempfile
from collections.abc import Iterable, Iterator
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from timetable.experiments.comparacao.adaptadores import observacao
from timetable.experiments.comparacao.campanha import resultado_tarefa
from timetable.experiments.comparacao.protocolo import identidade
from timetable.experiments.comparacao.sintonia import _conferir_rodada
from timetable.experiments.fechamento import arquivos
from timetable.experiments.persistencia import caminho_interno, serializar_json, sha256_bytes
from timetable.experiments.registros import ler_registro
from timetable.experiments.revisoes import materializar

MANIFESTO = "entrega.json"
TABELA = "resultados_e_tempos.csv"
TIPO = "entrega_irace_ufes_v1"
CAMPOS = ("metodo", "etapa", "rodada", "avaliacao", "instancia", "semente",
          "configuracao", "factivel_no_prazo", "fo_no_prazo", "tempo_contabilizado_s", "limite_s")
ERROS_EVIDENCIA = (OSError, KeyError, ValueError, TypeError, sqlite3.DatabaseError)


def _ler(path: Path) -> dict:
    return json.loads(path.read_bytes())


def _nome_seguro(nome: str) -> bool:
    caminho = PurePosixPath(nome)
    return (bool(caminho.parts) and not caminho.is_absolute() and ".." not in caminho.parts
            and "\\" not in nome and ":" not in nome and caminho.as_posix() == nome)


def verificar(pacote: Path) -> dict:
    """Lê todos os membros sem extrair, confere CRC, inventário e SHA-256."""
    with ZipFile(pacote) as zipado:
        membros = zipado.namelist()
        if (MANIFESTO not in membros or len({n.casefold() for n in membros}) != len(membros)
                or not all(_nome_seguro(n) for n in membros)):
            raise ValueError("Nomes inválidos ou repetidos no ZIP de entrega")
        meta = json.loads(zipado.read(MANIFESTO))
        if (meta["tipo"] != TIPO or meta["estado"] not in {"completa", "parcial"}
                or set(membros) != {MANIFESTO, *meta["arquivos"]}
                or MANIFESTO in meta["arquivos"]):
            raise ValueError("Inventário do ZIP de entrega divergente")
        for nome, sha in meta["arquivos"].items():
            with zipado.open(nome) as membro:
                if hashlib.file_digest(membro, "sha256").hexdigest() != sha:
                    raise ValueError(f"SHA-256 divergente no ZIP de entrega: {nome}")
    return meta


def _fontes(raiz: Path, codigo: dict) -> dict[str, Path]:
    checkout = materializar(raiz, codigo)
    nomes = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", "-z", codigo["commit"], "--", *codigo["escopo"]],
        cwd=checkout, timeout=60,
    ).decode("utf-8").split("\0")
    return {nome: checkout / nome for nome in nomes if nome}


def _linha_sintonia(metodo: str, recibo: Path, manifesto: dict, rodadas: dict) -> tuple:
    nome = recibo.parents[2].name
    meta = _ler(recibo)
    pedido = meta["pedido"]
    tarefa, cfg = pedido["tarefa"], pedido["configuracao"]
    if (pedido["manifesto_sha256"] != manifesto["sha256"]
            or tarefa["rodada_irace"] != rodadas[nome]["numero"]
            or tarefa["seed_irace"] != rodadas[nome]["seed_irace"]
            or tarefa["id"] != recibo.parent.name or cfg["id"] != tarefa["id"]):
        raise ValueError("Pedido de outro manifesto, rodada ou avaliação")
    registro = ler_registro(caminho_interno(recibo.parent, meta["registro"]))
    if identidade(registro) != meta["registro_sha256"]:
        raise ValueError("Registro de sintonia divergente")
    obs = observacao(registro)
    return (metodo, "sintonia", nome, tarefa["id"], tarefa["instancia"], tarefa["seed"],
            json.dumps(cfg["parametros"], ensure_ascii=False, sort_keys=True),
            obs["factivel"], obs["fo"], obs["tempo"], obs["limite_s"])


def _linhas(metodo: str, pasta: Path, manifestos: dict, rodadas: dict,
            pendencias: list[str]) -> Iterator[tuple]:
    padrao = "sintonia/rodadas/*/avaliacoes/*/conclusao.json"
    for recibo in sorted(pasta.glob(padrao)):
        try:
            linha = _linha_sintonia(metodo, recibo, manifestos["sintonia"], rodadas)
        except ERROS_EVIDENCIA as exc:
            pendencias.append(f"{recibo.relative_to(pasta).as_posix()}: {exc}")
        else:
            rodadas[linha[2]]["recibos_validos"] += 1
            yield linha
    selecao = pasta / "selecao"
    if "selecao" in manifestos:
        manifesto = manifestos["selecao"]
        for tarefa in manifesto["tarefas"]:
            try:
                resultado = resultado_tarefa(selecao, tarefa, manifesto["sha256"])
            except ERROS_EVIDENCIA as exc:
                pendencias.append(f"selecao/{tarefa['id']}: {exc}")
                continue
            if resultado:
                obs = resultado["observacao"]
                yield (metodo, "selecao", "", tarefa["id"], tarefa["instancia"], tarefa["seed"],
                       tarefa["configuracao"], obs["factivel"], obs["fo"], obs["tempo"],
                       obs["limite_s"])


def _conciliar_rodadas(pasta: Path, sintonia: dict, rodadas: dict, pendencias: list[str]) -> None:
    for nome, resumo in rodadas.items():
        rodada = pasta / "sintonia/rodadas" / nome
        if not (rodada / "concluida.json").is_file():
            continue
        try:
            _conferir_rodada(rodada, sintonia["sha256"], resumo["seed_irace"])
            if "orcamento_irace.json" not in _ler(rodada / "concluida.json")["sha256"]:
                raise ValueError("Comprovante da rodada sem hash do orçamento realizado")
            realizadas = _ler(rodada / "orcamento_irace.json")["realizadas"]
            if type(realizadas) is not int or realizadas < 1:
                raise ValueError("Contagem de avaliações realizadas inválida")
            resumo["realizadas_irace"] = realizadas
            if resumo["recibos_validos"] != realizadas:
                raise ValueError(f"{resumo['recibos_validos']} recibos válidos para "
                                 f"{realizadas} avaliações realizadas")
            resumo["conciliada"] = True
        except ERROS_EVIDENCIA as exc:
            pendencias.append(f"sintonia/rodadas/{nome}: {exc}")


def _adicionar_pasta(fontes: dict[str, Path], raiz: Path, pasta: Path) -> None:
    if not pasta.resolve().is_relative_to(raiz) or pasta.is_symlink() or pasta.resolve() == raiz:
        raise ValueError(f"Origem de entrega inválida: {pasta}")
    for arquivo in arquivos(pasta) if pasta.is_dir() else (pasta,):
        if arquivo.name != ".registros.lock":
            fontes[arquivo.relative_to(raiz).as_posix()] = arquivo


def _copiar(zipado: ZipFile, nome: str, path: Path) -> str:
    sha = hashlib.sha256()
    antes = path.stat()
    info = ZipInfo.from_file(path, nome, strict_timestamps=False)
    info.compress_type = ZIP_DEFLATED
    with path.open("rb") as entrada, zipado.open(info, "w", force_zip64=True) as saida:
        while bloco := entrada.read(1024 * 1024):
            sha.update(bloco)
            saida.write(bloco)
    depois = path.stat()
    if (antes.st_size, antes.st_mtime_ns) != (depois.st_size, depois.st_mtime_ns):
        raise ValueError(f"Arquivo alterado durante a entrega: {path}")
    return sha.hexdigest()


def empacotar(
    raiz: Path, controle: Path, campanhas: dict[str, Path], destino: Path,
    *, extras: Iterable[Path] = (),
) -> Path:
    """Cria e verifica o ZIP sob a mesma trava externa usada pelo executor dos braços."""
    raiz = raiz.resolve()
    controle, destino = raiz / controle, raiz / destino
    campanhas = {m: raiz / p for m, p in campanhas.items()}
    if set(campanhas) != {"alns", "brkga"}:
        raise ValueError("A entrega exige os braços ALNS e BRKGA")
    if not (controle / "fluxo.json").is_file():
        raise ValueError("Ainda não há fluxo do professor para empacotar")
    fluxo = _ler(controle / "fluxo.json")
    fontes = _fontes(raiz, fluxo["codigo"])
    nomes_codigo = list(fontes)
    compilacao = fluxo["compilacao_api"]
    nativo = raiz / ".tmp/brkga_api"
    if _ler(nativo / "compilacao.json") != compilacao:
        raise ValueError("A compilação atual diverge da registrada no fluxo")
    origens = [controle, nativo, *(p for p in campanhas.values() if p.exists()),
               *(raiz / p for p in extras)]
    for pasta in origens:
        if destino.resolve().is_relative_to(pasta.resolve()):
            raise ValueError("O ZIP deve ficar fora das pastas de origem")
        _adicionar_pasta(fontes, raiz, pasta)

    metodos = {}
    esperados = dict(fluxo["fontes"])
    esperados[".tmp/brkga_api/" + compilacao["binario"]] = compilacao["sha256"]
    esperados[".tmp/brkga_api/adaptacoes.patch"] = compilacao["patch_sha256"]
    tabela = io.StringIO(newline="")
    escritor = csv.writer(tabela)
    escritor.writerow(CAMPOS)
    for metodo, pasta in campanhas.items():
        manifestos = {}
        pendencias = []
        for etapa in ("sintonia", "selecao"):
            manifesto = pasta / etapa / "manifesto.json"
            if manifesto.is_file():
                plano = _ler(manifesto)
                if identidade({k: v for k, v in plano.items() if k != "sha256"}) != plano["sha256"]:
                    pendencias.append(f"{etapa}/manifesto.json: manifesto científico alterado")
                    continue
                manifestos[etapa] = plano
                for nome, sha in plano["entradas_sha256"].items():
                    if not _nome_seguro(nome) or esperados.setdefault(nome, sha) != sha:
                        raise ValueError(f"Entrada divergente ou caminho inválido: {nome}")
                    fontes.setdefault(nome, caminho_interno(raiz, nome))
        contagens = {"sintonia": 0, "selecao": 0}
        sintonia = manifestos.get("sintonia", {})
        rodadas = {f"r{i:02d}": {"numero": i, "seed_irace": seed, "recibos_validos": 0,
                                 "realizadas_irace": None, "conciliada": False}
                   for i, seed in enumerate(sintonia.get("plano", {}).get("seeds_irace", []), 1)}
        for linha in _linhas(metodo, pasta, manifestos, rodadas, pendencias):
            escritor.writerow(linha)
            contagens[linha[1]] += 1
        _conciliar_rodadas(pasta, sintonia, rodadas, pendencias)
        completa = (bool(rodadas) and all(r["conciliada"] for r in rodadas.values())
                    and 0 < contagens["selecao"] == len(manifestos.get("selecao", {}).get(
                        "tarefas", []))
                    and (pasta / "concluido.json").is_file()
                    and (pasta / "selecao/resumo.json").is_file() and not pendencias)
        metodos[metodo] = {"pasta": pasta.relative_to(raiz).as_posix(),
                           "concluida": completa, "rodadas": rodadas, "pendencias": pendencias,
                           "execucoes_com_recibo": contagens}

    concluida = ((controle / "concluido.json").is_file()
                 and all(m["concluida"] for m in metodos.values()))
    estado = "completa" if concluida else "parcial"
    pasta_controle = controle.relative_to(raiz).as_posix()
    identidade_fluxo = sha256_bytes((controle / "fluxo.json").read_bytes())
    anterior = verificar(destino) if destino.exists() else None
    if anterior and (anterior["fluxo_sha256"] != identidade_fluxo
                     or (anterior["estado"] == "completa" and not concluida)):
        raise ValueError("O ZIP existente pertence a outro fluxo ou preserva a entrega completa")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destino.parent, suffix=".zip.tmp", delete=False) as tmp:
        temporario = Path(tmp.name)
    try:
        with ZipFile(temporario, "w", ZIP_DEFLATED) as zipado:
            hashes = {nome: _copiar(zipado, nome, path) for nome, path in fontes.items()}
            checkout = hashlib.sha256()
            for nome in nomes_codigo:
                checkout.update(nome.encode("utf-8") + b"\0" + bytes.fromhex(hashes[nome]))
            if checkout.hexdigest() != fluxo["codigo"]["checkout_sha256"]:
                raise ValueError("Bytes de código no ZIP divergem do checkout da campanha")
            for nome, sha in esperados.items():
                if hashes.get(nome) != sha:
                    raise ValueError(f"Entrada no ZIP diverge da usada pela campanha: {nome}")
            dados = tabela.getvalue().encode("utf-8-sig")
            zipado.writestr(TABELA, dados)
            hashes[TABELA] = sha256_bytes(dados)
            meta = {"tipo": TIPO, "estado": estado, "controle": pasta_controle,
                    "fluxo_sha256": identidade_fluxo, "commit": fluxo["codigo"]["commit"],
                    "metodos": metodos, "arquivos": hashes}
            zipado.writestr(MANIFESTO, serializar_json(meta))
        verificar(temporario)
        if anterior and anterior["estado"] == "completa" and anterior != meta:
            raise ValueError("O ZIP completo existente contém evidências diferentes")
        if anterior != meta:
            os.replace(temporario, destino)
    finally:
        temporario.unlink(missing_ok=True)
    return destino


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Confere a integridade do ZIP irace da UFES")
    parser.add_argument("zip", type=Path)
    manifesto = verificar(parser.parse_args().zip)
    print(f"Entrega {manifesto['estado']} verificada. {len(manifesto['arquivos'])} arquivos.")
