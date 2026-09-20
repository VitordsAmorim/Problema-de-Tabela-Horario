"""Coleção transacional: resultados, grades e configurações em um único arquivo.

Os caminhos ``instancia/run_id.json`` são identificadores lógicos, não arquivos.
SQLite usa apenas a biblioteca padrão e remove o journal ao concluir a transação.
"""

from __future__ import annotations

from contextlib import contextmanager
from collections.abc import Iterator
import copy
import gzip
import json
from pathlib import Path
import sqlite3
from typing import Any


NOME = "colecao.sqlite3"


@contextmanager
def conectar(base: Path, *, escrita: bool = False) -> Iterator[sqlite3.Connection]:
    path = Path(base).absolute() / NOME
    if escrita:
        path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path.as_uri() + ("?mode=rwc" if escrita else "?mode=ro"),
                         uri=True, timeout=60)
    try:
        if escrita:
            db.execute("PRAGMA synchronous=FULL")
            for tabela, chave in (("registros", "chave"), ("objetos", "sha256"),
                                  ("solucoes", "sha256"), ("melhores", "grupo")):
                db.execute(f"CREATE TABLE IF NOT EXISTS {tabela} "
                           f"({chave} TEXT PRIMARY KEY, digest TEXT NOT NULL, dados BLOB NOT NULL)")
            # Uma falha na primeira execução deixa uma coleção vazia legível.
            db.commit()
            db.execute("BEGIN IMMEDIATE")
        yield db
        if escrita:
            db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def _guardar(db: sqlite3.Connection, tabela: str, chave: str, valor: Any,
             *, substituir: bool = False) -> None:
    from timetable.experiments.registros import _digest, _json

    dados = _json(valor)
    digest = _digest(dados)
    verbo = "INSERT OR REPLACE" if substituir else "INSERT"
    db.execute(f"{verbo} INTO {tabela} VALUES (?, ?, ?)",
               (chave, digest, gzip.compress(dados, mtime=0)))


def _ler(db: sqlite3.Connection, tabela: str, chave: str) -> Any:
    from timetable.experiments.registros import _digest, _ler_json

    coluna = {"registros": "chave", "objetos": "sha256",
              "solucoes": "sha256", "melhores": "grupo"}[tabela]
    row = db.execute(f"SELECT digest, dados FROM {tabela} WHERE {coluna}=?", (chave,)).fetchone()
    if row is None:
        raise FileNotFoundError(f"Item ausente na coleção: {tabela}/{chave}")
    dados = gzip.decompress(row[1])
    if _digest(dados) != row[0] or (tabela in {"objetos", "solucoes"} and row[0] != chave):
        raise ValueError(f"Hash divergente na coleção: {tabela}/{chave}")
    return _ler_json(dados)


def ler_item(base: Path, tabela: str, chave: str) -> Any:
    with conectar(Path(base).absolute()) as db:
        return _ler(db, tabela, chave)


def chaves(base: Path) -> list[str]:
    with conectar(Path(base).absolute()) as db:
        return [r[0] for r in db.execute("SELECT chave FROM registros ORDER BY chave")]


def _referenciar_inicial(registro: dict) -> dict | None:
    """Campanhas não repetem a grade e o diagnóstico já presentes na inicial compartilhada."""
    from timetable.experiments.catalogo import caminho_output
    from timetable.experiments.iniciais import resolver_inicial
    from timetable.experiments.registros import _digest, _json

    if registro.get("problema") == "itc2007_cbctt":
        from timetable.experiments.itc import grade, ler_inicial_referenciada
        from timetable.problems.itc2007.cb_ctt import Alocacao, Solucao
        ref = registro["construcao"]["referencia"]
        inicial = ler_inicial_referenciada(ref)
        original = grade(Solucao(tuple(Alocacao(*a) for a in inicial["grade"])))
        if _json(original) != _json(registro["antes"]["solucao"]):
            raise ValueError("Grade inicial ITC diverge do objeto compartilhado")
        registro["antes"].pop("solucao")
        return ref

    path = caminho_output(registro["construcao"]["arquivo"])
    manifesto = path.parent.parent / "manifesto.json"
    if not manifesto.is_file():
        return None
    m = json.loads(manifesto.read_bytes())
    if m.get("versao") != 2 or m.get("tipo") != "iniciais_citaveis":
        return None
    ref = m["iniciais"][path.parent.name]
    dados = resolver_inicial(path).read_bytes()
    if _digest(dados) != registro["construcao"]["arquivo_sha256"]:
        raise ValueError("Inicial alterada antes da persistência do resultado")
    inicial = json.loads(dados)
    solucao = registro["antes"].pop("solucao")
    original = inicial["melhor"]["solucao"]
    diferencas = {k: v for k, v in solucao.items() if _json(v) != _json(original.get(k))}
    ref = {"origem": ref["origem"], "sha256": ref["sha256"],
           "ajustes_solucao": diferencas, "chaves_solucao": list(solucao)}
    resultados = registro["construcao"].get("resultados_construtivos")
    if _json(resultados) == _json(inicial.get("resultados_construtivos")):
        registro["construcao"].pop("resultados_construtivos", None)
        ref["resultados_construtivos"] = True
    return ref


def restaurar_inicial(registro: dict, ref: dict) -> None:
    from timetable.experiments.registros import _digest
    from timetable.experiments.revisoes import raiz_dados
    from timetable.experiments.catalogo import caminho_output

    if ref.get("problema") == "itc2007_cbctt":
        from timetable.experiments.itc import grade, ler_inicial_referenciada
        from timetable.problems.itc2007.cb_ctt import Alocacao, Solucao
        inicial = ler_inicial_referenciada(ref)
        registro["antes"]["solucao"] = grade(Solucao(tuple(Alocacao(*a)
                                                          for a in inicial["grade"])))
        return

    relativo = Path(ref["origem"])
    if relativo.is_absolute() or ".." in relativo.parts:
        raise ValueError("Referência de inicial fora do repositório")
    dados = caminho_output(raiz_dados() / relativo).read_bytes()
    if _digest(dados) != ref["sha256"]:
        raise ValueError("Hash da inicial compartilhada divergente")
    inicial = json.loads(dados)
    solucao = {**inicial["melhor"]["solucao"], **ref["ajustes_solucao"]}
    registro["antes"]["solucao"] = {k: solucao[k] for k in ref["chaves_solucao"]}
    if ref.get("resultados_construtivos"):
        registro["construcao"]["resultados_construtivos"] = inicial["resultados_construtivos"]


def salvar(path: Path | str, payload: dict, perfil: str) -> Path:
    if payload.get('tipo') == 'execucao_cplex':
        from .cplex_registros import salvar as salvar_cplex
        return salvar_cplex(path, payload, perfil)
    if payload.get("tipo") == "execucao_brkga":
        from timetable.experiments.brkga_registros import salvar as salvar_brkga
        return salvar_brkga(Path(path), payload, perfil)

    from timetable.experiments.registros import (
        _compactar_solucao, _DETALHES_COMPARACAO, _DINAMICOS, _digest, _eventos,
        _grupo, _interno, _json, _ranking, metricas_trajetoria,
    )

    if perfil not in {"compacto", "diagnostico"}:
        raise ValueError("Perfil deve ser compacto ou diagnostico")
    if payload.get("tipo") != "execucao_alns" or payload.get("versao") != 1:
        raise ValueError("O gravador exige um envelope canônico ALNS v1")
    _json(payload)
    path = Path(path).absolute()
    base = path.parent.parent
    chave = path.relative_to(base).as_posix()
    _interno(base, chave)
    registro = copy.deepcopy(payload)
    inicial = _referenciar_inicial(registro)
    metricas, eventos = metricas_trajetoria(payload), _eventos(payload)
    if path.exists():
        raise FileExistsError(f"Registro já existe: {path}")
    with conectar(base, escrita=True) as db:
        if db.execute("SELECT 1 FROM registros WHERE chave=?", (chave,)).fetchone():
            raise FileExistsError(f"Registro já existe: {path}")

        def objeto(valor: Any, tabela: str = "objetos") -> str:
            sha = _digest(_json(valor))
            try:
                existente = _ler(db, tabela, sha)
            except FileNotFoundError:
                _guardar(db, tabela, sha, valor)
            else:
                if _json(existente) != _json(valor):
                    raise ValueError("Objeto compartilhado divergente")
            return sha

        refs = {nome: objeto(registro.pop(nome))
                for nome in ("antes", "construcao", "parametros_alns")}
        config = registro.pop("configuracao")
        refs["configuracao"] = objeto({k: v for k, v in config.items() if k not in _DINAMICOS})
        registro["configuracao_execucao"] = {k: v for k, v in config.items() if k in _DINAMICOS}
        solucao = objeto(_compactar_solucao(registro["depois"].pop("solucao")), "solucoes")
        grupo = _grupo(payload)
        registro["versao"] = 2  # Envelope compacto; transporte identificado pela coleção.
        registro["_armazenamento"] = {
            "formato": "colecao_v3", "perfil": perfil, "compartilhados": refs,
            "grupo": grupo, "solucao": solucao,
        }
        if inicial is not None:
            registro["_armazenamento"]["inicial"] = objeto(inicial)
        registro["alns"].update(metricas_trajetoria=metricas, eventos_melhoria=eventos)
        if perfil == "compacto":
            registro["alns"].pop("trajetoria", None)
            registro["depois"]["avaliacao"].pop("soft_detalhes", None)
            registro["comparacao"] = {k: v for k, v in registro["comparacao"].items()
                                      if k not in _DETALHES_COMPARACAO}
        try:
            anterior = _ler(db, "melhores", grupo)
        except FileNotFoundError:
            anterior = None
        if anterior is None or _ranking(payload) < tuple(anterior["ranking"]):
            _guardar(db, "melhores", grupo, {
                "run_id": payload["run_id"], "ranking": _ranking(payload), "registro": chave,
                "solucao_sha256": _digest(_json(payload["depois"]["solucao"])),
                "soft_detalhes": payload["depois"]["avaliacao"].get("soft_detalhes"),
                "comparacao": payload["comparacao"],
            }, substituir=True)
        _guardar(db, "registros", chave, registro)
    return path
