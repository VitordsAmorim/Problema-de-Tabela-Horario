"""Execução isolada de revisões Git; cache temporário compartilhado, fora de outputs."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

CAMINHOS = ("timetable", "scripts", "tuning/irace", "config", "data/instances",
            "data/instances_historicas",
            "requirements-lock.txt", "pyproject.toml")


def raiz_dados() -> Path:
    return Path(os.environ.get("TIMETABLE_REPOSITORIO", Path(__file__).resolve().parents[2]))


def _git(raiz: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=raiz, timeout=60,
                                   stderr=subprocess.PIPE)


def identificar(raiz: Path) -> dict:
    """Recusa mudanças rastreadas ou arquivos novos em qualquer entrada executável."""
    raiz = Path(raiz).resolve()
    commit = _git(raiz, "rev-parse", "HEAD").decode().strip()
    status = _git(raiz, "status", "--porcelain", "--untracked-files=all", "--", *CAMINHOS)
    if status.strip():
        raise ValueError("Campanha preservada exige código e entradas commitados. "
                         "Registre as alterações no Git antes de executar. "
                         "Testes descartáveis continuam disponíveis.\n" + status.decode("utf-8"))
    return {"tipo": "revisao_git", "commit": commit, "estado_working_tree": "limpo",
            "escopo": list(CAMINHOS), "serializacao": "git_archive_lf_v1"}


def materializar(raiz: Path, codigo: dict) -> Path:
    """Extrai apenas arquivos regulares do commit; nunca lê fontes do checkout."""
    commit = codigo["commit"]
    if len(commit) not in (40, 64) or any(c not in "0123456789abcdef" for c in commit):
        raise ValueError("Revisão Git inválida")
    identidade = hashlib.sha256(str(Path(raiz).resolve()).encode()).hexdigest()[:20]
    base = Path(tempfile.gettempdir()) / "timetable-revisoes" / identidade
    destino = base / commit
    escopo = codigo.get("escopo", tuple(p for p in CAMINHOS if p != "data/instances_historicas"))
    dados = _git(raiz, "archive", "--format=tar", commit, "--", *escopo)
    with tarfile.open(fileobj=io.BytesIO(dados)) as pacote:
        membros = [m for m in pacote.getmembers() if not m.isdir()]
        esperados = {}
        conteudos = {}
        for membro in membros:
            path = destino / membro.name
            if not membro.isfile() or not path.resolve().is_relative_to(destino.resolve()):
                raise ValueError("Entrada não regular no código commitado")
            arquivo = pacote.extractfile(membro)
            if arquivo is None:
                raise ValueError("Conteúdo regular ausente no código commitado")
            conteudos[membro.name] = arquivo.read()
            esperados[membro.name] = hashlib.sha256(conteudos[membro.name]).hexdigest()
    if destino.exists():
        for nome, sha in esperados.items():
            path = destino / nome
            if (not path.is_file() or path.is_symlink()
                    or hashlib.sha256(path.read_bytes()).hexdigest() != sha):
                raise ValueError(f"Cache da revisão alterado: {path}")
        extras = {p.relative_to(destino).as_posix() for p in destino.rglob("*") if p.is_file()}
        if extras != set(esperados):
            raise ValueError("Cache da revisão contém arquivos inesperados")
        return destino
    base.mkdir(parents=True, exist_ok=True)
    temporario = Path(tempfile.mkdtemp(prefix="preparando-", dir=base))
    try:
        for nome, conteudo in conteudos.items():
            path = temporario / nome
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(conteudo)
            if nome.endswith("target-runner"):
                path.chmod(0o755)
        try:
            temporario.rename(destino)
        except FileExistsError:
            return materializar(raiz, codigo)
    finally:
        if temporario.exists():
            shutil.rmtree(temporario)
    return destino


def codigo_em_execucao(raiz: Path) -> dict:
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
    cache = materializar(raiz, codigo)
    env = dict(os.environ, TIMETABLE_REPOSITORIO=str(Path(raiz).resolve()),
               TIMETABLE_CODIGO_JSON=json.dumps(codigo), PYTHONPATH=str(cache),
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
                argumento = opcao + str(cache / relativo)
        remapeados.append(argumento)
    comando = remapeados
    # Argumentos relativos continuam relativos ao projeto, com importação explícita do cache.
    if comando[0] != "-m":
        comando = [str(cache / comando[0]), *comando[1:]]
    else:
        modulo, *argumentos = comando[1:]
        bootstrap = ("import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); "
                     "mod=sys.argv.pop(1); runpy.run_module(mod,run_name='__main__')")
        comando = ["-c", bootstrap, str(cache), modulo, *argumentos]
    return subprocess.call([sys.executable, "-s", "-B", *comando], cwd=raiz, env=env)


def conferir_entrada(raiz: Path, path: Path) -> None:
    """Entradas preservadas precisam pertencer à árvore Git materializada."""
    if not Path(path).resolve().is_relative_to(Path(raiz).resolve()):
        raise ValueError(f"Entrada preservada fora da revisão commitada: {path}")


def fontes_campanha(pasta: Path, manifesto: dict | None = None) -> Path:
    manifesto = manifesto or json.loads((pasta / "manifesto.json").read_bytes())
    if manifesto.get("codigo", {}).get("tipo") == "revisao_git":
        return materializar(raiz_dados(), manifesto["codigo"])
    if manifesto.get("codigo", {}).get("tipo") == "checkout_descartavel":
        return Path(manifesto["codigo"]["raiz"])
    return pasta / "fontes"
