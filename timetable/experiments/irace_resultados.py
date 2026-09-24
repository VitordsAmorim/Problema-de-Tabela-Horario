"""Registros compactos do racing e melhores grades da execução original.

O lock do sistema operacional é liberado quando um worker morre. Os resultados
de todas as avaliações ficam em uma tabela JSONL; apenas o campeão elegível de
cada instância conserva a grade e a explicação completa das penalizações.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def _json(dados: dict) -> bytes:
    return json.dumps(dados, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


@contextmanager
def _trava(pasta: Path, timeout: float = 60) -> Iterator[None]:
    """Exclusão mútua entre processos, sem lock órfão após interrupção."""
    with (pasta / "resultados.lock").open("a+b") as arquivo:
        if arquivo.tell() == 0:
            arquivo.write(b"0")
            arquivo.flush()
        limite = time.monotonic() + timeout
        while True:
            arquivo.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(arquivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as exc:
                if time.monotonic() >= limite:
                    raise TimeoutError("Não foi possível gravar os resultados do irace.") from exc
                time.sleep(0.05)
        try:
            yield
        finally:
            arquivo.seek(0)
            if os.name == "nt":
                msvcrt.locking(arquivo.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(arquivo.fileno(), fcntl.LOCK_UN)


def _linhas(path: Path) -> Iterator[dict]:
    comprimido = path.with_suffix(path.suffix + ".gz")
    if path.exists() and comprimido.exists():
        if gzip.decompress(comprimido.read_bytes()) != path.read_bytes():
            raise ValueError("Tabela irace divergente entre versão original e comprimida.")
    if not path.exists() and comprimido.exists():
        with gzip.open(comprimido, "rt", encoding="utf-8") as arquivo:
            for linha in arquivo:
                if linha.strip():
                    yield json.loads(linha)
        return
    if path.exists():
        with path.open(encoding="utf-8") as arquivo:
            for linha in arquivo:
                if linha.strip():
                    yield json.loads(linha)


def _adicionar(path: Path, dados: dict) -> None:
    with path.open("ab") as arquivo:
        arquivo.write(_json(dados) + b"\n")
        arquivo.flush()


def _ordem(registro: dict) -> tuple:
    # Mesmo desempate do exportador do Rdata: configuração, seed, par instância/seed.
    return (registro["fo"], int(registro["config_id"]), registro["seed_alns"],
            int(registro["instance_id"]), registro["configuracao_sha256"])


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
    destino = pasta / "solucoes.json"
    with _trava(pasta):
        if (pasta / "resultados.jsonl.gz").exists():
            raise ValueError("Tentativa encerrada; uma retomada exige outra pasta.")
        configuracoes = pasta / "configuracoes.jsonl"
        if not any(r["sha256"] == registro["configuracao_sha256"]
                   for r in _linhas(configuracoes)):
            _adicionar(configuracoes, {"sha256": registro["configuracao_sha256"],
                                       "parametros": parametros})
        melhor = False
        if registro["elegivel"]:
            solucoes = json.loads(destino.read_bytes()) if destino.exists() else {}
            anterior = solucoes.get(identidade, {}).get("registro")
            melhor = anterior is None or _ordem(registro) < _ordem(anterior)
            if melhor:
                temporario = destino.with_suffix(f".{os.getpid()}.tmp")
                try:
                    dados = {"versao": 1, "tipo": "melhor_irace_original",
                             "registro": registro, "solucao": solucao,
                             "avaliacao": avaliacao}
                    solucoes[identidade] = dados
                    temporario.write_bytes(_json(solucoes))
                    os.replace(temporario, destino)
                finally:
                    temporario.unlink(missing_ok=True)
        _adicionar(pasta / "resultados.jsonl", registro)
    return melhor


def compactar_avaliacoes(pasta: Path) -> None:
    """Comprime as tabelas encerradas e confere os bytes antes de retirar o intermediário."""
    pasta = Path(pasta)
    with _trava(pasta):
        for nome in ("resultados.jsonl", "configuracoes.jsonl"):
            origem = pasta / nome
            destino = pasta / (nome + ".gz")
            if not origem.exists():
                continue
            dados = origem.read_bytes()
            if destino.exists():
                if gzip.decompress(destino.read_bytes()) != dados:
                    raise ValueError("Tabela comprimida diverge do intermediário original.")
            else:
                temporario = destino.with_suffix(f".{os.getpid()}.tmp")
                try:
                    temporario.write_bytes(gzip.compress(dados, mtime=0))
                    if gzip.decompress(temporario.read_bytes()) != dados:
                        raise ValueError("Falha ao conferir a compressão das avaliações.")
                    os.replace(temporario, destino)
                finally:
                    temporario.unlink(missing_ok=True)
            if origem.read_bytes() != dados:
                raise ValueError("Tabela foi alterada durante o encerramento.")
            origem.unlink()


def carregar_parametros(pasta: Path, sha: str) -> dict:
    """Lê a configuração compartilhada e verifica sua identidade por conteúdo."""
    for registro in _linhas(Path(pasta) / "configuracoes.jsonl"):
        if registro["sha256"] == sha:
            params = registro["parametros"]
            if hashlib.sha256(_json(params)).hexdigest() != sha:
                raise ValueError("Configuração original adulterada.")
            return params
    raise ValueError("Configuração original ausente.")


def resumir_avaliacoes(pasta: Path) -> dict:
    """Resume todas as avaliações persistidas, sem reconstruir buscas."""
    resumo = {"avaliacoes": 0, "elegiveis": 0, "inelegiveis": 0,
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


def resumir_rodada(base: Path) -> dict:
    """Inclui avaliações e campeões das tentativas anteriores de uma retomada."""
    base = Path(base)
    total = {"avaliacoes": 0, "elegiveis": 0, "inelegiveis": 0,
             "por_instancia": {}, "melhores": {}}
    for tentativa in [base, *sorted(base.glob("tentativa_*"))]:
        resumo = resumir_avaliacoes(tentativa)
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
