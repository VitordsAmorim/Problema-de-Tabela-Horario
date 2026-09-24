"""Metadados incorporados ao JSON canônico de cada execução.

Registra configuração, sementes, ambiente, dependências e hashes dos fontes.
Um commit com checkout modificado não identifica sozinho o código executado;
os estudos complementam os hashes com uma cópia congelada dos arquivos.

Revisão de 09/09/2026, motivada por uma auditoria dos 28 registros de
``outputs/execucoes/``. Dois defeitos de registro foram corrigidos aqui.

1. ``dirty`` degradava para ``null`` em silêncio. O timeout dos comandos git era
   de 5 s e o ``git status --porcelain`` deste repositório leva 11,0 s (medido),
   porque ``outputs/`` tem centenas de milhares de arquivos. Resultado: ``null``,
   indistinguível de "limpo" para quem lê o registro. Agora existe
   ``estado_working_tree`` com três valores, ``limpo``, ``sujo`` e
   ``indeterminado``, mais ``estado_motivo``, e o timeout tem padrão de 60 s,
   sobrescrevível por ``TIMETABLE_GIT_TIMEOUT_S``. ``dirty`` continua gravado,
   derivado, para que os registros antigos sigam legíveis.
   Contexto: nos 28 registros auditados, ``dirty`` é ``true`` em 26, ``null`` em
   2 e ``false`` em nenhum. E o commit não identifica o código: em ``d95e8f0``
   existem três ``fontes_digest`` distintos. O digest é a identidade; o commit é
   metadado secundário.

2. ``dependencias`` não descrevia o ambiente declarado. O campo vem de
   ``importlib.metadata.distributions()`` sem filtro, então tudo que estiver
   instalado na ``.venv`` entra: em 08/09 eram 74 distribuições contra 36 do
   ``requirements-lock.txt``, 27 delas da árvore do ``streamlit``, resíduo de uma
   interface web aposentada. Um apêndice de dependências tirado desse campo não
   descreveria o lock. E rodar fora da ``.venv`` gravava duas entradas, sem
   aviso: nos 28 registros o campo tem 0 entradas em 15, 2 em 2 e 74 em 11, para
   o mesmo experimento. Agora o bloco ``ambiente`` também grava o interpretador,
   os prefixos, o sha256 do lock, a lista de distribuições fora do lock e se o
   pacote ``timetable`` está instalado, e avisa em stderr quando algo dessa
   verificação não fecha.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime
from importlib.metadata import distributions
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from timetable.experiments.contratos import (
    AmbienteRegistro,
    ConfiguracaoRegistro,
    IdentidadeInstancia,
    LockOpcional,
)

TIMEOUT_GIT_PADRAO_S = 60.0
VAR_TIMEOUT_GIT = "TIMETABLE_GIT_TIMEOUT_S"

# Distribuicoes que legitimamente NAO constam do requirements-lock.txt: o proprio
# pacote, instalado em modo editavel com --no-deps, e o bootstrap do venv.
ESPERADOS_FORA_DO_LOCK = frozenset({"pip", "setuptools", "timetable"})
LOCKS_OPCIONAIS = ("config/ufes/requirements-cplex-lock.txt",)


def _normalizar_nome(nome: str) -> str:
    """Nome de distribuicao normalizado como manda a PEP 503."""
    return re.sub(r"[-_.]+", "-", nome).strip().lower()


def _timeout_git() -> float:
    """Timeout dos comandos git, em segundos. Padrao 60, ver docstring do modulo."""
    bruto = os.environ.get(VAR_TIMEOUT_GIT)
    if not bruto:
        return TIMEOUT_GIT_PADRAO_S
    try:
        valor = float(bruto)
    except ValueError:
        return TIMEOUT_GIT_PADRAO_S
    return valor if valor > 0 else TIMEOUT_GIT_PADRAO_S


def _git(args: List[str], raiz: Path) -> Tuple[bool, Optional[str], Optional[str]]:
    """Executa um comando git.

    Devolve ``(ok, saida, motivo)``. O ``ok`` existe para separar falha de saida
    vazia: num checkout limpo o ``git status --porcelain`` devolve string vazia,
    que e informacao, nao erro. A versao anterior devolvia ``None`` nos dois
    casos e essa confusao virava ``dirty = null`` no registro.
    """
    try:
        out = subprocess.check_output(
            ["git", *args],
            cwd=str(raiz),
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=_timeout_git(),
        )
    except subprocess.TimeoutExpired:
        return False, None, "timeout"
    except FileNotFoundError:
        return False, None, "git_ausente"
    except subprocess.CalledProcessError:
        return False, None, "erro"
    return True, out.strip(), None


def _git_metadata(raiz: Path) -> Dict[str, Any]:
    """Coleta commit, branch e o estado do working tree, em tres valores.

    ``estado_working_tree`` e ``limpo``, ``sujo`` ou ``indeterminado``.
    ``dirty`` segue gravado, derivado do primeiro, para nao invalidar a leitura
    dos registros anteriores a 09/09/2026: ``true`` para sujo, ``false`` para
    limpo e ``null`` para indeterminado. Quem quiser distinguir "nao sei" de
    "limpo" tem de ler ``estado_working_tree``, nao ``dirty``.
    """
    from timetable.experiments.revisoes import codigo_em_execucao
    if os.environ.get("TIMETABLE_CODIGO_JSON"):
        codigo = codigo_em_execucao(Path(__file__).resolve().parents[2])
        return {**codigo, "commit_short": codigo["commit"][:7], "branch": None,
                "dirty": False, "estado_motivo": None, "arquivos_modificados": []}
    _, commit, _ = _git(["rev-parse", "HEAD"], raiz)
    _, short, _ = _git(["rev-parse", "--short", "HEAD"], raiz)
    _, branch, _ = _git(["rev-parse", "--abbrev-ref", "HEAD"], raiz)
    ok, porcelain, motivo = _git(["status", "--porcelain"], raiz)
    if ok and porcelain is not None:
        arquivos_modificados = [linha for linha in porcelain.splitlines() if linha]
        estado = "sujo" if arquivos_modificados else "limpo"
        dirty: Optional[bool] = bool(arquivos_modificados)
        motivo = None
    else:
        arquivos_modificados = []
        estado = "indeterminado"
        dirty = None
    if estado == "indeterminado":
        print(
            "AVISO [config_snapshot]: nao foi possivel determinar se o checkout "
            f"esta limpo (motivo: {motivo}; timeout de {_timeout_git():.0f}s). O "
            "registro grava estado_working_tree='indeterminado'. Nao trate como "
            "limpo. Se for timeout, aumente TIMETABLE_GIT_TIMEOUT_S.",
            file=sys.stderr,
        )
    return {
        "commit": commit,
        "commit_short": short,
        "branch": branch,
        "dirty": dirty,
        "estado_working_tree": estado,
        "estado_motivo": motivo,
        "timeout_git_s": _timeout_git(),
        "arquivos_modificados": arquivos_modificados,
    }


def _nomes_do_lock(raiz: Path) -> set:
    """Nomes normalizados das distribuicoes fixadas no requirements-lock.txt."""
    caminho = raiz / "requirements-lock.txt"
    if not caminho.is_file():
        return set()
    nomes = set()
    for linha in caminho.read_text(encoding="utf-8", errors="replace").splitlines():
        linha = linha.split("#", 1)[0].strip()
        if not linha or linha.startswith("-"):
            continue
        nomes.add(_normalizar_nome(re.split(r"[=<>!~;\[]", linha, maxsplit=1)[0]))
    return nomes


def _versoes_do_lock_opcional(caminho: Path) -> Dict[str, str]:
    """Somente pins exatos de um lock opcional podem justificar a instalação."""
    versoes = {}
    for linha in caminho.read_text(encoding="utf-8", errors="replace").splitlines():
        linha = linha.split("#", 1)[0].strip()
        if not linha:
            continue
        partes = linha.split("==", 1)
        if len(partes) != 2 or not partes[0].strip() or not partes[1].strip():
            continue
        versoes[_normalizar_nome(partes[0])] = partes[1].strip()
    return versoes


def _ambiente(raiz: Path) -> AmbienteRegistro:
    """Identificacao do ambiente: interpretador, prefixos, lock e dependencias."""
    dependencias = dict(sorted(
        (d.metadata["Name"], d.version) for d in distributions() if d.metadata["Name"]
    ))
    lock = _nomes_do_lock(raiz)
    instalados = {_normalizar_nome(n) for n in dependencias}
    fora_do_lock = sorted(
        nome for nome in dependencias
        if _normalizar_nome(nome) not in lock
        and _normalizar_nome(nome) not in ESPERADOS_FORA_DO_LOCK
    ) if lock else []
    instalados_por_nome = {_normalizar_nome(nome): (nome, versao)
                           for nome, versao in dependencias.items()}
    locks_opcionais: dict[str, LockOpcional] = {}
    cobertos_por_opcional: set[str] = set()
    for relativo in LOCKS_OPCIONAIS:
        caminho = raiz / relativo
        if not caminho.is_file():
            continue
        versoes = _versoes_do_lock_opcional(caminho)
        compativeis = {
            instalados_por_nome[nome][0]: versao
            for nome, versao in versoes.items()
            if nome in instalados_por_nome and instalados_por_nome[nome][1] == versao
        }
        cobertos_por_opcional.update(_normalizar_nome(nome) for nome in compativeis)
        locks_opcionais[relativo] = {
            "sha256": _sha256_arquivo(caminho),
            "dependencias_instaladas_compativeis": dict(sorted(compativeis.items())),
        }
    nao_declaradas = sorted(
        nome for nome in fora_do_lock
        if _normalizar_nome(nome) not in cobertos_por_opcional
    )
    return {
        "python_version": sys.version,
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "executavel": sys.executable,
        "prefixo": sys.prefix,
        "prefixo_base": sys.base_prefix,
        "em_virtualenv": sys.prefix != sys.base_prefix,
        "lock_sha256": _sha256_arquivo(raiz / "requirements-lock.txt"),
        "lock_n_pacotes": len(lock) or None,
        "timetable_instalado": "timetable" in instalados,
        "dependencias": dependencias,
        "dependencias_fora_do_lock": fora_do_lock,
        "locks_opcionais": locks_opcionais,
        "dependencias_nao_declaradas": nao_declaradas,
    }


def _avisar_ambiente(ambiente: AmbienteRegistro) -> None:
    """Avisa quando um pacote fora do lock principal não tem cobertura opcional.

    Aviso, nao erro: um registro de diagnostico feito fora da .venv continua
    valido como diagnostico. O que nao pode e sair sem sinal, como saia antes.
    """
    fora = ambiente.get("dependencias_nao_declaradas")
    if fora is None:
        fora = ambiente.get("dependencias_fora_do_lock") or []
    if fora:
        # A lista inteira vai para o JSON; no stderr sai truncada, porque rodar
        # fora da .venv devolve mais de cem nomes e um aviso desse tamanho deixa
        # de ser lido.
        amostra = ", ".join(fora[:12])
        resto = f" e outras {len(fora) - 12}" if len(fora) > 12 else ""
        print(
            f"AVISO [config_snapshot]: {len(fora)} distribuicoes fora do "
            "requirements-lock.txt sem versao compativel no lock opcional "
            "entram no registro: "
            f"{amostra}{resto}. Consulte ambiente.dependencias_nao_declaradas "
            "e confira a .venv antes de abrir campanha.",
            file=sys.stderr,
        )
    if not ambiente.get("timetable_instalado"):
        print(
            "AVISO [config_snapshot]: o pacote 'timetable' nao esta entre as "
            "distribuicoes instaladas, o que indica execucao fora da .venv do "
            "projeto. O campo 'dependencias' vai sair quase vazio e o registro nao "
            "identificara o ambiente. Rode "
            "'python -m pip install --no-deps -e .' na .venv do projeto.",
            file=sys.stderr,
        )


def _sha256_arquivo(caminho: Path, chunk: int = 65536) -> Optional[str]:
    """Calcula SHA-256 de um arquivo. None se inexistente."""
    if not caminho.exists() or not caminho.is_file():
        return None
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        while True:
            data = f.read(chunk)
            if not data:
                break
            h.update(data)
    return h.hexdigest()


def _checksums_instancias(instancias: Iterable[Path]) -> dict[str, IdentidadeInstancia]:
    """Para cada instancia, calcula tamanho + sha256."""
    out: dict[str, IdentidadeInstancia] = {}
    for p in instancias:
        out[p.name] = {
            "caminho": str(p),
            "tamanho_bytes": p.stat().st_size if p.exists() else None,
            "sha256": _sha256_arquivo(p),
        }
    return out


def _serializar_args(args: argparse.Namespace) -> Dict[str, Any]:
    """Converte argparse.Namespace para dict, normalizando Path -> str."""
    raw = vars(args)
    out: Dict[str, Any] = {}
    for k, v in raw.items():
        if isinstance(v, Path):
            out[k] = str(v)
        else:
            out[k] = v
    return out


def criar_config_snapshot(
    *,
    run_id: str,
    seed: int,
    args: argparse.Namespace,
    raiz: Path,
    instancias: Iterable[Path],
    construtivos_a_executar: List[str],
    cli_constants: Dict[str, Any],
    solver_params: Optional[Dict[str, Any]] = None,
    pesos_soft: Optional[Dict[str, float]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> ConfiguracaoRegistro:
    """
    Constroi o dicionario do snapshot. Nao escreve em disco: para gravar,
    use ``salvar_config_snapshot``.

    Parameters
    ----------
    run_id : str
        Identificador da execucao (ex.: "20260507_023600_123456_seed42").
    seed : int
        Seed efetivamente usada.
    args : argparse.Namespace
        Namespace devolvido pelo argparse do CLI.
    raiz : Path
        Raiz do projeto, usada para chamar git.
    instancias : Iterable[Path]
        Caminhos das instancias que serao executadas.
    construtivos_a_executar : List[str]
        Nomes dos construtivos ativos nesta execucao.
    cli_constants : Dict[str, Any]
        Snapshot das constantes module-level do cli.py
        (INSTANCIAS, VARIANTES_JANELAS, EXECUTAR_*, ENABLE_RUN_LOGS, etc.).
    solver_params : Dict[str, Any], optional
        PARAMETROS_TABU, PARAMETROS_ALNS, PARAMETROS_EXPLOSAO etc.
    pesos_soft : Dict[str, float], optional
        Pesos efetivos das soft constraints.
    extra : Dict[str, Any], optional
        Campos arbitrarios para incluir no snapshot.
    """
    fontes_raiz = Path(__file__).resolve().parents[2]
    ambiente = _ambiente(fontes_raiz)
    _avisar_ambiente(ambiente)
    fontes_sha256 = {
        p.relative_to(fontes_raiz).as_posix(): _sha256_arquivo(p)
        for p in sorted((fontes_raiz / "timetable").rglob("*.py"))
    }
    snapshot: ConfiguracaoRegistro = {
        "run_id": run_id,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "seed": seed,
        "cli_args": _serializar_args(args),
        "construtivos_a_executar": list(construtivos_a_executar),
        "cli_constants": cli_constants,
        "solver_params": solver_params or {},
        "pesos_soft": pesos_soft or {},
        "instancias": _checksums_instancias(instancias),
        "git": _git_metadata(fontes_raiz),
        "fontes_sha256": fontes_sha256,
        "fontes_digest": hashlib.sha256(
            json.dumps(fontes_sha256, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "ambiente": ambiente,
    }
    if extra:
        snapshot["extra"] = extra
    return snapshot


def salvar_config_snapshot(
    snapshot: ConfiguracaoRegistro,
    caminho: Path,
) -> Path:
    """Persiste o snapshot em JSON formatado. Retorna o caminho efetivo."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        json.dumps(snapshot, indent=2, ensure_ascii=False, sort_keys=False),
        encoding="utf-8",
    )
    return caminho
