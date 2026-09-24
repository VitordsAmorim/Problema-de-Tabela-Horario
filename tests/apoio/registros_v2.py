"""Constrói exemplares V2 apenas para testar leitores do acervo histórico."""
import copy
import gzip
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from timetable.experiments.formato_registro import (
    CAMPOS_DINAMICOS,
    DETALHES_COMPARACAO,
    compactar_solucao,
    eventos_melhoria,
    grupo_alns,
    metricas_trajetoria,
    ranking_alns,
)
from timetable.experiments.legado.registros import ler_bruto as _ler_bruto
from timetable.experiments.persistencia import (
    caminho_interno,
    desserializar_json,
    escrever_atomico,
    serializar_json,
    sha256_bytes,
    travar_diretorio,
)
from timetable.experiments.registros import (
    VERSAO_REGISTRO,
    _tabela,
    ler_registro,
    listar_registros,
)


def _objeto(base: Path, valor: Any) -> str:
    dados = serializar_json(valor)
    sha = sha256_bytes(dados)
    path = caminho_interno(base, f"_compartilhados/{sha}.json.gz")
    if path.exists():
        if gzip.decompress(path.read_bytes()) != dados:
            raise ValueError(f"Objeto compartilhado adulterado: {path}")
    else:
        escrever_atomico(path, gzip.compress(dados, mtime=0))
    return sha


def _salvar_v2(path: Path | str, payload: Mapping[str, Any], *, perfil: str = "compacto") -> Path:
    """Salva exclusivamente uma nova execução; nunca modifica o payload recebido."""
    if perfil not in {"compacto", "diagnostico"}:
        raise ValueError("Perfil deve ser compacto ou diagnostico")
    if payload.get("tipo") != "execucao_alns" or payload.get("versao") != 1:
        raise ValueError("O gravador exige um envelope canônico ALNS v1")
    serializar_json(payload)  # Recusa números inválidos antes de criar arquivos.
    path = Path(path).absolute()
    base = path.parent.parent
    caminho_interno(base, path.relative_to(base).as_posix())
    registro = copy.deepcopy(payload)
    registro["versao"] = VERSAO_REGISTRO
    metricas = metricas_trajetoria(payload)
    eventos = eventos_melhoria(payload)
    with travar_diretorio(base):
        if path.exists():
            raise FileExistsError(f"Registro já existe: {path}")
        refs = {
            nome: _objeto(base, registro.pop(nome))
            for nome in ("antes", "construcao", "parametros_alns")
        }
        config = registro.pop("configuracao")
        refs["configuracao"] = _objeto(
            base, {k: v for k, v in config.items() if k not in CAMPOS_DINAMICOS}
        )
        registro["configuracao_execucao"] = {
            k: v for k, v in config.items() if k in CAMPOS_DINAMICOS
        }
        registro["depois"]["solucao"] = compactar_solucao(registro["depois"]["solucao"])
        grupo = grupo_alns(payload)
        registro["_armazenamento"] = {"perfil": perfil, "compartilhados": refs, "grupo": grupo}
        registro["alns"]["metricas_trajetoria"] = metricas
        registro["alns"]["eventos_melhoria"] = eventos
        if perfil == "compacto":
            registro["alns"].pop("trajetoria", None)
            registro["depois"]["avaliacao"].pop("soft_detalhes", None)
            registro["comparacao"] = {
                k: v for k, v in registro["comparacao"].items() if k not in DETALHES_COMPARACAO
            }
        campeao = caminho_interno(base, f"_melhores/{grupo}.json.gz")
        anterior = (
            desserializar_json(gzip.decompress(campeao.read_bytes())) if campeao.exists() else None
        )
        if anterior is None or ranking_alns(payload) < tuple(anterior["ranking"]):
            detalhes = {
                "run_id": payload["run_id"],
                "ranking": ranking_alns(payload),
                "registro": path.relative_to(base).as_posix(),
                "solucao_sha256": sha256_bytes(serializar_json(payload["depois"]["solucao"])),
                "soft_detalhes": payload["depois"]["avaliacao"].get("soft_detalhes"),
                "comparacao": payload["comparacao"],
            }
            escrever_atomico(campeao, gzip.compress(serializar_json(detalhes), mtime=0))
        escrever_atomico(path, serializar_json(registro) + b"\n")
    return path


def consolidar_registros(base: Path | str) -> Path:
    """Consolida uma coleção v2, sem converter nem reescrever registros históricos.

    ``base`` é a pasta imediatamente acima das instâncias (``outputs/execucoes``
    nos estudos). Escritas e consolidações usam a mesma trava. Interrupção entre
    a publicação do gzip e dos ponteiros é recuperável repetindo esta chamada.
    """
    base = Path(base).absolute()
    from timetable.experiments.colecao import NOME

    if (base / NOME).exists():
        # A coleção já é transacional e consolidada. Confere todos os vínculos.
        for path in listar_registros(base):
            ler_registro(path)
        return base / NOME
    with travar_diretorio(base):
        paths = listar_registros(base)
        compactos = []
        expandidos = []
        for path in paths:
            if path.parent.parent != base:
                raise ValueError("Consolide cada coleção no nível acima das instâncias")
            bruto = _ler_bruto(path)
            expandidos.append(ler_registro(path))
            if bruto.get("versao") == VERSAO_REGISTRO:
                compactos.append((path, bruto))
        destino = caminho_interno(base, "registros.jsonl.gz")
        if compactos:
            dados = b"".join(
                serializar_json({"caminho": p.relative_to(base).as_posix(), "registro": r}) + b"\n"
                for p, r in compactos
            )
            escrever_atomico(destino, gzip.compress(dados, mtime=0))
            for path, registro in compactos:
                ponteiro = {
                    "tipo": "referencia_execucao",
                    "versao": VERSAO_REGISTRO,
                    "arquivo": destino.name,
                    "chave": path.relative_to(base).as_posix(),
                    "sha256": sha256_bytes(serializar_json(registro)),
                }
                escrever_atomico(path, serializar_json(ponteiro) + b"\n")
        escrever_atomico(caminho_interno(base, "resultados.csv"), _tabela(expandidos))
    return destino
