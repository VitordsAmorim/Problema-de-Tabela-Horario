"""Campanha de referências MILP para o conjunto UFES, com retomada por registro."""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import tomllib
from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path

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
from timetable.experiments.iniciais import resolver_inicial
from timetable.experiments.milp_referencias import exportar_referencias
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


def montar_plano(args: argparse.Namespace) -> dict:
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
    nomes = args.instancias if args.instancias is not None else list(particoes)
    if len(set(nomes)) != len(nomes) or not set(nomes) <= fontes.keys():
        raise ValueError("Selecione nomes de instâncias distintos do protocolo UFES ou toy_UFES.")
    parametros, _ = carregar_config(config / "milp.toml")
    parametros = replace(parametros, tempo_max_s=args.tempo_max_s, threads=1, seed=args.seed,
                         gap_absoluto=0.0, gap_relativo=0.0)
    parametros.validar()
    entradas = {}
    tarefas = []
    for nome in nomes:
        entrada = fontes[nome]
        instancia = RAIZ / entrada["arquivo"]
        arquivo = f"{nome}.ctt" if nome == "toy_UFES" else f"{nome}.txt"
        sha = sha256_bytes(instancia.read_bytes())
        if (instancia != RAIZ / "data/instances/ufes" / arquivo
                or entrada["particao"] != particoes[nome] or sha != entrada["instancia_sha256"]
                or sha != protocolo["instancias"].get(nome, {}).get("sha256", sha)):
            raise ValueError(f"{nome}: arquivo, partição ou hash diverge do protocolo.")
        referencia = raiz_dados() / entrada["referencia_fixas"]
        _, identidade = carregar_grade(referencia, instancia, montar_contexto(instancia),
                                       seed=entrada["seed_construcao"])
        if identidade["sha256"] != entrada["referencia_sha256"]:
            raise ValueError(f"{nome}: hash da referência de fixações divergente.")
        entradas[nome] = entrada
        grupo = "teste_reservado" if particoes[nome] == "avaliacao_final" else particoes[nome]
        for solver in SOLVERS:
            tarefas.append({"id": f"{nome}_{solver}_seed{args.seed}", "instancia": nome,
                            "solver": solver, "seed_solver": args.seed, "grupo": grupo})
    return {"tipo": "referencias_exatas_ufes_v1", "papel": "referencia",
            "parametros": asdict(parametros), "inicio_mip": False, "entradas": entradas,
            "ambientes": {s: ambiente_solver(s) for s in SOLVERS}, "tarefas": tarefas,
            "pesos_sha256": pesos_sha}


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


def trabalhador(pasta: Path, tarefa_id: str, plano_sha: str) -> None:
    dados = (pasta / "manifesto.json").read_bytes()
    if sha256_bytes(dados) != plano_sha:
        raise ValueError("Manifesto alterado durante a campanha.")
    plano = json.loads(dados)
    codigo = codigo_em_execucao(RAIZ)
    if codigo != plano["codigo"]:
        raise ValueError("Revisão diferente da revisão congelada no manifesto.")
    tarefa = next(t for t in plano["tarefas"] if t["id"] == tarefa_id)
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
                 protocolo={"tipo": plano["tipo"], "papel": "referencia",
                            "plano_sha256": plano_sha, "tarefa_id": tarefa_id})


def despachar(pasta: Path, tarefa: dict, plano_sha: str) -> int:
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
                registro, _ = tentativas(pasta, tarefa, plano_sha)
                if not registro or not completo(registro):
                    print(f"{tarefa_id}: executando", flush=True)
                    retorno = despacho(pasta, tarefa, plano_sha)
                    registro, _ = tentativas(pasta, tarefa, plano_sha)
                    if retorno and not (registro and completo(registro)):
                        falhas[tarefa_id] = f"Processo retornou {retorno}"
                if registro:
                    tarefa["run_id"] = registro["run_id"]
                valido = bool(registro and completo(registro))
                if not valido:
                    falhas.setdefault(tarefa_id, registro["status"] if registro else "sem registro")
                depois = registro["depois"] if registro else None
                fo = depois["avaliacao"]["objetivo"] if depois else None
                registrar_tarefa(pasta, tarefa_id, valido=valido, factivel=fo is not None,
                                 fo=fo, estado="concluida" if valido else "falhou",
                                 motivo=falhas.get(tarefa_id), run_id=tarefa.get("run_id"))
                print(f"{tarefa_id}: {registro['status'] if registro else 'falhou'}, FO={fo}",
                      flush=True)
        finally:
            exportar_referencias(pasta, tarefas, falhas=falhas)
            encerrar_campanha(raiz, pasta, mover=False)
    return int(bool(falhas))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("acao", nargs="?", choices=("conferir", "executar"), default="executar")
    parser.add_argument("--tempo-max-s", type=float, default=3600.0,
                        help="Segundos de solver por instância (padrão: %(default)g).")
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
    plano = montar_plano(args)
    nome = f"referencia_milp_ufes_{args.tempo_max_s:g}s"
    if args.seed != 7:
        nome += f"_seed{args.seed}"
    if args.instancias:
        nome += "_" + sha256_bytes(serializar_json(args.instancias))[:10]
    pasta = resolver_campanha(raiz_dados(), nome_seguro(args.nome or nome), problema="ufes",
                              algoritmo="milp", finalidade="desempenho")
    print(f"{len(plano['entradas'])} instâncias, {len(plano['tarefas'])} execuções. "
          f"Limite de solver: {args.tempo_max_s:g} s. Saída: {pasta}", flush=True)
    if args.acao == "conferir":
        for nome, entrada in plano["entradas"].items():
            print(f"{nome}: {entrada['particao']}, referência {entrada['referencia_sha256']}")
        print("Entradas e solvers conferidos. A execução exige a revisão Git commitada.")
        return 0
    plano["codigo"] = codigo_em_execucao(RAIZ)
    return rodar(raiz_dados(), pasta, plano)
