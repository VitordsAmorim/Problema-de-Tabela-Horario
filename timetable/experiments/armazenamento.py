"""Saídas de testes limitadas a uma conclusão e uma falha; campanhas exclusivas."""

import json
import os
import re
import shutil
import stat
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from timetable.experiments.artefatos import escrever_json
from timetable.experiments.catalogo import (
    FINALIDADES_TESTE,
    caminho_grupo,
    encerrar_campanha,
    iniciar_campanha,
    pasta_problema,
    validar_grupo,
)


def nome_seguro(nome: str) -> str:
    """Recusa identificadores que poderiam escapar da hierarquia de resultados."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", nome):
        raise ValueError("Use um nome com letras, números, ponto, hífen ou sublinhado.")
    return nome


def executar_diagnostico(raiz: Path, categoria: str, acao: Callable[[Path], int]) -> int:
    """Adapta executores com código de saída ao ciclo atômico dos slots de teste."""
    class FalhaDiagnostico(RuntimeError):
        """Sinaliza falha do comando para preservar o slot de diagnóstico correspondente."""
        pass

    codigo = 0
    try:
        with area_teste(raiz, categoria) as destino:
            codigo = acao(destino)
            if codigo:
                raise FalhaDiagnostico(f"Diagnóstico terminou com código {codigo}.")
    except FalhaDiagnostico:
        return codigo
    return 0


def _operacao_windows(operacao: Callable[[], object]) -> None:
    """Indexadores podem reter handles brevemente após o término dos workers."""
    for tentativa in range(11):
        try:
            operacao()
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) not in {5, 32, 33, 1224} or tentativa == 10:
                raise
            time.sleep(0.5)


def _mover(origem: Path, destino: Path) -> None:
    """Move um slot, repetindo a operação em bloqueios transitórios do Windows."""
    _operacao_windows(lambda: origem.rename(destino))


def _sem_links(pasta: Path) -> None:
    """Não atravessar symlinks ou junctions, inclusive no Windows/Python 3.11."""
    for atual, dirs, files in os.walk(pasta, followlinks=False):
        for path in [Path(atual), *(Path(atual) / n for n in dirs + files)]:
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or (
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise ValueError(f"Link não permitido na área substituível: {path}")


def _remover_gerado(base: Path, pasta: Path) -> None:
    # Exclusão autorizada somente para os slots gerenciados dos testes rápidos.
    """Remove somente slots substituíveis validados, sem atravessar links."""
    if pasta.parent != base or pasta.name not in {"em_execucao", "anterior", "falha"}:
        raise ValueError("Recusa de limpeza fora dos slots de teste.")
    if pasta.exists():
        if not pasta.resolve().is_relative_to(base.resolve()):
            raise ValueError("Destino de limpeza fora da área de teste.")
        _sem_links(pasta)
        _operacao_windows(lambda: shutil.rmtree(pasta) if pasta.exists() else None)


def caminho_teste(
    raiz: Path, categoria: str = "sanidade", *, problema: str = "ufes",
    algoritmo: str | None = None, finalidade: str | None = None, interno: bool = False,
) -> Path:
    """Categorias antigas são rótulos, sem criar um novo slot por experimento."""
    nome_seguro(categoria)
    algoritmo = algoritmo or (categoria if categoria in {"construtivo", "alns",
                                                          "brkga", "cplex", "milp"} else "alns")
    validar_grupo(problema, algoritmo)
    if finalidade is None:
        if categoria in FINALIDADES_TESTE:
            finalidade = categoria
        elif categoria in {"alns", "construtivo", "irace_check"}:
            finalidade = "sanidade"
        elif any(termo in categoria.lower() for termo in ("perfil", "tempo", "benchmark")):
            finalidade = "desempenho"
        else:
            finalidade = "diagnostico"
    if finalidade not in FINALIDADES_TESTE:
        raise ValueError(f"Finalidade de teste inválida: {finalidade}")
    if not interno and categoria in {"sanidade", "alns", "brkga", "cplex", "milp",
                                     "construtivo"}:
        return caminho_grupo(raiz, problema, algoritmo) / "testes"
    metodo = "iniciais" if algoritmo == "construtivo" else algoritmo
    return Path(raiz).resolve() / ".tmp/testes" / pasta_problema(problema) / metodo / finalidade


@contextmanager
def area_teste(
    raiz: Path, categoria: str = "sanidade", *, problema: str = "ufes",
    algoritmo: str | None = None, finalidade: str | None = None, interno: bool = False,
) -> Iterator[Path]:
    """Publica em atual/ só ao concluir; falhas mantêm a última conclusão intacta."""
    raiz = Path(raiz).resolve()
    base = caminho_teste(raiz, categoria, problema=problema, algoritmo=algoritmo,
                         finalidade=finalidade, interno=interno)
    if base.resolve() != base.absolute():
        raise ValueError("Área de testes não pode ser um link para outra pasta.")
    marcador = base / "politica.json"
    if base.exists():
        if not marcador.is_file() or json.loads(marcador.read_text()) != {
            "versao": 1, "tipo": "teste_substituivel"
        }:
            raise ValueError(f"Pasta sem identificação de teste; não será apagada: {base}")
        _sem_links(base)
    else:
        base.mkdir(parents=True)
        escrever_json(marcador, {"versao": 1, "tipo": "teste_substituivel"}, exclusivo=True)
    lock = base / "em_uso.lock"
    with lock.open("x", encoding="utf-8") as arquivo:
        arquivo.write(str(os.getpid()))
    novo, atual, anterior = (base / n for n in ("em_execucao", "atual", "anterior"))
    try:
        if anterior.exists() and not atual.exists():
            _mover(anterior, atual)
        _remover_gerado(base, anterior)
        _remover_gerado(base, novo)
        novo.mkdir()
        try:
            yield novo
        except BaseException as exc:
            escrever_json(novo / "estado.json", {
                "estado": "falhou", "erro": str(exc),
                "data": datetime.now(timezone.utc).isoformat(),
            })
            _remover_gerado(base, base / "falha")
            _mover(novo, base / "falha")
            raise
        else:
            escrever_json(novo / "estado.json", {
                "estado": "concluido", "data": datetime.now(timezone.utc).isoformat(),
            })
            if atual.exists():
                _mover(atual, anterior)
            try:
                _mover(novo, atual)
            except BaseException:
                if anterior.exists():
                    _mover(anterior, atual)
                raise
            _remover_gerado(base, anterior)
    finally:
        _operacao_windows(lock.unlink)


@contextmanager
def area_preservada(
    raiz: Path, nome: str, *, problema: str = "ufes", algoritmo: str = "alns",
    finalidade: str = "avaliacao_final", tarefas: list[dict] | None = None,
    metadados: dict | None = None,
) -> Iterator[Path]:
    """Preserva o protocolo; somente a matriz explicitamente validada é completa."""
    destino = iniciar_campanha(
        raiz, nome, problema=problema, algoritmo=algoritmo, finalidade=finalidade,
        tarefas=tarefas or [{"id": "execucao"}], metadados=metadados,
    )
    try:
        yield destino
    except BaseException as exc:
        encerrar_campanha(raiz, destino, motivo=f"{type(exc).__name__}: {exc}")
        raise
    else:
        encerrar_campanha(raiz, destino)
