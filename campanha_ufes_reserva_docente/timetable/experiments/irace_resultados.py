"""Registros compactos do racing e melhores grades da execução original.

SQLite confirma avaliação e campeão na mesma transação. Apenas o campeão elegível
de cada instância conserva a grade e a explicação completa das penalizações.
JSONL e grades legadas continuam legíveis sem conversão.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import uuid
from pathlib import Path

from . import irace_colecao as banco
from .legado.irace import linhas as _linhas


def _json(dados: dict) -> bytes:
    return json.dumps(dados, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _ordem(registro: dict) -> tuple:
    # Mesmo desempate do exportador do Rdata: configuração, seed, par instância/seed.
    return (registro["fo"], int(registro["config_id"]), registro["seed_alns"],
            int(str(registro["instance_id"]).removesuffix("t")), registro["configuracao_sha256"])


def registrar_avaliacao(pasta: Path, registro: dict, parametros: dict,
                       solucao: dict, avaliacao: dict) -> bool:
    """Acrescenta um resumo e substitui o campeão sob lock, com desempate estável.

    ``registro`` exige identificação da instância por hash, seed, configuração,
    factibilidade e orçamento. Uma avaliação inválida permanece na tabela, mas
    nunca substitui uma solução elegível. Nenhuma chamada usa RNG do solver.
    """
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    registro = dict(registro)
    registro["fase"] = "teste" if str(registro["instance_id"]).endswith("t") else "treino"
    registro["configuracao_sha256"] = hashlib.sha256(_json(parametros)).hexdigest()
    if registro["fo"] != avaliacao["objetivo"]:
        raise ValueError("FO do resumo diverge da avaliação completa.")
    if (not registro["factivel"] or not registro["orcamento_completo"]
            or not avaliacao["hard_ok"] or solucao["nao_alocadas"] != 0):
        registro["elegivel"] = False
    else:
        registro["elegivel"] = bool(registro["elegivel"])
    # A chave é derivada dos bytes da instância; nomes iguais não se misturam.
    identidade = registro["instancia_sha256"]
    if len(identidade) != 64 or any(c not in "0123456789abcdef" for c in identidade):
        raise ValueError("SHA-256 da instância inválido no registro irace.")
    if any((pasta / nome).exists() for nome in (
        "resultados.jsonl", "resultados.jsonl.gz", "configuracoes.jsonl",
        "configuracoes.jsonl.gz", "solucoes.json", "melhores",
    )):
        raise ValueError("Tentativa legada preservada; uma retomada exige outra pasta.")
    with banco.transacao(pasta, escrita=True) as db:
        if db.execute("SELECT 1 FROM irace_itens WHERE tipo='controle' AND chave='encerrada'").fetchone():
            raise ValueError("Tentativa encerrada; uma retomada exige outra pasta.")
        sha = registro["configuracao_sha256"]
        try:
            anterior_config = banco.ler_item(db, "configuracoes", sha)
        except FileNotFoundError:
            banco.gravar(db, "configuracoes", sha, parametros, exclusivo=True)
        else:
            if _json(anterior_config) != _json(parametros):
                raise ValueError("Configuração original adulterada.")
        try:
            meta = banco.ler_item(db, "metadados", "rodada.json")
        except FileNotFoundError:
            meta = {}
        registro.update(rodada=meta.get("rodada"), tentativa=meta.get("tentativa", 1))
        melhor = False
        if registro["elegivel"]:
            tabela = "melhores_teste" if registro["fase"] == "teste" else "melhores"
            try:
                anterior = banco.ler_item(db, tabela, identidade)["registro"]
            except FileNotFoundError:
                anterior = None
            melhor = anterior is None or _ordem(registro) < _ordem(anterior)
            if melhor:
                banco.gravar(db, tabela, identidade, {
                    "versao": 1, "tipo": "melhor_irace_original", "registro": registro,
                    "solucao": solucao, "avaliacao": avaliacao,
                })
        banco.gravar(db, "avaliacoes", uuid.uuid4().hex, registro, exclusivo=True)
    return melhor


def compactar_avaliacoes(pasta: Path) -> None:
    """Sela SQLite; arquivos históricos são apenas lidos."""
    pasta = Path(pasta)
    if banco.tem_colecao(pasta):
        with banco.transacao(pasta, escrita=True) as db:
            banco.gravar(db, "resumos", "avaliacoes", banco.resumir(db))
            banco.gravar(db, "controle", "encerrada", True)
        return
    # Acervo histórico permanece byte a byte; apenas confere a leitura.
    resumir_avaliacoes(pasta)


def carregar_parametros(pasta: Path, sha: str) -> dict:
    """Lê a configuração compartilhada e verifica sua identidade por conteúdo."""
    if banco.tem_colecao(pasta):
        with banco.transacao(pasta) as db:
            params = banco.ler_item(db, "configuracoes", sha)
        if hashlib.sha256(_json(params)).hexdigest() != sha:
            raise ValueError("Configuração original adulterada.")
        return params
    for registro in _linhas(Path(pasta) / "configuracoes.jsonl"):
        if registro["sha256"] == sha:
            params = registro["parametros"]
            if hashlib.sha256(_json(params)).hexdigest() != sha:
                raise ValueError("Configuração original adulterada.")
            return params
    raise ValueError("Configuração original ausente.")


def resumir_avaliacoes(pasta: Path) -> dict:
    """Resume todas as avaliações persistidas, sem reconstruir buscas."""
    if banco.tem_colecao(pasta):
        with banco.transacao(pasta) as db:
            return banco.resumir(db)
    resumo: dict = {"avaliacoes": 0, "elegiveis": 0, "inelegiveis": 0,
              "por_instancia": {}, "melhores": {}}
    for registro in _linhas(Path(pasta) / "resultados.jsonl"):
        resumo["avaliacoes"] += 1
        campo = "elegiveis" if registro["elegivel"] else "inelegiveis"
        resumo[campo] += 1
        grupo = resumo["por_instancia"].setdefault(registro["instancia_sha256"],
            {"instancia": registro["instancia"], "avaliacoes": 0, "elegiveis": 0})
        grupo["avaliacoes"] += 1
        grupo["elegiveis"] += int(registro["elegivel"])
    for path in sorted((Path(pasta) / "melhores").glob("*.json.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as arquivo:
            registro = json.load(arquivo)["registro"]
        resumo["melhores"][registro["instancia_sha256"]] = {
            "instancia": registro["instancia"], "fo": registro["fo"],
            "seed_alns": registro["seed_alns"],
            "config_id": registro["config_id"], "instance_id": registro["instance_id"],
            "arquivo": path.relative_to(pasta).as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    path = Path(pasta) / "solucoes.json"
    if path.exists():
        dados = path.read_bytes()
        for chave, original in json.loads(dados).items():
            r = original["registro"]
            if chave != r["instancia_sha256"] or chave in resumo["melhores"]:
                raise ValueError("Grade original duplicada ou com identidade divergente")
            resumo["melhores"][chave] = {
                "instancia": r["instancia"], "fo": r["fo"], "seed_alns": r["seed_alns"],
                "config_id": r["config_id"], "instance_id": r["instance_id"],
                "arquivo": path.name, "chave": chave,
                "sha256": hashlib.sha256(dados).hexdigest(),
            }
    return resumo


def listar_avaliacoes(pasta: Path) -> list[dict]:
    if banco.tem_colecao(pasta):
        with banco.transacao(pasta) as db:
            return [valor for _, valor in banco.itens(db, "avaliacoes")]
    return list(_linhas(Path(pasta) / "resultados.jsonl"))


def resumir_rodada(base: Path) -> dict:
    """Inclui avaliações e campeões das tentativas anteriores de uma retomada."""
    base = Path(base)
    total: dict = {"avaliacoes": 0, "elegiveis": 0, "inelegiveis": 0,
             "por_instancia": {}, "melhores": {}}
    for tentativa in [base, *sorted(base.glob("tentativa_*"))]:
        resumo = resumir_avaliacoes(tentativa)
        if "avaliacoes_teste" in resumo:
            total["avaliacoes_teste"] = total.get("avaliacoes_teste", 0) + resumo["avaliacoes_teste"]
        for campo in ("avaliacoes", "elegiveis", "inelegiveis"):
            total[campo] += resumo[campo]
        for sha, item in resumo["por_instancia"].items():
            grupo = total["por_instancia"].setdefault(sha,
                {"instancia": item["instancia"], "avaliacoes": 0, "elegiveis": 0})
            for campo in ("avaliacoes", "elegiveis"):
                grupo[campo] += item[campo]
        for sha, item in resumo["melhores"].items():
            anterior = total["melhores"].get(sha)
            if anterior is None or (
                    item["fo"], int(item["config_id"]), item["seed_alns"],
                    int(item["instance_id"])) < (
                    anterior["fo"], int(anterior["config_id"]), anterior["seed_alns"],
                    int(anterior["instance_id"])):
                total["melhores"][sha] = {
                    **item,
                    "arquivo": (tentativa / item["arquivo"]).relative_to(base).as_posix(),
                }
    return total
