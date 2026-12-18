"""Resultados em TXT/JSON para ALNS-ITC e SQLite para os demais métodos.

``<base>/<instância>/<run_id>.json`` é físico no ALNS-ITC e lógico na coleção SQLite.
Os arquivos e ponteiros físicos V2 continuam legíveis, sem conversão automática.

O leitor expande a estrutura canônica v1. Séries descartadas nunca são inventadas:
``alns.trajetoria`` fica ausente no perfil compacto, com métricas e eventos reais
em seu lugar. ``detalhar=True`` reavalia quando o detalhe não é o do campeão.
"""

from __future__ import annotations

import csv
import gzip
import io
import re
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .formato_registro import (
    expandir_solucao,
    grupo_alns,
)
from .formato_registro import metricas_trajetoria as metricas_trajetoria
from .legado.registros import (
    VERSAO_REGISTRO,
)
from .legado.registros import (
    carregar_objeto as _carregar_objeto,
)
from .legado.registros import (
    ler_bruto as _ler_bruto,
)
from .persistencia import (
    caminho_interno,
    desserializar_json,
    escrever_atomico,
    serializar_json,
    sha256_bytes,
)


def salvar_registro(
    path: Path | str, payload: Mapping[str, Any], *, perfil: str = "compacto", formato: int = 3
) -> Path:
    """Seleciona o armazenamento corrente; formatos históricos são somente leitura."""
    if formato == 3:
        if (payload.get("tipo") == "execucao_alns"
                and payload.get("problema") == "itc2007_cbctt"):
            from .itc_registros import salvar

            return salvar(path, payload, perfil)
        if payload.get("tipo") == "execucao_milp":
            from .cplex_registros import salvar

            return salvar(path, payload, perfil)
        if payload.get("tipo") == "execucao_brkga":
            from .brkga_registros import salvar as salvar_brkga

            return salvar_brkga(Path(path), payload, perfil)
        from timetable.experiments.alns_registros import salvar

        return salvar(path, payload, perfil)
    raise ValueError("Somente o formato corrente (3) pode ser gravado")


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
    )
    from timetable.experiments.entradas import resolver_instancia_ufes
    from timetable.problems.ufes.contexto import montar_contexto

    if not assinatura_modelo_compativel(registro["construcao"].get("modelo_sha256")):
        raise ValueError("Detalhes exigem fontes compatíveis com o modelo do registro")
    original = Path(registro["instancia"])
    candidatos = [original]
    revisoes = []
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
                    revisoes.append((pasta, m))
    try:
        instancia = resolver_instancia_ufes(
            original, registro["instancia_sha256"], candidatos=candidatos,
        )
    except ValueError:
        if not revisoes:
            raise
        from timetable.experiments.revisoes import fontes_campanha

        candidatos.extend(
            fontes_campanha(pasta, m) / "data/instances/ufes" / original.name
            for pasta, m in revisoes
        )
        instancia = resolver_instancia_ufes(
            original, registro["instancia_sha256"], candidatos=candidatos,
        )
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
    if registro.get("_armazenamento", {}).get("formato") == "itc_txt_v1":
        from .itc_registros import ler

        return ler(path, registro, detalhar=detalhar)
    if registro.get("tipo") in {"execucao_milp", "execucao_cplex"} and registro.get("versao") == 2:
        from .cplex_registros import ler as ler_cplex

        return ler_cplex(path, registro, detalhar=detalhar)
    if registro.get("tipo") == "execucao_brkga" and registro.get("versao") == 2:
        from timetable.experiments.brkga_registros import ler as ler_brkga

        return ler_brkga(path, registro, detalhar=detalhar)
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


def ler_semente_busca(path: Path | str) -> int | None:
    """Lê a semente do envelope, inclusive em ponteiros e coleções com SHA verificado."""
    from timetable.experiments.catalogo import caminho_output

    path = caminho_output(path)
    registro = _ler_bruto(path)
    tipo = registro.get("tipo")
    if tipo in {"execucao_milp", "execucao_cplex", "execucao_construtivo"}:
        return None
    campo = {"execucao_alns": "seed_alns", "execucao_brkga": "seed_brkga"}.get(tipo)
    if (campo is None or registro.get("versao") not in (1, 2)
            or type(registro.get(campo)) is not int):
        raise ValueError(f"Envelope sem semente de busca válida: {path}")
    if "run_id" in registro and registro["run_id"] != path.stem:
        raise ValueError(f"Identificador divergente ao ler a semente de busca: {path}")
    return registro[campo]


def listar_registros(base: Path | str, *, estrito: bool = False) -> list[Path]:
    """Lista apenas execuções, omitindo metadados, objetos e fontes congeladas."""
    from timetable.experiments.catalogo import caminho_output

    base = caminho_output(base)
    paths = []
    for path in sorted(Path(base).rglob("*.json")):
        if any(
            p.startswith("_") or p in {"fontes", ".git"} for p in path.relative_to(base).parts[:-1]
        ):
            continue
        try:
            registro = desserializar_json(path.read_bytes())
        except (ValueError, UnicodeDecodeError) as erro:
            if estrito:
                raise ValueError(f"JSON ilegível na auditoria de registros: {path}") from erro
            continue
        if isinstance(registro, dict) and registro.get("tipo") in {
            "execucao_alns",
            "execucao_brkga",
            "execucao_cplex",
            "execucao_milp",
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
    from timetable.experiments.catalogo import caminho_output

    path = caminho_output(path)
    if path.exists():
        return True
    from timetable.experiments.colecao import NOME, chaves

    base = path.parent.parent
    return (base / NOME).exists() and path.relative_to(base).as_posix() in chaves(base)


def _tabela(registros: list[dict]) -> bytes:
    linhas = []
    for r in registros:
        if r.get("tipo") in {"execucao_milp", "execucao_cplex"}:
            from .cplex import linha_csv, normalizar_legado

            linhas.append(linha_csv(normalizar_legado(r)))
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


def exportar_tabela(registros: list[dict], destino: Path | str) -> Path:
    """Exporta o CSV canônico de execuções, sem alterar seus registros de origem."""
    destino = Path(destino)
    escrever_atomico(destino, _tabela(registros))
    return destino


def consolidar_registros(base: Path | str) -> Path:
    """Confere registros; SQLite já é consolidado e o legado nunca é reescrito."""
    from timetable.experiments.colecao import NOME

    base = Path(base).absolute()
    for path in listar_registros(base):
        ler_registro(path)
    if (base / NOME).exists():
        return base / NOME
    comprimido = base / "registros.jsonl.gz"
    return comprimido if comprimido.exists() else base
