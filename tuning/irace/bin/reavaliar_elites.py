"""Reavalia elites e referência no treino, com sementes novas e protocolo do racing.

--preparar congela um plano sem executar ALNS. --executar retoma apenas tarefas
sem registro; --resumir atualiza os derivados. Não reconstrói iniciais.
Novos planos usam 15 sementes por instância de treino, comuns às elites e referência.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import os
import subprocess
import sys
from importlib.metadata import distributions
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import piloto_parametros as piloto
from smoke_test import ler_parametros

RAIZ = piloto.RAIZ
SEMENTES_PADRAO = 15
CENARIOS = {"alns_reativo_740", "alns_reativo_740_4inst", "alns_reativo_1480"}


def ler_json(path: Path) -> dict:
    from timetable.experiments.fechamento import ler

    return ler(path)


def conferir_hashes(raiz: Path, hashes: dict) -> None:
    for relativo, esperado in hashes.items():
        if piloto.sha256_arquivo(raiz / relativo) != esperado:
            raise ValueError(f"Arquivo diverge do racing: {raiz / relativo}")


def conferir_campanha(rodada: Path) -> dict:
    campanha = rodada.parent.parent if rodada.name.startswith("tentativa_") else rodada.parent
    manifesto = ler_json(campanha / "manifesto.json")
    registro = ler_json(rodada / "rodada.json")
    resultado = ler_json(rodada / "resultado_irace.json")
    if ler_json(rodada / "execucao.json")["estado"] != "concluida":
        raise ValueError("O racing precisa estar concluído.")
    if registro["manifesto_sha256"] != piloto.sha256_arquivo(campanha / "manifesto.json"):
        raise ValueError("Manifesto do racing alterado.")
    if resultado["rdata_sha256"] != piloto.sha256_arquivo(rodada / "irace.Rdata"):
        raise ValueError("Rdata diverge do resultado registrado.")
    if int(resultado.get("avisos_orcamento", 0)):
        raise ValueError("O racing contém avisos de orçamento; revisar antes de reavaliar.")
    cenario = manifesto["cenario"]
    if cenario not in CENARIOS:
        raise ValueError(f"Cenário não suportado pela reavaliação: {cenario}")
    conferir_hashes(piloto.fontes_campanha(campanha, manifesto), manifesto["hashes"])
    conferir_hashes(campanha / "construtivos", manifesto["iniciais_hashes"])
    # Permite evoluir os executores, mas exige modelo, parâmetros e entradas idênticos.
    operacionais = {p: h for p, h in manifesto["hashes"].items()
                    if p.startswith(("timetable/", "config/", "data/instances/",
                                     f"tuning/irace/scenarios/{cenario}/"))
                    or p in {"requirements-lock.txt", "pyproject.toml"}}
    conferir_hashes(RAIZ, operacionais)
    arquivos_modelo = {p.relative_to(RAIZ).as_posix()
                       for p in (RAIZ / "timetable").rglob("*.py")}
    if arquivos_modelo != {p for p in operacionais if p.startswith("timetable/")}:
        raise ValueError("O conjunto de fontes do modelo mudou desde o racing.")
    piloto.conferir_ambiente(manifesto["ambiente"])
    instaladas = {f"{d.metadata['Name']}=={d.version}" for d in distributions()}
    faltantes = set(manifesto["ambiente"]["dependencias"]) - instaladas
    if faltantes:
        raise ValueError(f"Dependências diferentes das do racing: {sorted(faltantes)}")
    return manifesto


def interpretar_elites(
    texto: str, parametros: list[dict],
) -> tuple[dict, set[int], list[str]]:
    cabecalho, treino, tabela = texto.split("\n", 2)
    if not cabecalho.startswith("SEMENTES=") or not treino.startswith("INSTANCIAS="):
        raise ValueError("Saída do leitor R inválida.")
    seeds = {int(s) for s in cabecalho.removeprefix("SEMENTES=").split(",")}
    caminhos = treino.removeprefix("INSTANCIAS=").split("\t")
    instancias = []
    for caminho in dict.fromkeys(caminhos):
        nome = Path(caminho.replace("\\", "/")).name
        if not nome or Path(nome).suffix not in {".txt", ".ctt"} or nome in instancias:
            raise ValueError("Instâncias de treino inválidas ou com nomes ambíguos.")
        instancias.append(nome)
    leitor = csv.DictReader(io.StringIO(tabela))
    nomes = [p["nome"] for p in parametros]
    if set(leitor.fieldnames or []) != {*nomes, ".ID."}:
        raise ValueError("As elites não têm os parâmetros esperados.")
    configs = {}
    for linha in leitor:
        nome = f"elite_{int(linha['.ID.'])}"
        if nome in configs:
            raise ValueError("Elite duplicada.")
        valores = {}
        for p in parametros:
            valor = float(linha[p["nome"]])
            minimo, maximo = map(float, p["dominio"].strip("()").split(","))
            if not math.isfinite(valor) or not minimo <= valor <= maximo:
                raise ValueError(f"Elite fora do domínio: {p['nome']}")
            if p["tipo"] == "i" and not valor.is_integer():
                raise ValueError(f"Elite tem inteiro fracionário: {p['nome']}")
            valores[p["nome"]] = int(valor) if p["tipo"] == "i" else valor
        configs[nome] = valores
    if not configs:
        raise ValueError("Nenhuma elite final.")
    return configs, seeds, instancias


def conferir_sementes(sementes: list[int], usadas: set[int]) -> None:
    if not sementes or len(sementes) != len(set(sementes)):
        raise ValueError("Sementes vazias ou repetidas.")
    if min(sementes) < 1 or max(sementes) > 2147483647:
        raise ValueError("Use sementes entre 1 e 2147483647.")
    repetidas = set(sementes) & usadas
    if repetidas:
        raise ValueError(f"Sementes já usadas no piloto/racing: {sorted(repetidas)}")


def preparar(args: argparse.Namespace) -> Path:
    rodada = piloto.caminho_output(args.rodada, raiz=piloto.raiz_dados())
    manifesto = conferir_campanha(rodada)
    protocolo = manifesto["protocolo"]
    cenario = manifesto["cenario"]
    pasta_cenario = RAIZ / "tuning/irace/scenarios" / cenario
    esperado = piloto.carregar_protocolo(pasta_cenario / "protocolo.toml")
    if protocolo["iters"] != esperado["iters"] or protocolo["tempo"] != esperado["tempo_max_s"]:
        raise ValueError("O racing não usou o horizonte e teto do protocolo vigente.")
    if (protocolo["solver"], protocolo["selecao"], protocolo["temperatura"]) != (
            "alns_proposto", "selecao_reativa", "auto"):
        raise ValueError("Método do racing diferente do protocolo de reavaliação.")
    seeds_piloto = set()
    if args.piloto:
        args.piloto = piloto.caminho_output(args.piloto, raiz=piloto.raiz_dados())
        anterior = piloto.validar_plano(args.piloto)
        seeds_piloto = set(anterior["sementes_alns"])
    proc = subprocess.run(
        [args.rscript, "--vanilla", str(Path(__file__).with_name(
            "ler_elites_reavaliacao.R")), str(rodada / "irace.Rdata")],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    elites, seeds_racing, instancias = interpretar_elites(
        proc.stdout, ler_parametros(pasta_cenario / "parameters.txt"))
    for instancia in instancias:
        relativo = f"data/instances/ufes/{instancia}"
        if relativo not in manifesto["hashes"]:
            raise ValueError(f"Instância de treino sem hash no manifesto: {instancia}")
    sementes = list(range(args.semente_base, args.semente_base + args.sementes))
    conferir_sementes(sementes, seeds_piloto | seeds_racing)
    configs = {**piloto.configuracoes(1, 0, cenario), **elites}
    destino = piloto.resolver_campanha(piloto.raiz_dados(), piloto.nome_seguro(args.nome),
                                      finalidade="avaliacao_final")
    if destino.exists():
        raise FileExistsError(f"Campanha já existe: {destino}")
    opcoes = argparse.Namespace(
        cenario=cenario, iters=protocolo["iters"], tempo_max_s=protocolo["tempo"],
        dir_construtivos=(rodada.parent.parent if rodada.name.startswith("tentativa_")
                         else rodada.parent) / "construtivos", instancias=instancias,
        saida=destino, semente_base=args.semente_base, sementes=args.sementes,
        semente_configs=None, parallel=args.parallel, finalidade="avaliacao_final",
    )
    proveniencia = {
        "irace.Rdata": rodada / "irace.Rdata",
        "manifesto_racing.json": (rodada.parent.parent if rodada.name.startswith("tentativa_")
                                 else rodada.parent) / "manifesto.json",
        "rodada.json": rodada / "rodada.json",
        "resultado_irace.json": rodada / "resultado_irace.json",
        "leitor_elites.R": Path(__file__).with_name("ler_elites_reavaliacao.R"),
    }
    if (rodada / "colecao.sqlite3").is_file():
        proveniencia.pop("rodada.json")
        proveniencia.pop("resultado_irace.json")
        proveniencia["colecao.sqlite3"] = rodada / "colecao.sqlite3"
    if args.piloto:
        proveniencia["plano_piloto.json"] = args.piloto / "plano.json"
    return piloto.preparar(opcoes, configs=configs, proveniencia=proveniencia)


def main() -> int:
    """Coordena a reavaliação de elites e referência com sementes inéditas no treino."""
    ap = argparse.ArgumentParser(description=__doc__)
    modo = ap.add_mutually_exclusive_group(required=True)
    modo.add_argument("--preparar", action="store_true")
    modo.add_argument("--executar", type=Path)
    modo.add_argument("--resumir", type=Path)
    ap.add_argument("--rodada", type=Path)
    ap.add_argument("--nome")
    ap.add_argument("--piloto", type=Path,
                    help="Plano de piloto anterior, se houver, para excluir suas sementes.")
    ap.add_argument("--sementes", type=int, default=SEMENTES_PADRAO,
                    help="Sementes por instância, comuns às candidatas (padrão: 15).")
    ap.add_argument("--semente-base", type=int, default=20261001)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--rscript", default=os.environ.get("TT_RSCRIPT", "Rscript"))
    args = ap.parse_args()
    retorno = piloto.relancar(RAIZ, ["tuning/irace/bin/reavaliar_elites.py", *sys.argv[1:]],
                               preservar=bool(args.preparar))
    if retorno is not None:
        return retorno
    if args.executar:
        return piloto.executar(piloto.caminho_output(args.executar, raiz=piloto.raiz_dados()))
    if args.resumir:
        destino = piloto.caminho_output(args.resumir, raiz=piloto.raiz_dados())
        resumo = piloto.resumir(destino, piloto.validar_plano(destino))
        print(f"Completo: {resumo['completo']}; resumo em {destino / 'resumo.json'}")
        return 0
    if (not args.rodada or not args.nome
            or min(args.sementes, args.parallel) < 1):
        ap.error(
            "Preparar exige --rodada, --nome e números positivos "
            "de sementes/processos."
        )
    preparar(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
