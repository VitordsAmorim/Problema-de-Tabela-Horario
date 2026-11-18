"""Estudo fatorial destrutivo x reparo, com fontes e iniciais congeladas.

Triagem usa exclusivamente ALG_20232/VIX_20232. Cada rodada tem JSON canônico,
log e o mesmo orçamento em iterações. Não elimina operadores automaticamente.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import json
import math
import os
import platform
import random
import socket
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.armazenamento import area_teste, caminho_teste  # noqa: E402
from timetable.experiments.artefatos import (  # noqa: E402
    carregar_inicial,
    escrever_json,
    sha256_arquivo,
)
from timetable.experiments.campanha import execucao_campanha  # noqa: E402
from timetable.experiments.catalogo import (  # noqa: E402
    CLASSES,
    caminho_output,
    encerrar_campanha,
    registrar_campanha,
    registrar_tarefa,
    resolver_campanha,
)
from timetable.experiments.config_io import carregar_config_experimento  # noqa: E402
from timetable.experiments.construcao import caminho_inicial  # noqa: E402
from timetable.experiments.fatorial import resumir_fatorial  # noqa: E402
from timetable.experiments.registros import consolidar_registros  # noqa: E402
from timetable.experiments.revisoes import (  # noqa: E402
    codigo_em_execucao,
    fontes_campanha,
    raiz_dados,
    relancar,
)
from timetable.experiments.runner import ExperimentConfig, run_instance  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos  # noqa: E402
from timetable.solver.alns.ufes.algoritmo import (  # noqa: E402
    DESTROY_OPERATOR_STATES,
    REPAIR_OPERATOR_STATES,
)

INSTANCIAS_TREINO = ["data/instances/ufes/ALG_20232.txt", "data/instances/ufes/VIX_20232.txt"]
INSTANCIAS_TESTE = ["data/instances/ufes/ALG_20241.txt", "data/instances/ufes/VIX_20241.txt"]
INSTANCIA_VERIFICACAO = "data/instances/ufes/toy_UFES.ctt"
NOMES_DESTROY = [op.nome_operador for op in DESTROY_OPERATOR_STATES]
NOMES_REPAIR = [op.nome_operador for op in REPAIR_OPERATOR_STATES]


@dataclass(frozen=True)
class Tarefa:
    configuracao: str
    tipo: str
    destroy: str
    repair: str
    instancia: str
    semente: int
    tempo_max_s: float
    iters: int
    overrides: dict
    inicial: str = ""
    saida: str = ""
    seed_construcao: int | None = None
    inicial_sha256: str | None = None


def portfolio(params, chave, catalogo):
    selecionados = params.get(chave)
    if selecionados is None:
        return list(catalogo)
    if len(set(selecionados)) != len(selecionados) or set(selecionados) - set(catalogo):
        raise ValueError(f"Portfólio inválido: {chave}")
    if not selecionados:
        raise ValueError(f"Portfólio vazio em {chave}")
    return [n for n in catalogo if n in selecionados]


def _params_da_tarefa(t):
    params = dict(t.overrides)
    params.update(iters=t.iters, max_iters_sem_melhoria=t.iters + 1,
                  tempo_max_s=t.tempo_max_s, selecao_operador="selecao_reativa")
    if t.tipo == "par":
        if t.destroy not in NOMES_DESTROY or t.repair not in NOMES_REPAIR:
            raise ValueError("Par de operadores inválido")
        params["destroy_ops_ativos"] = [t.destroy]
        params["repair_ops_ativos"] = [t.repair]
    elif t.tipo != "base":
        raise ValueError("Tipo de tarefa desconhecido")
    return params


def montar_tarefas(instancias, sementes, tempo_max_s, overrides, iters):
    ds = portfolio(overrides, "destroy_ops_ativos", NOMES_DESTROY)
    rs = portfolio(overrides, "repair_ops_ativos", NOMES_REPAIR)
    variantes = [("base", "base", "", "")]
    variantes += [(f"par_d{i:02d}_r{j:02d}", "par", d, r)
                  for i, d in enumerate(ds) for j, r in enumerate(rs)]
    tarefas = [Tarefa(nome, tipo, d, r, inst, seed, tempo_max_s, iters, overrides)
               for inst in instancias for seed in sementes for nome, tipo, d, r in variantes]
    # Ordem experimental independente do gerador usado dentro do solver.
    random.Random(20260909).shuffle(tarefas)
    return tarefas


def executar(t):
    nome = Path(t.instancia).stem
    run_id = f"{t.configuracao}_seed{t.semente}"
    with open(os.devnull, "w", encoding="utf-8") as fh:
        with contextlib.redirect_stdout(fh), contextlib.redirect_stderr(fh):
            r = run_instance(
                caminho_instancia=RAIZ / t.instancia, run_id=run_id,
                args=argparse.Namespace(elite=0.5), raiz=Path(t.saida),
                seed_utilizada=t.semente, construtivos_a_executar=[],
                config=ExperimentConfig(solucao_inicial=str(Path(t.saida) / t.inicial),
                                        seed_construcao_esperada=t.seed_construcao,
                                        inicial_sha256_esperado=t.inicial_sha256,
                                        parametros_alns=_params_da_tarefa(t)),
            )
    av = r["depois"]["avaliacao"]
    completa = r["orcamento"]["orcamento_completo"] and r["execucao_status"] == "concluida"
    return {
        "configuracao": t.configuracao, "tipo": t.tipo,
        "destroy": t.destroy, "repair": t.repair, "instancia": nome, "semente": t.semente,
        "inicial_sha256": r["construcao"]["arquivo_sha256"],
        "construtivo": r["construcao"]["construtivo"],
        "fo_inicial": r["antes"]["avaliacao"]["objetivo"], "fo_best": av["objetivo"],
        "componentes": av["soft_custos"],
        "hard_ok": av["hard_ok"], "violacoes_duras": len(av["violacoes_hard"]),
        "iteracoes": r["orcamento"]["iteracoes_executadas"], "iters_orcamento": t.iters,
        "orcamento_completo": completa, "tempo_s": r["tempos_s"]["alns"],
        "status": "concluida" if completa and av["hard_ok"] else "incomparavel",
        "arquivo": f"outputs/execucoes/{nome}/{run_id}.json", "erro": "",
    }


def _escrever_csv(path, linhas):
    if not linhas:
        return
    campos = list(dict.fromkeys(k for r in linhas for k in r))
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)


def rodar_campanha(manifesto):
    destino = Path(manifesto).parent
    raiz = raiz_area(destino)
    try:
        with execucao_campanha(destino):
            retorno = _rodar_campanha(manifesto)
    except BaseException as exc:
        if (destino / "catalogo.json").exists():
            encerrar_campanha(raiz or RAIZ, destino, mover=raiz is not None,
                              motivo=f"{type(exc).__name__}: {exc}")
        raise
    if (destino / "catalogo.json").exists():
        final = encerrar_campanha(raiz or RAIZ, destino, mover=raiz is not None)
        print(f"Campanha registrada: {final}", flush=True)
    return retorno


def raiz_area(destino: Path) -> Path | None:
    """Reconhece a raiz externa mesmo quando executado pelas fontes congeladas."""
    if (len(destino.parents) >= 5 and destino.parents[0].name in {*CLASSES, "campanhas", "irace"}
            and destino.parents[1].name == "alns"
            and destino.parents[2].name == "ufes"
            and destino.parents[3].name == "outputs"):
        return destino.parents[4]
    return None


def tarefa_id(instancia: str, configuracao: str, semente: int) -> str:
    return f"{Path(instancia).stem}:{configuracao}:{semente}"


def _rodar_campanha(manifesto):
    m = json.loads(Path(manifesto).read_text(encoding="utf-8"))
    destino = Path(manifesto).parent
    tarefas = [Tarefa(**{**t, "saida": str(destino)}) for t in m["tarefas"]]
    linhas = []
    inicio = time.perf_counter()
    with ProcessPoolExecutor(max_workers=m["processos"]) as pool:
        futuros = {pool.submit(executar, t): t for t in tarefas}
        for n, futuro in enumerate(as_completed(futuros), 1):
            t = futuros[futuro]
            try:
                r = futuro.result()
            except Exception as exc:
                r = {"configuracao": t.configuracao, "tipo": t.tipo,
                     "destroy": t.destroy, "repair": t.repair,
                     "instancia": Path(t.instancia).stem, "semente": t.semente,
                     "status": "erro", "erro": repr(exc)}
            linhas.append(r)
            if (destino / "catalogo.json").exists():
                registrar_tarefa(
                    destino, tarefa_id(t.instancia, t.configuracao, t.semente),
                    estado="falhou" if r["status"] == "erro" else "concluida",
                    valido=bool(r.get("orcamento_completo")),
                    factivel=r.get("hard_ok"), fo=r.get("fo_best"),
                    motivo=r.get("erro") or None, componentes=r.get("componentes"),
                    tempo_s=r.get("tempo_s"), iteracoes=r.get("iteracoes"),
                )
            # Checkpoint após CADA rodada, inclusive erros; não espera toda a campanha.
            escrever_json(destino / "rodadas.json", {"rodadas": linhas})
            print(f"[{n}/{len(tarefas)}] {r['instancia']} | {t.configuracao} | "
                  f"seed={t.semente} | {r['status']} | FO={r.get('fo_best', '-')} | "
                  f"{(time.perf_counter()-inicio)/60:.1f} min", flush=True)
    linhas.sort(key=lambda r: (r["instancia"], r["semente"], r["configuracao"]))
    resumo = resumir_fatorial(linhas, m["tarefas"])
    if m.get("exportar_csv", False):
        _escrever_csv(destino / "rodadas.csv", linhas)
        _escrever_csv(destino / "efeitos.csv", resumo["efeitos"])
    ok = resumo["campanha_completa"]
    escrever_json(destino / "resumo.json", resumo)
    consolidar_registros(destino / "outputs/execucoes")
    print(f"Resultados: {destino}. Sem remoção automática de operadores.", flush=True)
    return 0 if ok else 2


def preparar_campanha(args, config, instancias, sementes, iters, tempo):
    codigo = (codigo_em_execucao(RAIZ) if not getattr(args, "descartavel", False)
              else {"tipo": "checkout_descartavel", "raiz": str(RAIZ)})
    destino = args.saida.resolve()
    iniciais = args.dir_construtivos or Path(config["execucao"]["dir_construtivos"])
    if not iniciais.is_absolute():
        iniciais = RAIZ / iniciais
    iniciais = caminho_output(iniciais)
    params = config["parametros"]["alns"]
    if params["selecao_operador"] != "selecao_reativa":
        raise ValueError("A referência utiliza a seleção reativa de produção.")
    tarefas = montar_tarefas(instancias, sementes, tempo, params, iters)
    origens = {}
    for inst in instancias:
        path = caminho_inicial(RAIZ, inst, iniciais)
        _, origem = carregar_inicial(path, RAIZ / inst, montar_contexto(RAIZ / inst))
        origens[inst] = {"arquivo": str(path), "sha256": sha256_arquivo(path),
                         "construtivo": origem["construtivo_escolhido"],
                         "seed_construcao": origem["seed_construcao"]}
    # Nunca reutilizar uma campanha ou sobrescrever iniciais usadas por outra.
    destino.mkdir(parents=True, exist_ok=False)
    from timetable.experiments.iniciais import congelar_iniciais

    conjunto = congelar_iniciais(
        {RAIZ / inst: Path(origem["arquivo"]) for inst, origem in origens.items()},
        destino / "construtivos", seed_esperada=config["execucao"]["seed_construcao"],
    )
    fontes = RAIZ
    paths = sorted(set((RAIZ / "timetable").rglob("*.py")) |
                   set((RAIZ / "config/ufes").glob("*.toml")) |
                   {Path(__file__).resolve(), RAIZ / "requirements-lock.txt",
                    RAIZ / "pyproject.toml", args.config.resolve()} |
                   {RAIZ / i for i in instancias})
    hashes = {p.relative_to(RAIZ).as_posix(): sha256_arquivo(p) for p in paths}
    registros = []
    for t in tarefas:
        d = asdict(t)
        identidade = conjunto["iniciais"][Path(t.instancia).stem]
        d.update(inicial=f"construtivos/{Path(t.instancia).stem}/melhor.json",
                 seed_construcao=identidade["seed_construcao"],
                 inicial_sha256=identidade["sha256"], saida=str(destino))
        registros.append(d)
    escrever_json(destino / "manifesto.json", {
        "metodo": "fatorial_completo_destroy_x_repair", "seed_ordem": 20260909,
        "exportar_csv": args.exportar_csv,
        "modo": args.modo, "comando": subprocess.list2cmdline([sys.executable, *sys.argv]),
        "commit": codigo.get("commit"), "git_status": codigo.get("estado_working_tree"),
        "host": socket.gethostname(),
        "python": sys.version, "plataforma": platform.platform(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"), "processos": args.processos,
        "sementes": sementes, "iters": iters, "teto_tempo_s": tempo,
        "config": str(args.config.resolve()), "iniciais": origens,
        "hashes": hashes,
        "codigo": codigo,
        "perfil_pesos": carregar_perfil_pesos(fontes / "config/ufes/pesos_soft.toml"),
        "tarefas": registros,
    }, exclusivo=True)
    (destino / "dependencias.txt").write_text(subprocess.check_output(
        [sys.executable, "-m", "pip", "freeze"], text=True), encoding="utf-8")
    registrar_campanha(
        destino, finalidade="sensibilidade", tarefas=[
            {"id": tarefa_id(t.instancia, t.configuracao, t.semente),
             "instancia": Path(t.instancia).stem, "grupo": t.configuracao,
             "seed_alns": t.semente, "destroy": t.destroy, "repair": t.repair}
            for t in tarefas
        ], metadados={"modo": args.modo, "manifesto_sha256": sha256_arquivo(
            destino / "manifesto.json")},
    )
    print(f"Campanha: {len(tarefas)} rodadas; {iters} iterações; sementes {sementes}.\n"
          f"Revisão e referências das iniciais registradas em {destino}", flush=True)
    return destino


def main(argv=None):
    """Prepara ou executa o estudo fatorial de destruição e reparo com protocolo congelado."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modo", choices=["triagem", "definitiva", "verificacao"], default="triagem")
    p.add_argument("--config", type=Path, default=RAIZ / "config" / "ufes" / "experimento.toml")
    p.add_argument("--instancias", nargs="+")
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--seeds", nargs="+", type=int)
    grupo.add_argument("--sementes", type=int, help="Quantidade de sementes consecutivas")
    p.add_argument("--semente-base", type=int, default=42)
    p.add_argument("--iters", type=int, help="Default: orçamento do TOML")
    p.add_argument("--tempo-max-s", type=float, default=2400.0)
    p.add_argument("--processos", type=int, default=4)
    p.add_argument("--dir-construtivos", type=Path)
    p.add_argument("--saida", type=Path)
    p.add_argument("--nome", help="Campanha preservada UFES/ALNS, sem sobrescrita.")
    p.add_argument("--exportar-csv", action="store_true",
                   help="Gera também CSVs derivados ao terminar (opcional).")
    p.add_argument("--fechar", action="store_true",
                   help="Fecha em ZIP e move originais para to_delete após a validação.")
    p.add_argument("--somente-planejar", action="store_true",
                   help="Congela o plano e as entradas sem iniciar as rodadas.")
    p.add_argument("--executar-manifesto", type=Path, help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    codigo = None
    if args.executar_manifesto:
        codigo = json.loads(args.executar_manifesto.read_bytes()).get("codigo")
    retorno = relancar(RAIZ, ["scripts/experimentos/sensibilidade_operadores.py",
                             *(argv if argv is not None else sys.argv[1:])],
                       preservar=(bool(args.nome or args.saida)
                                   or bool(codigo and codigo["tipo"] == "revisao_git")),
                       codigo=codigo)
    if retorno is not None:
        return retorno
    if args.executar_manifesto:
        return rodar_campanha(args.executar_manifesto)
    if os.environ.get("PYTHONHASHSEED") != "0":
        p.error("Defina PYTHONHASHSEED=0 antes de iniciar o Python.")
    if args.processos < 1 or not math.isfinite(args.tempo_max_s) or args.tempo_max_s <= 0:
        p.error("processos e tempo-max-s devem ser positivos e finitos.")
    if args.sementes is not None and args.sementes < 1:
        p.error("sementes deve ser positivo.")
    sementes = args.seeds or list(range(args.semente_base, args.semente_base + (args.sementes or 3)))
    if len(set(sementes)) != len(sementes):
        p.error("Sementes duplicadas não são réplicas independentes.")
    permitidas = (INSTANCIAS_TREINO if args.modo == "triagem" else
                  [INSTANCIA_VERIFICACAO] if args.modo == "verificacao" else
                  INSTANCIAS_TREINO + INSTANCIAS_TESTE)
    instancias = args.instancias or permitidas
    if not set(instancias) <= set(permitidas) or len(set(instancias)) != len(instancias):
        p.error(f"Instâncias permitidas neste modo, sem duplicatas: {permitidas}")
    try:
        config = carregar_config_experimento(args.config)
        iters = args.iters if args.iters is not None else config["parametros"]["alns"]["iters"]
        if iters < 1:
            p.error("iters deve ser positivo.")
        if args.nome and args.saida:
            p.error("Use --nome ou --saida, não ambos.")
        if args.nome:
            args.saida = resolver_campanha(raiz_dados(), args.nome,
                                          finalidade="sensibilidade")
            if args.saida.exists():
                p.error("Campanha já existe; escolha outro nome.")
        if not args.saida and args.modo != "verificacao":
            p.error("Triagem e definitiva exigem --nome ou --saida para preservar o estudo.")
        if args.saida and args.saida.resolve().is_relative_to(raiz_dados() / "outputs"):
            if (args.saida.resolve().parent !=
                    raiz_dados() / "outputs/ufes/alns/campanhas"):
                p.error("Use --nome ou --saida outputs/ufes/alns/campanhas/NOME.")
        if not args.saida:
            if args.somente_planejar or args.fechar:
                p.error("Planejamento ou fechamento requer um destino preservado explícito.")
            with area_teste(raiz_dados(), "fatorial", finalidade="diagnostico") as slot:
                args.descartavel = True
                args.saida = slot / "fatorial"
                retorno = preparar_e_executar(args, config, instancias, sementes, iters)
                if retorno:
                    raise SystemExit(retorno)
            print(f"Verificação: {caminho_teste(raiz_dados(), 'fatorial') / 'atual/fatorial'}")
            return 0
        return preparar_e_executar(args, config, instancias, sementes, iters)
    except (ValueError, OSError) as exc:
        p.error(str(exc))


def preparar_e_executar(args, config, instancias, sementes, iters):
    destino = preparar_campanha(args, config, instancias, sementes, iters, args.tempo_max_s)
    # Novo interpretador e seus workers importam a revisão registrada.
    if args.somente_planejar:
        print("Plano salvo. Use este executor com --executar-manifesto CAMINHO/manifesto.json.")
        return 0
    retorno = subprocess.call([
        sys.executable, "-B", str(fontes_campanha(destino) / "scripts/experimentos"
                                 / Path(__file__).name),
        "--executar-manifesto", str(destino / "manifesto.json"),
    ])
    destino = caminho_output(destino, raiz=raiz_dados())
    if retorno == 0 and args.fechar:
        from timetable.experiments.fechamento import fechar_campanha
        pacote, _ = fechar_campanha(destino, mover_originais=True)
        print(f"Pacote: {pacote}\nResumo: _acervo/resumo.csv dentro do ZIP")
    return retorno


if __name__ == "__main__":
    raise SystemExit(main())
