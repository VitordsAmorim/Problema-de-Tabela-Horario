"""Execução seriada com as iniciais validadas e os dois modelos canônicos."""
import json
import math
import os
import random
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from estrategias import Estudo

BASE = Path(__file__).resolve().parent
MOTOR = BASE / "motor"
os.environ["TIMETABLE_REPOSITORIO"] = str(MOTOR)
sys.path.insert(0, str(MOTOR))

from timetable.experiments import artefatos, itc_iniciais, itc_lote_validacao as oficial
from timetable.experiments.estudo_construtivos import _uma_execucao
from timetable.problems.itc2007 import cb_ctt as itc
from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.alns.itc2007.algoritmo import buscar
from timetable.solver.alns.itc2007.config import ParametrosALNS as ParamITC
from timetable.solver.alns.mecanismos import Orcamento
from timetable.solver.alns.ufes.algoritmo import alns_search
from timetable.solver.alns.ufes.config import PARAMETROS_ALNS
from timetable.solver.alns.ufes.parametros import ParametrosALNS as ParamUFES
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

PERFIL = json.loads((BASE / "perfil.json").read_bytes())
PASTA = MOTOR / "data/pacotes_instancias/ufes/referencias_irace_treino_3x3"
INICIAIS = json.loads((PASTA / "manifesto.json").read_bytes())["iniciais"]
DADOS = MOTOR / "data/instances"
ITC = {f"comp{i:02}": DADOS / f"itc2007/cb_ctt/comp{i:02}.ctt" for i in range(1, 15)}
UFES = {n: DADOS / f"ufes/{n}.txt" for n in INICIAIS}
ALVOS = oficial.ler_referencias(
    MOTOR / "config/itc2007/cb_ctt/referencias_publicadas.json", ITC)


def validar_itc(exe: Path, nome: str, instancia: itc.Instancia, sol: itc.Solucao) -> dict:
    av = itc.avaliar(instancia, sol)
    linha = {}
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        txt = Path(tmp) / "grade.sol"
        itc.escrever_solucao(txt, instancia, sol)
        oficial._conferir_oficial(linha, exe, ITC[nome], txt, [])
    if (not av.hard_ok or linha["validador_violacoes"] or linha["validador_fo"] != av.objetivo
            or any(linha["validador_hard_" + k] != v for k, v in av.violacoes_hard.items())
            or any(linha["validador_soft_" + k] != v for k, v in av.custos.items())):
        raise ValueError(f"{nome} diverge do validador oficial")
    return linha


def carregar_ufes(nome: str) -> tuple:
    ref = INICIAIS[nome]
    ctx = montar_contexto(UFES[nome])
    sol, original = artefatos.carregar_inicial(
        PASTA / ref["arquivo"], UFES[nome], ctx, seed_esperada=ref["seed_construcao"],
        sha256_esperado=ref["sha256"], manifesto_obrigatorio=True)
    return ctx, sol, original


def preparar(nome: str, deposito: Path, exe: Path, revision: str) -> dict:
    if nome in ITC:
        ref, original = itc_iniciais.preparar_inicial(
            ITC[nome], deposito, seed=42, parametros=ParametrosConstrucao(),
            codigo={"commit": revision})
        inst = itc.ler_instancia(ITC[nome])
        sol = itc.Solucao(tuple(itc.Alocacao(*a) for a in original["grade"]))
        validacao = validar_itc(exe, nome, inst, sol)
        return dict(ref=ref, custo=original["construcao"]["tempo_s"], seed_construcao=42,
                    fo=validacao["validador_fo"], validacao=validacao)
    ctx, sol, original = carregar_ufes(nome)
    ref = INICIAIS[nome]
    seed = ref["seed_construcao"]
    medidas = _uma_execucao(ctx, "fo_gulosa_cpp", seed)
    atual = medidas.pop("_estado")
    if (not medidas["factivel"] or medidas["nao_alocadas"]
            or atual["solucao"] != original["melhor"]["solucao"]
            or atual["avaliacao"]["soft_custos"] != original["melhor"]["avaliacao"]["soft_custos"]
            or sol.total_alocadas() != len(ctx.aulas)):
        raise ValueError(f"Remedição divergente em {nome}")
    return dict(ref=ref, custo=medidas["tempo_construcao_s"] + medidas["tempo_avaliacao_s"],
                seed_construcao=seed, fo=medidas["fo"], medidas=medidas)


def parametros(problema: str, limite: float) -> ParamITC | ParamUFES:
    perfil = PERFIL[problema]
    p = perfil["parametros"].copy()
    if problema == "itc":
        for k in ("repair_ops", "destroy_ops"):
            p[k] = tuple(p[k])
        return ParamITC(**p, tempo_max_s=limite,
                        horizonte_resfriamento_iteracoes=perfil["horizonte"])
    valores = {**PARAMETROS_ALNS, **p, "tempo_max_s": limite, "iters": perfil["horizonte"],
               "max_iters_sem_melhoria": None}
    valores.pop("criterio_parada", None)
    return ParamUFES.de_mapeamento(valores)


def rodar(nome: str, seed: int, variante: str, limite: float, inicial: dict,
          deposito: Path, exe: Path) -> dict:
    problema = "itc" if nome in ITC else "ufes"
    params = parametros(problema, limite)
    custo = inicial["custo"]
    if not 0 < custo < limite:
        raise ValueError(f"Custo incompatível em {nome}")
    if problema == "itc":
        orig = itc_iniciais.carregar_referencia(deposito, inicial["ref"], ITC[nome])
        inst = itc.ler_instancia(ITC[nome])
        sol = itc.Solucao(tuple(itc.Alocacao(*a) for a in orig["grade"]))
        alvo = ALVOS[nome]["melhor_conhecido"]
        otimo = ALVOS[nome]["otimo_referencia"]
    else:
        ctx, sol, _ = carregar_ufes(nome)
        alvo = otimo = PERFIL["otimos_ufes"]["valores"][nome]
    inicio = perf_counter() - custo
    orc = Orcamento(None, limite, None, inicio, perf_counter, inicio + limite)
    estudo = Estudo(variante, problema, PERFIL[problema]["parametros"]["selecao_reativa_b"],
                    orc, custo)
    if problema == "itc":
        r = buscar(inst, sol, seed=seed, parametros=params, orcamento_temporal=orc, estudo=estudo)
        fim = perf_counter() - inicio
        if r.motivo_parada != "tempo":
            raise KeyboardInterrupt
        validacao = validar_itc(exe, nome, inst, r.solucao)
        custos, fo = r.avaliacao.custos, r.avaliacao.objetivo
        grade = [asdict(a) for a in r.solucao.alocacoes]
    else:
        r = alns_search(sol, ctx, parametros=params, rng=random.Random(seed),
                        criterio_parada="tempo", orcamento_temporal=orc, estudo=estudo)
        fim = perf_counter() - inicio
        if r.interrompido:
            raise KeyboardInterrupt
        final = artefatos.estado_solucao(sol, ctx)
        av = final["avaliacao"]
        if (not av["hard_ok"] or sol.total_alocadas() != len(ctx.aulas)
                or av["soft_custos"] != r.avaliacao_best_global.soft_custos
                or av["objetivo"] != r.avaliacao_final.objetivo):
            raise ValueError("Avaliador UFES rejeitou a incumbente")
        validacao = dict(hard_ok=True, aulas=sol.total_alocadas())
        grade, custos, fo = final["solucao"], av["soft_custos"], av["objetivo"]
    eventos = [dict(iteracao=0, tempo_s=custo, objetivo=inicial["fo"])]
    for e in r.historico_fo:
        if e["iteracao"] == 0 or not e.get("disponivel_no_prazo", True):
            continue
        if not eventos[-1]["tempo_s"] <= e["tempo_s"] < limite:
            raise ValueError("Incumbente fora do prazo")
        eventos.append(e)
    if (not r.iteracoes or fo != int(fo) or sum(custos.values()) != fo or fo > inicial["fo"]
            or (otimo is not None and fo < otimo) or eventos[-1]["objetivo"] != fo
            or not math.isfinite(fim) or fim < limite or fim > limite + max(5, limite * .05)):
        raise ValueError(f"Revisar prazo, iterações e custo em {nome} ({fim=}, {fo=})")
    ganho = inicial["fo"] - fo
    return dict(problema=problema, instancia=nome, seed=seed, variante=variante,
                inicial_sha256=inicial["ref"]["sha256"], seed_construcao=inicial["seed_construcao"],
                limite_s=limite, duracao_s=fim, custo_inicial_s=custo, fo_inicial=inicial["fo"],
                fo=int(fo), ganho=ganho, ganho_pct=100 * ganho / inicial["fo"] if inicial["fo"] else None,
                alvo=alvo, otimo=otimo, distancia=fo - alvo, gap_pct=100 * (fo - alvo) / alvo if alvo else None,
                factivel=True, validacao=validacao, parcelas=custos, grade=grade,
                eventos=eventos, tempo_melhor_s=eventos[-1]["tempo_s"], iteracoes=r.iteracoes,
                iteracoes_s=r.iteracoes / (fim - custo), **estudo.resumo(r.iteracoes, int(fo)))
