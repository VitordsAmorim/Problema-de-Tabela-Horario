"""Catálogo de campanhas, estados de execução e migração verificável dos outputs.

Os manifestos científicos antigos não são reescritos. ``catalogo.json`` descreve
o plano de armazenamento; ``estado.json`` registra a execução desse plano. Uma
campanha concluída pode conter soluções inviáveis: conclusão não é factibilidade.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import stat
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(os.environ.get("TIMETABLE_REPOSITORIO", Path(__file__).resolve().parents[2]))
CLASSES = ("completas", "parciais", "em_andamento")
ALGORITMOS = {
    # "cplex" é o grupo anterior ao MILP com escolha de solver; mantido para leitura.
    "ufes": {"alns", "brkga", "cplex", "milp", "construtivo"},
    "itc": {"alns", "brkga", "construtivo"},
    "itc2007_cbctt": {"alns", "brkga", "construtivo"},
}
FINALIDADES_TESTE = {"sanidade", "desempenho", "diagnostico"}
FINALIDADES_CAMPANHA = {
    "avaliacao_final", "construcao", "desempenho", "diagnostico", "piloto",
    "sensibilidade", "sintonia",
}
def _agora() -> str:
    """Produz uma marca de tempo UTC para os estados do catálogo."""
    return datetime.now(timezone.utc).isoformat()


def _mover(origem: Path, destino: Path) -> None:
    """Renomeia a pasta tolerando bloqueios transitórios de arquivos no Windows."""
    for tentativa in range(11):
        try:
            origem.rename(destino)
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) not in {5, 32, 33, 1224} or tentativa == 10:
                raise
            time.sleep(0.5)


def _nome(nome: str) -> str:
    """Valida um identificador simples, sem separadores de caminho."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", nome):
        raise ValueError(f"Identificador inválido: {nome!r}")
    return nome


def validar_grupo(problema: str, algoritmo: str) -> None:
    """Recusa combinações de problema e algoritmo ausentes do catálogo."""
    if algoritmo not in ALGORITMOS.get(problema, set()):
        raise ValueError(f"Grupo de resultados não previsto: {problema}/{algoritmo}")


def pasta_problema(problema: str) -> str:
    """Converte o identificador científico do problema para o nome usado no disco."""
    if problema not in ALGORITMOS:
        raise ValueError(f"Problema não previsto: {problema}")
    return "itc" if problema == "itc2007_cbctt" else problema


def caminho_grupo(raiz: Path, problema: str, algoritmo: str) -> Path:
    """Nome curto no disco; identificadores científicos antigos são preservados."""
    validar_grupo(problema, algoritmo)
    metodo = "solucoes_construtivas" if algoritmo == "construtivo" else algoritmo
    return Path(raiz).resolve() / "outputs" / pasta_problema(problema) / metodo


def pasta_finalidade(finalidade: str) -> str:
    """Valida a finalidade e resolve seu nome na hierarquia de resultados."""
    if finalidade not in FINALIDADES_CAMPANHA:
        raise ValueError(f"Finalidade de campanha não prevista: {finalidade}")
    return "pilotos" if finalidade == "piloto" else finalidade


def _ler(path: Path) -> dict:
    """Lê metadados JSON do catálogo usando UTF-8."""
    return json.loads(path.read_text(encoding="utf-8"))


def _gravar(path: Path, dados: Any) -> None:
    """Publicação atômica, inclusive para interrupções durante atualização do índice."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", delete=False,
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp",
    ) as arquivo:
        temporario = Path(arquivo.name)
        try:
            json.dump(dados, arquivo, ensure_ascii=False, indent=2, allow_nan=False)
            arquivo.write("\n")
        except BaseException:
            arquivo.close()
            temporario.unlink(missing_ok=True)
            raise
    try:
        for tentativa in range(11):
            try:
                temporario.replace(path)
                break
            except OSError as exc:
                if getattr(exc, "winerror", None) not in {5, 32, 33} or tentativa == 10:
                    raise
                time.sleep(0.5)
    finally:
        temporario.unlink(missing_ok=True)


def _sem_links(path: Path, raiz: Path) -> None:
    """Confere contenção na raiz e recusa links ou junctions na árvore inspecionada."""
    raiz = raiz.resolve()
    absoluto = path.absolute()
    if not absoluto.is_relative_to(raiz) or not absoluto.resolve().is_relative_to(raiz):
        raise ValueError(f"Caminho fora da raiz autorizada: {path}")
    candidatos = [absoluto, *absoluto.parents]
    for atual in candidatos:
        if atual == raiz.parent:
            break
        if atual.exists() or atual.is_symlink():
            info = atual.lstat()
            if stat.S_ISLNK(info.st_mode) or (
                getattr(info, "st_file_attributes", 0)
                & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
            ):
                raise ValueError(f"Link ou junction não permitido: {atual}")
    if path.is_dir():
        for atual, diretorios, arquivos in os.walk(path, followlinks=False):
            for nome in diretorios + arquivos:
                filho = Path(atual) / nome
                info = filho.lstat()
                if stat.S_ISLNK(info.st_mode) or (
                    getattr(info, "st_file_attributes", 0)
                    & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
                ):
                    raise ValueError(f"Link ou junction não permitido: {filho}")


def caminho_output(caminho: str | Path, *, raiz: Path = RAIZ_PROJETO) -> Path:
    """Resolve aliases após arquivos, coleções e manifestos de iniciais locais."""
    raiz = Path(raiz).resolve()
    path = Path(caminho)
    fontes = Path(__file__).resolve().parents[2]
    if fontes != raiz and path.is_absolute() and path.is_relative_to(fontes / "outputs"):
        path = raiz / path.relative_to(fontes)
    path = path if path.is_absolute() else raiz / path
    if path.exists():
        return path
    if path.suffix == ".json":
        from .colecao import NOME

        if (path.parent.parent / NOME).is_file():
            return path
        # melhor.json pode ser uma referência virtual; sua identidade é validada
        # pelo consumidor do manifesto, sem substituir o conjunto por um alias.
        if path.name == "melhor.json" and (path.parent.parent / "manifesto.json").is_file():
            return path
    try:
        relativo = path.relative_to(raiz).as_posix()
    except ValueError:
        return path
    from .legado.caminhos import resolver_alias

    alias = resolver_alias(raiz, relativo)
    if alias is not None:
        return alias
    partes = Path(relativo).parts
    if (len(partes) >= 6 and partes[0] == "outputs"
            and partes[1] in ALGORITMOS and partes[3] in CLASSES
            and partes[4] in {pasta_finalidade(f) for f in FINALIDADES_CAMPANHA}):
        algoritmo = ("construtivo" if partes[2] in {"iniciais", "solucoes_construtivas"}
                     else partes[2])
        encontrada = resolver_campanha(raiz, partes[5], problema=partes[1], algoritmo=algoritmo)
        return encontrada.joinpath(*partes[6:])
    return path


def resolver_campanha(
    raiz: Path, nome: str, *, problema: str = "ufes", algoritmo: str = "alns",
    finalidade: str = "avaliacao_final",
) -> Path:
    """Localiza uma campanha entre layouts conhecidos e recusa nomes duplicados."""
    validar_grupo(problema, algoritmo)
    nome = _nome(nome)
    raiz = Path(raiz).resolve()
    grupo = caminho_grupo(raiz, problema, algoritmo)
    pasta_finalidade(finalidade)
    candidatos = [grupo / area / nome for area in ("campanhas", "irace")]
    candidatos += [p for classe in CLASSES for p in (grupo / classe).glob(f"*/{nome}")]
    if algoritmo == "construtivo":
        antigo = grupo.with_name("iniciais")
        candidatos += [p for classe in CLASSES for p in (antigo / classe).glob(f"*/{nome}")]
    candidatos += [p for c in CLASSES for p in [grupo / c / nome]
                   if (p / "catalogo.json").is_file() or (p / "manifesto.json").is_file()]
    candidatos += [raiz / "outputs" / c / problema / algoritmo / nome for c in CLASSES]
    candidatos.append(raiz / "outputs/campanhas" / nome)
    presentes = [p for p in candidatos if p.exists()]
    if len(presentes) > 1:
        raise ValueError(f"Campanha duplicada entre áreas: {nome}")
    return (presentes[0] if presentes else
            grupo / ("irace" if finalidade == "sintonia" else "campanhas") / nome)


def registrar_campanha(
    pasta: Path, *, problema: str = "ufes", algoritmo: str = "alns",
    finalidade: str = "avaliacao_final", tarefas: list[dict], metadados: dict | None = None,
) -> dict:
    """Congela a matriz esperada antes da execução, sem inferir dez repetições."""
    pasta = Path(pasta)
    validar_grupo(problema, algoritmo)
    pasta_finalidade(finalidade)
    ids = [t.get("id") for t in tarefas]
    if not ids or any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("O plano exige tarefas não vazias com IDs únicos.")
    dados = {
        "versao": 1, "id": f"{problema}:{algoritmo}:{_nome(pasta.name)}",
        "nome": pasta.name, "problema": problema, "algoritmo": algoritmo,
        "finalidade": finalidade, "tarefas": tarefas, "metadados": metadados or {},
    }
    catalogo = pasta / "catalogo.json"
    if catalogo.exists():
        if _ler(catalogo) != dados:
            raise ValueError("O plano da campanha já foi congelado e não pode mudar.")
        return dados
    if (pasta / "estado.json").exists():
        raise ValueError("Estado preexistente sem catálogo; requer migração explícita.")
    pasta.mkdir(parents=True, exist_ok=True)
    _gravar(catalogo, dados)
    _gravar(pasta / "estado.json", {
        "versao": 1, "campanha_id": dados["id"], "estado": "em_andamento",
        "atualizado_em": _agora(), "tarefas": {},
    })
    return dados


def iniciar_campanha(raiz: Path, nome: str, **protocolo: Any) -> Path:
    """Cria uma campanha nova e registra sua matriz de tarefas sem sobrescrever outra."""
    problema = protocolo.get("problema", "ufes")
    algoritmo = protocolo.get("algoritmo", "alns")
    pasta = resolver_campanha(raiz, nome, problema=problema, algoritmo=algoritmo,
                             finalidade=protocolo.get("finalidade", "avaliacao_final"))
    if pasta.exists():
        raise FileExistsError(f"Campanha já existe: {pasta}")
    pasta.mkdir(parents=True, exist_ok=False)
    registrar_campanha(pasta, **protocolo)
    return pasta


def registrar_tarefa(
    pasta: Path, tarefa_id: str, *, estado: str = "concluida", valido: bool,
    factivel: bool | None = None, fo: float | None = None, motivo: str | None = None,
    **metricas: Any,
) -> dict:
    """Atualiza o estado de uma tarefa prevista, distinguindo validade de factibilidade."""
    pasta = Path(pasta)
    catalogo = _ler(pasta / "catalogo.json")
    if tarefa_id not in {t["id"] for t in catalogo["tarefas"]}:
        raise ValueError(f"Tarefa ausente do plano: {tarefa_id}")
    if estado not in {"em_execucao", "concluida", "falhou", "interrompida"}:
        raise ValueError(f"Estado de tarefa inválido: {estado}")
    if type(valido) is not bool or (factivel is not None and type(factivel) is not bool):
        raise ValueError("Validade e factibilidade devem ser booleanas (ou factibilidade ausente).")
    atual = _ler(pasta / "estado.json")
    atual["tarefas"][tarefa_id] = {
        **metricas, "estado": estado, "valido": valido, "factivel": factivel,
        "fo": fo, "motivo": motivo,
    }
    atual["atualizado_em"] = _agora()
    _gravar(pasta / "estado.json", atual)
    return atual


def resumo_campanha(pasta: Path) -> dict:
    """Confronta tarefas previstas e válidas e resume a melhor FO factível por grupo."""
    catalogo = _ler(Path(pasta) / "catalogo.json")
    estado = _ler(Path(pasta) / "estado.json")
    resultados = estado.get("tarefas", {})
    tarefas = catalogo["tarefas"]
    concluidas = [t for t in tarefas if resultados.get(t["id"], {}).get("estado") == "concluida"]
    validas = [t for t in concluidas if resultados[t["id"]].get("valido") is True]
    faltantes = [t["id"] for t in tarefas if t not in validas]
    melhores: dict[str, float] = {}
    for tarefa in validas:
        resultado = resultados[tarefa["id"]]
        if resultado.get("factivel") is not True or resultado.get("fo") is None:
            continue
        instancia = tarefa.get("instancia", "nao_informada")
        grupo = tarefa.get("grupo", "padrao")
        chave = f"{instancia}/{grupo}"
        melhores[chave] = min(melhores.get(chave, float("inf")), resultado["fo"])
    return {
        "previstas": len(tarefas), "concluidas": len(concluidas), "validas": len(validas),
        "faltantes": faltantes, "completa": not faltantes, "melhor_fo": melhores,
    }


def _mudar_area(raiz: Path, pasta: Path) -> Path:
    """Move uma campanha da hierarquia conhecida ao destino canônico sem sobrescrita."""
    raiz = Path(raiz).resolve()
    pasta = Path(pasta).absolute()
    dados = _ler(pasta / "catalogo.json")
    validar_grupo(dados["problema"], dados["algoritmo"])
    _nome(dados["nome"])
    grupo = caminho_grupo(raiz, dados["problema"], dados["algoritmo"])
    finalidade_pasta = (pasta.parent.name if pasta.parent.parent.name in CLASSES else
                        pasta_finalidade(dados["finalidade"]))
    permitidas = [grupo / classe / finalidade_pasta / dados["nome"]
                 for classe in CLASSES] + [grupo / classe / dados["nome"]
                 for classe in CLASSES] + [
        raiz / "outputs" / classe / dados["problema"] / dados["algoritmo"] / dados["nome"]
        for classe in CLASSES
    ] + [raiz / "outputs/campanhas" / dados["nome"]]
    destino = grupo / ("irace" if dados["finalidade"] == "sintonia" else "campanhas") / dados["nome"]
    permitidas.append(destino)
    if pasta not in permitidas:
        raise ValueError(f"Campanha fora da hierarquia gerenciada: {pasta}")
    _sem_links(pasta, raiz / "outputs")
    _sem_links(destino, raiz / "outputs")
    if pasta != destino:
        if destino.exists():
            raise FileExistsError(f"Recusa de sobrescrita: {destino}")
        destino.parent.mkdir(parents=True, exist_ok=True)
        _mover(pasta, destino)
    return destino


def encerrar_campanha(
    raiz: Path, pasta: Path, *, motivo: str | None = None, mover: bool = True,
) -> Path:
    """Registra completude ou pendências e, quando solicitado, organiza o destino."""
    resumo = resumo_campanha(pasta)
    estado = _ler(Path(pasta) / "estado.json")
    if any(t.get("estado") == "em_execucao" for t in estado.get("tarefas", {}).values()):
        raise ValueError("Campanha possui tarefa em execução; encerre o processo primeiro.")
    estado.update({
        "estado": "completa" if resumo["completa"] else "parcial",
        "motivo": motivo, "resumo": resumo, "atualizado_em": _agora(),
    })
    _gravar(Path(pasta) / "estado.json", estado)
    if not mover:
        return Path(pasta)
    raiz = Path(raiz).resolve()
    with _travar_catalogo(raiz / "outputs"):
        destino = _mudar_area(raiz, pasta)
    return destino


def reabrir_campanha(raiz: Path, pasta: Path) -> Path:
    """Reativa somente campanhas incompletas sem tarefas ainda em execução."""
    estado_atual = _ler(Path(pasta) / "estado.json")
    if any(t.get("estado") == "em_execucao" for t in estado_atual.get("tarefas", {}).values()):
        raise ValueError("Campanha possui tarefa em execução; não pode ser movida.")
    if resumo_campanha(pasta)["completa"]:
        raise ValueError("Campanha completa não pode ser reaberta; crie outro protocolo.")
    raiz = Path(raiz).resolve()
    with _travar_catalogo(raiz / "outputs"):
        destino = _mudar_area(raiz, pasta)
        estado = _ler(destino / "estado.json")
        estado.update({"estado": "em_andamento", "atualizado_em": _agora()})
        _gravar(destino / "estado.json", estado)
    return destino


def inventario(pasta: Path, *, raiz: Path | None = None) -> dict[str, dict]:
    """Registra tamanho e hash de cada arquivo após validar a árvore de origem."""
    pasta = Path(pasta).absolute()
    _sem_links(pasta, Path(raiz).resolve() if raiz else pasta.parent.resolve())
    if not pasta.is_dir():
        raise FileNotFoundError(pasta)
    return {
        p.relative_to(pasta).as_posix(): {
            "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }
        for p in sorted(pasta.rglob("*")) if p.is_file()
    }


@contextmanager
def _travar_catalogo(saidas: Path):
    """Serializa mudanças no catálogo sem criar artefatos dentro de outputs."""
    identificador = hashlib.sha256(str(saidas.resolve()).casefold().encode()).hexdigest()
    diretorio = Path(tempfile.gettempdir()) / "timetable-catalogo-locks"
    diretorio.mkdir(parents=True, exist_ok=True)
    with (diretorio / f"{identificador}.lock").open("a+b") as arquivo:
        arquivo.seek(0, os.SEEK_END)
        if arquivo.tell() == 0:
            arquivo.write(b"0")
            arquivo.flush()
        arquivo.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(arquivo.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(arquivo.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            arquivo.seek(0)
            if os.name == "nt":
                msvcrt.locking(arquivo.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(arquivo.fileno(), fcntl.LOCK_UN)


def gerar_indice(raiz: Path = RAIZ_PROJETO) -> Path:
    """Atualiza o índice de campanhas sob bloqueio exclusivo do catálogo."""
    raiz = Path(raiz).resolve()
    saidas = raiz / "outputs"
    saidas.mkdir(parents=True, exist_ok=True)
    with _travar_catalogo(saidas):
        return _gerar_indice(raiz)


def _gerar_indice(raiz: Path) -> Path:
    """Publica um CSV com estado, completude, melhor FO e localização das campanhas."""
    saidas = raiz / "outputs"
    linhas = []
    arquivos = set()
    for area in (*CLASSES, "campanhas", "irace"):
        arquivos.update(saidas.glob(f"*/*/{area}/*/*/catalogo.json"))
        arquivos.update(saidas.glob(f"*/*/{area}/*/catalogo.json"))
        arquivos.update((saidas / area).glob("*/*/*/catalogo.json"))
    for arquivo in sorted(arquivos):
        pasta = arquivo.parent
        if not (pasta / "estado.json").is_file():
            continue  # Cadastramento ainda está publicando seu estado inicial.
        dados = _ler(arquivo)
        resumo = resumo_campanha(pasta)
        finalidade = ("piloto" if pasta.parent.name == "pilotos" else
                      pasta.parent.name if pasta.parent.name in {
                          pasta_finalidade(f) for f in FINALIDADES_CAMPANHA
                      } else dados["finalidade"])
        from .legado.migracao_finalidades import PILOTOS_BRKGA

        if (dados["problema"] == "ufes" and dados["algoritmo"] == "brkga"
                and dados["nome"] in PILOTOS_BRKGA):
            finalidade = "piloto"  # Classificação histórica; catálogo congelado não muda.
        linhas.append({
            "campanha_id": dados["id"], "problema": dados["problema"],
            "algoritmo": dados["algoritmo"], "campanha": dados["nome"],
            "finalidade": finalidade, "classe": _ler(pasta / "estado.json")["estado"],
            "previstas": resumo["previstas"], "concluidas": resumo["concluidas"],
            "validas": resumo["validas"],
            "melhor_fo_por_instancia_grupo": json.dumps(resumo["melhor_fo"], sort_keys=True),
            "bytes": sum(p.stat().st_size for p in pasta.rglob("*") if p.is_file()),
            "caminho": pasta.relative_to(raiz).as_posix(),
        })
    campos = [
        "campanha_id", "problema", "algoritmo", "campanha", "finalidade", "classe",
        "previstas", "concluidas", "validas", "melhor_fo_por_instancia_grupo", "bytes", "caminho",
    ]
    destino = saidas / "indice.csv"
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", delete=False,
        dir=saidas, prefix=".indice.", suffix=".tmp",
    ) as arquivo:
        temporario = Path(arquivo.name)
        try:
            escritor = csv.DictWriter(arquivo, fieldnames=campos)
            escritor.writeheader()
            escritor.writerows(linhas)
        except BaseException:
            arquivo.close()
            temporario.unlink(missing_ok=True)
            raise
    try:
        temporario.replace(destino)
    finally:
        temporario.unlink(missing_ok=True)
    return destino
