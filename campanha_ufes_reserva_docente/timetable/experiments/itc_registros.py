"""Resultados ALNS-ITC: melhor grade em TXT oficial e metadados em JSON."""

from __future__ import annotations

import copy
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .alns_registros import _referenciar_inicial, restaurar_inicial
from .formato_registro import eventos_melhoria, metricas_trajetoria
from .persistencia import (
    caminho_interno,
    escrever_atomico,
    serializar_json,
    sha256_bytes,
    travar_diretorio,
)

FORMATO = "itc_txt_v1"


def salvar(path: Path | str, payload: Mapping[str, Any], perfil: str) -> Path:
    """Publica o JSON após o TXT; nunca sobrescreve resultados existentes."""
    from timetable.problems.itc2007.cb_ctt import escrever_solucao, ler_instancia

    from .itc import detalhar, instancia_do_registro, solucao_da_grade
    from .registros import registro_existe

    if (payload.get("tipo") != "execucao_alns" or payload.get("versao") != 1
            or payload.get("problema") != "itc2007_cbctt"):
        raise ValueError("O gravador TXT exige um envelope ALNS-ITC v1")
    if perfil not in {"compacto", "diagnostico"}:
        raise ValueError("Perfil deve ser compacto ou diagnostico")
    path = Path(path).absolute()
    if path.suffix != ".json" or path.stem != payload["run_id"]:
        raise ValueError("Caminho do registro incompatível com a execução ITC")
    base = path.parent.parent
    chave = path.relative_to(base).as_posix()
    caminho_interno(base, chave)
    txt = caminho_interno(base, path.with_suffix(".txt").relative_to(base).as_posix())
    payload = dict(payload)
    registro = copy.deepcopy(payload)
    detalhar(registro)
    if not registro["depois"]["avaliacao"]["hard_ok"]:
        raise ValueError("Somente a melhor grade factível pode ser salva em TXT oficial")
    instancia = ler_instancia(instancia_do_registro(registro))
    solucao = solucao_da_grade(registro["depois"]["solucao"])
    registro["alns"].update(
        metricas_trajetoria=metricas_trajetoria(payload), eventos_melhoria=eventos_melhoria(payload)
    )
    inicial = _referenciar_inicial(registro)
    registro["depois"].pop("solucao")
    if perfil == "compacto":
        registro["alns"].pop("trajetoria", None)
    registro["versao"] = 2
    registro["_armazenamento"] = {
        "formato": FORMATO, "perfil": perfil, "chave": chave,
        "inicial": inicial, "solucao": {"arquivo": txt.name},
    }
    serializar_json(registro)  # Recusar NaN/Infinity antes de escrever a grade.
    with travar_diretorio(base):
        if registro_existe(path) or txt.exists():
            raise FileExistsError(f"Resultado já existe: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            escrever_solucao(txt, instancia, solucao)
            registro["_armazenamento"]["solucao"]["sha256"] = sha256_bytes(txt.read_bytes())
            escrever_atomico(path, serializar_json(registro))
        except FileExistsError:
            # O gravador oficial usa criação exclusiva: preservar um arquivo preexistente.
            raise
        except BaseException:
            # O JSON é o marcador de publicação. Uma falha normal não deixa TXT órfão.
            if not path.exists():
                txt.unlink(missing_ok=True)
            raise
    return path


def ler(path: Path, registro: dict, *, detalhar: bool = False) -> dict:
    """Confere o TXT e a inicial e devolve o envelope comum aos consumidores."""
    from timetable.problems.itc2007.cb_ctt import ler_instancia, ler_solucao

    from .itc import grade, instancia_do_registro

    if (registro.get("tipo") != "execucao_alns" or registro.get("versao") != 2
            or registro.get("problema") != "itc2007_cbctt"):
        raise ValueError("Registro TXT incompatível com ALNS-ITC")
    armazenamento = registro.pop("_armazenamento")
    if (armazenamento["chave"] != path.relative_to(path.parent.parent).as_posix()
            or path.stem != registro["run_id"]
            or armazenamento["solucao"]["arquivo"] != path.with_suffix(".txt").name
            or armazenamento["inicial"] != registro["construcao"]["referencia"]):
        raise ValueError("Referências do registro TXT ITC divergentes")
    txt = caminho_interno(path.parent, armazenamento["solucao"]["arquivo"])
    if sha256_bytes(txt.read_bytes()) != armazenamento["solucao"]["sha256"]:
        raise ValueError("Hash da solução TXT ITC divergente")
    instancia = ler_instancia(instancia_do_registro(registro))
    registro["depois"]["solucao"] = grade(ler_solucao(txt, instancia))
    restaurar_inicial(registro, armazenamento["inicial"])
    registro["versao"] = 1
    if detalhar:
        from .itc import detalhar as conferir

        conferir(registro)
    return registro
