"""Campanha de ablação do ALNS na VIXNBK235659."""
import argparse
import ctypes
import datetime
import json
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import time
from contextlib import nullcontext
from dataclasses import asdict
from pathlib import Path

import buscas as b
from analise import FAMILIAS, relatorio
from auditar_sementes_vix import SEMENTES, TECNICAS
from estrategias import VARIANTES
from timetable.experiments.execucao_dedicada import impedir_suspensao
from timetable.experiments.persistencia import (
    escrever_atomico, serializar_json, sha256_bytes, travar_diretorio,
)

BASE = b.BASE
SAIDA = BASE / "outputs"
CAMPANHA = "ablacao_vix_01"
MAQUINA = "VIXNBK235659"
CONTROLE = SAIDA / CAMPANHA
DEPOSITO = CONTROLE / "iniciais_itc"
NOMES = {"itc": list(b.ITC), "ufes": list(b.UFES)}
PILOTO = {"itc": ["comp05"], "ufes": ["ALG_20251"]}
MODOS = ("conferir", "piloto", "executar", "status", "retomar", "completo", "relatorio")


def agora() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def hash_obj(obj: object) -> str:
    return sha256_bytes(serializar_json(obj))


def hash_arquivo(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def ler(p: Path) -> dict:
    obj = json.loads(p.read_bytes())
    if obj["sha256"] != hash_obj(obj["conteudo"]):
        raise ValueError(f"Arquivo alterado ou incompleto: {p}")
    return obj["conteudo"]


def salvar(p: Path, obj: dict) -> None:
    if p.exists():
        if hash_obj(ler(p)) != hash_obj(obj):
            raise ValueError(f"Preservado arquivo divergente: {p}")
        return
    escrever_atomico(p, serializar_json(dict(sha256=hash_obj(obj), conteudo=obj)))


def integridade() -> dict:
    p = BASE / "integridade.json"
    manifest = json.loads(p.read_bytes())
    for nome, esperado in manifest["sha256"].items():
        arq = BASE / nome
        if not arq.resolve().is_relative_to(BASE) or hash_arquivo(arq) != esperado:
            raise ValueError(f"Integridade divergente: {nome}")
    for p2 in b.MOTOR.rglob("*.py"):
        if p2.relative_to(BASE).as_posix() not in manifest["sha256"]:
            raise ValueError(f"Fonte adicional no motor: {p2}")
    if (len(NOMES["itc"]) != 14 or set(NOMES["ufes"]) != set(b.PERFIL["otimos_ufes"]["valores"])
            or len(NOMES["ufes"]) != 6 or any(not x["referencias_coerentes"]
            or x["melhor_conhecido"] is None for x in b.ALVOS.values())):
        raise ValueError("Instâncias de treino ou referências divergentes")
    seeds = [s for grupo in (SEMENTES, TECNICAS) for ss in grupo.values() for s in ss]
    antigas = {42, *(r["seed_construcao"] for r in b.INICIAIS.values())}
    if len(set(seeds)) != 26 or set(seeds) & antigas:
        raise ValueError("Colisão de sementes")
    assinatura = b.artefatos.assinatura_modelo()
    if any(r["modelo_sha256"] != assinatura for r in b.INICIAIS.values()):
        raise ValueError("A assinatura do modelo UFES diverge das iniciais")
    return dict(base=manifest["revisao_base"], pacote=hash_arquivo(p), modelo=assinatura)


def ambiente() -> dict:
    if platform.node().split(".")[0].upper() != MAQUINA or platform.system() != "Windows":
        raise RuntimeError(f"Coleta restrita ao Windows da {MAQUINA}.")
    if (sys.version_info[:3] != (3, 11, 9) or platform.python_implementation() != "CPython"
            or os.environ.get("PYTHONHASHSEED") != "0" or not sys.flags.no_site):
        raise RuntimeError("Use o lançador com CPython 3.11.9, -S e PYTHONHASHSEED=0")
    gpp = shutil.which("g++")
    if not gpp:
        raise RuntimeError("g++ ausente para o validador oficial")
    return dict(maquina=platform.node(), sistema=platform.platform(), cpu=platform.processor(),
                arquitetura=platform.machine(), logicos=os.cpu_count(), python=sys.version,
                threads=1, pythonhashseed=0, compilador=hash_arquivo(Path(gpp)),
                gpp=subprocess.check_output([gpp, "--version"], text=True).splitlines()[0])


def cpu() -> tuple[int, int]:
    idle, kernel, user = [ctypes.c_ulonglong() for _ in range(3)]
    if not ctypes.windll.kernel32.GetSystemTimes(
            ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        raise OSError("Não foi possível medir a ocupação da CPU")
    return idle.value, kernel.value + user.value


class RecursosIndisponiveis(RuntimeError):
    """A coleta deve aguardar CPU ou disco disponível na VIX."""


def conferir_carga() -> None:
    i1, t1 = cpu()
    time.sleep(3)
    i2, t2 = cpu()
    carga = 1 - (i2 - i1) / max(1, t2 - t1)
    print(f"Ocupação inicial da CPU {carga:.1%}")
    if carga > .20 or shutil.disk_usage(BASE).free < 2 * 1024**3:
        raise RecursosIndisponiveis("Reservar máquina livre e pelo menos 2 GiB antes da coleta")


def localizar() -> Path:
    nome = "benchmark_my_windows_machine.exe"
    if os.getenv("ITC_BENCHMARK"):
        exe = Path(os.environ["ITC_BENCHMARK"]).expanduser().resolve()
        if exe.is_file():
            return exe
        raise FileNotFoundError(f"ITC_BENCHMARK aponta para um arquivo ausente: {exe}")
    opcoes = list((BASE / "benchmark").rglob(nome))
    if len(opcoes) != 1:
        raise FileNotFoundError(f"Forneça o programa oficial {nome} em benchmark/ ou ITC_BENCHMARK")
    return opcoes[0].resolve()


def segundos(texto: str) -> int:
    numeros = re.findall(r"allowed to run your algorithm for\s+(\d+)\s+seconds? on this machine",
                         texto, re.IGNORECASE)
    if len(numeros) != 1 or int(numeros[0]) < 1:
        raise ValueError(f"Saída não reconhecida do benchmark oficial: {texto[-600:]}")
    return int(numeros[0])


def benchmark(exe: Path) -> dict:
    logs = []
    for i in range(2):
        print(f"Benchmark oficial do ITC {i+1}/2", flush=True)
        processo = subprocess.run([str(exe)], cwd=exe.parent, input="\n\n", text=True,
                                  capture_output=True, check=True, errors="replace", timeout=1800)
        logs.append(processo.stdout + "\n" + processo.stderr)
    limites = [segundos(log) for log in logs]
    if limites[0] != limites[1]:
        raise ValueError(f"Medições divergentes {limites}. Conferir a carga antes de repetir.")
    return dict(limite=limites[0], logs=logs, sha256=hash_arquivo(exe), data=agora())


def programar(piloto: bool) -> list[tuple]:
    # Blocos de Williams. As seis rotações equilibram posição e vizinhança.
    plano = []
    for problema, nomes in (PILOTO if piloto else NOMES).items():
        seeds = (TECNICAS if piloto else SEMENTES)[problema]
        rng = random.Random(263519 + int(piloto))
        ordem = rng.sample(VARIANTES, 6)
        for j, seed in enumerate(seeds):
            for nome in rng.sample(nomes, len(nomes)):
                turno = (j + nomes.index(nome)) % 6
                for k in (0, 1, 5, 2, 4, 3):
                    plano.append((problema, nome, seed, ordem[(turno + k) % 6]))
    if len(plano) != (36 if piloto else 1200) or len(set(plano)) != len(plano):
        raise ValueError("Matriz experimental divergente")
    return plano


def pasta(problema: str, piloto: bool) -> Path:
    return SAIDA / problema / "alns" / "campanhas" / CAMPANHA / ("piloto" if piloto else "estudo")


def caminho(tarefa: tuple, piloto: bool) -> Path:
    problema, nome, seed, v = tarefa
    return pasta(problema, piloto) / "recibos" / f"{nome}_{seed}_{v}.json"


def conferir_recibo(p: Path, tarefa: tuple, assinatura: str, piloto: bool) -> dict:
    r = ler(p)
    chave = tuple(r[k] for k in ("problema", "instancia", "seed", "variante"))
    if (chave != tarefa or r["protocolo"] != assinatura or r["piloto"] != piloto
            or not r["factivel"] or r["fo"] != sum(r["parcelas"].values())
            or r["tempo_melhor_s"] >= r["limite_s"] or not r["grade"]
            or (r["reaquecimento"] and not chave[3].endswith("+"))):
        raise ValueError(f"Recibo incompatível: {p}")
    return r


def lote(plano: dict, exe: Path, piloto: bool, somente_ler: bool = False) -> None:
    assinatura = hash_obj(plano)
    tarefas = programar(piloto)
    esperados = {caminho(t, piloto) for t in tarefas}
    for problema in NOMES:
        for p in (pasta(problema, piloto) / "recibos").glob("*.json"):
            if p not in esperados:
                raise ValueError(f"Recibo externo ao plano: {p}")
    existentes = {}
    selo = CONTROLE / ("piloto.json" if piloto else "conclusao.json")
    if selo.exists():
        anterior = ler(selo)
        if (anterior["plano"] != assinatura or
                anterior["recibos"] != [hash_arquivo(caminho(t, piloto)) for t in tarefas]):
            raise ValueError("O lote concluído perdeu recibos ou sofreu alteração")
    for t in tarefas:
        p = caminho(t, piloto)
        if p.exists():
            conferir_recibo(p, t, assinatura, piloto)
            existentes[t] = hash_arquivo(p)
    disparos = dict.fromkeys(NOMES, 0)
    linhas = {nome: [] for nome in NOMES}
    for i, t in enumerate(tarefas, 1):
        prob, nome, seed, variante = t
        p = caminho(t, piloto)
        if t in existentes:
            if existentes[t] != hash_arquivo(p):
                raise RuntimeError(f"Recibo modificado durante a execução: {p}")
        elif somente_ler:
            continue
        else:
            if i == 1 or i % 6 == 1:
                if integridade() != plano["revisao"]:
                    raise ValueError("Revisão alterada durante a coleta")
            print(f"{agora()} {p.parent.parent.name} {i}/{len(tarefas)} {nome} {seed} {variante}",
                  flush=True)
            inicio = agora()
            r = b.rodar(nome, seed, variante, plano["limites"][prob], plano["iniciais"][nome],
                        DEPOSITO, exe)
            r.update(protocolo=assinatura, piloto=piloto, inicio=inicio, fim=agora(), ordem=i)
            salvar(p, r)
        r = conferir_recibo(p, t, assinatura, piloto)
        if r["reaquecimento"]:
            disparos[prob] += 1
        if not piloto:
            linhas[prob].append({k: v for k, v in r.items()
                                 if k not in {"grade", "eventos", "probabilidades"}})
    if piloto:
        if sum(disparos.values()) == 0:
            raise ValueError("Nenhum disparo no piloto. Suspensa a coleta para diagnóstico.")
        salvar(CONTROLE / "piloto.json", dict(plano=assinatura, disparos=disparos,
               recibos=[hash_arquivo(caminho(t, True)) for t in tarefas]))
    else:
        for prob in NOMES:
            relatorio(pasta(prob, False), linhas[prob], NOMES[prob], SEMENTES[prob])
        if not somente_ler:
            salvar(CONTROLE / "conclusao.json", dict(plano=assinatura,
                   recibos=[hash_arquivo(caminho(t, False)) for t in tarefas]))


def status() -> None:
    arquivo_fila = CONTROLE / "fila" / "estado.json"
    if arquivo_fila.is_file():
        estado = json.loads(arquivo_fila.read_bytes())
        print(f"Fila da VIX: {estado['situacao']} ({estado['atualizado_em']})")
        if estado.get("motivo"):
            print(estado["motivo"])
    for piloto in (True, False):
        for prob in NOMES:
            tarefas = [t for t in programar(piloto) if t[0] == prob]
            n = sum(caminho(t, piloto).is_file() for t in tarefas)
            print("Piloto" if piloto else "Estudo", prob, f"{n}/{len(tarefas)} recibos")
    print("Conclusão registrada" if (CONTROLE / "conclusao.json").exists() else "Sem conclusão")


def executar(modo: str) -> None:
    if modo == "status":
        status()
        return
    if SAIDA.resolve() != SAIDA or not SAIDA.resolve().is_relative_to(BASE):
        raise ValueError("Saída externa recusada")
    revisao = integridade()
    if modo == "relatorio":
        plano = ler(CONTROLE / "protocolo.json")
        if plano["revisao"] != revisao:
            raise RuntimeError("Protocolo divergente")
        with travar_diretorio(CONTROLE):
            lote(plano, Path(), False, somente_ler=True)
        return
    amb = ambiente()
    if modo != "conferir":
        for nome in ("liberacao", "sementes_vix"):
            try:
                ler(CONTROLE / "fila" / f"{nome}.json")
            except FileNotFoundError:
                raise RuntimeError("Use o modo aguardar para conferir a fila e as sementes") from None
    bench = localizar()
    energia = nullcontext() if modo == "conferir" else impedir_suspensao()
    with travar_diretorio(CONTROLE), energia:
        if modo == "executar" and not (CONTROLE / "piloto.json").is_file():
            raise ValueError("Faça o piloto antes ou use completo")
        for f in ("protocolo", "preparo", "ambiente"):
            if (CONTROLE / f"{f}.json").exists():
                anterior = ler(CONTROLE / f"{f}.json")
                if anterior["revisao"] != revisao or anterior["ambiente"] != amb:
                    raise ValueError("Pacote ou máquina diferente. Retomada recusada.")
        conferir_carga()
        exe = b.oficial.compilar_validador(b.MOTOR, CONTROLE / "validador")
        print("Ambiente, sementes, entradas, compilador e integridade conferidos.")
        if modo == "conferir":
            print(f"Benchmark localizado em {bench}. Será medido no ciclo completo ou piloto.")
            return
        salvar(CONTROLE / "ambiente.json", dict(revisao=revisao, ambiente=amb))
        medicao = CONTROLE / "benchmark.json"
        preparo = CONTROLE / "preparo.json"
        if (CONTROLE / "protocolo.json").exists() and not (CONTROLE / "piloto.json").is_file():
            raise ValueError("Ausência do comprovante do piloto em estudo iniciado")
        if (CONTROLE / "piloto.json").exists() and not preparo.is_file():
            raise ValueError("Ausência do preparo em estudo iniciado")
        if preparo.exists() and not medicao.is_file():
            raise ValueError("Ausência do benchmark original")
        if not medicao.exists():
            salvar(medicao, benchmark(bench))
        med = ler(medicao)
        if med["sha256"] != hash_arquivo(bench):
            raise ValueError("Benchmark divergente")
        limites = dict(itc=med["limite"], ufes=480)
        print(f"Estudo {(840 * limites['itc'] + 360 * 480) / 3600:.2f} h, "
              f"piloto {18 * sum(limites.values()) / 3600:.2f} h nominais", flush=True)
        if not preparo.exists():
            iniciais = {}
            for prob, nomes in NOMES.items():
                for nome in nomes:
                    print(f"Preparando {nome}", flush=True)
                    ref = b.preparar(nome, DEPOSITO, exe, revisao["base"])
                    if not 0 < ref["custo"] < limites[prob]:
                        raise ValueError(f"Custo inicial fora do prazo em {nome}")
                    iniciais[nome] = ref
            salvar(preparo, dict(revisao=revisao, ambiente=amb, benchmark=med,
                   parametros={p: asdict(b.parametros(p, s)) for p, s in limites.items()},
                   perfil=b.PERFIL, limites=limites, iniciais=iniciais, familias=FAMILIAS,
                   sementes=SEMENTES, piloto=TECNICAS, ordem_piloto=programar(True),
                   ordem=programar(False), alpha=0.05))
        plano = ler(preparo)
        if plano["benchmark"] != med or plano["limites"] != limites:
            raise ValueError("Benchmark diferente do preparo")
        lote(plano, exe, True)
        print("Piloto aprovado.", flush=True)
        plano["aprovacao"] = hash_arquivo(CONTROLE / "piloto.json")
        salvar(CONTROLE / "protocolo.json", plano)
        if modo != "piloto":
            lote(plano, exe, False)
            print("Matriz completa e relatórios gerados.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("modo", choices=MODOS)
    try:
        executar(parser.parse_args().modo)
    except KeyboardInterrupt:
        sys.exit("Interrompido. Use retomar para continuar pelos recibos completos.")
