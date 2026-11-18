"""Diagnóstico ITC por iterações e sementes, usando somente iniciais já salvas."""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import subprocess
import sys
import tomllib
from dataclasses import asdict, replace
from pathlib import Path
from uuid import uuid4

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from scripts.experimentos.apoio_orcamentos import (  # noqa: E402
    escrever_tabelas,
    exportar_melhores_excel,
)
from scripts.experimentos.itc_piloto_sintonia import assinatura_codigo  # noqa: E402
from scripts.manutencao.exportar_teste import exportar  # noqa: E402
from timetable.experiments.armazenamento import area_teste, caminho_teste  # noqa: E402
from timetable.experiments.itc import executar, ler_inicial  # noqa: E402
from timetable.experiments.persistencia import (  # noqa: E402
    escrever_atomico,
    serializar_json,
    sha256_bytes,
)
from timetable.experiments.registros import consolidar_registros  # noqa: E402
from timetable.problems.itc2007.cb_ctt import (  # noqa: E402
    Alocacao,
    Solucao,
    avaliar,
    ler_instancia,
)
from timetable.problems.itc2007.cb_ctt.avaliacao import PESOS  # noqa: E402
from timetable.solver.alns.itc2007.config import carregar  # noqa: E402


def conferir_fontes(hashes: dict[str, str], assinatura: str) -> None:
    """Recusa conclusão com entradas, parâmetros, iniciais ou fontes alterados."""
    if assinatura_codigo() != assinatura or any(
            sha256_bytes(Path(p).read_bytes()) != h for p, h in hashes.items()):
        raise RuntimeError("Código, configuração ou entrada mudou durante o lote ITC")


def main(argv: list[str] | None = None) -> None:
    """Avalia orçamentos ITC com sementes explícitas e iniciais previamente salvas."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instancias", nargs="+", type=Path,
                        default=[RAIZ / f"data/instances/itc2007/cb_ctt/comp{i:02}.ctt"
                                 for i in range(1, 22)])
    parser.add_argument("--config", type=Path,
                        default=RAIZ / "config/itc2007/cb_ctt/piloto_sintonizado.toml")
    parser.add_argument("--manifesto-iniciais", type=Path, default=RAIZ /
                        "outputs/itc/solucoes_construtivas/testes/atual/manifesto.json")
    parser.add_argument("--seed-construcao", type=int, default=42)
    parser.add_argument("--orcamentos", nargs="+", type=int, default=[360, 720, 1440, 2880])
    parser.add_argument("--sementes", nargs="+", type=int, default=[101, 211, 307])
    parser.add_argument("--teto-s", type=float, default=2400)
    parser.add_argument("--excel-melhores", action="store_true")
    parser.add_argument("--exportar-zip", type=Path)
    parser.add_argument("--conferir", action="store_true", help="Valida sem executar buscas.")
    args = parser.parse_args(argv)
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        parser.error("Use a .venv Python 3.11.9 e PYTHONHASHSEED=0")
    if os.environ.get("TIMETABLE_REPOSITORIO") or os.environ.get("TIMETABLE_CODIGO_JSON"):
        parser.error("Execute o diagnóstico no checkout local, sem variáveis de campanha")
    if (any(n < 1 for n in args.orcamentos) or any(s < 1 for s in args.sementes)
            or len(set(args.orcamentos)) != len(args.orcamentos)
            or len(set(args.sementes)) != len(args.sementes)
            or not math.isfinite(args.teto_s) or args.teto_s <= 0):
        parser.error("Use sementes e orçamentos positivos, sem repetições, e teto positivo")
    instancias = [(p if p.is_absolute() else RAIZ / p).resolve() for p in args.instancias]
    if len({p.stem for p in instancias}) != len(instancias):
        parser.error("As instâncias devem ter nomes únicos")
    args.config = (RAIZ / args.config).resolve()
    args.manifesto_iniciais = (RAIZ / args.manifesto_iniciais).resolve()
    if args.exportar_zip:
        args.exportar_zip = (RAIZ / args.exportar_zip).resolve()
        if args.exportar_zip.exists() and not args.conferir:
            parser.error("ZIP já existe; escolha outro nome para preservar o lote anterior")
    _, params = carregar(args.config)
    if params.criterio_parada != "iteracoes":
        parser.error("O diagnóstico exige critério de parada por iterações")
    protocolo_path = RAIZ / "config/itc2007/cb_ctt/protocolo.toml"
    protocolo = tomllib.loads(protocolo_path.read_text(encoding="utf-8"))
    hashes = {str(p): sha256_bytes(p.read_bytes()) for p in (
        args.config, args.manifesto_iniciais, protocolo_path,
        Path(__file__).resolve(), Path(__file__).with_name("apoio_orcamentos.py"),
        RAIZ / "requirements-lock.txt",
    )}
    iniciais = {}
    for path in instancias:
        inst = ler_instancia(path)
        payload, ref = ler_inicial(args.manifesto_iniciais, path, args.seed_construcao)
        sol = Solucao(tuple(Alocacao(*a) for a in payload["grade"]))
        av = avaliar(inst, sol)
        if not av.hard_ok or av.aulas_faltantes or av.aulas_excedentes:
            raise ValueError(f"Inicial ITC não completa e factível: {path.stem}")
        objeto = RAIZ / ref["origem"]
        hashes[str(path)] = sha256_bytes(path.read_bytes())
        hashes[str(objeto)] = ref["sha256"]
        iniciais[path.stem] = {**ref, "fo": av.objetivo,
                               "seed_construcao": args.seed_construcao}
    nomes = [p.stem for p in instancias]
    previstas = len(nomes) * len(args.sementes) * len(args.orcamentos)
    print(f"ITC: {previstas} execuções sequenciais; orçamentos {args.orcamentos}; "
          f"sementes {args.sementes}; mesmas iniciais salvas.", flush=True)
    if args.conferir:
        for nome, ref in iniciais.items():
            print(f"{nome}: inicial factível; FO {ref['fo']}; SHA-256 {ref['sha256']}")
        print("Conferência concluída; nenhuma busca executada.")
        return
    assinatura = assinatura_codigo()
    execucao_id = str(uuid4())
    codigo = {"tipo": "checkout_descartavel", "raiz": str(RAIZ),
              "fontes_sha256": assinatura}
    base = caminho_teste(RAIZ, "orcamentos_itc", problema="itc", algoritmo="alns",
                         finalidade="desempenho")
    if args.exportar_zip and args.exportar_zip.is_relative_to(base):
        parser.error("O ZIP deve ficar fora do slot substituível")
    if args.exportar_zip and (base / "atual").is_dir():
        anterior = args.exportar_zip.with_name(args.exportar_zip.stem + "_anterior.zip")
        if anterior.exists():
            parser.error("ZIP do lote anterior já existe; escolha outro nome de exportação")
        exportar(base, anterior)
        print(f"Conteúdo anterior do slot preservado: {anterior}", flush=True)
    try:
        with area_teste(RAIZ, "orcamentos_itc", problema="itc", algoritmo="alns",
                        finalidade="desempenho") as destino:
            escrever_atomico(destino / "plano_orcamentos.json", serializar_json({
                "tipo": "comparacao_orcamentos_itc", "problema": "itc2007_cbctt",
                "variante": "UD2", "exploratorio": True, "avaliacao_final": False,
                "selecao_parametros": False, "execucao_id": execucao_id,
                "instancias": nomes, "sementes": args.sementes,
                "orcamentos": args.orcamentos, "teto_s": args.teto_s,
                "parametros_base": asdict(params), "pesos_soft": dict(PESOS),
                "iniciais": iniciais, "hashes": hashes, "codigo": codigo,
                "commit_referencia": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip(),
                "python": platform.python_version(), "maquina": platform.node(),
                "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
                "protocolo_grupos": {k: protocolo[k] for k in
                                     ("treino", "validacao", "avaliacao_final")},
                "cronograma": "Recalculado por orçamento, mantendo razao_declinio",
                "desvio": "Amostral, n-1; não definido para uma única semente",
                "pareamento": "Mesma instância, inicial e semente; FO_maior - FO_menor",
                "excel_melhores": args.excel_melhores,
                "selecao_excel": "Menor FO factível; empate: menor orçamento e semente",
            }))
            for path in instancias:
                for seed in args.sementes:
                    for iters in args.orcamentos:
                        conferir_fontes(hashes, assinatura)
                        print(f"{path.stem}: semente {seed}; {iters} iterações", flush=True)
                        r = executar(
                            path, args.manifesto_iniciais, seed=seed,
                            seed_construcao=args.seed_construcao,
                            parametros=replace(params, iters=iters, tempo_max_s=args.teto_s),
                            codigo=codigo, destino=destino / "resultados",
                            run_id=f"s{seed}_i{iters}",
                        )
                        resumo = escrever_tabelas(destino, nomes, args.sementes, args.orcamentos)
                        if r["construcao"]["arquivo_sha256"] != iniciais[path.stem]["sha256"]:
                            raise RuntimeError("Inicial ITC mudou durante o lote")
                        print(f"FO {r['antes']['avaliacao']['objetivo']} -> "
                              f"{r['depois']['avaliacao']['objetivo']}; "
                              f"{r['orcamento']['iters_executadas']} iterações; "
                              f"factível={r['depois']['avaliacao']['hard_ok']}", flush=True)
                        if r["execucao_status"] == "interrompida":
                            raise SystemExit(130)
                        if not r["orcamento"]["orcamento_completo"]:
                            raise RuntimeError("Orçamento ITC truncado; lote parcial preservado")
            consolidar_registros(destino / "resultados")
            if not resumo["completo"]:
                raise RuntimeError("Matriz ITC incompleta ou infactível")
            conferir_fontes(hashes, assinatura)
            if args.excel_melhores:
                exportar_melhores_excel(destino, nomes)
                conferir_fontes(hashes, assinatura)
    except BaseException:
        plano = base / "falha/plano_orcamentos.json"
        if (args.exportar_zip and plano.is_file()
                and json.loads(plano.read_bytes()).get("execucao_id") == execucao_id):
            exportar(base, args.exportar_zip, estado="falha")
            print(f"Evidência parcial arquivada: {args.exportar_zip}", flush=True)
        raise
    final = base / "atual"
    if args.exportar_zip:
        exportar(base, args.exportar_zip)
        print(f"Evidências, tabelas e Excel arquivados: {args.exportar_zip}")
    print(f"Resultados ITC: {final}")
    if args.excel_melhores:
        print(f"Planilhas das melhores soluções: {final / 'excel'}")


if __name__ == "__main__":
    main()
