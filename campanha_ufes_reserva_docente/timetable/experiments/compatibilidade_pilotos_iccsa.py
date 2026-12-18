"""Verifica a transição da coleta da VIX para o coordenador pós-piloto."""

import hashlib
import json
import subprocess
from functools import lru_cache
from pathlib import Path

from .artefatos import sha256_arquivo
from .revisoes import CAMINHOS

PILOTO = "2477d81f2994c231b82c3a3791dbe45a26251962"
MANIFESTO = "outputs/ufes/alns/campanhas/pilotos_iccsa_vix/manifesto.json"
MANIFESTO_SHA = "35c5a214f14be8b29d8c74f56b930305f3747ef6f814cc87e576fe0885b82ba2"
FONTES_PILOTO = "f125d92472ce2d17b5bac7efefb1fab1870a6b1a6082ff28cbf922732d6e4c3c"
TRANSICAO = "config/ufes/iccsa_transicao_pilotos.json"
TRANSICAO_COMP05 = "config/itc2007/cb_ctt/iccsa_transicao_comp05.json"


@lru_cache(maxsize=4)
def _conferir_transicao(
    raiz: Path, revisao: str, checkout_anterior: str, *, comp05: bool = False,
) -> None:
    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", *args], cwd=raiz, timeout=60)

    if git("rev-parse", "HEAD").decode().strip() != revisao:
        raise ValueError("A revisão em execução diverge do checkout")
    # Cada alteração anterior à entrega foi revisada. Recusar alterações posteriores
    # em fontes de busca, domínios, dependências e nos próprios módulos de coordenação.
    tabela = TRANSICAO_COMP05 if comp05 else TRANSICAO
    previstos = json.loads((raiz / tabela).read_bytes())["blobs_git"]
    caminhos = git("diff", "--name-only", "--no-renames", "-z", PILOTO, revisao, "--", *CAMINHOS)
    mudaram = {p.decode() for p in caminhos.split(b"\0") if p}
    if mudaram != set(previstos) | {tabela}:
        raise ValueError("A revisão difere da transição documentada dos pilotos ICCSA")
    for nome, blob in previstos.items():
        if git("rev-parse", f"{revisao}:{nome}").decode().strip() != blob:
            raise ValueError(f"Arquivo diverge da transição conferida: {nome}")
    # Reconstituir somente o digest histórico, sem materializar um checkout ou
    # importar código antigo. Os arquivos comuns entram com seus bytes reais na VIX.
    originais = git("ls-tree", "--name-only", "-rz", PILOTO, "--", *CAMINHOS)
    recibo = raiz / "outputs/ufes/alns/campanhas/horizontes_iccsa_vix/transicao_piloto.json"
    anteriores = json.loads(recibo.read_bytes())["arquivos"] if recibo.is_file() else {}
    digest = hashlib.sha256()
    for relativo in filter(None, originais.split(b"\0")):
        nome = relativo.decode()
        if nome in mudaram and nome in anteriores:
            sha = bytes.fromhex(anteriores[nome])
        else:
            dados = (git("cat-file", "--filters", f"{PILOTO}:{nome}")
                     if nome in mudaram else (raiz / nome).read_bytes())
            sha = hashlib.sha256(dados).digest()
        digest.update(relativo + b"\0" + sha)
    if digest.hexdigest() != checkout_anterior:
        raise ValueError("Bytes das fontes comuns incompatíveis com o checkout original da VIX")


def conferir_codigo_piloto(
    raiz: Path, codigo_piloto: dict, codigo: dict, *, comp05: bool = False,
) -> None:
    """Uma campanha nova pode citar o piloto; cada retomada conserva seu próprio commit."""
    if codigo == codigo_piloto:
        return
    if (codigo_piloto.get("commit") != PILOTO or codigo.get("tipo") != "revisao_git"
            or codigo.get("estado_working_tree") != "limpo"):
        raise ValueError("A revisão do piloto diverge da revisão da fila")
    manifesto = raiz / MANIFESTO
    if (sha256_arquivo(manifesto) != MANIFESTO_SHA
            or json.loads(manifesto.read_bytes())["codigo"] != codigo_piloto):
        raise ValueError("Código ou manifesto do piloto da VIX divergente")
    _conferir_transicao(raiz.resolve(), codigo["commit"], codigo_piloto["checkout_sha256"],
                        comp05=comp05)
