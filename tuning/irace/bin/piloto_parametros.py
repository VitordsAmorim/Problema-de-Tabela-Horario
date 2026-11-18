"""Piloto pareado no treino, com referência, fontes e iniciais congeladas.

--preparar grava o plano sem executar ALNS. --executar PASTA executa esse plano
e preserva registros já existentes; incompletos são sinalizados. Não reconstrói iniciais.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from importlib.metadata import distributions
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.armazenamento import area_teste, caminho_teste, nome_seguro  # noqa: E402
from timetable.experiments.artefatos import (  # noqa: E402
    carregar_inicial,
    diretorio_iniciais_padrao,
    escrever_json,
    sha256_arquivo,
)
from timetable.experiments.catalogo import (  # noqa: E402
    caminho_output,
    encerrar_campanha,
    reabrir_campanha,
    registrar_campanha,
    registrar_tarefa,
    resolver_campanha,
)
from timetable.experiments.iniciais import congelar_iniciais  # noqa: E402
from timetable.experiments.protocolo_irace import (  # noqa: E402
    carregar_protocolo,
    conferir_ambiente,
    parametros_protocolo,
)
from timetable.experiments.registros import (  # noqa: E402
    consolidar_registros,
    ler_registro,
    metricas_trajetoria,
    registro_existe,
)
from timetable.experiments.revisoes import (  # noqa: E402
    codigo_em_execucao,
    fontes_campanha,
    raiz_dados,
    relancar,
)
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402

TREINO = ("ALG_20232.txt", "ALG_20241.txt", "VIX_20232.txt", "VIX_20241.txt")
CENARIO = "alns_reativo_740_4inst"


def configuracoes(n: int, seed: int, cenario: str) -> dict:
    """N inclui a referência; demais pontos seguem os domínios do cenário."""
    from medir_snr import sortear_configs
    from smoke_test import ler_parametros

    pasta = RAIZ / "tuning/irace/scenarios" / cenario
    linhas = [s.split() for s in (pasta / "default.txt").read_text().splitlines()
              if s.strip() and not s.lstrip().startswith("#")]
    tipos = {p["nome"]: p["tipo"] for p in ler_parametros(pasta / "parameters.txt")}
    if linhas[0] != list(tipos) or len(linhas[1]) != len(tipos):
        raise ValueError("Default e parâmetros não têm as mesmas colunas.")
    referencia = {k: int(v) if tipos[k] == "i" else float(v)
                  for k, v in zip(*linhas, strict=False)}
    return {"referencia": referencia, **sortear_configs(n - 1, seed, cenario)}


def preparar(
    args: argparse.Namespace, *, configs: dict | None = None,
    proveniencia: dict[str, Path] | None = None,
) -> Path:
    codigo = (codigo_em_execucao(RAIZ) if not getattr(args, "teste", False)
              else {"tipo": "checkout_descartavel", "raiz": str(RAIZ)})
    pasta = RAIZ / "tuning/irace/scenarios" / args.cenario
    protocolo = carregar_protocolo(pasta / "protocolo.toml")
    conferir_ambiente(protocolo)
    if configs is None:
        configs = configuracoes(args.configs, args.semente_configs, args.cenario)
    efetivos = {n: parametros_protocolo(protocolo, v, iters=args.iters,
                                       tempo_max_s=args.tempo_max_s)
                for n, v in configs.items()}
    iniciais = []
    dir_iniciais = args.dir_construtivos or diretorio_iniciais_padrao()
    dir_iniciais = caminho_output(dir_iniciais, raiz=raiz_dados())
    for instancia in args.instancias:
        entrada = RAIZ / "data/instances/ufes" / instancia
        inicial = Path(dir_iniciais) / Path(instancia).stem / "melhor.json"
        ctx = montar_contexto(entrada)
        sol, origem = carregar_inicial(inicial, entrada, ctx,
                                      seed_esperada=protocolo.get("seed_construcao"))
        if not ctx.avaliador.avaliar(sol).hard_ok:
            raise ValueError(f"Inicial não factível: {inicial}")
        iniciais.append((instancia, inicial, origem["seed_construcao"]))
    destino = args.saida.resolve()
    destino.mkdir(parents=True, exist_ok=False)
    conjunto = congelar_iniciais(
        {RAIZ / "data/instances/ufes" / i: p for i, p, _ in iniciais},
        destino / "construtivos", seed_esperada=protocolo.get("seed_construcao"),
    )
    arquivos = set((RAIZ / "timetable").rglob("*.py"))
    arquivos.update((RAIZ / "tuning/irace").rglob("*.py"))
    arquivos.update((RAIZ / "config/ufes").glob("*.toml"))
    arquivos.update(pasta.iterdir())
    arquivos.update([RAIZ / "requirements-lock.txt", RAIZ / "pyproject.toml"])
    hashes = {}
    for origem in sorted(arquivos):
        relativo = origem.relative_to(RAIZ)
        hashes[relativo.as_posix()] = sha256_arquivo(origem)
    seeds_construcao = {}
    for instancia, _inicial, seed in iniciais:
        seeds_construcao[instancia] = seed
        for origem, relativo in [
            (RAIZ / "data/instances/ufes" / instancia, Path("data/instances/ufes") / instancia),
        ]:
            hashes[relativo.as_posix()] = sha256_arquivo(origem)
    sementes = list(range(args.semente_base, args.semente_base + args.sementes))
    plano = {
        "versao": 2, "codigo": codigo,
        "cenario": args.cenario, "python": platform.python_version(),
        "iniciais": conjunto["iniciais"],
        "pythonhashseed": os.environ["PYTHONHASHSEED"], "plataforma": platform.platform(),
        "comando_preparacao": subprocess.list2cmdline([sys.executable, *sys.argv]),
        "semente_configs": args.semente_configs, "sementes_alns": sementes,
        "sementes_construcao": seeds_construcao, "parallel": args.parallel,
        "configuracoes": configs, "parametros_efetivos": efetivos, "hashes": hashes,
        "tarefas": [{"config": c, "instancia": i, "seed": s}
                    for c in configs for i in args.instancias for s in sementes],
    }
    if proveniencia:
        plano["proveniencia"] = {}
        for nome, origem in proveniencia.items():
            relativo = Path("proveniencia") / nome_seguro(nome)
            alvo = destino / relativo
            alvo.parent.mkdir(exist_ok=True)
            shutil.copy2(origem, alvo)
            plano["proveniencia"][relativo.as_posix()] = {
                "origem": str(origem.resolve()), "sha256": sha256_arquivo(alvo),
            }
    freeze = "\n".join(sorted(
        f"{d.metadata['Name']}=={d.version}" for d in distributions()
    )) + "\n"
    plano["dependencias"] = freeze.splitlines()
    escrever_json(destino / "plano.json", plano, exclusivo=True)
    (destino / "plano.sha256").write_text(sha256_arquivo(destino / "plano.json"))
    if destino.parent == raiz_dados() / "outputs/ufes/alns/campanhas":
        registrar_campanha(
            destino, finalidade=getattr(args, "finalidade", "sensibilidade"),
            tarefas=[{"id": tarefa_id(t), "grupo": t["config"], **t}
                     for t in plano["tarefas"]],
            metadados={"tipo": "piloto", "plano_sha256": sha256_arquivo(destino / "plano.json")},
        )
    print(f"Preparado: {destino}\nAvaliações: {len(plano['tarefas'])}", flush=True)
    return destino


def registro(destino: Path, tarefa: dict) -> Path:
    return (destino / "outputs/execucoes" / Path(tarefa["instancia"]).stem
            / f"{tarefa['config']}_seed{tarefa['seed']}.json")


def validar_plano(destino: Path) -> dict:
    if sha256_arquivo(destino / "plano.json") != (destino / "plano.sha256").read_text():
        raise ValueError("O plano congelado foi alterado.")
    plano = json.loads((destino / "plano.json").read_text(encoding="utf-8"))
    conferir_ambiente(plano)
    instaladas = {f"{d.metadata['Name']}=={d.version}" for d in distributions()}
    faltantes = set(plano.get("dependencias", [])) - instaladas
    if faltantes:
        raise ValueError(f"Dependências diferentes das do plano: {sorted(faltantes)}")
    for relativo, esperado in plano["hashes"].items():
        if sha256_arquivo(fontes_campanha(destino, plano) / relativo) != esperado:
            raise ValueError(f"Fonte congelada alterada: {relativo}")
    for nome, esperado in plano.get("iniciais", {}).items():
        path = destino / "construtivos" / nome / "melhor.json"
        if sha256_arquivo(path) != esperado["sha256"]:
            raise ValueError(f"Inicial congelada alterada: {path}")
    for relativo, esperado in plano.get("proveniencia", {}).items():
        if sha256_arquivo(destino / relativo) != esperado["sha256"]:
            raise ValueError(f"Proveniência alterada: {relativo}")
    return plano


def worker(destino: Path, indice: int) -> int:
    from timetable.experiments.runner import ExperimentConfig, run_instance
    from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos

    plano = json.loads((destino / "plano.json").read_text(encoding="utf-8"))
    tarefa = plano["tarefas"][indice]
    entrada = RAIZ / "data/instances/ufes" / tarefa["instancia"]
    nova = plano.get("versao", 1) >= 2
    inicial = ((destino / "construtivos") if nova else RAIZ / "iniciais")
    identidade = plano.get("iniciais", {}).get(entrada.stem, {})
    resultado = run_instance(
        caminho_instancia=entrada, run_id=f"{tarefa['config']}_seed{tarefa['seed']}",
        args=argparse.Namespace(), raiz=destino, seed_utilizada=tarefa["seed"],
        construtivos_a_executar=[], config=ExperimentConfig(
            solucao_inicial=str(inicial / entrada.stem / "melhor.json"),
            seed_construcao_esperada=plano["sementes_construcao"][tarefa["instancia"]],
            inicial_sha256_esperado=identidade.get("sha256"),
            manifesto_iniciais_obrigatorio=nova,
            parametros_alns=plano["parametros_efetivos"][tarefa["config"]],
            perfil_pesos=carregar_perfil_pesos(RAIZ / "config/ufes/pesos_soft.toml"),
        ),
    )
    return 0 if (resultado["orcamento"]["orcamento_completo"]
                 and resultado["depois"]["avaliacao"]["hard_ok"]
                 and resultado["execucao_status"] == "concluida") else 1


def comparar_pares(linhas: list[dict], plano: dict) -> list[dict]:
    """Diferença elite - referência: negativa favorece a elite; só pares válidos."""
    validos = {(r["config"], r["instancia"], r["seed"]): r for r in linhas
               if r["hard_ok"] and r["orcamento_completo"]
               and r["execucao_status"] == "concluida"}
    grupos = []
    for nome in plano["configuracoes"]:
        if nome == "referencia":
            continue
        for instancia in plano["sementes_construcao"]:
            pares = []
            for seed in plano["sementes_alns"]:
                ref = validos.get(("referencia", instancia, seed))
                atual = validos.get((nome, instancia, seed))
                if ref is not None and atual is not None:
                    pares.append({"seed": seed, "fo_referencia": ref["fo"],
                                  "fo_config": atual["fo"],
                                  "diferenca": atual["fo"] - ref["fo"],
                                  "diferenca_tempo_s": atual["tempo_s"] - ref["tempo_s"]})
            difs = [p["diferenca"] for p in pares]
            grupos.append({
                "config": nome, "instancia": instancia, "n_pares": len(pares),
                "pares_previstos": len(plano["sementes_alns"]),
                "diferenca_media": statistics.mean(difs) if difs else None,
                "diferenca_mediana": statistics.median(difs) if difs else None,
                "diferenca_desvio": statistics.stdev(difs) if len(difs) > 1 else None,
                "vitorias": sum(d < 0 for d in difs), "empates": sum(d == 0 for d in difs),
                "derrotas": sum(d > 0 for d in difs), "pares": pares,
            })
    return grupos


def resumir(destino: Path, plano: dict) -> dict:
    linhas = []
    for tarefa in plano["tarefas"]:
        path = registro(destino, tarefa)
        if not registro_existe(path):
            continue
        r = ler_registro(path)
        metricas = metricas_trajetoria(r)
        linhas.append({
            **tarefa, "registro": str(path.relative_to(destino)),
            "fo_inicial": r["antes"]["avaliacao"]["objetivo"],
            "fo": r["depois"]["avaliacao"]["objetivo"],
            "componentes": r["depois"]["avaliacao"]["soft_custos"],
            "hard_ok": r["depois"]["avaliacao"]["hard_ok"],
            "orcamento_completo": r["orcamento"]["orcamento_completo"],
            "execucao_status": r["execucao_status"],
            "iteracoes": r["orcamento"]["iteracoes_executadas"],
            "tempo_s": r["tempos_s"]["alns"],
            "aulas_alteradas": r["comparacao"]["aulas_alteradas"],
            **{nome: metricas[nome] for nome in (
                "remocoes_pedidas_media", "remocoes_efetivas_media", "candidatas_incompletas",
                "pioras_cauda", "pioras_aceitas_cauda")},
            "operadores": r["alns"]["operadores"],
        })
    grupos = []
    for nome in plano["configuracoes"]:
        for inst in plano["sementes_construcao"]:
            rs = [r for r in linhas if r["config"] == nome and r["instancia"] == inst]
            validos = [r for r in rs if r["hard_ok"] and r["orcamento_completo"]
                       and r["execucao_status"] == "concluida"]
            fos = [r["fo"] for r in validos]
            grupos.append({
                "config": nome, "instancia": inst, "n": len(rs), "n_validos": len(fos),
                "fo_media": statistics.mean(fos) if fos else None,
                "fo_mediana": statistics.median(fos) if fos else None,
                "fo_min": min(fos) if fos else None, "fo_max": max(fos) if fos else None,
                "fo_desvio": statistics.stdev(fos) if len(fos) > 1 else None,
                "tempo_medio_s": statistics.mean(r["tempo_s"] for r in rs) if rs else None,
            })
    completo = len(linhas) == len(plano["tarefas"]) and all(
        r["hard_ok"] and r["orcamento_completo"] and r["execucao_status"] == "concluida"
        for r in linhas)
    resumo = {"previstas": len(plano["tarefas"]), "registradas": len(linhas),
              "completo": completo, "grupos": grupos, "execucoes": linhas,
              "comparacoes_pareadas": comparar_pares(linhas, plano)}
    escrever_json(destino / "resumo.json", resumo)
    return resumo


def tarefa_id(tarefa: dict) -> str:
    return f"{Path(tarefa['instancia']).stem}:{tarefa['config']}:{tarefa['seed']}"


def registrar_estado_piloto(destino: Path, resumo: dict) -> None:
    """Todos os resultados ficam registrados; factibilidade não define conclusão."""
    for linha in resumo["execucoes"]:
        concluida = linha["execucao_status"] == "concluida"
        registrar_tarefa(
            destino, tarefa_id(linha), estado="concluida" if concluida else "interrompida",
            valido=bool(concluida and linha["orcamento_completo"]),
            factivel=linha["hard_ok"], fo=linha["fo"],
            componentes=linha["componentes"], tempo_s=linha["tempo_s"],
            iteracoes=linha["iteracoes"], orcamento_completo=linha["orcamento_completo"],
        )


def executar(destino: Path) -> int:
    destino = caminho_output(destino, raiz=raiz_dados())
    plano = validar_plano(destino)
    codigo = plano.get("codigo")
    retorno = relancar(RAIZ, ["tuning/irace/bin/piloto_parametros.py", "--executar", str(destino)],
                       preservar=bool(codigo and codigo["tipo"] == "revisao_git"), codigo=codigo)
    if retorno is not None:
        return retorno
    gerenciada = (destino / "catalogo.json").exists()
    estado = (json.loads((destino / "estado.json").read_bytes())["estado"]
              if gerenciada else None)
    if estado == "completa":
        raise ValueError("Piloto completo; use --resumir para consultar seus resultados.")
    if estado == "parcial":
        destino = reabrir_campanha(raiz_dados(), destino)
    lock = destino / "em_uso.lock"
    with lock.open("x") as f:
        f.write(str(os.getpid()))
    try:
        codigo = _executar(destino)
    except BaseException as exc:
        lock.unlink()
        if gerenciada:
            encerrar_campanha(raiz_dados(), destino, motivo=f"{type(exc).__name__}: {exc}")
        raise
    else:
        lock.unlink()
        if gerenciada:
            plano = validar_plano(destino)
            registrar_estado_piloto(destino, resumir(destino, plano))
            final = encerrar_campanha(raiz_dados(), destino)
            print(f"Campanha salva: {final}", flush=True)
        return codigo
    finally:
        if lock.exists():
            lock.unlink()


def _executar(destino: Path) -> int:
    plano = validar_plano(destino)
    fontes = fontes_campanha(destino, plano)
    script = fontes / "tuning/irace/bin/piloto_parametros.py"
    pendentes = [(i, t) for i, t in enumerate(plano["tarefas"])
                 if not registro_existe(registro(destino, t))]
    inicio = time.perf_counter()

    def chamar(item: tuple) -> tuple:
        i, tarefa = item
        with open(os.devnull, "w", encoding="utf-8") as log:
            result = subprocess.run(
                [sys.executable, "-B", str(script), "--worker", str(destino), str(i)],
                cwd=fontes, stdout=log, stderr=subprocess.STDOUT,
                env={**os.environ, "PYTHONHASHSEED": "0", "PYTHONUTF8": "1"},
            )
        return tarefa, result.returncode

    print(f"Executando {len(pendentes)} pendentes", flush=True)
    with ThreadPoolExecutor(max_workers=plano["parallel"]) as pool:
        futuros = [pool.submit(chamar, t) for t in pendentes]
        for pronto, futuro in enumerate(as_completed(futuros), 1):
            tarefa, rc = futuro.result()
            print(f"{pronto}/{len(pendentes)} {tarefa} rc={rc}", flush=True)
    resumo = resumir(destino, plano)
    consolidar_registros(destino / "outputs/execucoes")
    print(f"Registros: {resumo['registradas']}/{resumo['previstas']}; "
          f"completo={resumo['completo']}; parede={time.perf_counter() - inicio:.1f}s")
    return 0 if resumo["completo"] else 1


def main() -> int:
    """Prepara, executa ou resume um piloto pareado com entradas e fontes congeladas."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--saida", type=Path)
    ap.add_argument("--nome", help="Cria campanha UFES/ALNS; classifica ao encerrar.")
    ap.add_argument("--teste", action="store_true",
                    help="Ensaio descartável no slot UFES/ALNS/diagnostico.")
    ap.add_argument("--preparar", action="store_true")
    ap.add_argument("--executar", type=Path)
    ap.add_argument("--resumir", type=Path)
    ap.add_argument("--worker", nargs=2, metavar=("PASTA", "INDICE"))
    ap.add_argument("--cenario", default=CENARIO)
    ap.add_argument("--configs", type=int, default=None, help="Total, incluindo referência.")
    ap.add_argument("--sementes", type=int, default=None)
    ap.add_argument("--semente-base", type=int, default=20260910)
    ap.add_argument("--semente-configs", type=int, default=20260910)
    ap.add_argument("--parallel", type=int, default=None)
    ap.add_argument("--iters", type=int, default=None,
                    help="Omitir: horizonte do protocolo selecionado; menor só para smoke.")
    ap.add_argument("--tempo-max-s", type=float, default=None)
    ap.add_argument("--dir-construtivos", type=Path)
    ap.add_argument("--instancias", nargs="+", choices=[*TREINO, "toy_UFES.ctt"],
                    default=None)
    args = ap.parse_args()
    codigo = None
    if args.executar:
        codigo = json.loads((caminho_output(args.executar) / "plano.json").read_bytes()).get("codigo")
    retorno = relancar(RAIZ, ["tuning/irace/bin/piloto_parametros.py", *sys.argv[1:]],
                       preservar=(not (args.teste or args.worker or args.resumir or args.executar)
                                   or bool(codigo and codigo["tipo"] == "revisao_git")),
                       codigo=codigo)
    if retorno is not None:
        return retorno
    if args.teste and (args.nome or args.saida or args.preparar or args.executar
                       or args.resumir or args.worker):
        ap.error("--teste executa um ensaio novo; não combinar com destinos ou retomada.")
    if args.worker:
        return worker(Path(args.worker[0]), int(args.worker[1]))
    if args.executar:
        return executar(caminho_output(args.executar, raiz=raiz_dados()))
    if args.resumir:
        destino = caminho_output(args.resumir, raiz=raiz_dados())
        resumir(destino, validar_plano(destino))
        return 0
    args.configs = args.configs if args.configs is not None else (2 if args.teste else 12)
    args.sementes = args.sementes if args.sementes is not None else (1 if args.teste else 5)
    args.parallel = args.parallel if args.parallel is not None else (2 if args.teste else 6)
    if not args.instancias:
        from timetable.experiments.protocolo_irace import instancias_treino

        args.instancias = (["toy_UFES.ctt"] if args.teste else [p.name for p in
            instancias_treino(RAIZ / f"tuning/irace/scenarios/{args.cenario}/scenario.txt", RAIZ)])
    if args.teste and args.iters is None:
        args.iters = 20
    if args.teste and args.tempo_max_s is None:
        args.tempo_max_s = 60
    if args.nome and args.saida:
        ap.error("Use --nome ou --saida, não ambos.")
    if args.nome:
        args.saida = resolver_campanha(raiz_dados(), nome_seguro(args.nome),
                                      finalidade=getattr(args, "finalidade", "sensibilidade"))
        if args.saida.exists():
            ap.error("Campanha já existe; use --executar ou outro nome.")
    if not args.saida and not args.teste:
        ap.error("Informe --nome/--saida para preservar ou --teste para substituir.")
    if (args.saida and args.saida.resolve().parent !=
            raiz_dados() / "outputs/ufes/alns/campanhas"):
        ap.error("--saida deve usar outputs/ufes/alns/campanhas/NOME.")
    if min(args.configs, args.sementes, args.parallel) < 1 or args.configs < 2:
        ap.error("Use pelo menos duas configurações; sementes e processos positivos.")
    if len(set(args.instancias)) != len(args.instancias):
        ap.error("Não repita instâncias; --sementes já define as repetições.")
    if args.teste:
        with area_teste(raiz_dados(), "piloto") as pasta:
            args.saida = pasta / "ensaio"
            destino = preparar(args)
            codigo = executar(destino)
            if codigo:
                raise SystemExit(codigo)
        print(f"Ensaio salvo em {caminho_teste(raiz_dados(), 'piloto') / 'atual/ensaio'}")
        return 0
    destino = preparar(args)
    return 0 if args.preparar else executar(destino)


if __name__ == "__main__":
    raise SystemExit(main())
