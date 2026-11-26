"""Campanha de referências MILP para o conjunto UFES, com retomada por registro."""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
import tomllib
from collections.abc import Callable
from dataclasses import asdict, replace
from multiprocessing.connection import Connection
from pathlib import Path

from timetable.experiments import milp_complementar
from timetable.experiments.armazenamento import nome_seguro
from timetable.experiments.catalogo import (
    encerrar_campanha,
    reabrir_campanha,
    registrar_campanha,
    registrar_tarefa,
    resolver_campanha,
)
from timetable.experiments.cplex import SOLVERS, carregar_grade, executar
from timetable.experiments.cplex_cli import ambiente_solver, carregar_config
from timetable.experiments.execucao_dedicada import impedir_suspensao
from timetable.experiments.iniciais import resolver_inicial
from timetable.experiments.milp_referencias import exportar_referencias
from timetable.experiments.milp_supervisao import PrazoExcedido, RelogioResolucao, supervisionar
from timetable.experiments.persistencia import (
    escrever_atomico,
    serializar_json,
    sha256_bytes,
    travar_diretorio,
)
from timetable.experiments.registros import ler_registro, registro_existe
from timetable.experiments.revisoes import codigo_em_execucao, raiz_dados, relancar
from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.cplex.ufes.busca import ParametrosCPLEX

RAIZ = Path(__file__).resolve().parents[2]
SCRIPT = "scripts/experimentos/referencias_exatas_ufes.py"


def _tempo_maximo(args: argparse.Namespace) -> float:
    if args.tempo_max_s is not None:
        return args.tempo_max_s
    return milp_complementar.LIMITE_S if getattr(args, "complementar", False) else 3600.0


def montar_plano(args: argparse.Namespace, *, conferir_matrizes: bool = True) -> dict:
    config = RAIZ / "config/ufes"
    protocolo = tomllib.loads((config / "protocolo.toml").read_text(encoding="utf-8"))
    particoes = {
        "toy_UFES": "toy", **dict.fromkeys(protocolo["treino"], "treino"),
        **dict.fromkeys(protocolo["avaliacao_final"], "avaliacao_final"),
    }
    mapa = json.loads((config / "milp_referencias.json").read_bytes())
    fontes = mapa["instancias"]
    pesos_sha = sha256_bytes((config / "pesos_soft.toml").read_bytes())
    if pesos_sha != mapa["pesos_sha256"]:
        raise ValueError("Pesos UFES divergentes do mapa de referências.")
    if set(fontes) != set(particoes):
        raise ValueError("O mapa de referências deve cobrir a Toy e todo o protocolo UFES.")
    complementar = getattr(args, "complementar", False)
    parametros, _ = carregar_config(config / "milp.toml")
    parametros = replace(parametros, tempo_max_s=float(_tempo_maximo(args)), threads=1,
                         seed=args.seed, gap_absoluto=0.0, gap_relativo=0.0)
    parametros.validar()
    extras = {}
    if complementar:
        if args.instancias is not None or getattr(args, "nome", None) not in (
            None, milp_complementar.NOME_CAMPANHA
        ):
            raise ValueError("O modo complementar usa os pares e o destino do protocolo.")
        pares, ambientes, origem = milp_complementar.carregar_complemento(
            config, mapa, asdict(parametros)
        )
        extras = {"tipo": "tempo_ate_otimo_ufes_v1", "papel": "tempo_ate_otimo", "origem": origem}
    else:
        nomes = args.instancias if args.instancias is not None else list(particoes)
        if len(set(nomes)) != len(nomes) or not set(nomes) <= fontes.keys():
            raise ValueError("Selecione instâncias distintas do protocolo UFES ou toy_UFES.")
        pares = {(nome, solver): {} for nome in nomes for solver in SOLVERS}
        ambientes = {s: ambiente_solver(s) for s in SOLVERS}
    entradas = {}
    tarefas = []
    for (nome, solver), alvo in pares.items():
        grupo = "teste_reservado" if particoes[nome] == "avaliacao_final" else particoes[nome]
        tarefas.append({"id": f"{nome}_{solver}_seed{args.seed}", "instancia": nome,
                        "solver": solver, "seed_solver": args.seed, "grupo": grupo, **alvo})
        if nome in entradas:
            continue
        entrada = fontes[nome]
        instancia = RAIZ / entrada["arquivo"]
        arquivo = f"{nome}.ctt" if nome == "toy_UFES" else f"{nome}.txt"
        sha = sha256_bytes(instancia.read_bytes())
        if (instancia != RAIZ / "data/instances/ufes" / arquivo
                or entrada["particao"] != particoes[nome] or sha != entrada["instancia_sha256"]
                or sha != protocolo["instancias"].get(nome, {}).get("sha256", sha)):
            raise ValueError(f"{nome}: arquivo, partição ou hash diverge do protocolo.")
        referencia = raiz_dados() / entrada["referencia_fixas"]
        contexto = montar_contexto(instancia)
        grade, identidade = carregar_grade(referencia, instancia, contexto,
                                           seed=entrada["seed_construcao"])
        if identidade["sha256"] != entrada["referencia_sha256"]:
            raise ValueError(f"{nome}: hash da referência de fixações divergente.")
        if complementar and conferir_matrizes:
            milp_complementar.conferir_matriz(nome, contexto, grade, alvo)
        entradas[nome] = entrada
    return {"tipo": "referencias_exatas_ufes_v1", "papel": "referencia",
            "parametros": asdict(parametros), "inicio_mip": False, "entradas": entradas,
            "ambientes": ambientes, "tarefas": tarefas, "pesos_sha256": pesos_sha, **extras}


def completo(registro: dict) -> bool:
    return (registro["execucao_status"] == "concluida"
            and registro["orcamento"]["orcamento_completo"] is True)


def tentativas(pasta: Path, tarefa: dict, plano_sha: str) -> tuple[dict | None, str]:
    """Recupera inclusive a transação salva antes de uma interrupção do controlador."""
    ultimo = None
    numero = 1
    base = f'{tarefa["solver"]}_seed{tarefa["seed_solver"]}'
    while True:
        run_id = base if numero == 1 else f"{base}_tentativa{numero}"
        caminho = pasta / "resultados" / tarefa["instancia"] / f"{run_id}.json"
        if not registro_existe(caminho):
            return ultimo, run_id
        ultimo = ler_registro(caminho)
        if (ultimo["protocolo"].get("plano_sha256") != plano_sha
                or ultimo["protocolo"].get("tarefa_id") != tarefa["id"]):
            raise ValueError(f"Registro incompatível com o plano ou a tarefa: {caminho}")
        if completo(ultimo):
            return ultimo, run_id
        numero += 1


def trabalhador(pasta: Path, tarefa_id: str, plano_sha: str,
                emissor: Connection | None = None) -> None:
    dados = (pasta / "manifesto.json").read_bytes()
    if sha256_bytes(dados) != plano_sha:
        raise ValueError("Manifesto alterado durante a campanha.")
    plano = json.loads(dados)
    codigo = codigo_em_execucao(RAIZ)
    if codigo != plano["codigo"]:
        raise ValueError("Revisão diferente da revisão congelada no manifesto.")
    tarefa = next(t for t in plano["tarefas"] if t["id"] == tarefa_id)
    if "fo_alvo" in tarefa and emissor is None:
        raise ValueError("A campanha complementar exige supervisão do prazo.")
    entrada = plano["entradas"][tarefa["instancia"]]
    # Outra invocação pode ter encontrado um worker sobrevivente à queda do controlador.
    with travar_diretorio(pasta / "resultados"):
        ultimo, run_id = tentativas(pasta, tarefa, plano_sha)
        if ultimo and completo(ultimo):
            return
        instancia = RAIZ / entrada["arquivo"]
        referencia = raiz_dados() / entrada["referencia_fixas"]
        sha_referencia = sha256_bytes(resolver_inicial(referencia).read_bytes())
        if (sha256_bytes(instancia.read_bytes()) != entrada["instancia_sha256"]
                or sha_referencia != entrada["referencia_sha256"]):
            raise ValueError("Instância ou referência de fixações mudou desde a conferência.")
        executar(instancia, parametros=ParametrosCPLEX(**plano["parametros"]),
                 codigo=codigo, destino=pasta / "resultados", run_id=run_id,
                 referencia=referencia, solver=tarefa["solver"],
                 relogio=(RelogioResolucao(emissor, plano["parametros"]["tempo_max_s"])
                          if emissor is not None else None),
                 protocolo={"tipo": plano["tipo"], "papel": plano["papel"],
                            "plano_sha256": plano_sha, "tarefa_id": tarefa_id})


def despachar(pasta: Path, tarefa: dict, plano_sha: str) -> int:
    if "fo_alvo" in tarefa:
        limite_s = json.loads((pasta / "manifesto.json").read_bytes())["parametros"]["tempo_max_s"]
        with impedir_suspensao():
            return supervisionar(trabalhador, (pasta, tarefa["id"], plano_sha), limite_s)
    return subprocess.run(
        [sys.executable, "-B", str(RAIZ / SCRIPT), "--worker",
         str(pasta), tarefa["id"], plano_sha], cwd=RAIZ,
    ).returncode


def rodar(raiz: Path, pasta: Path, plano: dict,
          despacho: Callable[[Path, dict, str], int] = despachar) -> int:
    """O mesmo plano reaproveita execuções completas e retenta apenas as demais."""
    if pasta.resolve() != pasta.absolute():
        raise ValueError(f"Destino de campanha redirecionado: {pasta}")
    dados = serializar_json(plano)
    plano_sha = sha256_bytes(dados)
    tarefas = [dict(t) for t in plano["tarefas"]]
    with travar_diretorio(pasta):
        arquivo = pasta / "manifesto.json"
        if arquivo.exists() and arquivo.read_bytes() != dados:
            raise ValueError("Campanha existente com outro protocolo, ambiente ou commit.")
        if not arquivo.exists() and any(
            p.name not in {".registros.lock"} for p in pasta.iterdir()
        ):
            raise ValueError(f"Campanha preexistente sem manifesto compatível: {pasta}")
        if not arquivo.exists():
            escrever_atomico(arquivo, dados)
        registrar_campanha(pasta, problema="ufes", algoritmo="milp", finalidade="desempenho",
                           tarefas=tarefas, metadados={"plano_sha256": plano_sha})
        estado = json.loads((pasta / "estado.json").read_bytes())
        if estado["estado"] == "parcial":
            reabrir_campanha(raiz, pasta)
        falhas = {}
        try:
            for tarefa in tarefas:
                tarefa_id = tarefa["id"]
                medicao_falha = {}
                registro, run_id = tentativas(pasta, tarefa, plano_sha)
                if not registro or not completo(registro):
                    tarefa["run_id"] = run_id
                    print(f"{tarefa_id}: executando", flush=True)
                    try:
                        retorno = despacho(pasta, tarefa, plano_sha)
                    except PrazoExcedido as exc:
                        falhas[tarefa_id] = str(exc)
                        medicao_falha["tempo_parede_supervisionado_s"] = exc.decorrido_s
                        arquivo = pasta / "supervisao" / f"{tarefa_id}_{time.time_ns()}.json"
                        escrever_atomico(arquivo, serializar_json({
                            "tarefa_id": tarefa_id, "plano_sha256": plano_sha,
                            "limite_s": exc.limite_s, "decorrido_s": exc.decorrido_s,
                            "motivo": str(exc),
                        }))
                        retorno = 1
                    registro, _ = tentativas(pasta, tarefa, plano_sha)
                    if registro and registro["run_id"] != run_id and not completo(registro):
                        registro = None
                    if retorno and not (registro and completo(registro)):
                        falhas.setdefault(tarefa_id, f"Processo retornou {retorno}")
                if registro:
                    tarefa["run_id"] = registro["run_id"]
                valido = bool(registro and completo(registro))
                if not valido:
                    falhas.setdefault(tarefa_id, registro["status"] if registro else "sem registro")
                depois = registro["depois"] if registro else None
                fo = depois["avaliacao"]["objetivo"] if depois else None
                registrar_tarefa(pasta, tarefa_id, valido=valido, factivel=fo is not None,
                                 fo=fo, estado="concluida" if valido else "falhou",
                                 motivo=falhas.get(tarefa_id), run_id=tarefa.get("run_id"),
                                 **medicao_falha)
                print(f"{tarefa_id}: {registro['status'] if registro else 'falhou'}, FO={fo}",
                      flush=True)
        finally:
            exportar_referencias(pasta, tarefas, falhas=falhas)
            encerrar_campanha(raiz, pasta, mover=False)
    return int(bool(falhas))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("acao", nargs="?", choices=("conferir", "executar"), default="executar")
    parser.add_argument("--complementar", action="store_true",
                        help="Mede o tempo até o ótimo nos 14 pares pendentes da referência.")
    parser.add_argument("--tempo-max-s", type=float,
                        help="Segundos de solver por instância (3600 na referência, 10800 no "
                             "protocolo complementar).")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--nome", help="Nome da campanha local.")
    parser.add_argument("--instancias", nargs="+", help="Subconjunto explícito do protocolo.")
    parser.add_argument("--worker", nargs=3, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if (platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0"
            or Path(sys.prefix).resolve() != (raiz_dados() / ".venv").resolve()):
        parser.error("Use o BAT com a .venv Python 3.11.9 da raiz.")
    if args.worker:
        pasta, tarefa_id, plano_sha = args.worker
        trabalhador(Path(pasta), tarefa_id, plano_sha)
        return 0
    if args.acao == "executar":
        retorno = relancar(RAIZ, [SCRIPT, *sys.argv[1:]], preservar=True)
        if retorno is not None:
            return retorno
    tempo = _tempo_maximo(args)
    nome = (milp_complementar.NOME_CAMPANHA if args.complementar
            else f"referencia_milp_ufes_{tempo:g}s")
    if args.seed != 7:
        nome += f"_seed{args.seed}"
    if args.instancias:
        nome += "_" + sha256_bytes(serializar_json(args.instancias))[:10]
    pasta = resolver_campanha(raiz_dados(), nome_seguro(args.nome or nome), problema="ufes",
                              algoritmo="milp", finalidade="desempenho")
    # Na retomada, rodar exige o mesmo manifesto, inclusive revisão, ambiente e alvos.
    plano = montar_plano(args, conferir_matrizes=(
        args.acao == "conferir" or not (pasta / "manifesto.json").exists()
    ))
    print(f"{len(plano['entradas'])} instâncias, {len(plano['tarefas'])} execuções. "
          f"Limite de solver: {tempo:g} s. Saída: {pasta}", flush=True)
    if args.acao == "conferir":
        for nome, entrada in plano["entradas"].items():
            print(f"{nome}: {entrada['particao']}, referência {entrada['referencia_sha256']}")
        if args.complementar:
            for tarefa in plano["tarefas"]:
                fo = tarefa["fo_1h"]
                anterior = "sem incumbente" if fo is None else f"{fo:g}"
                print(f"{tarefa['instancia']} {tarefa['solver']}: FO 1 h = {anterior}, "
                      f"ótimo certificado = {tarefa['fo_alvo']:g}")
        print("Entradas e solvers conferidos. A execução exige a revisão Git commitada.")
        return 0
    plano["codigo"] = codigo_em_execucao(RAIZ)
    return rodar(raiz_dados(), pasta, plano)
