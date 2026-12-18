"""Uso local das instâncias; referências a fontes de código não são execuções."""

import json
import re
import tomllib
import zipfile
from pathlib import Path

from timetable.experiments.persistencia import sha256_bytes

from .protocolo import identidade

TREINO_UFES_HISTORICO = ("ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241")
TREINO_UFES = tuple(tomllib.loads(
    (Path(__file__).resolve().parents[3] / "config/ufes/protocolo.toml")
    .read_text(encoding="utf-8"))["treino"])
METADADOS = {"manifesto.json", "plano.json"}
EXCLUIR = {"fontes", ".venv", "objetos"}


def protocolo_ufes(raiz: Path) -> dict:
    p = tomllib.loads((raiz / "config/ufes/protocolo.toml").read_text(encoding="utf-8"))
    p["aprovacoes_ufes"] = {
        n: {**p["aprovacao"], **p["instancias"][n].get("aprovacao", {}),
            "sha256": p["instancias"][n]["sha256"],
            "exposicoes_sem_influencia": [e for e in p["exposicoes"] if n in e["instancias"]]}
        for n in p["avaliacao_final"]
    }
    return p


def usos_locais(raiz: Path, nomes: list[str]) -> dict:
    """Inclui planos e pilotos preservados, inclusive os retirados e os ZIPs."""
    evidencias = {n: [] for n in nomes}
    erros = []
    hashes = {}
    for nome in nomes:
        for path in (raiz / "data/instances/ufes").glob(nome + ".*"):
            hashes[sha256_bytes(path.read_bytes())] = nome

    def observar(origem: str, bruto: bytes) -> None:
        try:
            m = json.loads(bruto)
            p = m.get("plano", m)
            # Apenas campos de execução: um snapshot pode conter todas as entradas.
            campos = {k: p[k] for k in (
                "instancias", "instancia", "iniciais", "entrada"
            ) if k in p}
            texto = json.dumps(campos)
            usados = {n for n in nomes if re.search(rf"\b{re.escape(n)}\b", texto)}
            if m.get("instancia_sha256") in hashes:
                usados.add(hashes[m["instancia_sha256"]])
            for nome in usados:
                etapa = p.get("etapa", m.get("tipo", m.get("metodo", "não classificado")))
                treino = nome in p.get("particoes", {}).get("treino", [])
                uso = {
                    "arquivo": origem, "sha256": sha256_bytes(bruto), "etapa": etapa,
                    "escolha_parametros": treino or etapa in {"sintonia", "selecao"}
                    or "irace" in str(etapa) or "selecao_elites" in str(etapa),
                }
                ref = p.get("selecao_origem", {})
                if (etapa == "avaliacao_final" and p.get("avaliacao_ufes") == "prospectiva"
                        and ref.get("tipo") == "elites_iccsa_ufes"
                        and m.get("sha256") == identidade({k: v for k, v in m.items()
                                                          if k != "sha256"})):
                    decisao = ref["decisao"]
                    uso["decisao_iccsa"] = (decisao, p["fontes_auxiliares_sha256"][decisao])
                evidencias[nome].append(uso)
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            erros.append({"arquivo": origem, "erro": str(exc)})

    for base in (raiz / "outputs", raiz / "to_delete/campanhas"):
        if not base.exists():
            continue
        for path in sorted(base.rglob("*.json")):
            if path.name in METADADOS and not EXCLUIR.intersection(path.relative_to(base).parts):
                observar(path.relative_to(raiz).as_posix(), path.read_bytes())
        for path in sorted(base.rglob("*.zip")):
            try:
                with zipfile.ZipFile(path) as z:
                    for membro in sorted(z.namelist()):
                        partes = Path(membro).parts
                        if partes and partes[-1] in METADADOS and not EXCLUIR.intersection(partes):
                            observar(f"{path.relative_to(raiz).as_posix()}!{membro}", z.read(membro))
            except (OSError, zipfile.BadZipFile) as exc:
                erros.append({"arquivo": str(path), "erro": str(exc)})
    return {"instancias": evidencias, "erros": erros}


def conferir_teste_ufes(plano: dict, raiz: Path) -> None:
    """Confere aprovações e mantém a independência como exigência padrão."""
    finais = plano["particoes"]["avaliacao_final"]
    if not finais:
        raise ValueError("Teste UFES independente ainda não declarado")
    prospectiva = plano.get("avaliacao_ufes") == "prospectiva"
    origem = plano.get("selecao_origem", {})
    decisao = origem.get("decisao") if origem.get("tipo") == "elites_iccsa_ufes" else None
    usos_prospectivos = {}
    fonte = raiz / "config/ufes/protocolo.toml"
    if prospectiva and not fonte.is_file():
        raise ValueError("Avaliação prospectiva exige o protocolo UFES vigente")
    if fonte.exists():
        vigente = protocolo_ufes(raiz)
        if prospectiva:
            usos_prospectivos = vigente["usos_prospectivos_sha256"]
        if not set(finais) <= set(vigente["avaliacao_final"]) or any(
            plano.get("aprovacoes_ufes", {}).get(n) != vigente["aprovacoes_ufes"].get(n)
            or plano["entradas"][n]["arquivo"] != vigente["instancias"][n]["arquivo"]
            for n in finais
        ):
            raise ValueError("Aprovações ou partições divergem do protocolo UFES vigente")
    treino_hashes = {
        sha256_bytes(p.read_bytes())
        for n in TREINO_UFES for p in (raiz / "data/instances/ufes").glob(n + ".*")
    }
    auditoria = usos_locais(raiz, finais)
    if auditoria["erros"]:
        raise ValueError("Auditoria local incompleta: metadados ilegíveis")
    for nome in finais:
        arq = raiz / plano["entradas"][nome]["arquivo"]
        sha = sha256_bytes(arq.read_bytes())
        if nome in TREINO_UFES or sha in treino_hashes:
            raise ValueError("Instância UFES usada no treino não pode ser teste independente")
        a = plano.get("aprovacoes_ufes", {}).get(nome, {})
        aceita_exposicao = prospectiva and a.get("avaliacao_prospectiva") is True
        if a.get("independencia_historica") is False and not aceita_exposicao:
            raise ValueError(f"{nome}: a aprovação prospectiva não atesta independência histórica")
        if a.get("sha256") != sha or not all(
            isinstance(a.get(k), str) and a[k].strip() and not a[k].startswith("PREENCHER")
            for k in ("confirmacao_institucional", "auditoria_outras_maquinas")
        ):
            raise ValueError(f"{nome}: confirmar instituição, hash e uso nas duas máquinas")
        reconhecidas = {
            (e["arquivo"], e["sha256"]) for e in a.get("exposicoes_sem_influencia", [])
            if isinstance(e.get("justificativa"), str) and e["justificativa"].strip()
        }
        for e in auditoria["instancias"][nome]:
            if not e["escolha_parametros"]:
                if decisao:
                    if ((e["etapa"] == "iniciais_citaveis"
                         and e["arquivo"] == plano["entradas"][nome].get("manifesto"))
                            or e.get("decisao_iccsa") == (
                                decisao, plano["fontes_auxiliares_sha256"][decisao])):
                        continue
                elif e["etapa"] in {
                    "avaliacao_final", "ablacao", "controle_referencia", "iniciais_citaveis",
                }:
                    continue
            if (usos_prospectivos.get(e["arquivo"]) == e["sha256"]
                    and (not e["escolha_parametros"] or aceita_exposicao)):
                continue
            if e["escolha_parametros"]:
                raise ValueError(f"{nome}: exposição a escolha de parâmetros: {e['arquivo']}")
            if (e["arquivo"], e["sha256"]) not in reconhecidas:
                raise ValueError(f"{nome}: declarar influência do uso anterior: {e['arquivo']}")
