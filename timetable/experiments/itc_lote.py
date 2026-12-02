"""Diagnóstico pareado de ALNS e BRKGA nas 21 instâncias oficiais UD2."""

import argparse
import csv
import io
import json
import math
import re
import shutil
import subprocess
import tempfile
import time
import tomllib
from pathlib import Path

from .armazenamento import nome_seguro
from .catalogo import caminho_grupo, encerrar_campanha, inventario, registrar_campanha
from .catalogo import registrar_tarefa as atualizar_catalogo
from .comparacao.protocolo import ambiente, identidade
from .itc_lote_metodos import executar_metodo, preparar_iniciais
from .itc_lote_validacao import (
    SHA256_FONTE_VALIDADOR,
    avaliar_execucao,
    compilar_validador,
    ler_referencias,
)
from .persistencia import escrever_atomico, serializar_json, sha256_bytes, travar_diretorio
from .registros import ler_registro, registro_existe
from .revisoes import identificar, raiz_dados

CONFIG = Path("config/itc2007/cb_ctt")
DADOS = Path("data/instances/itc2007/cb_ctt")
METODOS = ("alns", "brkga")
NOME_PADRAO = "diagnostico_21_180s"
CONCLUIDAS = {"aprovada", "sem_solucao"}
COM_RESULTADO = CONCLUIDAS | {"falha_validacao"}


def _instancias(raiz: Path) -> dict[str, str]:
    plano = tomllib.loads((raiz / CONFIG / "protocolo.toml").read_text(encoding="utf-8"))
    itens = [(n, grupo) for grupo in ("treino", "validacao", "avaliacao_final")
             for n in plano[grupo]]
    if sorted(n for n, _ in itens) != [f"comp{i:02}" for i in range(1, 22)]:
        raise ValueError("O diagnóstico exige as 21 entradas oficiais, cada uma em uma partição")
    manifesto = (raiz / DADOS / "MANIFESTO.md").read_text(encoding="utf-8")
    originais = dict(re.findall(r"^\| (comp\d+)\.ctt \|[^\n]*`([a-f0-9]{64})` \|$",
                                manifesto, re.MULTILINE))
    for n, _ in itens:
        if sha256_bytes((raiz / DADOS / f"{n}.ctt").read_bytes()) != originais.get(n):
            raise ValueError(f"Entrada {n} diverge dos bytes oficiais no manifesto")
    return dict(itens)


def conferir(raiz: Path) -> dict:
    """Conferência de entradas, referências e ferramentas, sem iniciar buscas."""
    from timetable.solver.brkga import compilar_api

    particoes = _instancias(raiz)
    arquivos = {n: raiz / DADOS / f"{n}.ctt" for n in particoes}
    refs = raiz / CONFIG / "referencias_publicadas.json"
    referencias = ler_referencias(refs, arquivos)
    maquina = ambiente()
    if maquina["python"] != "3.11.9" or maquina["pythonhashseed"] != "0":
        raise ValueError("Use a .venv Python 3.11.9 e PYTHONHASHSEED=0")
    compilador = shutil.which("g++")
    if not compilador:
        raise RuntimeError("Validador ITC e API BRKGA exigem g++ no PATH")
    fonte = raiz / "tests/fixtures/itc2007/validator.cc"
    if sha256_bytes(fonte.read_bytes()) != SHA256_FONTE_VALIDADOR:
        raise ValueError("O hash da fonte do validador oficial diverge")
    versao = subprocess.check_output([compilador, "--version"], text=True).splitlines()[0]
    compilacao = None
    if (compilar_api.DESTINO / "compilacao.json").exists():
        compilacao = compilar_api.conferir_binario()[1]
    return {
        "instancias": particoes, "metodos": list(METODOS),
        "tempo_s": 180.0, "tarefas_por_semente": len(METODOS) * len(arquivos),
        "otimos_de_referencia": {n: r["otimo_referencia"] for n, r in referencias.items()
                                 if r["otimo_referencia"] is not None},
        "ambiente": maquina, "compilacao_api": compilacao, "g++": versao,
        "validador_fonte_sha256": SHA256_FONTE_VALIDADOR,
        "instancias_sha256": {n: sha256_bytes(p.read_bytes()) for n, p in arquivos.items()},
        "perfis_sha256": {n: sha256_bytes((raiz / CONFIG / n).read_bytes()) for n in (
            "protocolo.toml", "experimento.toml", "brkga.toml", refs.name)},
    }


def _tarefas(particoes: dict, sementes: tuple[int, ...], limite: float) -> list[dict]:
    linhas = []
    for s, seed in enumerate(sementes):
        for i, (instancia, particao) in enumerate(particoes.items()):
            for metodo in (METODOS if (i + s) % 2 == 0 else reversed(METODOS)):
                linhas.append({
                    "instancia": instancia, "particao": particao, "metodo": metodo,
                    "semente": seed, "limite_s": limite, "estado": "pendente", "erro": "",
                })
    return linhas


def _csv(controle: Path, linhas: list[dict]) -> None:
    campos = dict.fromkeys(["instancia", "particao", "metodo", "semente", "limite_s", "estado",
                            "fo", "tempo_total_s", "tempo_primeira_melhor_s",
                            "tempo_primeiro_otimo_s", "status_validacao", "erro"])
    for linha in linhas:
        campos.update(dict.fromkeys(linha))
    texto = io.StringIO(newline="")
    writer = csv.DictWriter(texto, fieldnames=list(campos), delimiter=";")
    writer.writeheader()
    writer.writerows(linhas)
    escrever_atomico(controle / "execucoes.csv", texto.getvalue().encode("utf-8-sig"))


def _pasta_tarefa(pastas: dict[str, Path], linha: dict) -> Path:
    return pastas[linha["metodo"]] / "tarefas" / linha["instancia"] / f"seed{linha['semente']}"


def _evidencias(tentativa: Path, iniciais: Path | None, busca: Path | None = None) -> dict:
    provas = {"execucao": inventario(tentativa)}
    if busca is not None and busca != tentativa:
        provas["busca"] = inventario(busca)
    if iniciais is not None:
        provas["inicial"] = inventario(iniciais)
    return provas


def _recuperar(pasta: Path, linha: dict, plano_sha: str, iniciais: Path | None) -> Path | None:
    caminho = pasta / "recibo.json"
    ultimas = sorted((p for p in pasta.glob("t*.json") if p.stem[1:].isdigit()),
                     key=lambda p: int(p.stem[1:]))
    if not ultimas and not caminho.exists():
        return None
    if not ultimas:
        raise ValueError(f"Recibo sem a tentativa correspondente: {pasta}")
    ultimo = ultimas[-1]
    conteudo = ultimo.read_bytes()
    recibo = json.loads(conteudo)
    if (recibo["plano"] != plano_sha or identidade(recibo["dados"]) != recibo["sha256"]
            or recibo["dados"]["tentativa"] != ultimo.stem
            or any(recibo["dados"]["linha"][k] != linha[k]
                   for k in ("instancia", "metodo", "semente", "particao", "limite_s"))):
        raise ValueError(f"Recibo incompatível ou adulterado: {ultimo}")
    copia = caminho.read_bytes() if caminho.exists() else None
    if copia is not None and copia != conteudo:
        # Após uma queda entre as escritas, a cópia pode apontar para o último erro técnico.
        if len(ultimas) < 2 or copia != ultimas[-2].read_bytes() or (
                json.loads(copia)["dados"]["linha"]["estado"] in COM_RESULTADO):
            raise ValueError(f"Recibos divergentes: {caminho}")
    dados = recibo["dados"]
    origem = dados.get("tentativa_busca")
    busca = pasta / nome_seguro(origem) if origem else None
    if busca is not None or dados["linha"]["estado"] in COM_RESULTADO:
        tentativa = pasta / nome_seguro(dados["tentativa"])
        if (not tentativa.is_dir() or (busca is not None and not busca.is_dir())
                or dados["evidencias"] != _evidencias(tentativa, iniciais, busca)):
            raise ValueError(f"Hash das evidências diverge do recibo: {pasta}")
    if copia != conteudo:
        escrever_atomico(caminho, conteudo)
    linha.update(dados["linha"])
    return busca


def _executar_tarefa(raiz: Path, pasta: Path, linha: dict, plano: dict,
                     iniciais: Path | None, validador: Path, referencias: dict) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    anteriores = sorted((p for p in pasta.glob("t[0-9]*") if p.is_dir() and p.name[1:].isdigit()),
                        key=lambda p: int(p.name[1:]))
    numero = int(anteriores[-1].name[1:]) + 1 if anteriores else 1
    tentativa = pasta / f"t{numero}"
    instancia = raiz / DADOS / (linha["instancia"] + ".ctt")
    relativo = Path("resultados") / instancia.stem / f"seed{linha['semente']}.json"
    atestada = _recuperar(pasta, linha.copy(), identidade(plano), iniciais) if anteriores else None
    busca = None
    # Sem recibo, a persistência canônica ainda pode ter publicado o resultado antes da queda.
    for anterior in ([atestada] if atestada else anteriores):
        if not registro_existe(anterior / relativo):
            if atestada:
                raise ValueError(f"Registro da busca atestada ausente: {anterior / relativo}")
            continue
        salvo = ler_registro(anterior / relativo)
        if salvo["execucao_status"] == "interrompida":
            continue
        if salvo["execucao_status"] != "concluida" or not salvo["orcamento"]["orcamento_completo"]:
            raise ValueError(f"Estado incompatível com a busca temporal: {anterior / relativo}")
        if busca is not None:
            raise ValueError(f"Duas buscas concluídas para a mesma tarefa: {pasta}")
        busca = anterior
    tentativa.mkdir()
    origem = busca if busca is not None else tentativa
    seed_ini = plano["seed_construcao"]
    inicio = time.perf_counter()
    linha["erro"] = ""
    try:
        manifesto = (preparar_iniciais(raiz, iniciais, {instancia.stem: instancia},
                                       seed_ini, plano["codigo"]) if iniciais else None)
        registro, grade = executar_metodo(
            linha["metodo"], instancia, manifesto, linha["semente"], seed_ini,
            linha["limite_s"], plano["codigo"], origem)
        if registro["execucao_status"] == "interrompida":
            raise KeyboardInterrupt
        busca = origem
        linha["registro"] = (busca / relativo).relative_to(raiz).as_posix()
        linha["grade"] = grade.relative_to(raiz).as_posix() if grade else None
        linha["log_validador"] = (tentativa / "validador.log").relative_to(raiz).as_posix()
        linha.update(avaliar_execucao(registro, instancia, grade, validador, referencias,
                                     tentativa / "validador.log"))
        linha["estado"] = {"certificada": "aprovada", "sem_solucao": "sem_solucao",
                           "invalida": "falha_validacao",
                           "erro_tecnico": "erro"}[linha["status_validacao"]]
        linha["erro"] = linha.get("erro_validacao") or ""
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        linha.update(estado="erro", erro=f"{type(exc).__name__}: {exc}")
        if "log_validador" in linha:
            linha["status_validacao"] = "erro_tecnico"
        if busca is None and registro_existe(origem / relativo):
            # A exportação da grade pode falhar após a gravação canônica do solver.
            busca = origem
    linha["tempo_parede_tarefa_s"] = time.perf_counter() - inicio
    if identificar(raiz) != plano["codigo"]:
        raise ValueError("O checkout mudou durante o diagnóstico")
    prova_inicial = iniciais if iniciais is not None and iniciais.exists() else None
    dados = {"tentativa": tentativa.name, "tentativa_busca": busca.name if busca else None,
             "linha": linha, "evidencias": _evidencias(tentativa, prova_inicial, busca)}
    recibo = {"plano": identidade(plano), "dados": dados, "sha256": identidade(dados)}
    # Arquivo por tentativa conserva também as falhas anteriores; o recibo aponta a última.
    escrever_atomico(pasta / (tentativa.name + ".json"), serializar_json(recibo))
    escrever_atomico(pasta / "recibo.json", serializar_json(recibo))


def _validar_pedido(nome: str, sementes: tuple[int, ...], tempo_s: float,
                    seed_construcao: int) -> None:
    nome_seguro(nome)
    if (not math.isfinite(tempo_s) or tempo_s <= 0 or not sementes
            or len(set(sementes)) != len(sementes)
            or any(type(s) is not int or not 0 < s < 2**32 for s in sementes)
            or type(seed_construcao) is not int or seed_construcao < 0):
        raise ValueError("Informe tempo positivo e sementes válidas e distintas")


def executar(raiz: Path, nome: str, *, sementes: tuple[int, ...] = (7,),
             tempo_s: float = 180, seed_construcao: int = 42) -> Path:
    """Executa ou retoma a matriz. Somente recibos completos e íntegros são reutilizados."""
    from timetable.solver.brkga import compilar_api

    raiz = raiz.resolve()
    if raiz != raiz_dados().resolve():
        raise ValueError("O diretório de dados precisa coincidir com o checkout da campanha")
    _validar_pedido(nome, sementes, tempo_s, seed_construcao)
    codigo = identificar(raiz)
    plano = conferir(raiz)
    if plano["compilacao_api"] is None:
        with travar_diretorio(compilar_api.DESTINO):
            if not (compilar_api.DESTINO / "compilacao.json").exists():
                compilar_api.compilar()
            plano["compilacao_api"] = compilar_api.conferir_binario()[1]
    plano.update(tipo="diagnostico_itc_21", nome=nome, codigo=codigo, tempo_s=float(tempo_s),
                 sementes=list(sementes), seed_construcao=seed_construcao)
    particoes = plano["instancias"]
    arquivos = {n: raiz / DADOS / f"{n}.ctt" for n in particoes}
    referencias = ler_referencias(raiz / CONFIG / "referencias_publicadas.json", arquivos)
    tarefas_previstas = _tarefas(particoes, sementes, tempo_s)
    linhas = [t.copy() for t in tarefas_previstas]
    pastas = {m: caminho_grupo(raiz, "itc", m) / "campanhas" / nome for m in METODOS}
    controle = pastas["alns"]
    plano_sha = identidade(plano)
    with travar_diretorio(controle), tempfile.TemporaryDirectory() as tmp:
        for metodo, pasta in pastas.items():
            if pasta.exists() and not (pasta / "catalogo.json").exists() and any(
                    p.name != ".registros.lock" for p in pasta.iterdir()):
                raise ValueError(f"Destino já contém material de outra coleta: {pasta}")
            tarefas = [{"id": f"{t['instancia']}_s{t['semente']}", "instancia": t["instancia"]}
                       for t in linhas if t["metodo"] == metodo]
            registrar_campanha(pasta, problema="itc", algoritmo=metodo, finalidade="diagnostico",
                               tarefas=tarefas, metadados={"plano_sha256": plano_sha})
        plano_path = controle / "plano.json"
        if plano_path.exists() and json.loads(plano_path.read_bytes()) != plano:
            raise ValueError("Plano divergente da campanha existente")
        escrever_atomico(plano_path, serializar_json(plano))
        for linha in linhas:
            inicial = (controle / "iniciais" / linha["instancia"]
                       if linha["metodo"] == "alns" else None)
            _recuperar(_pasta_tarefa(pastas, linha), linha, plano_sha, inicial)
        _csv(controle, linhas)
        validador = compilar_validador(raiz, Path(tmp))
        for i, linha in enumerate(linhas, 1):
            metodo, n = linha["metodo"], linha["instancia"]
            if linha["estado"] not in COM_RESULTADO:
                linha = tarefas_previstas[i - 1].copy()
                linhas[i - 1] = linha
                print(f"[{i}/{len(linhas)}] {n} {metodo.upper()} semente {linha['semente']}",
                      flush=True)
                inicial = controle / "iniciais" / n if metodo == "alns" else None
                _executar_tarefa(raiz, _pasta_tarefa(pastas, linha), linha, plano, inicial,
                                 validador, referencias)
                print(f"  {linha['estado']}  FO={linha.get('fo')}  {linha['erro']}", flush=True)
                _csv(controle, linhas)
            valida = linha["estado"] in CONCLUIDAS
            atualizar_catalogo(pastas[metodo], f"{n}_s{linha['semente']}",
                               estado="concluida" if valida else "falhou", valido=valida,
                               factivel=linha["estado"] == "aprovada", fo=linha.get("fo"),
                               motivo=linha["erro"])
        for pasta in pastas.values():
            encerrar_campanha(raiz, pasta, mover=False)
    return controle


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("acao", choices=("conferir", "executar"))
    ap.add_argument("--nome", default=NOME_PADRAO)
    ap.add_argument("--sementes", nargs="+", type=int, default=[7])
    args = ap.parse_args()
    raiz = Path(__file__).resolve().parents[2]
    if args.acao == "conferir":
        _validar_pedido(args.nome, tuple(args.sementes), 180, 42)
        plano = conferir(raiz)
        identificar(raiz)
        with tempfile.TemporaryDirectory() as tmp:
            compilar_validador(raiz, Path(tmp))
        compilar = "verificada" if plano["compilacao_api"] else "será compilada antes da busca"
        total = plano["tarefas_por_semente"] * len(args.sementes)
        print(f"{len(plano['instancias'])} instâncias, {total} execuções de 180 s. "
              f"BRKGA API C++: {compilar}. g++: {plano['g++']}.")
        print("Ótimos estabelecidos pelas referências locais:",
              len(plano["otimos_de_referencia"]))
        return
    controle = executar(raiz, args.nome, sementes=tuple(args.sementes))
    with (controle / "execucoes.csv").open(encoding="utf-8-sig", newline="") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    aprovadas = sum(linha["estado"] == "aprovada" for linha in linhas)
    print(f"{aprovadas}/{len(linhas)} grades aprovadas pelo validador. "
          f"{controle / 'execucoes.csv'}")
    if aprovadas != len(linhas):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
