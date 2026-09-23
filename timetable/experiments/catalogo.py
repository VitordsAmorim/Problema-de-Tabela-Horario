"""Catálogo de campanhas, estados de execução e migração verificável dos outputs.

Os manifestos científicos antigos não são reescritos. ``catalogo.json`` descreve
o plano de armazenamento; ``estado.json`` registra a execução desse plano. Uma
campanha concluída pode conter soluções inviáveis: conclusão não é factibilidade.
"""

from __future__ import annotations

import csv
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time
from typing import Any

RAIZ_PROJETO = Path(os.environ.get("TIMETABLE_REPOSITORIO", Path(__file__).resolve().parents[2]))
CLASSES = ("completas", "parciais", "em_andamento")
ALGORITMOS = {
    "ufes": {"alns", "brkga", "cplex", "construtivo"},
    "itc": {"alns", "brkga", "construtivo"},
    "itc2007_cbctt": {"alns", "brkga", "construtivo"},
}
FINALIDADES_TESTE = {"sanidade", "desempenho", "diagnostico"}
FINALIDADES_CAMPANHA = {
    "avaliacao_final", "construcao", "desempenho", "diagnostico", "piloto",
    "sensibilidade", "sintonia",
}
MIGRACOES = (
    ("outputs/campanhas/irace_final_vix_01",
     "outputs/completas/ufes/alns/irace_final_vix_01"),
    ("outputs/campanhas/irace_oficial_2400",
     "outputs/parciais/ufes/alns/irace_oficial_2400"),
    ("outputs/campanhas/iniciais_producao_20260909",
     "outputs/iniciais/ufes/iniciais_producao_20260909"),
    ("outputs/analises/irace_final_vix_01_20260917",
     "outputs/completas/ufes/alns/irace_final_vix_01/derivadas/"
     "irace_final_vix_01_20260917"),
)


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _mover(origem: Path, destino: Path) -> None:
    for tentativa in range(11):
        try:
            origem.rename(destino)
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) not in {5, 32, 33, 1224} or tentativa == 10:
                raise
            time.sleep(0.5)


def _nome(nome: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", nome):
        raise ValueError(f"Identificador inválido: {nome!r}")
    return nome


def validar_grupo(problema: str, algoritmo: str) -> None:
    if algoritmo not in ALGORITMOS.get(problema, set()):
        raise ValueError(f"Grupo de resultados não previsto: {problema}/{algoritmo}")


def pasta_problema(problema: str) -> str:
    if problema not in ALGORITMOS:
        raise ValueError(f"Problema não previsto: {problema}")
    return "itc" if problema == "itc2007_cbctt" else problema


def caminho_grupo(raiz: Path, problema: str, algoritmo: str) -> Path:
    """Nome curto no disco; identificadores científicos antigos são preservados."""
    validar_grupo(problema, algoritmo)
    metodo = "iniciais" if algoritmo == "construtivo" else algoritmo
    return Path(raiz).resolve() / "outputs" / pasta_problema(problema) / metodo


def pasta_finalidade(finalidade: str) -> str:
    if finalidade not in FINALIDADES_CAMPANHA:
        raise ValueError(f"Finalidade de campanha não prevista: {finalidade}")
    return "pilotos" if finalidade == "piloto" else finalidade


def _ler(path: Path) -> dict:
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
    """Resolve somente aliases locais conhecidos; arquivos existentes têm precedência."""
    raiz = Path(raiz).resolve()
    path = Path(caminho)
    fontes = Path(__file__).resolve().parents[2]
    if fontes != raiz and path.is_absolute() and path.is_relative_to(fontes / "outputs"):
        path = raiz / path.relative_to(fontes)
    path = path if path.is_absolute() else raiz / path
    if path.exists():
        return path
    try:
        relativo = path.relative_to(raiz).as_posix()
    except ValueError:
        return path
    for origem, destino in MIGRACOES:
        if relativo == origem or relativo.startswith(origem + "/"):
            return caminho_output(raiz / (destino + relativo[len(origem):]), raiz=raiz)
    partes = Path(relativo).parts
    if len(partes) >= 3 and partes[:2] == ("outputs", "campanhas"):
        encontrada = resolver_campanha(raiz, partes[2])
        return encontrada.joinpath(*partes[3:])
    if len(partes) >= 5 and partes[0] == "outputs" and partes[1] in CLASSES:
        encontrada = resolver_campanha(raiz, partes[4], problema=partes[2], algoritmo=partes[3])
        return encontrada.joinpath(*partes[5:])
    if len(partes) >= 3 and partes[:2] == ("outputs", "iniciais"):
        return raiz.joinpath("outputs", pasta_problema(partes[2]), "iniciais", *partes[3:])
    if len(partes) >= 4 and partes[:2] == ("outputs", "testes"):
        return caminho_grupo(raiz, partes[2], partes[3]).joinpath("testes", *partes[4:])
    if (len(partes) >= 6 and partes[0] == "outputs"
            and partes[1] in ALGORITMOS and partes[3] in CLASSES
            and partes[4] in {pasta_finalidade(f) for f in FINALIDADES_CAMPANHA}):
        algoritmo = "construtivo" if partes[2] == "iniciais" else partes[2]
        encontrada = resolver_campanha(raiz, partes[5], problema=partes[1], algoritmo=algoritmo)
        return encontrada.joinpath(*partes[6:])
    if (len(partes) >= 5 and partes[0] == "outputs"
            and partes[1] in ALGORITMOS and partes[3] in CLASSES):
        algoritmo = "construtivo" if partes[2] == "iniciais" else partes[2]
        encontrada = resolver_campanha(raiz, partes[4], problema=partes[1], algoritmo=algoritmo)
        return encontrada.joinpath(*partes[5:])
    return path


def resolver_campanha(
    raiz: Path, nome: str, *, problema: str = "ufes", algoritmo: str = "alns",
    finalidade: str = "avaliacao_final",
) -> Path:
    validar_grupo(problema, algoritmo)
    nome = _nome(nome)
    raiz = Path(raiz).resolve()
    grupo = caminho_grupo(raiz, problema, algoritmo)
    candidatos = [p for classe in CLASSES for p in (grupo / classe).glob(f"*/{nome}")]
    candidatos += [p for c in CLASSES for p in [grupo / c / nome]
                   if (p / "catalogo.json").is_file() or (p / "manifesto.json").is_file()]
    candidatos += [raiz / "outputs" / c / problema / algoritmo / nome for c in CLASSES]
    candidatos.append(raiz / "outputs/campanhas" / nome)
    presentes = [p for p in candidatos if p.exists()]
    if len(presentes) > 1:
        raise ValueError(f"Campanha duplicada entre áreas: {nome}")
    return (presentes[0] if presentes else
            grupo / "em_andamento" / pasta_finalidade(finalidade) / nome)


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


def _mudar_area(raiz: Path, pasta: Path, area: str) -> Path:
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
    if pasta not in permitidas:
        raise ValueError(f"Campanha fora da hierarquia gerenciada: {pasta}")
    destino = grupo / area / finalidade_pasta / dados["nome"]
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
        destino = _mudar_area(raiz, pasta, "completas" if resumo["completa"] else "parciais")
    return destino


def reabrir_campanha(raiz: Path, pasta: Path) -> Path:
    estado_atual = _ler(Path(pasta) / "estado.json")
    if any(t.get("estado") == "em_execucao" for t in estado_atual.get("tarefas", {}).values()):
        raise ValueError("Campanha possui tarefa em execução; não pode ser movida.")
    if resumo_campanha(pasta)["completa"]:
        raise ValueError("Campanha completa não pode ser reaberta; crie outro protocolo.")
    raiz = Path(raiz).resolve()
    with _travar_catalogo(raiz / "outputs"):
        destino = _mudar_area(raiz, pasta, "em_andamento")
        estado = _ler(destino / "estado.json")
        estado.update({"estado": "em_andamento", "atualizado_em": _agora()})
        _gravar(destino / "estado.json", estado)
    return destino


def inventario(pasta: Path, *, raiz: Path | None = None) -> dict[str, dict]:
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


def planejar_migracao(raiz: Path) -> dict:
    raiz = Path(raiz).resolve()
    registro = raiz / "outputs/migracao_layout_20260917.json"
    if registro.exists():
        return _ler(registro)
    movimentos = []
    for origem, destino in MIGRACOES:
        fonte, alvo = raiz / origem, raiz / destino
        _sem_links(fonte, raiz / "outputs")
        _sem_links(alvo, raiz / "outputs")
        if not fonte.exists():
            if alvo.exists():
                raise FileExistsError(f"Destino sem registro de migração: {alvo}")
            continue
        if alvo.exists():
            raise FileExistsError(f"Origem e destino presentes: {fonte} / {alvo}")
        movimentos.append({
            "origem": origem, "destino": destino, "arquivos": inventario(fonte, raiz=raiz),
            "estado": "planejado",
        })
    return {"versao": 1, "criado_em": _agora(), "movimentos": movimentos}


def executar_migracao(raiz: Path, plano: dict | None = None) -> dict:
    """Move somente as árvores nominais; verifica cada byte e permite retomada.

    Deve ser chamado após confirmar que as campanhas não possuem processos ativos.
    Não limpa árvores vazias nem altera qualquer arquivo científico original.
    """
    raiz = Path(raiz).resolve()
    plano = plano or planejar_migracao(raiz)
    registro = raiz / "outputs/migracao_layout_20260917.json"
    permitidos = set(MIGRACOES)
    for item in plano["movimentos"]:
        if (item["origem"], item["destino"]) not in permitidos:
            raise ValueError("Movimento não pertence à migração nominal autorizada.")
        origem, destino = raiz / item["origem"], raiz / item["destino"]
        _sem_links(origem, raiz / "outputs")
        _sem_links(destino, raiz / "outputs")
        if origem.exists() and destino.exists():
            raise FileExistsError(f"Destino ocupado: {destino}")
        atual = origem if origem.exists() else destino
        conferido = inventario(atual, raiz=raiz)
        if origem.exists() and conferido != item["arquivos"]:
            raise ValueError(f"Origem mudou após planejar: {origem}")
        if not origem.exists() and any(
            conferido.get(k) != v for k, v in item["arquivos"].items()
        ):
            raise ValueError(f"Destino diverge do inventário original: {destino}")
    _gravar(registro, plano)
    for item in plano["movimentos"]:
        origem, destino = raiz / item["origem"], raiz / item["destino"]
        if origem.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            _mover(origem, destino)
        atual = inventario(destino, raiz=raiz)
        if any(atual.get(k) != v for k, v in item["arquivos"].items()):
            raise ValueError(f"Verificação após mover falhou: {destino}")
        item["estado"] = "verificado"
        _gravar(registro, plano)
    plano["concluido_em"] = plano.get("concluido_em") or _agora()
    _gravar(registro, plano)
    return plano


def cadastrar_legado(pasta: Path, *, motivo: str | None = None) -> dict:
    """Deriva a matriz de rodadas irace sem reescrever o manifesto histórico."""
    pasta = Path(pasta)
    manifesto = _ler(pasta / "manifesto.json")
    rodadas = int(manifesto["protocolo"]["rodadas"])
    tarefas = [{"id": f"rodada_{i:02d}", "rodada": i} for i in range(1, rodadas + 1)]
    dados = registrar_campanha(pasta, finalidade="sintonia", tarefas=tarefas, metadados={
        "origem": "legado", "manifesto_sha256": hashlib.sha256(
            (pasta / "manifesto.json").read_bytes()
        ).hexdigest(),
    })
    for tarefa in tarefas:
        rodada = pasta / tarefa["id"]
        resultado_path = rodada / "resultado_irace.json"
        execucao = _ler(rodada / "execucao.json") if (rodada / "execucao.json").is_file() else {}
        resultado = _ler(resultado_path) if resultado_path.is_file() else {}
        rdata = rodada / "irace.Rdata"
        autentico = rdata.is_file() and resultado.get("rdata_sha256") == hashlib.sha256(
            rdata.read_bytes()
        ).hexdigest()
        concluida = execucao.get("estado") == "concluida"
        if execucao:
            registrar_tarefa(
                pasta, tarefa["id"], estado="concluida" if concluida else "interrompida",
                valido=bool(concluida and autentico and not resultado.get("avisos_orcamento")),
                motivo=None if concluida else motivo or "Registro histórico sem encerramento.",
                avisos_orcamento=resultado.get("avisos_orcamento"),
                avaliacoes=resultado.get("avaliacoes"),
                estado_historico=execucao.get("estado"),
            )
    return dados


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
    raiz = Path(raiz).resolve()
    saidas = raiz / "outputs"
    saidas.mkdir(parents=True, exist_ok=True)
    with _travar_catalogo(saidas):
        return _gerar_indice(raiz)


def _gerar_indice(raiz: Path) -> Path:
    saidas = raiz / "outputs"
    linhas = []
    for area in CLASSES:
        arquivos = set(saidas.glob(f"*/*/{area}/*/*/catalogo.json"))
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
            linhas.append({
                "campanha_id": dados["id"], "problema": dados["problema"],
                "algoritmo": dados["algoritmo"], "campanha": dados["nome"],
                "finalidade": finalidade, "classe": area,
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
