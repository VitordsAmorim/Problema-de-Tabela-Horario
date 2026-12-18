"""Piloto descartável de orçamento, apenas no treino, sem iniciar irace."""

import argparse
import copy
import json
import math
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from timetable.experiments.brkga import assinatura_execucao
from timetable.experiments.persistencia import sha256_bytes
from timetable.experiments.registros import ler_registro, listar_registros

from .adaptadores import executar, observacao
from .analise import eventos
from .campanha import gravar
from .dados import modelo
from .faixas_ufes import configuracoes_faixas
from .protocolo import ambiente, identidade

RAIZ = Path(__file__).resolve().parents[3]
FONTES_ESPACO_UFES_11 = (
    "tuning/irace/comparacao/alns_ufes_11_referencia.json",
    "tuning/irace/comparacao/alns_ufes_11_parameters.txt",
)


def preservar_registros_alns(p: dict) -> bool:
    """O diagnóstico dos 11 parâmetros retém sua coleção UFES autossuficiente."""
    return (p.get("espaco_parametros") == "alns_ufes_11"
            and set(p.get("configuracoes_piloto", {})) == {"alns"})


def plano_piloto(
    problema: str,
    tempo: float,
    sementes: list[int],
    instancias: list[str] | None = None,
    *,
    limites: list[float] | None = None,
    parallel: list[int] | None = None,
    representativas: bool = False,
    horizonte: int | None = None,
    metodos: list[str] | None = None,
    perfil: str = "vazao",
    iccsa: bool = False,
) -> dict:
    if perfil not in {"vazao", "faixas"}:
        raise ValueError("Perfil do piloto deve ser vazao ou faixas")
    if perfil == "faixas" and (problema != "ufes" or representativas
                              or metodos is not None and metodos != ["alns"]):
        raise ValueError("O perfil faixas exige UFES/ALNS e não aceita --representativas")
    p = modelo(problema, "alns", iccsa=iccsa)
    if not math.isfinite(tempo) or tempo <= 0:
        raise ValueError("Tempo total deve ser positivo e finito")
    if not sementes or len(set(sementes)) != len(sementes) or any(s < 1 for s in sementes):
        raise ValueError("Use sementes positivas únicas")
    nomes = instancias if instancias is not None else p["particoes"]["treino"]
    if not nomes or len(set(nomes)) != len(nomes) or set(nomes) - set(p["particoes"]["treino"]):
        raise ValueError("Piloto aceita somente instâncias únicas do treino")
    limites = limites or [tempo]
    parallel = parallel or [1]
    if (
        len(set(limites)) != len(limites)
        or any(not math.isfinite(t) or t <= 0 for t in limites)
        or len(set(parallel)) != len(parallel)
        or any(type(n) is not int or n < 1 for n in parallel)
    ):
        raise ValueError("Limites e níveis de paralelismo devem ser positivos e únicos")
    if horizonte is not None and (type(horizonte) is not int or horizonte < 1):
        raise ValueError("Horizonte deve ser inteiro positivo")
    if metodos is None:
        metodos = ["alns"] if perfil == "faixas" else ["alns", "brkga"]
    if not metodos or len(set(metodos)) != len(metodos) or set(metodos) - {"alns", "brkga"}:
        raise ValueError("Selecione métodos únicos entre alns e brkga")
    p.update(
        instancias=nomes,
        sementes=sementes,
        tempo_total_s=tempo,
        parallel=1,
        limites_tempo_s=limites,
        niveis_parallel=parallel,
        representativas=representativas,
        perfil_piloto=perfil,
        medir_desempenho=True,
    )
    if horizonte is not None:
        p["horizonte_resfriamento_iteracoes"] = horizonte
    p["configuracoes_piloto"] = {}
    for metodo in metodos:
        modelo_metodo = modelo(problema, metodo, iccsa=iccsa)
        if problema == "itc2007_cbctt" and metodo == "brkga":
            p["perfil_brkga"] = {k: modelo_metodo[k] for k in (
                "motor_brkga", "genes_por_aula", "decodificador_brkga", "espaco_parametros")}
        ref = modelo_metodo["configuracoes"][0]
        configs = configuracoes_faixas(ref) if perfil == "faixas" else [ref]
        if representativas:
            if metodo == "brkga":
                baixo, alto = (
                    {"populacao": 3, "rcl_tamanho": 2 if problema == "itc2007_cbctt" else 1},
                    {"populacao": 100, "rcl_tamanho": 8},
                )
            else:
                if problema == "ufes":
                    baixo = {"fracao_destroy": 0.05, "repair_k_regret": 2,
                             "worst_sample_size": 12}
                    alto = {
                        "fracao_destroy": 0.40,
                        "repair_k_regret": 8,
                        "repair_noise_insercao": 0.20,
                        "worst_sample_size": 48,
                    }
                else:
                    baixo = {"destroy_fracao_max": 0.04, "regret_k": 2}
                    alto = {"destroy_fracao_max": 0.20, "regret_k": 8, "ruido": 0.1}
            configs += [
                {"id": "leve", "parametros": {**ref["parametros"], **baixo}},
                {"id": "ampla", "parametros": {**ref["parametros"], **alto}},
            ]
        p["configuracoes_piloto"][metodo] = configs
    return p


def aplicar_referencia_piloto(p: dict, ref: dict) -> None:
    """Rebaseia as variações e conserva as iniciais explicitamente congeladas."""
    if ref["problema"] != p["problema"] or len(ref["configuracoes"]) != 1:
        raise ValueError("Plano de referência deve pertencer ao problema e conter uma configuração")
    metodo = ref["metodo"]
    if metodo not in p["configuracoes_piloto"]:
        raise ValueError("O método do plano de referência deve estar entre --metodos")
    nova = copy.deepcopy(ref["configuracoes"][0])
    if p.get("perfil_piloto") == "faixas":
        if ref.get("espaco_parametros") != "alns_ufes_11":
            raise ValueError("O perfil faixas exige o espaço alns_ufes_11")
        configs = configuracoes_faixas(nova)
    else:
        anteriores = p["configuracoes_piloto"][metodo]
        base = anteriores[0]["parametros"]
        configs = [nova]
        for cfg in anteriores[1:]:
            alterados = {k: v for k, v in cfg["parametros"].items() if base.get(k) != v}
            configs.append({**cfg, "parametros": {**nova["parametros"], **alterados}})
    p["configuracoes_piloto"][metodo] = configs
    if metodo == "alns":
        p["espaco_parametros"] = ref.get("espaco_parametros", "padrao")
        p["configuracoes"] = [nova]
    elif p["problema"] == "itc2007_cbctt":
        from .motor_brkga import conferir_motor

        conferir_motor(ref)
        p["perfil_brkga"] = {k: ref[k] for k in (
            "motor_brkga", "genes_por_aula", "decodificador_brkga", "espaco_parametros",
            "compilacao_api") if k in ref}
    p["plano_referencia_sha256"] = identidade(ref)
    if ref.get("iniciais_fixas"):
        if p["problema"] != "ufes":
            raise ValueError("Reuso das iniciais selecionadas aplica-se somente à UFES")
        for nome in p["instancias"]:
            if ref["entradas"][nome]["arquivo"] != p["entradas"][nome]["arquivo"]:
                raise ValueError("Inicial selecionada pertence a outra entrada")
            p["entradas"][nome] = copy.deepcopy(ref["entradas"][nome])
        p["iniciais_fixas"] = True


def conferir(p: dict) -> dict:
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Exige Python 3.11.9 e PYTHONHASHSEED=0")
    if os.environ.get("TIMETABLE_CODIGO_JSON"):
        raise ValueError("Piloto descartável deve usar o checkout, sem ambiente de campanha")
    if Path(os.environ.get("TIMETABLE_REPOSITORIO", RAIZ)).resolve() != RAIZ.resolve():
        raise ValueError("Código e dados do piloto devem pertencer à mesma pasta de trabalho")
    import matplotlib  # noqa: F401

    if p.get("iniciais_fixas"):
        from timetable.experiments.selecao_iniciais import carregar_selecionada

        for nome in p["instancias"]:
            carregar_selecionada(p["entradas"][nome], raiz=RAIZ)
    for nome in p["instancias"]:
        arq = RAIZ / p["entradas"][nome]["arquivo"]
        if not arq.is_file():
            raise FileNotFoundError(arq)
    from .adaptadores import parametros

    for metodo, cfgs in p["configuracoes_piloto"].items():
        perfil = p.get("perfil_brkga", {}) if metodo == "brkga" else {}
        for cfg in cfgs:
            parametros({**p, **perfil, "metodo": metodo}, cfg)
    n = (
        len(p["instancias"])
        * len(p["sementes"])
        * len(p["limites_tempo_s"])
        * len(p["niveis_parallel"])
        * sum(map(len, p["configuracoes_piloto"].values()))
    )
    return {
        "raiz": str(RAIZ),
        "python": sys.executable,
        "ambiente": ambiente(),
        "tipo": "diagnostico_descartavel",
        "problema": p["problema"],
        "espaco_parametros": p.get("espaco_parametros", "padrao"),
        "perfil_piloto": p.get("perfil_piloto", "vazao"),
        "instancias_treino": p["instancias"],
        "sementes": p["sementes"],
        "execucoes": n,
        "tempo_total_por_execucao_s": p["tempo_total_s"],
        "limites_tempo_s": p["limites_tempo_s"],
        "niveis_parallel": p["niveis_parallel"],
        "representativas": p["representativas"],
        "metodos": list(p["configuracoes_piloto"]),
        "configuracoes_por_metodo": {
            metodo: len(cfgs) for metodo, cfgs in p["configuracoes_piloto"].items()},
        "minutos_nominais_buscas": (n / len(p["limites_tempo_s"]) * sum(p["limites_tempo_s"]) / 60),
        "aviso": (
            "Acrescentar preparação das iniciais e persistência; não é prazo garantido. "
            + ("Faixas: um fator por configuração, sem calibrar B/H nem alterar domínios do irace."
               if p.get("perfil_piloto") == "faixas" else "Vazão: calibração de B e horizonte.")
        ),
    }


def preparar_iniciais(
    p: dict, pasta: Path, codigo: dict, *, raiz: Path | None = None
) -> tuple[dict, dict]:
    raiz = raiz or RAIZ
    entradas = copy.deepcopy(p["entradas"])
    custos = {}
    if p["problema"] == "ufes":
        from timetable.experiments.construcao import preparar_construtivos
        from timetable.experiments.iniciais import registrar_manifesto
        from timetable.problems.ufes.contexto import montar_contexto

        base = pasta / "iniciais_ufes"
        for nome in p["instancias"]:
            arq = raiz / entradas[nome]["arquivo"]
            inicial = base / nome / "melhor.json"
            if p.get("iniciais_fixas"):
                from timetable.experiments.selecao_iniciais import copiar_para_execucao

                print(f"Reusando inicial UFES selecionada: {nome}", flush=True)
                payload = copiar_para_execucao(entradas[nome], inicial, raiz=raiz)
            else:
                print(f"Preparando inicial UFES de diagnóstico: {nome}", flush=True)
                payload = preparar_construtivos(
                    montar_contexto(arq), arq, inicial, seed=42, exclusivo=True
                )
            if not payload["melhor"]["avaliacao"]["hard_ok"]:
                raise ValueError(f"Construção UFES incompleta: {nome}; consultar inicial salva")
            custos[nome] = sum(r["tempo_s"] for r in payload["resultados_construtivos"].values())
            entradas[nome].update(
                inicial=inicial.relative_to(raiz).as_posix(),
                seed_construcao=payload["seed_construcao"],
                maquina_construcao=platform.node(),
            )
        registrar_manifesto(base)
    else:
        from timetable.experiments.itc_iniciais import preparar_inicial
        from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

        base = pasta / "iniciais_itc"
        manifesto = base / "manifesto.json"
        referencias = {}
        for nome in p["instancias"]:
            print(f"Preparando inicial ITC de diagnóstico: {nome}", flush=True)
            ref, payload = preparar_inicial(
                raiz / entradas[nome]["arquivo"],
                base / "deposito",
                seed=42,
                parametros=ParametrosConstrucao(),
                codigo=codigo,
            )
            referencias[nome] = {**ref, "base_deposito": "manifesto", "deposito": "deposito"}
            custos[nome] = payload["construcao"]["tempo_s"]
            entradas[nome].update(
                manifesto=manifesto.relative_to(raiz).as_posix(),
                seed_construcao=42,
                maquina_construcao=platform.node(),
            )
        gravar(manifesto, {"problema": p["problema"], "iniciais": referencias})
    return entradas, custos


def memoria_processo() -> int | None:
    """Pico RSS/working set do processo; a soma dos picos não é pico simultâneo."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class Contadores(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (n, ctypes.c_size_t)
                for n in (
                    "PeakWorkingSetSize",
                    "WorkingSetSize",
                    "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage",
                    "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage",
                    "PagefileUsage",
                    "PeakPagefileUsage",
                )
            ]

        counters = Contadores()
        counters.cb = ctypes.sizeof(counters)
        get_process = ctypes.windll.kernel32.GetCurrentProcess
        get_process.restype = wintypes.HANDLE
        consultar = ctypes.windll.psapi.GetProcessMemoryInfo
        consultar.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        if consultar(get_process(), ctypes.byref(counters), counters.cb):
            return counters.PeakWorkingSetSize
        return None
    try:
        import resource

        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(rss if sys.platform == "darwin" else rss * 1024)
    except ImportError:
        return None


def medir_tarefa(p: dict, tarefa: dict, codigo: dict, pasta: Path) -> dict:
    atual = copy.deepcopy(p)
    metodo, nome = tarefa["metodo"], tarefa["instancia"]
    if metodo == "brkga":
        atual.update(p.get("perfil_brkga", {}))
    atual.update(metodo=metodo, tempo_total_s=tarefa["limite_s"])
    cfg = tarefa["cfg"]
    destino = pasta / tarefa["id"] / "resultado"
    executar(atual, tarefa, cfg, codigo=codigo, destino=destino)
    paths = listar_registros(destino)
    if len(paths) != 1:
        raise ValueError("Execução não produziu um registro canônico")
    r = ler_registro(paths[0])
    obs = observacao(r)
    conta, orc = r["contabilidade"], r["orcamento"]
    historico = eventos(r)
    linha = {
        "instancia": nome,
        "metodo": metodo,
        "configuracao": cfg["id"],
        "parametros": r.get("parametros_brkga", r.get("parametros_alns", cfg["parametros"])),
        "seed": tarefa["seed"],
        "limite_s": tarefa["limite_s"],
        "parallel": tarefa["parallel"],
        "factivel": obs["factivel"],
        "fo": obs["fo"],
        "componentes": obs["componentes"],
        "tempo_real_s": obs["tempo"],
        "construcao_creditada_s": conta["construcao_creditada_s"],
        "preparacao_s": conta["preparacao_s"],
        "limite_busca_s": conta["limite_busca_s"],
        "passos": orc.get(
            "geracoes_completas", orc.get("iteracoes_executadas", orc.get("iters_executadas"))
        ),
        "unidade": "iteracoes" if metodo == "alns" else "geracoes",
        "avaliacoes": orc.get("avaliacoes"),
        "populacao_inicial_avaliada": orc.get("populacao_inicial_avaliada"),
        "desempenho_brkga": r.get("desempenho"),
        "memoria_pico_processo_bytes": memoria_processo(),
        "eventos_melhoria": [
            {"tempo_total_s": t, "fo": fo, "passo": passo} for t, fo, passo in historico
        ],
        "ultima_melhoria_s": historico[-1][0] if historico else None,
    }
    if metodo == "alns" and p["problema"] == "ufes" and "primeiro_piso" in r["alns"]:
        piso = r["alns"]["primeiro_piso"]
        linha["primeiro_piso"] = None if piso is None else {
            "iteracao": piso["iteracao"],
            "tempo_total_s": conta["deslocamento_curva_s"] + piso["tempo_s"],
            "no_prazo": piso["no_prazo"],
        }
    if preservar_registros_alns(p):
        linha.update(
            registro=paths[0].relative_to(pasta).as_posix(),
            registro_sha256=identidade(r),
            faltantes=obs["faltantes"],
            fo_encerramento=obs["fo_encerramento"],
            violacoes_hard=r["depois"]["avaliacao"].get("violacoes_hard"),
            seed_construcao=r.get("construcao", r.get("entrada", {})).get("seed"),
        )
    if metodo == "brkga" and p["problema"] == "itc2007_cbctt":
        decoder = r["entrada"]["decodificador"]
        motor = r["configuracao"].get("motor_brkga", {})
        linha.update(
            motor_brkga=motor.get("nome", "python"), genes_por_aula=decoder["genes_por_aula"],
            decodificador_brkga=decoder["versao"], compilacao_api=motor.get("compilacao"),
        )
        for k, v in p["perfil_brkga"].items():
            if k != "espaco_parametros" and linha.get(k) != v:
                raise ValueError(f"Execução do piloto BRKGA diverge do plano: {k}")
    if p.get("espaco_parametros") == "alns_ufes_11" and metodo == "alns":
        linha["cronograma_efetivo"] = orc.get("cronograma_efetivo")
    for fracao in (0.25, 0.5, 1.0):
        valores = [fo for t, fo, _ in historico if t <= tarefa["limite_s"] * fracao]
        linha[f"fo_em_{int(100 * fracao)}pct"] = min(valores) if valores else None
    return linha


def matriz_piloto(p: dict, parallel: int) -> list[dict]:
    tarefas = []
    for limite in p["limites_tempo_s"]:
        for i_seed, seed in enumerate(p["sementes"]):
            for i_nome, nome in enumerate(p["instancias"]):
                metodos = list(p["configuracoes_piloto"])
                if (i_seed + i_nome) % 2:
                    metodos.reverse()
                for metodo in metodos:
                    for cfg in p["configuracoes_piloto"][metodo]:
                        tarefas.append(
                            {
                                "id": f"t{len(tarefas):05d}_p{parallel}",
                                "instancia": nome,
                                "metodo": metodo,
                                "seed": seed,
                                "limite_s": limite,
                                "parallel": parallel,
                                "cfg": cfg,
                            }
                        )
    return tarefas


def recomendacoes(p: dict, linhas: list[dict]) -> list[dict]:
    """Heurísticas declaradas, sem interpretar prefixos como ensaios independentes."""
    if p.get("perfil_piloto") == "faixas":
        return []
    saida = []
    n_operadores = 16 if p["problema"] == "ufes" else 12
    for limite in p["limites_tempo_s"]:
        for parallel in p["niveis_parallel"]:
            for metodo in p["configuracoes_piloto"]:
                grupo = [
                    r
                    for r in linhas
                    if r["limite_s"] == limite
                    and r["parallel"] == parallel
                    and r["metodo"] == metodo
                ]
                rec = {
                    "metodo": metodo,
                    "limite_s": limite,
                    "parallel": parallel,
                    "dominio": None,
                    "motivo": None,
                }
                if metodo == "alns":
                    passos = [r["passos"] for r in grupo if r["passos"] is not None]
                    conservador = min(passos, default=0)
                    bmin, bmax = 5 * n_operadores, conservador // 5
                    rec.update(
                        horizonte_resfriamento_iteracoes=int(statistics.median(passos))
                        if passos
                        else None,
                        iteracoes_minimas=conservador,
                        criterio="5 observações uniformes esperadas/operador; >=5 segmentos",
                    )
                    if bmax > bmin:
                        rec["dominio"] = [bmin, bmax]
                    else:
                        rec["motivo"] = (
                            "Orçamento insuficiente para variar B com observação e cinco atualizações"
                        )
                else:
                    custos = []
                    estimavel = True
                    for r in grupo:
                        d = r.get("desempenho_brkga")
                        if not d:
                            estimavel = False
                            continue
                        f = d["fases"]["avaliacao"]
                        if f["n"] and f["max_s"] > 0:
                            custos.append(f["max_s"])
                        else:
                            estimavel = False
                    testado = max((r["parametros"]["populacao"] for r in grupo), default=0)
                    disponivel = min((r["limite_busca_s"] for r in grupo), default=0)
                    # População inicial + cinco gerações; não descontar elites é conservador.
                    estimado = math.floor(disponivel * 0.9 / (6 * max(custos))) if custos else 0
                    maximo = min(estimado, testado) if estimavel else 0
                    rec["criterio"] = (
                        "População inicial + >=5 gerações, sem creditar elites; margem 10%"
                    )
                    if maximo > 3:
                        rec["dominio"] = [3, maximo]
                    else:
                        rec["motivo"] = (
                            "Avaliações completas insuficientes para variar população com evolução"
                        )
                saida.append(rec)
    return saida


def executar_piloto(p: dict, pasta: Path) -> dict:
    """O gerenciador teste_rapido fornece e publica a área descartável."""
    pasta = pasta.resolve()
    if not pasta.is_relative_to((RAIZ / ".tmp/testes").resolve()):
        raise ValueError("Execute pelo gerenciador teste_rapido, em .tmp/testes")
    if p.get("perfil_brkga", {}).get("motor_brkga") == "api_cpp":
        from timetable.solver.brkga.compilar_api import conferir_binario

        p = copy.deepcopy(p)
        compilacao = conferir_binario()[1]
        if p["perfil_brkga"].get("compilacao_api", compilacao) != compilacao:
            raise ValueError("Compilação da API diverge do plano do piloto")
        p["perfil_brkga"]["compilacao_api"] = compilacao
    info = conferir(p)
    assinatura = assinatura_execucao()
    fontes = {
        p["entradas"][n]["arquivo"]: sha256_bytes((RAIZ / p["entradas"][n]["arquivo"]).read_bytes())
        for n in p["instancias"]
    }
    if p["problema"] == "ufes":
        fontes["config/ufes/pesos_soft.toml"] = sha256_bytes(
            (RAIZ / "config/ufes/pesos_soft.toml").read_bytes()
        )
    if p.get("espaco_parametros") == "alns_ufes_11":
        fontes.update({nome: sha256_bytes((RAIZ / nome).read_bytes())
                       for nome in FONTES_ESPACO_UFES_11})
    if p.get("iniciais_fixas"):
        for n in p["instancias"]:
            inicial = Path(p["entradas"][n]["inicial"])
            for relativo in (inicial, inicial.parent.parent / "manifesto.json"):
                fontes[relativo.as_posix()] = sha256_bytes((RAIZ / relativo).read_bytes())
    revisao = subprocess.run(
        ["git", "-C", str(RAIZ), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    codigo = {"tipo": "checkout_descartavel", "fontes_sha256": assinatura, "commit_base": revisao}
    auxiliares = pasta / "_auxiliares"
    if auxiliares.exists():
        raise FileExistsError("Área auxiliar já existe; use um slot novo do gerenciador")
    auxiliares.mkdir()
    inicio = time.perf_counter()
    if p["problema"] == "itc2007_cbctt" and set(p["configuracoes_piloto"]) == {"brkga"}:
        entradas, custos = p["entradas"], {}
    else:
        entradas, custos = preparar_iniciais(p, auxiliares, codigo)
    for nome, custo in custos.items():
        if custo >= min(p["limites_tempo_s"]):
            raise ValueError(
                f"Construção de {nome} consumiu {custo:.1f}s; "
                "aumente -TempoTotalS para haver tempo de busca."
            )
    atual = copy.deepcopy(p)
    atual["entradas"] = entradas
    request = auxiliares / "plano.json"
    gravar(request, {"plano": atual, "codigo": codigo})
    linhas, lotes = [], []
    for parallel in p["niveis_parallel"]:
        tarefas = matriz_piloto(p, parallel)
        inicio_lote = time.perf_counter()

        def rodar(tarefa: dict) -> dict:
            path = auxiliares / f"{tarefa['id']}.json"
            gravar(path, tarefa)
            env = dict(os.environ, PYTHONPATH=str(RAIZ), TIMETABLE_REPOSITORIO=str(RAIZ))
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "timetable.experiments.comparacao.piloto",
                    "worker",
                    "--plano",
                    str(request),
                    "--tarefa",
                    str(path),
                    "--saida",
                    str(auxiliares),
                ],
                env=env,
                cwd=RAIZ,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if proc.returncode:
                raise RuntimeError(proc.stdout[-4000:] + proc.stderr[-4000:])
            return json.loads(path.read_bytes())

        with ThreadPoolExecutor(max_workers=parallel) as pool:
            for linha in pool.map(rodar, tarefas):
                linhas.append(linha)
                print(
                    f"{len(linhas)}/{info['execucoes']} {linha['instancia']} "
                    f"{linha['metodo']} {linha['configuracao']} p={parallel}",
                    flush=True,
                )
                gravar(pasta / "resumo.json", {**info, "completo": False, "medicoes": linhas})
        duracao = time.perf_counter() - inicio_lote
        picos = [
            r["memoria_pico_processo_bytes"]
            for r in linhas
            if r["parallel"] == parallel and r["memoria_pico_processo_bytes"] is not None
        ]
        lotes.append(
            {
                "parallel": parallel,
                "duracao_real_s": duracao,
                "execucoes": len(tarefas),
                "vazao_execucoes_por_hora": len(tarefas) * 3600 / duracao,
                "memoria_limite_conservador_bytes": parallel * max(picos) if picos else None,
                "memoria_coordenador_pico_bytes": memoria_processo(),
            }
        )
    if assinatura_execucao() != assinatura or any(
        sha256_bytes((RAIZ / n).read_bytes()) != sha for n, sha in fontes.items()
    ):
        raise ValueError("Código ou entradas mudaram durante o piloto")
    resumo = {
        **info,
        "completo": len(linhas) == info["execucoes"],
        "plano": p,
        "codigo": codigo,
        "entradas_sha256": fontes,
        "sem_carga_externa": p.get("sem_carga_externa", False),
        "duracao_real_s": time.perf_counter() - inicio,
        "construcao_s": custos,
        "medicoes": linhas,
        "lotes_parallel": lotes,
        "recomendacoes": recomendacoes(p, linhas),
        "limitacoes": [
            "Piloto descartável: não é sintonia nem comparação científica final.",
            "Uma semente mede custo inicial; não estima estabilidade estatística.",
            "Marcos de tempo são prefixos da mesma execução, não repetições independentes.",
            ("Grades selecionadas reutilizadas; custo creditado vem do estudo na mesma máquina."
             if p.get("iniciais_fixas") else
             "Iniciais novas exclusivas do diagnóstico; produção permanece intacta."),
            "Instrumentação tem overhead; confirmar população e horizonte antes da sintonia.",
            "Memória é limite conservador de picos por processo, não pico simultâneo observado.",
        ],
    }
    preservar_registros = preservar_registros_alns(p)
    if preservar_registros:
        resumo["artefatos_base"] = auxiliares.relative_to(pasta).as_posix()
        resumo["iniciais"] = {
            nome: {
                "arquivo": (RAIZ / entradas[nome]["inicial"]).relative_to(pasta).as_posix(),
                "sha256": sha256_bytes((RAIZ / entradas[nome]["inicial"]).read_bytes()),
            }
            for nome in p["instancias"]
        }
        resumo["limitacoes"].append(
            "Registros e iniciais completos ficam no slot substituível; "
            "preservar a pasta inteira antes de reutilizar o slot."
        )
    resumo["sha256"] = identidade(resumo)
    gravar(pasta / "resumo.json", resumo)
    # Apenas auxiliares criados nesta chamada; o resumo retém medições e hashes.
    if auxiliares.parent.resolve() != pasta or not auxiliares.resolve().is_relative_to(pasta):
        raise ValueError("Área auxiliar fora do slot")
    if not preservar_registros:
        shutil.rmtree(auxiliares)
    return resumo


def calibrar(plano: dict, resumo: dict) -> dict:
    if resumo.get("perfil_piloto", "vazao") != "vazao":
        raise ValueError("Calibração de B/H exige o perfil vazao; faixas é diagnóstico separado")
    if (
        identidade({k: v for k, v in resumo.items() if k != "sha256"}) != resumo.get("sha256")
        or not resumo.get("completo")
        or not resumo.get("sem_carga_externa")
    ):
        raise ValueError("Calibração exige piloto íntegro, completo e sem carga externa")
    espaco = resumo.get("espaco_parametros", resumo.get("plano", {}).get(
        "espaco_parametros", "padrao"))
    perfil_brkga = {}
    if plano["problema"] == "itc2007_cbctt" and plano["metodo"] == "brkga":
        from .motor_brkga import conferir_motor

        conferir_motor(plano)
        perfil_brkga = resumo.get("plano", {}).get("perfil_brkga", {})
        for campo in ("genes_por_aula", "motor_brkga", "decodificador_brkga"):
            if perfil_brkga.get(campo) != plano[campo]:
                raise ValueError(f"Calibração do piloto usa outro BRKGA: {campo}")
        if plano["motor_brkga"] == "api_cpp":
            from timetable.solver.brkga.compilar_api import conferir_binario

            compilacao = conferir_binario()[1]
            if (perfil_brkga.get("compilacao_api") != compilacao
                    or plano.get("compilacao_api", compilacao) != compilacao):
                raise ValueError("Compilação do piloto diverge do plano ou do binário atual")
        espaco = perfil_brkga["espaco_parametros"]
    if espaco != plano.get("espaco_parametros", "padrao"):
        raise ValueError("Piloto pertence a outro espaço de parâmetros")
    if (
        resumo["problema"] != plano["problema"]
        or not resumo["representativas"]
        or len(resumo["sementes"]) < 2
        or set(resumo["instancias_treino"]) != set(plano["particoes"]["treino"])
    ):
        raise ValueError(
            "Piloto deve cobrir treino, configurações representativas e várias sementes"
        )
    candidatas = [
        r
        for r in resumo["recomendacoes"]
        if r["metodo"] == plano["metodo"]
        and r["limite_s"] == plano["tempo_total_s"]
        and r["parallel"] == plano["parallel"]
    ]
    if len(candidatas) != 1 or candidatas[0]["dominio"] is None:
        raise ValueError("Piloto não sustenta domínio neste orçamento/paralelismo")
    rec = candidatas[0]
    prova = {
        **rec,
        "piloto_sha256": resumo["sha256"],
        "espaco_parametros": espaco,
        "problema": resumo["problema"],
        "ambiente": resumo["ambiente"],
        "codigo": resumo["codigo"],
        "entradas_sha256": resumo["entradas_sha256"],
        "instancias": resumo["instancias_treino"],
        "sementes": resumo["sementes"],
        "sem_carga_externa": True,
        "representativas": True,
        "medicoes_base": [
            r
            for r in resumo.get("medicoes", [])
            if r["metodo"] == plano["metodo"]
            and r["limite_s"] == plano["tempo_total_s"]
            and r["parallel"] == plano["parallel"]
        ],
    }
    prova.update(perfil_brkga)
    prova["sha256"] = identidade(prova)
    novo = copy.deepcopy(plano)
    novo.update(perfil_brkga)
    if resumo.get("plano", {}).get("iniciais_fixas"):
        novo["iniciais_fixas"] = True
        for n in resumo["instancias_treino"]:
            novo["entradas"][n] = copy.deepcopy(resumo["plano"]["entradas"][n])
    novo["calibracao_temporal"] = prova
    nome = "populacao" if plano["metodo"] == "brkga" else "selecao_reativa_b"
    from .adaptadores import parametros_canonicos

    ref = novo["configuracoes"][0]
    valor = parametros_canonicos(novo, ref)[nome]
    ref["parametros"][nome] = max(rec["dominio"][0], min(valor, rec["dominio"][1]))
    if plano["metodo"] == "alns":
        novo["horizonte_resfriamento_iteracoes"] = rec["horizonte_resfriamento_iteracoes"]
    conferir_calibracao(novo)
    return novo


def conferir_calibracao(plano: dict) -> None:
    c = plano.get("calibracao_temporal")
    if not c or identidade({k: v for k, v in c.items() if k != "sha256"}) != c.get("sha256"):
        raise ValueError("Sintonia temporal exige calibração congelada por piloto")
    espaco = plano.get("espaco_parametros", "padrao")
    if c.get("espaco_parametros", "padrao") != espaco:
        raise ValueError("Calibração pertence a outro espaço de parâmetros")
    if espaco == "alns_ufes_11":
        from timetable.solver.alns.ufes.parametros import CAMPOS_TEMPERATURA_LEGADA

        if not set(FONTES_ESPACO_UFES_11).issubset(c["entradas_sha256"]):
            raise ValueError("Calibração não preserva referência e domínio dos 11 parâmetros")
        medicoes = c.get("medicoes_base", [])
        if not medicoes or any(
            (r.get("cronograma_efetivo") or {}).get("parametrizacao") != "absoluta"
            or CAMPOS_TEMPERATURA_LEGADA.intersection(r.get("parametros", {}))
            or any(r.get("parametros", {}).get(k) is None
                   or r["parametros"][k] != (r.get("cronograma_efetivo") or {}).get(k)
                   for k in ("temperatura_inicial", "temperatura_minima"))
            for r in medicoes
        ):
            raise ValueError("Calibração dos 11 exige medições com temperaturas absolutas")
    if plano.get("motor_brkga") == "api_cpp":
        for campo in ("motor_brkga", "genes_por_aula", "compilacao_api"):
            if c.get(campo) != plano.get(campo):
                raise ValueError(f"Calibração usa outro motor/compilação: {campo}")
    if plano["metodo"] == "brkga" and plano["problema"] == "itc2007_cbctt":
        campos = ("genes_por_aula", "motor_brkga", "decodificador_brkga", "compilacao_api")
        if (not c["medicoes_base"] or any(c.get(k) != plano.get(k) for k in campos)
                or any(any(r.get(k) != c.get(k) for k in campos) for r in c["medicoes_base"])):
            raise ValueError("Medições da calibração ITC usam outro motor ou decodificador")
    if (
        c["problema"] != plano["problema"]
        or c["metodo"] != plano["metodo"]
        or c["limite_s"] != plano["tempo_total_s"]
        or c["parallel"] != plano["parallel"]
    ):
        raise ValueError("Calibração pertence a outro problema, método ou orçamento/paralelismo")
    atual = ambiente()
    for campo in (
        "maquina",
        "python",
        "pythonhashseed",
        "processador",
        "lock_sha256",
        "cpu_logicas",
        "plataforma",
    ):
        if c["ambiente"][campo] != atual[campo]:
            raise ValueError(f"Calibração foi medida em outro ambiente: {campo}")
    if c["codigo"]["fontes_sha256"] != assinatura_execucao():
        from timetable.experiments.compatibilidade_pilotos_iccsa import (
            FONTES_PILOTO,
            conferir_codigo_piloto,
        )

        from .campanha import codigo_atual

        if (not plano.get("protocolo_iccsa") or plano["problema"] != "itc2007_cbctt"
                or c["codigo"]["fontes_sha256"] != FONTES_PILOTO):
            raise ValueError("Código mudou após medir a calibração")
        anterior = {k: v for k, v in c["codigo"].items() if k != "fontes_sha256"}
        atual_codigo = codigo_atual()
        if anterior == atual_codigo:
            raise ValueError("Fontes alteradas na própria revisão do piloto")
        if plano.get("decisoes_experimentais", {}).get("revisao_comp05") is not None:
            from .motor_brkga import conferir_motor

            conferir_motor(plano)
            conferir_codigo_piloto(RAIZ, anterior, atual_codigo, comp05=True)
        else:
            conferir_codigo_piloto(RAIZ, anterior, atual_codigo)
    if (
        plano["metodo"] == "alns"
        and c["horizonte_resfriamento_iteracoes"] != plano["horizonte_resfriamento_iteracoes"]
    ):
        raise ValueError("Horizonte térmico diverge do piloto")
    for relativo, sha in c["entradas_sha256"].items():
        if sha256_bytes((RAIZ / relativo).read_bytes()) != sha:
            raise ValueError("Entradas mudaram após o piloto")


def main() -> int:
    from timetable.experiments.execucao_dedicada import vincular_worker

    vincular_worker()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=["conferir", "executar", "resumir", "worker", "calibrar"])
    ap.add_argument("--problema", choices=["ufes", "itc2007_cbctt"])
    ap.add_argument("--tempo-total-s", type=float, default=180)
    ap.add_argument("--sementes", type=int, nargs="+", default=[101])
    ap.add_argument("--instancias", nargs="+")
    ap.add_argument("--limites", type=float, nargs="+")
    ap.add_argument("--parallel", type=int, nargs="+")
    ap.add_argument("--representativas", action="store_true")
    ap.add_argument("--perfil", choices=["vazao", "faixas"], default="vazao")
    ap.add_argument("--maquina-ociosa", action="store_true")
    ap.add_argument("--horizonte", type=int)
    ap.add_argument("--metodos", choices=["alns", "brkga"], nargs="+")
    ap.add_argument("--plano", type=Path)
    ap.add_argument("--tarefa", type=Path)
    ap.add_argument("--saida", type=Path)
    args = ap.parse_args()
    if args.etapa == "worker":
        request = json.loads(args.plano.read_bytes())
        linha = medir_tarefa(
            request["plano"], json.loads(args.tarefa.read_bytes()), request["codigo"], args.saida
        )
        gravar(args.tarefa, linha)
        return 0
    if args.etapa == "calibrar":
        if args.plano is None or args.saida is None:
            ap.error("calibrar exige --plano e --saida com resumo.json")
        plano = json.loads(args.plano.read_bytes())
        gravar(args.plano, calibrar(plano, json.loads((args.saida / "resumo.json").read_bytes())))
        print("Plano calibrado nesta máquina; conferir domínio e repetir a referência.")
        return 0
    if args.etapa == "resumir":
        if args.saida is None:
            ap.error("resumir exige --saida")
        r = json.loads((args.saida / "resumo.json").read_bytes())
        print(f"Problema: {r['problema']}; duração real: {r['duracao_real_s'] / 60:.1f} min")
        for linha in r["medicoes"]:
            print(
                f"{linha['instancia']} {linha['metodo']} seed={linha['seed']}: "
                f"FO={linha['fo']}; factível={linha['factivel']}; "
                f"{linha['passos']} {linha['unidade']}; "
                f"tempo={linha['tempo_real_s']:.1f}s"
            )
        print(f"Arquivos: {args.saida.resolve()}")
        return 0
    if args.problema is None:
        ap.error("conferir/executar exigem --problema")
    p = plano_piloto(
        args.problema,
        args.tempo_total_s,
        args.sementes,
        args.instancias,
        limites=args.limites,
        parallel=args.parallel,
        representativas=args.representativas,
        horizonte=args.horizonte,
        metodos=args.metodos,
        perfil=args.perfil,
    )
    if args.plano is not None:
        ref = json.loads(args.plano.read_bytes())
        aplicar_referencia_piloto(p, ref)
        if args.limites is None:
            p["limites_tempo_s"] = [ref["tempo_total_s"]]
            p["tempo_total_s"] = ref["tempo_total_s"]
        if args.parallel is None:
            p["niveis_parallel"] = [ref["parallel"]]
        if ref["metodo"] == "alns" and args.horizonte is None:
            p["horizonte_resfriamento_iteracoes"] = ref["horizonte_resfriamento_iteracoes"]
    p["sem_carga_externa"] = args.maquina_ociosa
    if args.etapa == "conferir":
        print(json.dumps(conferir(p), ensure_ascii=False, indent=2))
    else:
        if args.saida is None:
            ap.error("executar exige --saida do gerenciador de testes")
        r = executar_piloto(p, args.saida)
        print(f"Piloto concluído: {len(r['medicoes'])} execuções. Consulte resumo.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
