"""Revisões Git verificadas no checkout, sem copiar código durante a execução."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

CAMINHOS = ("timetable", "scripts", "tuning/irace", "config", "data/instances",
            "requirements-lock.txt", "pyproject.toml")


def raiz_dados() -> Path:
    """Resolve a raiz dos dados, que pode diferir do checkout das fontes."""
    return Path(os.environ.get("TIMETABLE_REPOSITORIO", Path(__file__).resolve().parents[2]))


def _git(raiz: Path, *args: str) -> bytes:
    """Consulta o Git na raiz indicada, propagando falhas e limitando a espera."""
    return subprocess.check_output(["git", *args], cwd=raiz, timeout=60,
                                   stderr=subprocess.PIPE)


def _conferir_checkout(raiz: Path, commit: str, escopo: tuple[str, ...],
                       *, exigir_bytes_git: bool = False) -> str:
    """Compara blobs filtrados e registra os bytes efetivamente importados."""
    if Path(_git(raiz, "rev-parse", "--show-toplevel").decode().strip()).resolve() != raiz:
        raise ValueError("Informe a raiz do checkout Git preparado")
    status = _git(raiz, "status", "--porcelain", "--untracked-files=all", "--", *escopo)
    if status.strip():
        raise ValueError("Campanha preservada exige código e entradas commitados. "
                         "Registre as alterações no Git antes de executar. "
                         "Testes descartáveis continuam disponíveis.\n" + status.decode("utf-8"))
    arvore = _git(raiz, "ls-tree", "-r", "-z", commit, "--", *escopo)
    nomes, blobs, hashes = [], [], []
    formato = _git(raiz, "rev-parse", "--show-object-format").decode().strip()
    for entrada in arvore.split(b"\0"):
        if not entrada:
            continue
        atributos, relativo = entrada.split(b"\t", 1)
        modo, tipo, blob = atributos.split()
        nome = relativo.decode("utf-8")
        arquivo = raiz / nome
        if (modo not in {b"100644", b"100755"} or tipo != b"blob"
                or any(c in nome for c in '\n\r\0') or nome.startswith('"')
                or not arquivo.is_file() or arquivo.is_symlink()
                or not arquivo.resolve().is_relative_to(raiz)):
            raise ValueError(f"Entrada não regular no checkout commitado: {nome}")
        dados = arquivo.read_bytes()
        if exigir_bytes_git:
            objeto = b"blob " + str(len(dados)).encode() + b"\0" + dados
            if hashlib.new(formato, objeto).hexdigest().encode() != blob:
                raise ValueError("A revisão histórica exige os bytes Git originais, "
                                 f"inclusive fins de linha: {nome}")
        nomes.append(nome)
        blobs.append(blob)
        hashes.append(hashlib.sha256(dados).digest())
    if not nomes:
        raise ValueError("A revisão não contém arquivos no escopo declarado")
    proc = subprocess.run(
        ["git", "hash-object", "--stdin-paths"], cwd=raiz,
        input=("\n".join(nomes) + "\n").encode("utf-8"),
        capture_output=True, check=True, timeout=60,
    )
    if proc.stdout.splitlines() != blobs:
        raise ValueError("Bytes do checkout divergem do commit declarado")
    digest = hashlib.sha256()
    for nome, sha in zip(nomes, hashes, strict=True):
        if hashlib.sha256((raiz / nome).read_bytes()).digest() != sha:
            raise ValueError(f"Arquivo alterado durante a verificação: {nome}")
        digest.update(nome.encode("utf-8") + b"\0")
        digest.update(sha)
    return digest.hexdigest()


def identificar(raiz: Path) -> dict:
    """Recusa mudanças rastreadas ou arquivos novos em qualquer entrada executável."""
    raiz = Path(raiz).resolve()
    commit = _git(raiz, "rev-parse", "HEAD").decode().strip()
    sha = _conferir_checkout(raiz, commit, CAMINHOS)
    return {"tipo": "revisao_git", "commit": commit, "estado_working_tree": "limpo",
            "escopo": list(CAMINHOS), "serializacao": "checkout_bytes_v1",
            "checkout_sha256": sha}


def materializar(raiz: Path, codigo: dict) -> Path:
    """Resolve somente um checkout já preparado; não cria cópia ou cache de fontes."""
    commit = codigo["commit"]
    if (not isinstance(commit, str) or len(commit) not in (40, 64)
            or any(c not in "0123456789abcdef" for c in commit)):
        raise ValueError("Revisão Git inválida")
    raiz = Path(raiz).resolve()
    atual = _git(raiz, "rev-parse", "HEAD").decode().strip()
    if atual != commit:
        preparado = os.environ.get("TIMETABLE_CHECKOUT_REVISAO")
        if not preparado:
            raise ValueError("Revisão histórica exige checkout preparado antes da execução. "
                             "Indique sua raiz em TIMETABLE_CHECKOUT_REVISAO; "
                             "nenhuma cópia de código será criada automaticamente.")
        raiz = Path(preparado).resolve()
        if _git(raiz, "rev-parse", "HEAD").decode().strip() != commit:
            raise ValueError("O checkout preparado não está no commit declarado")
    escopo = tuple(codigo.get("escopo", CAMINHOS))
    # Manifestos preservados podem declarar este caminho no checkout antigo.
    permitidos = {*CAMINHOS, "data/instances_historicas"}
    if not escopo or len(set(escopo)) != len(escopo) or not set(escopo) <= permitidos:
        raise ValueError("Escopo da revisão Git inválido")
    serializacao = codigo.get("serializacao", "git_archive_lf_v1")
    if serializacao not in {"git_archive_lf_v1", "checkout_bytes_v1"}:
        raise ValueError("Serialização da revisão Git desconhecida")
    sha = _conferir_checkout(raiz, commit, escopo,
                            exigir_bytes_git=serializacao == "git_archive_lf_v1")
    if serializacao == "checkout_bytes_v1" and sha != codigo.get("checkout_sha256"):
        raise ValueError("Bytes efetivos do checkout divergem da revisão registrada")
    return raiz


def codigo_em_execucao(raiz: Path) -> dict:
    """Confere se o processo importa a revisão declarada para a campanha."""
    valor = os.environ.get("TIMETABLE_CODIGO_JSON")
    if valor:
        codigo = json.loads(valor)
        esperado = materializar(raiz_dados(), codigo)
        if Path(raiz).resolve() != esperado.resolve():
            raise ValueError("O processo não está executando a revisão declarada")
        return codigo
    # Uma preparação sem execução ainda precisa conferir o checkout.
    return identificar(raiz)


def relancar(raiz: Path, comando: list[str], *, preservar: bool,
             codigo: dict | None = None) -> int | None:
    """O processo filho importa o commit desde o início, inclusive em Windows/spawn."""
    if not preservar:
        return None
    if os.environ.get("TIMETABLE_CODIGO_JSON"):
        atual = codigo_em_execucao(raiz)
        if codigo is not None and codigo != atual:
            raise ValueError("Revisão executada difere da revisão da campanha")
        return None
    codigo = codigo or identificar(raiz)
    checkout = materializar(raiz, codigo)
    env = dict(os.environ, TIMETABLE_REPOSITORIO=str(Path(raiz).resolve()),
               TIMETABLE_CODIGO_JSON=json.dumps(codigo), PYTHONPATH=str(checkout),
               PYTHONDONTWRITEBYTECODE="1")
    remapeados = []
    for argumento in comando:
        prefixo, separador, valor = argumento.partition("=")
        opcao = prefixo + separador if separador and prefixo.startswith("--") else ""
        candidato = Path(valor if opcao else argumento)
        candidato = candidato if candidato.is_absolute() else Path(raiz) / candidato
        if candidato.is_file() and candidato.resolve().is_relative_to(Path(raiz).resolve()):
            relativo = candidato.resolve().relative_to(Path(raiz).resolve())
            if any(relativo.as_posix() == p or relativo.as_posix().startswith(p + "/")
                   for p in CAMINHOS):
                argumento = opcao + str(checkout / relativo)
        remapeados.append(argumento)
    comando = remapeados
    # Argumentos relativos continuam no projeto; imports usam o checkout verificado.
    if comando[0] != "-m":
        comando = [str(checkout / comando[0]), *comando[1:]]
    else:
        modulo, *argumentos = comando[1:]
        bootstrap = ("import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); "
                     "mod=sys.argv.pop(1); runpy.run_module(mod,run_name='__main__')")
        comando = ["-c", bootstrap, str(checkout), modulo, *argumentos]
    return subprocess.call([sys.executable, "-s", "-B", *comando], cwd=raiz, env=env)


def conferir_entrada(raiz: Path, path: Path) -> None:
    """Entradas preservadas precisam pertencer ao checkout verificado."""
    if not Path(path).resolve().is_relative_to(Path(raiz).resolve()):
        raise ValueError(f"Entrada preservada fora da revisão commitada: {path}")


def fontes_campanha(pasta: Path, manifesto: dict | None = None) -> Path:
    """Localiza o checkout ou as fontes preservadas segundo o manifesto da campanha."""
    manifesto = manifesto or json.loads((pasta / "manifesto.json").read_bytes())
    if manifesto.get("codigo", {}).get("tipo") == "revisao_git":
        return materializar(raiz_dados(), manifesto["codigo"])
    if manifesto.get("codigo", {}).get("tipo") == "checkout_descartavel":
        return Path(manifesto["codigo"]["raiz"])
    return pasta / "fontes"
