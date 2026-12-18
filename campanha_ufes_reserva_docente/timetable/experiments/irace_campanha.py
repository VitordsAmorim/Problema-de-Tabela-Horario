"""Campanhas irace executadas com fontes congelados, sem alterar registros ALNS."""
from __future__ import annotations

import argparse
import csv
import io
import math
import os
import platform
import re
import shutil
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from importlib.metadata import distributions
from pathlib import Path

from timetable.core.caminhos import caminho_projeto
from timetable.experiments.armazenamento import nome_seguro
from timetable.experiments.artefatos import escrever_json, sha256_arquivo
from timetable.experiments.campanha import execucao_campanha
from timetable.experiments.catalogo import (
    encerrar_campanha,
    reabrir_campanha,
    registrar_campanha,
    registrar_tarefa,
    resolver_campanha,
)
from timetable.experiments.fechamento import _fontes, inventario, ler
from timetable.experiments.iniciais import preparar_conjunto
from timetable.experiments.irace_colecao import contar_avisos, gravar_metadado, metadado_existe
from timetable.experiments.irace_resultados import compactar_avaliacoes, resumir_rodada
from timetable.experiments.revisoes import (
    codigo_em_execucao,
    fontes_campanha,
    raiz_dados,
    relancar,
)

RAIZ = Path(__file__).resolve().parents[2]


def ambiente(rscript: str) -> dict:
    r = subprocess.run([rscript, "--vanilla", "-e",
                        'cat(as.character(getRversion()), "\\n", '
                        'as.character(packageVersion("irace")), sep="")'],
                       capture_output=True, text=True, check=True)
    return {"python": platform.python_version(), "r_irace": r.stdout.strip(),
            "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
            "dependencias": sorted(f"{d.metadata['Name']}=={d.version}"
                                   for d in distributions())}


def fontes_projeto(raiz: Path) -> dict[str, str]:
    paths = list((raiz / "timetable").rglob("*.py"))
    paths += [p for p in (raiz / "tuning/irace").rglob("*")
              if p.is_file() and "__pycache__" not in p.parts
              and (p.suffix in {".py", ".R", ".txt", ".toml", ".ps1", ".sh", ".bat"}
                   or p.name == "target-runner")]
    paths += list((raiz / "data/instances/ufes").glob("*.txt"))
    paths += list((raiz / "data/instances/ufes").glob("*.ctt"))
    paths += [raiz / p for p in ("config/ufes/experimento.toml", "config/ufes/pesos_soft.toml",
                                "requirements-lock.txt", "pyproject.toml")]
    return {p.relative_to(raiz).as_posix(): sha256_arquivo(p) for p in sorted(set(paths))}


def preparar(destino: Path, cenario: str, protocolo: dict, runtime: dict,
             *, raiz: Path = RAIZ, preservar: bool = True) -> dict:
    """Cria uma vez; código, ambiente e orçamento divergentes exigem outra campanha."""
    nome_seguro(cenario)
    if not (raiz / f"tuning/irace/scenarios/{cenario}/scenario.txt").is_file():
        raise ValueError("Cenário ativo inexistente.")
    if runtime["python"] != "3.11.9" or runtime["pythonhashseed"] != "0":
        raise ValueError("Use Python 3.11.9 e PYTHONHASHSEED=0.")
    hashes = fontes_projeto(raiz)
    codigo = (codigo_em_execucao(raiz) if preservar else
              {"tipo": "checkout_descartavel", "raiz": str(raiz)})
    opcoes_iniciais = {}
    if cenario in {"smoke_toy", "alns_reativo_740_4inst", "alns_reativo_1480"}:
        from timetable.experiments.protocolo_irace import instancias_treino

        opcoes_iniciais["instancias"] = instancias_treino(
            raiz / f"tuning/irace/scenarios/{cenario}/scenario.txt", raiz)
    if destino.exists():
        m = ler(destino / "manifesto.json")
        if (m.get("tipo") != "campanha_irace" or m["cenario"] != cenario
                or m["protocolo"] != protocolo or m["ambiente"] != runtime
                or m["hashes"] != hashes):
            raise ValueError("Campanha incompatível com fontes/ambiente/protocolo atuais.")
        _fontes(destino, m)
        preparar_conjunto(destino / "construtivos", **opcoes_iniciais)
        if inventario(destino / "construtivos") != m["iniciais_hashes"]:
            raise ValueError("Iniciais da campanha alteradas.")
        return m
    destino.mkdir(parents=True, exist_ok=False)
    preparar_conjunto(destino / "construtivos", **opcoes_iniciais)
    m = {"versao": 2, "tipo": "campanha_irace", "cenario": cenario,
         "retencao": {"formato": "irace_sqlite_v2", "captura_original": True},
         "protocolo": protocolo, "ambiente": runtime, "hashes": hashes,
         "codigo": codigo,
         "iniciais_hashes": inventario(destino / "construtivos"),
         "commit": codigo.get("commit"), "criado": datetime.now(timezone.utc).isoformat()}
    escrever_json(destino / "manifesto.json", m, exclusivo=True)
    _fontes(destino, m)
    return m


def inspecionar_rdata(path: Path, rscript: str, script: Path | None = None) -> dict:
    script = script or RAIZ / "tuning/irace/bin/registro_campanha.R"
    p = subprocess.run([rscript, "--vanilla", str(script), "inspecionar", str(path)],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    rows = list(csv.DictReader(io.StringIO(p.stdout)))
    if len(rows) != 1:
        raise ValueError("Resposta inválida ao conferir Rdata.")
    return rows[0]


def _processo_ativo(pid: int) -> bool:
    if pid <= 0:
        raise ValueError("PID inválido no registro operacional.")
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
    # os.kill(pid, 0) não serve como consulta no Windows: pode encerrar o PID.
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        erro = ctypes.get_last_error()
        if erro == 87:  # ERROR_INVALID_PARAMETER: PID já não existe.
            return False
        if erro == 5:  # Acesso negado: não há prova de que terminou.
            return True
        raise ctypes.WinError(erro)
    try:
        codigo = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(codigo)):
            raise ctypes.WinError(ctypes.get_last_error())
        return codigo.value == 259  # STILL_ACTIVE
    finally:
        kernel.CloseHandle(handle)


def reconhecer_interrupcao(destino: Path, motivo: str) -> None:
    """Reconhece morte comprovada, antes do encerramento parcial explícito.

    Não reescreve manifestos nem resultados científicos. Um processo vivo ou
    um registro de outra máquina impede a alteração do estado operacional.
    """
    estado = ler(destino / "estado.json")
    pendentes = []
    for tarefa_id, tarefa in estado["tarefas"].items():
        if tarefa["estado"] != "em_execucao":
            continue
        base = destino / tarefa_id
        ultima = [base, *sorted(base.glob("tentativa_*"))][-1]
        path = ultima / "execucao.json"
        operacional = ler(path)
        pids = [operacional["pid"]]
        if operacional.get("worker_pid"):
            pids.append(operacional["worker_pid"])
        if operacional.get("host") != platform.node() or any(_processo_ativo(p) for p in pids):
            raise ValueError("Rodada ativa ou de outra máquina; interrupção não comprovada.")
        pendentes.append((tarefa_id, path, operacional))
    lock = destino / "em_uso.lock"
    if lock.exists():
        host, pid = lock.read_text(encoding="utf-8").strip().rsplit(":", 1)
        if host != platform.node() or _processo_ativo(int(pid)):
            raise ValueError("Lock de processo vivo ou de outra máquina; aguarde o encerramento.")
    for tarefa_id, path, operacional in pendentes:
        operacional.update(estado="falhou", interrupcao_reconhecida=motivo,
                           fim=datetime.now(timezone.utc).isoformat())
        gravar_metadado(path, operacional)
        registrar_tarefa(destino, tarefa_id, estado="interrompida", valido=False, motivo=motivo)
    lock.unlink(missing_ok=True)


@contextmanager
def _acompanhar_rodada(destino: Path, rodada: Path, numero: int, gerenciada: bool):
    """Publica o estado da campanha somente depois do encerramento dos workers."""
    if not gerenciada:
        yield
        return
    tarefa = f"rodada_{numero:02d}"
    lock = destino / "em_uso.lock"
    with lock.open("x", encoding="utf-8") as arquivo:
        arquivo.write(f"{platform.node()}:{os.getpid()}\n")
    try:
        try:
            registrar_tarefa(destino, tarefa, estado="em_execucao", valido=False)
            yield
        finally:
            lock.unlink()
    except BaseException as exc:
        registrar_tarefa(destino, tarefa, estado="falhou", valido=False,
                          motivo=f"{type(exc).__name__}: {exc}")
        novo = encerrar_campanha(raiz_dados(), destino, motivo=f"Rodada {numero} interrompida.")
        print(f"Campanha parcial preservada: {novo}", file=sys.stderr)
        raise
    else:
        resultado = ler(rodada / "resultado_irace.json")
        registrar_tarefa(destino, tarefa, valido=resultado["elegivel"],
                          avisos_orcamento=resultado["avisos_orcamento"],
                          avaliacoes=int(resultado["avaliacoes"]),
                          captura=resultado["captura"],
                          motivo=None if resultado["elegivel"] else
                          "Avaliações ausentes, inviáveis ou com orçamento incompleto.")
        previstas = ler(destino / "manifesto.json")["protocolo"]["rodadas"]
        encerradas = 0
        for n in range(1, previstas + 1):
            base = destino / f"rodada_{n:02d}"
            ultima = [base, *sorted(base.glob("tentativa_*"))][-1]
            estado = ultima / "execucao.json"
            if metadado_existe(estado) and ler(estado)["estado"] == "concluida":
                encerradas += 1
        if encerradas == previstas:
            novo = encerrar_campanha(raiz_dados(), destino,
                                     motivo="Todas as rodadas previstas foram encerradas.")
            print(f"Campanha encerrada: {novo}")


def executar(args: argparse.Namespace, destino: Path | None = None) -> int:
    gerenciada = destino is None
    destino = destino or resolver_campanha(raiz_dados(), nome_seguro(args.campanha),
                                          finalidade="sintonia")
    if (destino / "em_uso.lock").exists():
        raise ValueError("Campanha em uso. Se o processo morreu, reconheça a interrupção "
                         "com --encerrar-parcial MOTIVO antes de retomar.")
    if any((raiz_dados() / "outputs/acervo/ufes" / f"{nome}.zip").exists()
           for nome in (destino.name, f"ufes__alns__{destino.name}")):
        raise ValueError("Campanha fechada; não acrescentar rodadas ao acervo publicado.")
    if (not 1 <= args.rodada <= args.rodadas or args.iters < 1
            or not math.isfinite(args.tempo) or args.tempo <= 0
            or args.parallel < 0 or args.max_experiments < 0):
        raise ValueError("Rodada ou orçamento inválido.")
    if args.seed <= 0:
        texto = (RAIZ / f"tuning/irace/scenarios/{args.cenario}/scenario.txt"
                 ).read_text(encoding="utf-8-sig")
        match = re.search(r"(?m)^\s*seed\s*=\s*(\d+)\s*(?:#.*)?$", texto)
        if not match:
            raise ValueError("Informe uma semente positiva explícita.")
        args.seed = int(match[1]) + args.rodada - 1
    seed_base = args.seed - args.rodada + 1
    if seed_base <= 0:
        raise ValueError("A semente inicial do plano deve ser positiva.")
    protocolo = {"rodadas": args.rodadas, "iters": args.iters, "tempo": args.tempo,
                 "seed_irace_base": seed_base,
                 "parallel": args.parallel, "max_experiments": args.max_experiments,
                 "solver": os.environ.get("TT_IRACE_SOLVER", "alns_proposto"),
                 "selecao": os.environ.get("TT_IRACE_SELECAO", "selecao_reativa"),
                 "temperatura": os.environ.get("TT_IRACE_TEMPERATURA_MODO", "auto")}
    m = preparar(destino, args.cenario, protocolo, ambiente(args.rscript),
                 preservar=not getattr(args, "teste", False))
    if gerenciada:
        registrar_campanha(
            destino, finalidade="sintonia",
            tarefas=[{"id": f"rodada_{n:02d}", "rodada": n,
                      "seed_irace": seed_base + n - 1}
                     for n in range(1, args.rodadas + 1)],
            metadados={"cenario": args.cenario,
                       "manifesto_sha256": sha256_arquivo(destino / "manifesto.json")},
        )
    if args.preparar:
        print(f"Campanha preparada: {destino}")
        return 0
    rodada_base = destino / f"rodada_{args.rodada:02d}"
    rodada = rodada_base
    if rodada.exists() and not args.recuperar:
        raise FileExistsError(f"Rodada preservada já existe: {rodada}")
    recuperacao = None
    if args.recuperar:
        if args.recuperar == "auto":
            raise ValueError("Retomada exige caminho explícito da rodada interrompida.")
        recuperacao = Path(args.recuperar).resolve()
        if recuperacao.is_dir():
            recuperacao /= "irace.Rdata"
        anterior = ler(recuperacao.parent / "rodada.json")
        if (not recuperacao.is_relative_to(rodada_base) or anterior["seed_irace"] != args.seed
                or anterior["manifesto_sha256"] != sha256_arquivo(destino / "manifesto.json")
                or ler(recuperacao.parent / "execucao.json")["estado"] != "falhou"):
            raise ValueError("Retomada exige tentativa falha da mesma rodada e semente.")
        tentativas = [rodada_base, *sorted(rodada_base.glob("tentativa_*"))]
        if recuperacao.parent != tentativas[-1]:
            raise ValueError("Retome somente a última tentativa da rodada.")
        rodada = rodada_base / f"tentativa_{len(tentativas) + 1:02d}"
    for pasta in destino.glob("rodada_*"):
        if ler(pasta / "rodada.json")["seed_irace"] == args.seed and recuperacao is None:
            raise ValueError("Semente repetida entre corridas independentes.")
    if gerenciada:
        rodada_relativa = rodada.relative_to(destino)
        recuperacao_relativa = recuperacao.relative_to(destino) if recuperacao else None
        destino = reabrir_campanha(raiz_dados(), destino)
        rodada_base = destino / f"rodada_{args.rodada:02d}"
        rodada = destino / rodada_relativa
        recuperacao = destino / recuperacao_relativa if recuperacao_relativa else None
    rodada.mkdir()
    if recuperacao is None:
        reservas = destino / "sementes"
        reservas.mkdir(exist_ok=True)
        escrever_json(reservas / f"{args.seed}.json", {"rodada": args.rodada}, exclusivo=True)
    fontes = fontes_campanha(destino, m)
    inicial = destino / "construtivos/manifesto.json"
    perfil = caminho_projeto("config/pesos_soft.toml", raiz=fontes)
    env = {k: v for k, v in os.environ.items() if not k.startswith("TT_")}
    env.update(TT_PYTHON=sys.executable, PYTHONHASHSEED="0", PYTHONUTF8="1",
               PYTHONDONTWRITEBYTECODE="1", TT_IRACE_EXECDIR=str(rodada),
               TT_IRACE_ITERS=str(args.iters), TT_IRACE_TEMPO_MAX_S=str(args.tempo),
               TT_IRACE_SOLVER=protocolo["solver"], TT_IRACE_SELECAO=protocolo["selecao"],
               TT_IRACE_TEMPERATURA_MODO=protocolo["temperatura"],
               TT_IRACE_INICIAIS_MANIFESTO=str(inicial),
               TT_IRACE_INICIAIS_SHA256=sha256_arquivo(inicial),
               TT_IRACE_CAPTURAR_RESULTADOS="1",
               TT_IRACE_PESOS_SOFT=str(perfil), TT_IRACE_PESOS_SHA256=sha256_arquivo(perfil))
    proto = fontes / f"tuning/irace/scenarios/{args.cenario}/protocolo.toml"
    if proto.exists():
        env["TT_IRACE_PROTOCOLO"] = str(proto)
    runner = "tuning/irace/target-runner" + (".bat" if os.name == "nt" else "")
    if os.name != "nt":
        (fontes / runner).chmod(0o755)
    cmd = [args.rscript, "--vanilla", str(fontes / "tuning/irace/bin/registro_campanha.R"),
           "executar", "--scenario", f"tuning/irace/scenarios/{args.cenario}/scenario.txt",
           "--target-runner", runner, "--exec-dir", str(rodada),
           "--log-file", "irace.Rdata", "--seed", str(args.seed)]
    for flag, value in (("--parallel", args.parallel),
                        ("--max-experiments", args.max_experiments)):
        if value:
            cmd += [flag, str(value)]
    if recuperacao:
        shutil.copy2(recuperacao, rodada / "recuperacao.Rdata")
        cmd += ["--recovery-file", str(rodada / "recuperacao.Rdata")]
    meta = {"rodada": args.rodada, "tentativa": len(tentativas) + 1 if recuperacao else 1,
            "seed_irace": args.seed,
            "manifesto_sha256": sha256_arquivo(destino / "manifesto.json"),
            "retomada_de": recuperacao.relative_to(destino).as_posix() if recuperacao else None,
            "recuperacao_sha256": sha256_arquivo(recuperacao) if recuperacao else None,
            "comando": cmd, "host": platform.node(), "plataforma": platform.platform(),
            "processador": platform.processor(), "cpus": os.cpu_count(), "ambiente": env}
    # Somente variáveis experimentais, nunca credenciais herdadas do processo.
    meta["ambiente"] = {k: v for k, v in env.items()
                        if k.startswith("TT_") or k in {"PYTHONHASHSEED", "PYTHONUTF8"}}
    gravar_metadado(rodada / "rodada.json", meta, exclusivo=True)
    with _acompanhar_rodada(destino, rodada, args.rodada, gerenciada), execucao_campanha(rodada, irace=True):
        log_path = rodada / "irace.stdout.log"
        with log_path.open("x+", encoding="utf-8") as log:
            proc = subprocess.Popen(cmd, cwd=fontes, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True,
                                    encoding="utf-8", errors="replace",
                                    creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP
                                                   if os.name == "nt" else 0),
                                    start_new_session=os.name != "nt")
            # Se o supervisor morrer, a retomada também confere o processo R.
            operacional = ler(rodada / "execucao.json")
            operacional["worker_pid"] = proc.pid
            gravar_metadado(rodada / "execucao.json", operacional)
            try:
                for line in proc.stdout:
                    log.write(line)
                    log.flush()
                    if log.tell() > 1024 * 1024:
                        cauda = log_path.read_bytes()[-1024 * 1024:].decode("utf-8", "replace")
                        log.seek(0)
                        log.write(cauda)
                        log.truncate()
                    if args.verboso or re.match(r"^(\||#.*(Iteration|Finished)|Error|Warning)", line):
                        print(line, end="", flush=True)
                rc = proc.wait()
            except BaseException:
                # Não deixar workers escrevendo depois de registrar a interrupção.
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                                   capture_output=True, check=False)
                else:
                    import signal
                    os.killpg(proc.pid, signal.SIGTERM)
                proc.wait()
                raise
        if rc:
            raise RuntimeError(f"irace terminou com código {rc}. Consulte {rodada}")
        _fontes(destino, m)
        registro = inspecionar_rdata(rodada / "irace.Rdata", args.rscript,
                                    fontes / "tuning/irace/bin/registro_campanha.R")
        registro["rdata_sha256"] = sha256_arquivo(rodada / "irace.Rdata")
        if int(registro["seed"]) != args.seed:
            raise ValueError("A semente efetiva do Rdata diverge da rodada planejada.")
        registro["avisos_orcamento"] = contar_avisos(rodada, "avisos_orcamento.log")
        registro["captura"] = resumir_rodada(rodada_base)
        # Uma retomada conserva as avaliações anteriores e soma as novas.
        if recuperacao is not None:
            for tentativa in [rodada_base, *sorted(rodada_base.glob("tentativa_*"))]:
                if tentativa == rodada:
                    break
                registro["avisos_orcamento"] += contar_avisos(tentativa, "avisos_orcamento.log")
        registro["elegivel"] = bool(
            registro["captura"]["avaliacoes"] >= int(registro["avaliacoes"])
            and registro["captura"]["elegiveis"] > 0
            and registro["captura"]["inelegiveis"] == 0
            and registro["avisos_orcamento"] == 0
        )
        for tentativa in [rodada_base, *sorted(rodada_base.glob("tentativa_*"))]:
            compactar_avaliacoes(tentativa)
        gravar_metadado(rodada / "resultado_irace.json", registro, exclusivo=True)
    print(f"Rodada {args.rodada} concluída: {destino.name}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--campanha")
    p.add_argument("--teste", action="store_true",
                   help="Racing descartável; orçamento continua sendo o informado.")
    # 740 para uso local; o cenário de 1480 continua disponível explicitamente.
    p.add_argument("--cenario", default="alns_reativo_740_4inst")
    p.add_argument("--rscript", default="Rscript")
    p.add_argument("--rodada", type=int, default=1)
    p.add_argument("--rodadas", type=int, default=3)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--iters", type=int, default=None,
                   help="Omitir: horizonte do protocolo do cenário selecionado.")
    p.add_argument("--tempo", type=float, default=2400)
    p.add_argument("--parallel", type=int, default=0)
    p.add_argument("--max-experiments", type=int, default=0)
    p.add_argument("--recuperar")
    p.add_argument("--preparar", action="store_true")
    p.add_argument("--verboso", action="store_true")
    p.add_argument("--encerrar-parcial", metavar="MOTIVO",
                   help="Encerra a campanha preparada, preservando seu resultado parcial.")
    try:
        args = p.parse_args()
        codigo = None
        if args.campanha:
            existente = resolver_campanha(raiz_dados(), nome_seguro(args.campanha))
            if (existente / "manifesto.json").is_file():
                codigo = ler(existente / "manifesto.json").get("codigo")
        retorno = relancar(RAIZ, ["-m", "timetable.experiments.irace_campanha", *sys.argv[1:]],
                           preservar=not args.teste and not args.encerrar_parcial, codigo=codigo)
        if retorno is not None:
            return retorno
        if args.iters is None:
            from timetable.experiments.protocolo_irace import carregar_protocolo

            nome_seguro(args.cenario)
            args.iters = carregar_protocolo(
                RAIZ / f"tuning/irace/scenarios/{args.cenario}/protocolo.toml")["iters"]
        if args.encerrar_parcial:
            if not args.campanha or args.teste or args.recuperar or args.preparar:
                p.error("--encerrar-parcial exige --campanha e nenhum modo de execução.")
            destino = resolver_campanha(raiz_dados(), nome_seguro(args.campanha),
                                       finalidade="sintonia")
            reconhecer_interrupcao(destino, args.encerrar_parcial)
            destino = encerrar_campanha(raiz_dados(), destino, motivo=args.encerrar_parcial)
            print(f"Campanha encerrada: {destino}")
            return 0
        if args.teste:
            if args.campanha or args.recuperar or args.preparar or args.rodada != 1:
                p.error("--teste executa uma corrida nova em área substituível.")
            from timetable.experiments.armazenamento import area_teste
            args.rodadas = 1
            with area_teste(raiz_dados(), "irace_campanha", problema="ufes", algoritmo="alns",
                            finalidade="diagnostico") as destino:
                retorno = executar(args, destino / "campanha")
                resultado = ler(destino / "campanha/rodada_01/resultado_irace.json")
                if (retorno != 0 or resultado.get("elegivel") is not True
                        or resultado.get("avisos_orcamento", 0)):
                    raise RuntimeError(
                        "Teste irace inelegível ou com orçamento truncado; "
                        "última execução válida preservada."
                    )
                return retorno
        if not args.campanha:
            p.error("Informe --campanha ou --teste.")
        return executar(args)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"Campanha recusada: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
