"""Coleção SQLite nova e leitura compatível dos formatos históricos V1 e V2.

``<base>/<instância>/<run_id>.json`` é um identificador lógico no formato novo.
Os arquivos e ponteiros físicos V2 continuam legíveis, sem conversão automática.

O leitor expande a estrutura canônica v1. Séries descartadas nunca são inventadas:
``alns.trajetoria`` fica ausente no perfil compacto, com métricas e eventos reais
em seu lugar. ``detalhar=True`` reavalia quando o detalhe não é o do campeão.
"""

from __future__ import annotations

import copy
import csv
import gzip
import io
import re
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .formato_registro import (
    CAMPOS_DINAMICOS,
    DETALHES_COMPARACAO,
    compactar_solucao,
    eventos_melhoria,
    expandir_solucao,
    grupo_alns,
    ranking_alns,
)
from .formato_registro import metricas_trajetoria as metricas_trajetoria
from .persistencia import (
    caminho_interno,
    desserializar_json,
    escrever_atomico,
    serializar_json,
    sha256_bytes,
    travar_diretorio,
)

VERSAO_REGISTRO = 2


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


def _carregar_objeto(base: Path, sha: str) -> Any:
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("Hash de objeto compartilhado inválido")
    dados = gzip.decompress(caminho_interno(base, f"_compartilhados/{sha}.json.gz").read_bytes())
    if sha256_bytes(dados) != sha:
        raise ValueError("Hash divergente no objeto compartilhado")
    return desserializar_json(dados)


def salvar_registro(
    path: Path | str, payload: Mapping[str, Any], *, perfil: str = "compacto", formato: int = 3
) -> Path:
    """Novas execuções usam uma coleção única; formato 2 atende testes do legado."""
    if formato == 3:
        if payload.get("tipo") == "execucao_cplex":
            from .cplex_registros import salvar

            return salvar(path, payload, perfil)
        if payload.get("tipo") == "execucao_brkga":
            from .brkga_registros import salvar

            return salvar(Path(path), payload, perfil)
        from timetable.experiments.alns_registros import salvar

        return salvar(path, payload, perfil)
    if formato != 2:
        raise ValueError("Formato de armazenamento desconhecido")
    return _salvar_v2(path, payload, perfil=perfil)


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


def _ler_bruto(path: Path) -> dict:
    if not path.exists():
        from timetable.experiments.colecao import ler_item

        base = path.parent.parent
        return ler_item(base, "registros", path.relative_to(base).as_posix())
    registro = desserializar_json(path.read_bytes())
    if registro.get("tipo") != "referencia_execucao":
        return registro
    if registro.get("versao") != VERSAO_REGISTRO:
        raise ValueError("Versão de referência incompatível")
    base = path.parent.parent
    if registro.get("arquivo") != "registros.jsonl.gz":
        raise ValueError("Arquivo de registros consolidado inválido")
    chave = path.relative_to(base).as_posix()
    if registro.get("chave") != chave:
        raise ValueError("Referência foi deslocada para outra execução")
    encontrados = []
    with gzip.open(caminho_interno(base, registro["arquivo"]), "rb") as arquivo:
        for linha in arquivo:
            item = desserializar_json(linha)
            if item["caminho"] == chave:
                encontrados.append(item["registro"])
    if len(encontrados) != 1 or sha256_bytes(serializar_json(encontrados[0])) != registro.get(
        "sha256"
    ):
        raise ValueError("Registro ausente, duplicado ou adulterado no consolidado")
    return encontrados[0]


def _detalhar(registro: dict, base: Path, grupo: str) -> None:
    if registro.get("problema") == "itc2007_cbctt":
        from timetable.experiments.itc import detalhar

        detalhar(registro)
        return
    if "soft_detalhes" in registro["depois"]["avaliacao"]:
        return
    if not isinstance(grupo, str) or not re.fullmatch(r"[0-9a-f]{64}", grupo):
        raise ValueError("Identidade do grupo comparável inválida")
    path = caminho_interno(base, f"_melhores/{grupo}.json.gz")
    from timetable.experiments.colecao import NOME, ler_item

    if (base / NOME).exists() and not path.exists():
        try:
            campeao = ler_item(base, "melhores", grupo)
        except FileNotFoundError:
            campeao = None
    else:
        campeao = desserializar_json(gzip.decompress(path.read_bytes())) if path.exists() else None
    if campeao is not None:
        if (
            campeao["run_id"] == registro["run_id"]
            and campeao["solucao_sha256"]
            == sha256_bytes(serializar_json(registro["depois"]["solucao"]))
            and campeao.get("soft_detalhes") is not None
        ):
            registro["depois"]["avaliacao"]["soft_detalhes"] = campeao["soft_detalhes"]
            registro["comparacao"] = campeao["comparacao"]
            return
    from timetable.experiments.artefatos import (
        assinatura_modelo_compativel,
        comparar_estados,
        restaurar_solucao,
        sha256_arquivo,
    )
    from timetable.problems.ufes.contexto import montar_contexto

    if not assinatura_modelo_compativel(registro["construcao"].get("modelo_sha256")):
        raise ValueError("Detalhes exigem fontes compatíveis com o modelo do registro")
    original = Path(registro["instancia"])
    candidatos = [original]
    for pasta in (base, *base.parents):
        if (pasta / "manifesto.json").is_file() or (pasta / "catalogo.json").is_file():
            candidatos.extend(
                pasta / relativo / original.name
                for relativo in ("fontes/data/instances/ufes", "fontes/data/instances")
            )
            manifesto = pasta / "manifesto.json"
            if manifesto.is_file():
                m = desserializar_json(manifesto.read_bytes())
                if m.get("codigo", {}).get("tipo") == "revisao_git":
                    from timetable.experiments.revisoes import fontes_campanha

                    candidatos.append(
                        fontes_campanha(pasta, m) / "data/instances/ufes" / original.name
                    )
    instancia = next(
        (
            p
            for p in candidatos
            if p.is_file() and sha256_arquivo(p) == registro["instancia_sha256"]
        ),
        None,
    )
    if instancia is None:
        raise ValueError("Detalhes exigem a instância original validada pelo hash")
    config = registro["configuracao"]
    perfil = config.get("extra", {}).get("perfil_pesos") or {
        "arquivo": "pesos explícitos do registro",
        "pesos_soft": config["pesos_soft"],
    }
    if perfil["pesos_soft"] != config["pesos_soft"]:
        raise ValueError("Pesos do perfil divergem da configuração do registro")
    ctx = montar_contexto(
        instancia,
        perfil_pesos=perfil,
        variante_janelas=config.get("cli_constants", {}).get("variante_janelas", "periodos_vagos"),
    )
    for lado in ("antes", "depois"):
        solucao = restaurar_solucao(registro[lado]["solucao"], ctx)
        atual = desserializar_json(serializar_json(asdict(ctx.avaliador.avaliar(solucao))))
        gravada = registro[lado]["avaliacao"]
        for campo in ("objetivo", "soft_custos", "soft_penalidades", "hard_ok", "stats"):
            if atual[campo] != gravada[campo]:
                raise ValueError(f"Reavaliação difere do registro: {lado}.{campo}")
        registro[lado]["avaliacao"] = atual
    registro["comparacao"] = comparar_estados(registro["antes"], registro["depois"])


def ler_registro(path: Path | str, *, detalhar: bool = False) -> dict:
    """Lê v1, v2 e referências; detalhes extensos são reconstituídos sob demanda."""
    from timetable.experiments.catalogo import caminho_output

    path = caminho_output(path)
    registro = _ler_bruto(path)
    if registro.get("tipo") == "execucao_cplex" and registro.get("versao") == 2:
        from .cplex_registros import ler

        return ler(path, registro, detalhar=detalhar)
    if registro.get("tipo") == "execucao_brkga" and registro.get("versao") == 2:
        from timetable.experiments.brkga_registros import ler

        return ler(path, registro, detalhar=detalhar)
    if registro.get("versao") != VERSAO_REGISTRO:
        return registro
    if registro.get("tipo") != "execucao_alns":
        raise ValueError("Tipo de registro v2 incompatível")
    base = path.parent.parent
    armazenamento = registro.pop("_armazenamento")
    colecao = armazenamento.get("formato") == "colecao_v3"
    for nome, sha in armazenamento["compartilhados"].items():
        if nome not in {"antes", "construcao", "parametros_alns", "configuracao"}:
            raise ValueError("Referência compartilhada desconhecida")
        if colecao:
            from timetable.experiments.colecao import ler_item

            registro[nome] = ler_item(base, "objetos", sha)
        else:
            registro[nome] = _carregar_objeto(base, sha)
    if colecao:
        registro["depois"]["solucao"] = ler_item(base, "solucoes", armazenamento["solucao"])
        if "inicial" in armazenamento:
            from timetable.experiments.alns_registros import restaurar_inicial

            restaurar_inicial(registro, ler_item(base, "objetos", armazenamento["inicial"]))
    registro["configuracao"].update(registro.pop("configuracao_execucao"))
    registro["depois"]["solucao"] = expandir_solucao(registro["depois"]["solucao"])
    registro["versao"] = 1
    if detalhar:
        _detalhar(registro, base, armazenamento["grupo"])
    return registro


def listar_registros(base: Path | str) -> list[Path]:
    """Lista apenas execuções, omitindo metadados, objetos e fontes congeladas."""
    paths = []
    for path in sorted(Path(base).rglob("*.json")):
        if any(
            p.startswith("_") or p in {"fontes", ".git"} for p in path.relative_to(base).parts[:-1]
        ):
            continue
        try:
            registro = desserializar_json(path.read_bytes())
        except (ValueError, UnicodeDecodeError):
            continue
        if isinstance(registro, dict) and registro.get("tipo") in {
            "execucao_alns",
            "execucao_brkga",
            "execucao_cplex",
            "referencia_execucao",
        }:
            paths.append(path)
    from timetable.experiments.colecao import NOME, chaves

    for colecao in Path(base).rglob(NOME):
        paths.extend(caminho_interno(colecao.parent, chave) for chave in chaves(colecao.parent))
    if len(paths) != len(set(paths)):
        raise ValueError("Execução duplicada entre coleção e arquivos individuais")
    return sorted(paths)


def registro_existe(path: Path | str) -> bool:
    path = Path(path).absolute()
    if path.exists():
        return True
    from timetable.experiments.colecao import NOME, chaves

    base = path.parent.parent
    return (base / NOME).exists() and path.relative_to(base).as_posix() in chaves(base)


def _tabela(registros: list[dict]) -> bytes:
    linhas = []
    for r in registros:
        if r.get("tipo") == "execucao_cplex":
            from .cplex import linha_csv

            linhas.append(linha_csv(r))
            continue
        if r.get("tipo") == "execucao_brkga":
            from timetable.experiments.brkga_registros import linha_csv

            linhas.append(linha_csv(r))
            continue
        av = r["depois"]["avaliacao"]
        linha = {
            "instancia": Path(r["instancia"]).stem,
            "run_id": r["run_id"],
            "algoritmo": "alns",
            "grupo_comparavel": grupo_alns(r),
            "seed_alns": r["seed_alns"],
            "seed_construcao": r["construcao"]["seed"],
            "fo": av["objetivo"],
            "hard_ok": av["hard_ok"],
            "fo_inicial": r["antes"]["avaliacao"]["objetivo"],
            "nao_alocadas": r["depois"]["solucao"]["nao_alocadas"],
            "execucao_status": r.get("execucao_status"),
        }
        linha.update({f"tempo_{k}_s": v for k, v in r.get("tempos_s", {}).items()})
        linha.update(
            {k: v for k, v in r.get("orcamento", {}).items() if not isinstance(v, (dict, list))}
        )
        for campo in ("soft_custos", "soft_penalidades"):
            linha.update({f"{campo}_{nome}": valor for nome, valor in av.get(campo, {}).items()})
        linhas.append(linha)
    buffer = io.StringIO(newline="")
    if linhas:
        campos = list(dict.fromkeys(k for linha in linhas for k in linha))
        escritor = csv.DictWriter(buffer, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(linhas)
    return buffer.getvalue().encode("utf-8-sig")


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
