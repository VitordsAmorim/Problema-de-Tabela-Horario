"""Coleção SQLite nova e leitura compatível dos formatos históricos V1 e V2.

``<base>/<instância>/<run_id>.json`` é um identificador lógico no formato novo.
Os arquivos e ponteiros físicos V2 continuam legíveis, sem conversão automática.

O leitor expande a estrutura canônica v1. Séries descartadas nunca são inventadas:
``alns.trajetoria`` fica ausente no perfil compacto, com métricas e eventos reais
em seu lugar. ``detalhar=True`` reavalia quando o detalhe não é o do campeão.
"""

from __future__ import annotations

from contextlib import contextmanager
import copy
import csv
from dataclasses import asdict
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import statistics
import tempfile
import time
from typing import Any, Iterator


VERSAO_REGISTRO = 2
_DINAMICOS = {"run_id", "timestamp", "seed", "cli_args"}
_DETALHES_COMPARACAO = {"mudancas", "ocorrencias_resolvidas", "ocorrencias_novas"}


def _json(valor: Any) -> bytes:
    return json.dumps(valor, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _ler_json(dados: bytes) -> Any:
    def invalido(valor: str) -> None:
        raise ValueError(f"Número não finito no registro: {valor}")
    return json.loads(dados, parse_constant=invalido)


def _digest(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


def _interno(base: Path, relativo: str) -> Path:
    path = base / relativo
    if not path.resolve().is_relative_to(base.resolve()) or path.is_symlink():
        raise ValueError(f"Caminho fora da coleção de resultados: {relativo}")
    return path


def _atomico(path: Path, dados: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, nome = tempfile.mkstemp(prefix=".registro-", suffix=".tmp", dir=path.parent)
    temporario = Path(nome)
    try:
        with os.fdopen(fd, "wb") as arquivo:
            arquivo.write(dados)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        os.replace(temporario, path)
    finally:
        temporario.unlink(missing_ok=True)


@contextmanager
def _travar(base: Path) -> Iterator[None]:
    base.mkdir(parents=True, exist_ok=True)
    trava = _interno(base, ".registros.lock")
    # O sistema libera a trava ao encerrar o processo, inclusive após interrupção.
    # O arquivo permanece: removê-lo permitiria travas concorrentes em inodes distintos.
    with trava.open("a+b") as arquivo:
        if arquivo.tell() == 0:
            arquivo.write(b"0")
            arquivo.flush()
        limite = time.monotonic() + 30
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
            except OSError:
                if time.monotonic() >= limite:
                    raise TimeoutError(f"Coleção em uso: {base}") from None
                time.sleep(0.02)
        try:
            yield
        finally:
            arquivo.seek(0)
            if os.name == "nt":
                msvcrt.locking(arquivo.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(arquivo.fileno(), fcntl.LOCK_UN)


def _objeto(base: Path, valor: Any) -> str:
    dados = _json(valor)
    sha = _digest(dados)
    path = _interno(base, f"_compartilhados/{sha}.json.gz")
    if path.exists():
        if gzip.decompress(path.read_bytes()) != dados:
            raise ValueError(f"Objeto compartilhado adulterado: {path}")
    else:
        _atomico(path, gzip.compress(dados, mtime=0))
    return sha


def _carregar_objeto(base: Path, sha: str) -> Any:
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("Hash de objeto compartilhado inválido")
    dados = gzip.decompress(_interno(base, f"_compartilhados/{sha}.json.gz").read_bytes())
    if _digest(dados) != sha:
        raise ValueError("Hash divergente no objeto compartilhado")
    return _ler_json(dados)


def _compactar_solucao(solucao: dict) -> dict:
    compacta = copy.deepcopy(solucao)
    alocacoes = compacta.pop("alocacoes")
    colunas = sorted({nome for linha in alocacoes for nome in linha})
    if any(set(linha) != set(colunas) for linha in alocacoes):
        raise ValueError("Alocações com colunas inconsistentes")
    compacta["colunas"] = colunas
    compacta["linhas"] = [[linha[nome] for nome in colunas] for linha in alocacoes]
    return compacta


def _expandir_solucao(solucao: dict) -> dict:
    expandida = copy.deepcopy(solucao)
    colunas = expandida.pop("colunas")
    linhas = expandida.pop("linhas")
    if len(colunas) != len(set(colunas)) or any(len(x) != len(colunas) for x in linhas):
        raise ValueError("Grade compacta com dimensões inconsistentes")
    expandida["alocacoes"] = [dict(zip(colunas, linha)) for linha in linhas]
    return expandida


def metricas_trajetoria(registro: dict) -> dict:
    """Calcula antes do descarte as mesmas estatísticas usadas pelos pilotos.

    Os campos de remoções e pioras seguem as definições históricas. Para uma
    inicial incompleta, a pontuação anterior e o número inicial de faltantes
    também entram no cálculo; não se presume factibilidade da construção.
    """
    alns = registro.get("alns", {})
    if "trajetoria" not in alns:
        return copy.deepcopy(alns.get("metricas_trajetoria", {}))
    traj = alns["trajetoria"]
    n = len(traj.get("iteracoes", []))
    campos = ("fo_corrente", "n_aulas_inviaveis", "pontuacao_candidata", "aceito",
              "destroy_limit", "n_removidas", "n_inseridas")
    if any(len(traj.get(c, [])) != n for c in campos):
        raise ValueError("Trajetória incompleta: não é seguro descartar suas séries")
    faltantes = registro["antes"]["solucao"]["nao_alocadas"]
    penalidade = registro.get("parametros_alns", {}).get("penalidade_nao_alocada", 0)
    anteriores = [registro["antes"]["avaliacao"]["objetivo"] + penalidade * faltantes]
    anteriores.extend(fo + penalidade * falta for fo, falta in zip(
        traj.get("fo_corrente", []), traj.get("n_aulas_inviaveis", [])))
    pioras = [i for i in range(n * 4 // 5, n)
              if traj["pontuacao_candidata"][i] > anteriores[i]]
    return {
        "checkpoints": n,
        "remocoes_pedidas_media": statistics.mean(traj["destroy_limit"]) if n else None,
        "remocoes_efetivas_media": statistics.mean(traj["n_removidas"]) if n else None,
        "candidatas_incompletas": sum(
            antes + removidas - inseridas > 0
            for antes, removidas, inseridas in zip(
                [faltantes, *traj.get("n_aulas_inviaveis", [])[:-1]],
                traj.get("n_removidas", []), traj.get("n_inseridas", []))),
        "pioras_cauda": len(pioras),
        "pioras_aceitas_cauda": sum(traj["aceito"][i] for i in pioras),
    }


def _eventos(registro: dict) -> list[dict]:
    traj = registro.get("alns", {}).get("trajetoria", {})
    n = len(traj.get("iteracoes", []))
    for nome in ("fo_best_global", "best_hard_ok", "n_faltantes_best"):
        if len(traj.get(nome, [])) != n:
            raise ValueError("Trajetória sem identidade das incumbentes")
    antes = registro["antes"]
    anterior = (not antes["avaliacao"]["hard_ok"], antes["solucao"]["nao_alocadas"],
                antes["avaliacao"]["objetivo"])
    eventos = []
    for i, iteracao in enumerate(traj.get("iteracoes", [])):
        chave = (not traj["best_hard_ok"][i], traj["n_faltantes_best"][i],
                 traj["fo_best_global"][i])
        if chave < anterior:
            eventos.append({"iteracao": iteracao, "objetivo": chave[2],
                            "hard_ok": not chave[0], "nao_alocadas": chave[1]})
        anterior = chave
    return eventos


def _grupo(registro: dict) -> str:
    if registro.get("tipo") == "execucao_cplex":
        from timetable.experiments.cplex import grupo
        return grupo(registro)
    if registro.get("tipo") == "execucao_brkga":
        from timetable.experiments.brkga_registros import grupo
        return grupo(registro)
    config = registro.get("configuracao", {})
    ambiente = config.get("ambiente", {})
    identidade = {
        "tipo": registro["tipo"], "instancia": registro["instancia_sha256"],
        "parametros": registro.get("parametros_alns"),
        "pesos": config.get("pesos_soft"), "fontes": config.get("fontes_digest"),
        "modelo": registro["construcao"].get("modelo_sha256"),
        "inicial": registro["construcao"]["arquivo_sha256"],
        "python": ambiente.get("python_version"),
        "lock": ambiente.get("lock_sha256"),
        "pythonhashseed": registro.get("pythonhashseed"),
        "protocolo": registro.get("protocolo"),
    }
    if registro.get("problema") == "itc2007_cbctt":
        identidade["problema"] = "itc2007_cbctt"
        identidade["codigo"] = config.get("codigo")
    return _digest(_json(identidade))


def _ranking(registro: dict) -> tuple:
    depois = registro["depois"]
    concluida = registro.get("execucao_status") == "concluida"
    elegivel = bool(concluida and registro.get("orcamento", {}).get("orcamento_completo")
                    and depois["avaliacao"]["hard_ok"]
                    and depois["solucao"]["nao_alocadas"] == 0)
    return (not elegivel, not depois["avaliacao"]["hard_ok"],
            depois["solucao"]["nao_alocadas"],
            depois["avaliacao"]["objetivo"],
            not concluida, registro["run_id"])


def salvar_registro(path: Path | str, payload: dict, *, perfil: str = "compacto",
                    formato: int = 3) -> Path:
    """Novas execuções usam uma coleção única; formato 2 atende testes do legado."""
    if formato == 3:
        from timetable.experiments.colecao import salvar
        return salvar(path, payload, perfil)
    if formato != 2:
        raise ValueError("Formato de armazenamento desconhecido")
    return _salvar_v2(path, payload, perfil=perfil)


def _salvar_v2(path: Path | str, payload: dict, *, perfil: str = "compacto") -> Path:
    """Salva exclusivamente uma nova execução; nunca modifica o payload recebido."""
    if perfil not in {"compacto", "diagnostico"}:
        raise ValueError("Perfil deve ser compacto ou diagnostico")
    if payload.get("tipo") != "execucao_alns" or payload.get("versao") != 1:
        raise ValueError("O gravador exige um envelope canônico ALNS v1")
    _json(payload)  # Recusa números inválidos antes de criar arquivos.
    path = Path(path).absolute()
    base = path.parent.parent
    _interno(base, path.relative_to(base).as_posix())
    registro = copy.deepcopy(payload)
    registro["versao"] = VERSAO_REGISTRO
    metricas = metricas_trajetoria(payload)
    eventos = _eventos(payload)
    with _travar(base):
        if path.exists():
            raise FileExistsError(f"Registro já existe: {path}")
        refs = {nome: _objeto(base, registro.pop(nome))
                for nome in ("antes", "construcao", "parametros_alns")}
        config = registro.pop("configuracao")
        refs["configuracao"] = _objeto(base, {k: v for k, v in config.items()
                                            if k not in _DINAMICOS})
        registro["configuracao_execucao"] = {k: v for k, v in config.items()
                                           if k in _DINAMICOS}
        registro["depois"]["solucao"] = _compactar_solucao(registro["depois"]["solucao"])
        grupo = _grupo(payload)
        registro["_armazenamento"] = {"perfil": perfil, "compartilhados": refs,
                                      "grupo": grupo}
        registro["alns"]["metricas_trajetoria"] = metricas
        registro["alns"]["eventos_melhoria"] = eventos
        if perfil == "compacto":
            registro["alns"].pop("trajetoria", None)
            registro["depois"]["avaliacao"].pop("soft_detalhes", None)
            registro["comparacao"] = {k: v for k, v in registro["comparacao"].items()
                                      if k not in _DETALHES_COMPARACAO}
        campeao = _interno(base, f"_melhores/{grupo}.json.gz")
        anterior = _ler_json(gzip.decompress(campeao.read_bytes())) if campeao.exists() else None
        if anterior is None or _ranking(payload) < tuple(anterior["ranking"]):
            detalhes = {
                "run_id": payload["run_id"], "ranking": _ranking(payload),
                "registro": path.relative_to(base).as_posix(),
                "solucao_sha256": _digest(_json(payload["depois"]["solucao"])),
                "soft_detalhes": payload["depois"]["avaliacao"].get("soft_detalhes"),
                "comparacao": payload["comparacao"],
            }
            _atomico(campeao, gzip.compress(_json(detalhes), mtime=0))
        _atomico(path, _json(registro) + b"\n")
    return path


def _ler_bruto(path: Path) -> dict:
    if not path.exists():
        from timetable.experiments.colecao import ler_item
        base = path.parent.parent
        return ler_item(base, "registros", path.relative_to(base).as_posix())
    registro = _ler_json(path.read_bytes())
    if registro.get("tipo") != "referencia_execucao":
        return registro
    if registro.get("versao") != VERSAO_REGISTRO:
        raise ValueError("Versão de referência incompatível")
    base = path.parent.parent
    if registro.get("arquivo") != "registros.jsonl.gz":
        raise ValueError("Arquivo de registros consolidado inválido")
    chave = path.relative_to(base).as_posix()
    if registro.get("chave") != chave:
        raise ValueError("Referência foi deslocada para outra execução")
    encontrados = []
    with gzip.open(_interno(base, registro["arquivo"]), "rb") as arquivo:
        for linha in arquivo:
            item = _ler_json(linha)
            if item["caminho"] == chave:
                encontrados.append(item["registro"])
    if len(encontrados) != 1 or _digest(_json(encontrados[0])) != registro.get("sha256"):
        raise ValueError("Registro ausente, duplicado ou adulterado no consolidado")
    return encontrados[0]


def _detalhar(registro: dict, base: Path, grupo: str) -> None:
    if registro.get("problema") == "itc2007_cbctt":
        from timetable.experiments.itc import detalhar
        detalhar(registro)
        return
    if "soft_detalhes" in registro["depois"]["avaliacao"]:
        return
    if not isinstance(grupo, str) or not re.fullmatch(r"[0-9a-f]{64}", grupo):
        raise ValueError("Identidade do grupo comparável inválida")
    path = _interno(base, f"_melhores/{grupo}.json.gz")
    from timetable.experiments.colecao import NOME, ler_item
    if (base / NOME).exists() and not path.exists():
        try:
            campeao = ler_item(base, "melhores", grupo)
        except FileNotFoundError:
            campeao = None
    else:
        campeao = _ler_json(gzip.decompress(path.read_bytes())) if path.exists() else None
    if campeao is not None:
        if (campeao["run_id"] == registro["run_id"]
                and campeao["solucao_sha256"] == _digest(_json(registro["depois"]["solucao"]))
                and campeao.get("soft_detalhes") is not None):
            registro["depois"]["avaliacao"]["soft_detalhes"] = campeao["soft_detalhes"]
            registro["comparacao"] = campeao["comparacao"]
            return
    from timetable.experiments.artefatos import (
        assinatura_modelo_compativel, comparar_estados, restaurar_solucao, sha256_arquivo,
    )
    from timetable.problems.ufes.contexto import montar_contexto

    if not assinatura_modelo_compativel(registro["construcao"].get("modelo_sha256")):
        raise ValueError("Detalhes exigem fontes compatíveis com o modelo do registro")
    original = Path(registro["instancia"])
    candidatos = [original]
    for pasta in (base, *base.parents):
        if (pasta / "manifesto.json").is_file() or (pasta / "catalogo.json").is_file():
            candidatos.extend(pasta / relativo / original.name for relativo in (
                "fontes/data/instances/ufes", "fontes/data/instances"))
            manifesto = pasta / "manifesto.json"
            if manifesto.is_file():
                m = _ler_json(manifesto.read_bytes())
                if m.get("codigo", {}).get("tipo") == "revisao_git":
                    from timetable.experiments.revisoes import fontes_campanha
                    candidatos.append(fontes_campanha(pasta, m) /
                                      "data/instances/ufes" / original.name)
    instancia = next((p for p in candidatos if p.is_file()
                      and sha256_arquivo(p) == registro["instancia_sha256"]), None)
    if instancia is None:
        raise ValueError("Detalhes exigem a instância original validada pelo hash")
    config = registro["configuracao"]
    perfil = config.get("extra", {}).get("perfil_pesos") or {
        "arquivo": "pesos explícitos do registro", "pesos_soft": config["pesos_soft"]}
    if perfil["pesos_soft"] != config["pesos_soft"]:
        raise ValueError("Pesos do perfil divergem da configuração do registro")
    ctx = montar_contexto(instancia, perfil_pesos=perfil,
                          variante_janelas=config.get("cli_constants", {}).get(
                              "variante_janelas", "periodos_vagos"))
    for lado in ("antes", "depois"):
        solucao = restaurar_solucao(registro[lado]["solucao"], ctx)
        atual = _ler_json(_json(asdict(ctx.avaliador.avaliar(solucao))))
        gravada = registro[lado]["avaliacao"]
        for campo in ("objetivo", "soft_custos", "soft_penalidades", "hard_ok", "stats"):
            if atual[campo] != gravada[campo]:
                raise ValueError(f"Reavaliação difere do registro: {lado}.{campo}")
        registro[lado]["avaliacao"] = atual
    registro["comparacao"] = comparar_estados(registro["antes"], registro["depois"])


def ler_registro(path: Path | str, *, detalhar: bool = False) -> dict:
    """Lê v1, v2 e referências; detalhes extensos são reconstituídos sob demanda."""
    from timetable.experiments.catalogo import caminho_output

    path = caminho_output(path)
    registro = _ler_bruto(path)
    if registro.get('tipo') == 'execucao_cplex' and registro.get('versao') == 2:
        from .cplex_registros import ler
        return ler(path, registro, detalhar=detalhar)
    if registro.get("tipo") == "execucao_brkga" and registro.get("versao") == 2:
        from timetable.experiments.brkga_registros import ler
        return ler(path, registro, detalhar=detalhar)
    if registro.get("versao") != VERSAO_REGISTRO:
        return registro
    if registro.get("tipo") != "execucao_alns":
        raise ValueError("Tipo de registro v2 incompatível")
    base = path.parent.parent
    armazenamento = registro.pop("_armazenamento")
    colecao = armazenamento.get("formato") == "colecao_v3"
    for nome, sha in armazenamento["compartilhados"].items():
        if nome not in {"antes", "construcao", "parametros_alns", "configuracao"}:
            raise ValueError("Referência compartilhada desconhecida")
        if colecao:
            from timetable.experiments.colecao import ler_item
            registro[nome] = ler_item(base, "objetos", sha)
        else:
            registro[nome] = _carregar_objeto(base, sha)
    if colecao:
        registro["depois"]["solucao"] = ler_item(base, "solucoes", armazenamento["solucao"])
        if "inicial" in armazenamento:
            from timetable.experiments.colecao import restaurar_inicial
            restaurar_inicial(registro, ler_item(base, "objetos", armazenamento["inicial"]))
    registro["configuracao"].update(registro.pop("configuracao_execucao"))
    registro["depois"]["solucao"] = _expandir_solucao(registro["depois"]["solucao"])
    registro["versao"] = 1
    if detalhar:
        _detalhar(registro, base, armazenamento["grupo"])
    return registro


def listar_registros(base: Path | str) -> list[Path]:
    """Lista apenas execuções, omitindo metadados, objetos e fontes congeladas."""
    paths = []
    for path in sorted(Path(base).rglob("*.json")):
        if any(p.startswith("_") or p in {"fontes", ".git"}
               for p in path.relative_to(base).parts[:-1]):
            continue
        try:
            registro = _ler_json(path.read_bytes())
        except (ValueError, UnicodeDecodeError):
            continue
        if isinstance(registro, dict) and registro.get("tipo") in {
                "execucao_alns", "execucao_brkga", "execucao_cplex", "referencia_execucao"}:
            paths.append(path)
    from timetable.experiments.colecao import NOME, chaves
    for colecao in Path(base).rglob(NOME):
        paths.extend(_interno(colecao.parent, chave) for chave in chaves(colecao.parent))
    if len(paths) != len(set(paths)):
        raise ValueError("Execução duplicada entre coleção e arquivos individuais")
    return sorted(paths)


def registro_existe(path: Path | str) -> bool:
    path = Path(path).absolute()
    if path.exists():
        return True
    from timetable.experiments.colecao import NOME, chaves
    base = path.parent.parent
    return ((base / NOME).exists() and path.relative_to(base).as_posix() in chaves(base))


def _tabela(registros: list[dict]) -> bytes:
    linhas = []
    for r in registros:
        if r.get('tipo') == 'execucao_cplex':
            from .cplex import linha_csv
            linhas.append(linha_csv(r))
            continue
        if r.get("tipo") == "execucao_brkga":
            from timetable.experiments.brkga_registros import linha_csv
            linhas.append(linha_csv(r))
            continue
        av = r["depois"]["avaliacao"]
        linha = {"instancia": Path(r["instancia"]).stem, "run_id": r["run_id"],
                 "algoritmo": "alns", "grupo_comparavel": _grupo(r),
                 "seed_alns": r["seed_alns"],
                 "seed_construcao": r["construcao"]["seed"],
                 "fo": av["objetivo"], "hard_ok": av["hard_ok"],
                 "fo_inicial": r["antes"]["avaliacao"]["objetivo"],
                 "nao_alocadas": r["depois"]["solucao"]["nao_alocadas"],
                 "execucao_status": r.get("execucao_status")}
        linha.update({f"tempo_{k}_s": v for k, v in r.get("tempos_s", {}).items()})
        linha.update({k: v for k, v in r.get("orcamento", {}).items()
                      if not isinstance(v, (dict, list))})
        for campo in ("soft_custos", "soft_penalidades"):
            linha.update({f"{campo}_{nome}": valor for nome, valor in av.get(campo, {}).items()})
        linhas.append(linha)
    buffer = io.StringIO(newline="")
    if linhas:
        campos = list(dict.fromkeys(k for linha in linhas for k in linha))
        escritor = csv.DictWriter(buffer, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(linhas)
    return buffer.getvalue().encode("utf-8-sig")


def consolidar_registros(base: Path | str) -> Path:
    """Consolida uma coleção v2, sem converter nem reescrever registros históricos.

    ``base`` é a pasta imediatamente acima das instâncias (``outputs/execucoes``
    nos estudos). Escritas e consolidações usam a mesma trava. Interrupção entre
    a publicação do gzip e dos ponteiros é recuperável repetindo esta chamada.
    """
    base = Path(base).absolute()
    from timetable.experiments.colecao import NOME
    if (base / NOME).exists():
        # A coleção já é transacional e consolidada. Confere todos os vínculos.
        for path in listar_registros(base):
            ler_registro(path)
        return base / NOME
    with _travar(base):
        paths = listar_registros(base)
        compactos = []
        expandidos = []
        for path in paths:
            if path.parent.parent != base:
                raise ValueError("Consolide cada coleção no nível acima das instâncias")
            bruto = _ler_bruto(path)
            expandidos.append(ler_registro(path))
            if bruto.get("versao") == VERSAO_REGISTRO:
                compactos.append((path, bruto))
        destino = _interno(base, "registros.jsonl.gz")
        if compactos:
            dados = b"".join(_json({"caminho": p.relative_to(base).as_posix(), "registro": r})
                             + b"\n" for p, r in compactos)
            _atomico(destino, gzip.compress(dados, mtime=0))
            for path, registro in compactos:
                ponteiro = {"tipo": "referencia_execucao", "versao": VERSAO_REGISTRO,
                            "arquivo": destino.name, "chave": path.relative_to(base).as_posix(),
                            "sha256": _digest(_json(registro))}
                _atomico(path, _json(ponteiro) + b"\n")
        _atomico(_interno(base, "resultados.csv"), _tabela(expandidos))
    return destino
