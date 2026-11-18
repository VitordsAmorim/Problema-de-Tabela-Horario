"""Entrada independente: avaliar grades oficiais ou preparar iniciais CB-CTT."""

import argparse
import json
import os
import platform
import sys
from dataclasses import asdict
from pathlib import Path

from . import avaliar, ler_instancia, ler_solucao


def main(argv: list[str] | None = None) -> int:
    """Interpreta a CLI de construção ITC e organiza iniciais e registros conforme o modo
    solicitado.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    modos = ap.add_subparsers(dest="modo", required=True)
    validar = modos.add_parser("avaliar")
    validar.add_argument("instancia", type=Path)
    validar.add_argument("solucao", type=Path)
    construir = modos.add_parser("construir")
    construir.add_argument("instancias", type=Path, nargs="+")
    construir.add_argument("--seed", type=int, required=True)
    construir.add_argument("--reinicios", type=int, default=10)
    construir.add_argument("--max-passos", type=int, default=5000)
    construir.add_argument("--max-ejecoes", type=int, default=3)
    construir.add_argument("--tempo-max-s", type=float, default=60)
    construir.add_argument("--preservar", metavar="NOME")
    args = ap.parse_args(argv)
    if args.modo == "avaliar":
        inst = ler_instancia(args.instancia)
        av = avaliar(inst, ler_solucao(args.solucao, inst))
        print(json.dumps({**asdict(av), "hard_ok": av.hard_ok, "fo": av.objetivo}))
        return 0 if av.hard_ok else 2

    from timetable.experiments.armazenamento import area_preservada, area_teste
    from timetable.experiments.catalogo import registrar_tarefa
    from timetable.experiments.itc_iniciais import ConstrucaoIncompleta, preparar_inicial
    from timetable.experiments.persistencia import escrever_atomico
    from timetable.experiments.revisoes import codigo_em_execucao, raiz_dados, relancar
    from timetable.problems.itc2007.cb_ctt.avaliacao import PESOS
    from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

    raiz_codigo = Path(__file__).resolve().parents[4]
    retorno = relancar(raiz_codigo, ["-m", "timetable.problems.itc2007.cb_ctt",
                                    *(sys.argv[1:] if argv is None else argv)],
                       preservar=bool(args.preservar))
    if retorno is not None:
        return retorno
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        ap.error("Use Python 3.11.9 e PYTHONHASHSEED=0")
    parametros = ParametrosConstrucao(args.reinicios, args.max_passos, args.max_ejecoes,
                                      args.tempo_max_s)
    parametros.validar()
    paths = [p.resolve() for p in args.instancias]
    if len({p.stem for p in paths}) != len(paths):
        ap.error("Instâncias repetidas ou nomes ambíguos")
    codigo = (codigo_em_execucao(raiz_codigo) if args.preservar
              else {"tipo": "checkout_descartavel"})
    if args.preservar and any(not p.is_relative_to(raiz_codigo) for p in paths):
        ap.error("Entradas preservadas devem pertencer à revisão commitada")
    for path in paths:
        ler_instancia(path)
    tarefas = [{"id": p.stem, "instancia": p.stem, "seed_construcao": args.seed} for p in paths]
    area = (area_preservada(raiz_dados(), args.preservar, problema="itc",
                           algoritmo="construtivo", finalidade="construcao", tarefas=tarefas)
            if args.preservar else area_teste(raiz_dados(), "construtivo", problema="itc",
                                             algoritmo="construtivo", finalidade="sanidade"))
    with area as pasta:
        deposito = (raiz_dados() / "outputs/itc/solucoes_construtivas/compartilhadas"
                    if args.preservar else pasta / "deposito")
        manifesto = {
            "versao": 1, "problema": "itc2007_cbctt", "variante": "UD2",
            "codigo": codigo, "iniciais": {}, "pesos": dict(PESOS),
            "seed_construcao": args.seed, "parametros_construcao": asdict(parametros),
            "ambiente": {"python": platform.python_version(),
                         "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
                         "plataforma": platform.platform()},
        }
        escrever_atomico(pasta / "manifesto.json", json.dumps(manifesto, indent=2).encode())
        for path in paths:
            try:
                ref, payload = preparar_inicial(path, deposito, seed=args.seed,
                                                parametros=parametros, codigo=codigo)
            except ConstrucaoIncompleta as exc:
                escrever_atomico(pasta / "falha_construcao.json", json.dumps({
                    "instancia": path.name, "avaliacao": asdict(exc.resultado.avaliacao),
                    "tentativas": exc.resultado.tentativas,
                    "tempo_s": exc.resultado.tempo_s,
                    "motivo_parada": exc.resultado.motivo_parada,
                }).encode())
                if args.preservar:
                    registrar_tarefa(pasta, path.stem, estado="falhou", valido=False,
                                      factivel=False, motivo=str(exc))
                raise
            manifesto["iniciais"][path.stem] = {
                **ref, "deposito": (deposito.relative_to(raiz_dados()).as_posix()
                                     if args.preservar else "deposito"),
                "base_deposito": "repositorio" if args.preservar else "manifesto",
                "seed_construcao": args.seed,
            }
            escrever_atomico(pasta / "manifesto.json", json.dumps(manifesto, indent=2).encode())
            if args.preservar:
                registrar_tarefa(pasta, path.stem, estado="concluida", valido=True,
                                  factivel=True, fo=sum(payload["avaliacao"]["custos"].values()))
            print(f"{path.stem}: factível; FO={sum(payload['avaliacao']['custos'].values())}; "
                  f"inicial={ref['sha256']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
