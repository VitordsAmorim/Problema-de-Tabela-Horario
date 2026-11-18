"""Grava o envelope ALNS na coleção e restaura referências às iniciais."""

from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from . import colecao
from .formato_registro import (
    CAMPOS_DINAMICOS,
    DETALHES_COMPARACAO,
    compactar_solucao,
    eventos_melhoria,
    grupo_alns,
    metricas_trajetoria,
    ranking_alns,
)
from .persistencia import caminho_interno, serializar_json, sha256_bytes


def _referenciar_inicial(registro: dict) -> dict | None:
    """Campanhas não repetem a grade e o diagnóstico já presentes na inicial compartilhada."""
    from timetable.experiments.catalogo import caminho_output
    from timetable.experiments.iniciais import resolver_inicial

    if registro.get("problema") == "itc2007_cbctt":
        from timetable.experiments.itc import grade, ler_inicial_referenciada
        from timetable.problems.itc2007.cb_ctt import Alocacao, Solucao

        ref = registro["construcao"]["referencia"]
        inicial = ler_inicial_referenciada(ref)
        original = grade(Solucao(tuple(Alocacao(*a) for a in inicial["grade"])))
        if serializar_json(original) != serializar_json(registro["antes"]["solucao"]):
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
    if sha256_bytes(dados) != registro["construcao"]["arquivo_sha256"]:
        raise ValueError("Inicial alterada antes da persistência do resultado")
    inicial = json.loads(dados)
    solucao = registro["antes"].pop("solucao")
    original = inicial["melhor"]["solucao"]
    diferencas = {
        k: v for k, v in solucao.items() if serializar_json(v) != serializar_json(original.get(k))
    }
    ref = {
        "origem": ref["origem"],
        "sha256": ref["sha256"],
        "ajustes_solucao": diferencas,
        "chaves_solucao": list(solucao),
    }
    resultados = registro["construcao"].get("resultados_construtivos")
    if serializar_json(resultados) == serializar_json(inicial.get("resultados_construtivos")):
        registro["construcao"].pop("resultados_construtivos", None)
        ref["resultados_construtivos"] = True
    return ref


def restaurar_inicial(registro: dict, ref: dict) -> None:
    """Reinsere no registro a inicial compartilhada depois de verificar sua integridade."""
    from timetable.experiments.catalogo import caminho_output
    from timetable.experiments.revisoes import raiz_dados

    if ref.get("problema") == "itc2007_cbctt":
        from timetable.experiments.itc import grade, ler_inicial_referenciada
        from timetable.problems.itc2007.cb_ctt import Alocacao, Solucao

        inicial = ler_inicial_referenciada(ref)
        registro["antes"]["solucao"] = grade(Solucao(tuple(Alocacao(*a) for a in inicial["grade"])))
        return

    relativo = Path(ref["origem"])
    if relativo.is_absolute() or ".." in relativo.parts:
        raise ValueError("Referência de inicial fora do repositório")
    dados = caminho_output(raiz_dados() / relativo).read_bytes()
    if sha256_bytes(dados) != ref["sha256"]:
        raise ValueError("Hash da inicial compartilhada divergente")
    inicial = json.loads(dados)
    solucao = {**inicial["melhor"]["solucao"], **ref["ajustes_solucao"]}
    registro["antes"]["solucao"] = {k: solucao[k] for k in ref["chaves_solucao"]}
    if ref.get("resultados_construtivos"):
        registro["construcao"]["resultados_construtivos"] = inicial["resultados_construtivos"]


def salvar(path: Path | str, payload: Mapping[str, Any], perfil: str) -> Path:
    """Persiste o ALNS em transação, compartilhando objetos e recusando registros duplicados."""
    if perfil not in {"compacto", "diagnostico"}:
        raise ValueError("Perfil deve ser compacto ou diagnostico")
    if payload.get("tipo") != "execucao_alns" or payload.get("versao") != 1:
        raise ValueError("O gravador exige um envelope canônico ALNS v1")
    serializar_json(payload)
    path = Path(path).absolute()
    base = path.parent.parent
    chave = path.relative_to(base).as_posix()
    caminho_interno(base, chave)
    registro = copy.deepcopy(payload)
    inicial = _referenciar_inicial(registro)
    metricas, eventos = metricas_trajetoria(payload), eventos_melhoria(payload)
    if path.exists():
        raise FileExistsError(f"Registro já existe: {path}")
    with colecao.conectar(base, escrita=True) as db:
        if db.execute("SELECT 1 FROM registros WHERE chave=?", (chave,)).fetchone():
            raise FileExistsError(f"Registro já existe: {path}")

        def objeto(valor: Any, tabela: str = "objetos") -> str:
            """Reutiliza conteúdo pelo hash, conferindo igualdade antes de compartilhar a
            referência.
            """
            sha = sha256_bytes(serializar_json(valor))
            try:
                existente = colecao.ler_item_transacao(db, tabela, sha)
            except FileNotFoundError:
                colecao.gravar_item(db, tabela, sha, valor)
            else:
                if serializar_json(existente) != serializar_json(valor):
                    raise ValueError("Objeto compartilhado divergente")
            return sha

        refs = {
            nome: objeto(registro.pop(nome)) for nome in ("antes", "construcao", "parametros_alns")
        }
        config = registro.pop("configuracao")
        refs["configuracao"] = objeto(
            {k: v for k, v in config.items() if k not in CAMPOS_DINAMICOS}
        )
        registro["configuracao_execucao"] = {
            k: v for k, v in config.items() if k in CAMPOS_DINAMICOS
        }
        solucao = objeto(compactar_solucao(registro["depois"].pop("solucao")), "solucoes")
        grupo = grupo_alns(payload)
        registro["versao"] = 2  # Envelope compacto; transporte identificado pela coleção.
        registro["_armazenamento"] = {
            "formato": "colecao_v3",
            "perfil": perfil,
            "compartilhados": refs,
            "grupo": grupo,
            "solucao": solucao,
        }
        if inicial is not None:
            registro["_armazenamento"]["inicial"] = objeto(inicial)
        registro["alns"].update(metricas_trajetoria=metricas, eventos_melhoria=eventos)
        if perfil == "compacto":
            registro["alns"].pop("trajetoria", None)
            registro["depois"]["avaliacao"].pop("soft_detalhes", None)
            registro["comparacao"] = {
                k: v for k, v in registro["comparacao"].items() if k not in DETALHES_COMPARACAO
            }
        try:
            anterior = colecao.ler_item_transacao(db, "melhores", grupo)
        except FileNotFoundError:
            anterior = None
        if anterior is None or ranking_alns(payload) < tuple(anterior["ranking"]):
            colecao.gravar_item(
                db,
                "melhores",
                grupo,
                {
                    "run_id": payload["run_id"],
                    "ranking": ranking_alns(payload),
                    "registro": chave,
                    "solucao_sha256": sha256_bytes(serializar_json(payload["depois"]["solucao"])),
                    "soft_detalhes": payload["depois"]["avaliacao"].get("soft_detalhes"),
                    "comparacao": payload["comparacao"],
                },
                substituir=True,
            )
        colecao.gravar_item(db, "registros", chave, registro)
    return path
