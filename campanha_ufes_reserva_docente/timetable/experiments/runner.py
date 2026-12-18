"""Executa o ALNS a partir de uma construção salva; um registro por rodada."""

from __future__ import annotations

import copy
import os
import random
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from timetable.experiments.artefatos import (
    VERSAO_FORMATO,
    carregar_inicial,
    comparar_estados,
    estado_solucao,
    sha256_arquivo,
)
from timetable.experiments.catalogo import caminho_output
from timetable.experiments.construcao import caminho_inicial, preparar_construtivos
from timetable.experiments.registros import registro_existe, salvar_registro
from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.alns.mecanismos import Orcamento
from timetable.solver.alns.ufes.config import PARAMETROS_ALNS, PARAMETROS_ALNS_LEGADOS
from timetable.solver.alns.ufes.parametros import CAMPOS_TEMPERATURA_LEGADA
from timetable.solver.base import SOLVERS
from timetable.solver.construtivos.ufes.config import PARAMETROS_EXPLOSAO
from timetable.utils.config_snapshot import criar_config_snapshot

from .contratos import PerfilArmazenamento, PerfilPesos, RegistroALNS


@dataclass(frozen=True)
class ExperimentConfig:
    etapa: Literal["construir", "alns"] = "alns"
    variantes_janelas: list[str] = field(default_factory=lambda: ["periodos_vagos"])
    parametros_alns: dict[str, Any] = field(default_factory=dict)
    parametros_explosao: dict[str, Any] = field(default_factory=lambda: dict(PARAMETROS_EXPLOSAO))
    dir_construtivos: str | None = None
    solucao_inicial: str | None = None
    perfil_pesos: PerfilPesos | None = None
    diretorio_resultados: str | None = None
    construcao_exclusiva: bool = False
    seed_construcao_esperada: int | None = None
    inicial_sha256_esperado: str | None = None
    manifesto_iniciais_obrigatorio: bool = False
    perfil_armazenamento: PerfilArmazenamento = "compacto"
    tempo_total_s: float | None = None
    criterio_parada: str = "iteracoes"
    codigo: dict[str, Any] | None = None
    protocolo: dict[str, Any] | None = None


def run_instance(
    *, caminho_instancia, run_id, args, raiz, seed_utilizada,
    construtivos_a_executar, config: ExperimentConfig
):
    if config.variantes_janelas != ["periodos_vagos"]:
        raise ValueError("Produção utiliza apenas a variante periodos_vagos.")
    if config.etapa not in ("construir", "alns"):
        raise ValueError("Etapa deve ser construir ou alns.")
    if (Path(raiz).resolve() == Path(__file__).resolve().parents[2]
            and config.etapa == "alns" and not config.diretorio_resultados):
        raise ValueError("Informe diretorio_resultados em uma área gerenciada de teste/campanha.")
    inicio = time.perf_counter()
    print(
        f"[{Path(caminho_instancia).stem}] etapa={config.etapa} seed={seed_utilizada}",
        file=sys.stderr,
        flush=True,
    )
    perfil = dict(config.perfil_pesos) if config.perfil_pesos is not None else None
    ctx = montar_contexto(caminho_instancia, variante_janelas="periodos_vagos",
                           perfil_pesos=perfil)
    inicial = (
        caminho_output(config.solucao_inicial)
        if config.solucao_inicial
        else caminho_inicial(raiz, caminho_instancia, config.dir_construtivos)
    )
    if config.etapa == "construir":
        if config.construcao_exclusiva and inicial.exists():
            raise FileExistsError(f"Inicial preservada já existe: {inicial}")

        def progresso_construcao(nome, avaliacao):
            print(
                f"{nome}: FO={avaliacao['objetivo']:.4f} "
                f"| factível={avaliacao['hard_ok']} | {avaliacao['tempo_s']:.1f}s",
                file=sys.stderr,
                flush=True,
            )

        inicial_payload = preparar_construtivos(
            ctx,
            caminho_instancia,
            inicial,
            seed=seed_utilizada,
            elite=getattr(args, "elite", 0.5),
            construtivos=construtivos_a_executar,
            explosao=config.parametros_explosao,
            progresso=progresso_construcao,
            exclusivo=config.construcao_exclusiva,
        )
        av = inicial_payload["melhor"]["avaliacao"]
        print(
            f"Construção: {inicial_payload['construtivo_escolhido']} | FO={av['objetivo']:.4f} "
            f"| admissível={av['hard_ok']}\nSalvo: {inicial}"
        )
        return inicial_payload

    # Falha explícita se o arquivo estiver ausente ou desatualizado. Não executa
    # construtivos implicitamente: o custo da construção é uma etapa separada.
    sol, origem = carregar_inicial(
        inicial, caminho_instancia, ctx, seed_esperada=config.seed_construcao_esperada,
        sha256_esperado=config.inicial_sha256_esperado,
        manifesto_obrigatorio=config.manifesto_iniciais_obrigatorio,
    )
    antes = estado_solucao(sol, ctx)
    base = (PARAMETROS_ALNS_LEGADOS
            if CAMPOS_TEMPERATURA_LEGADA.intersection(config.parametros_alns)
            else PARAMETROS_ALNS)
    params = copy.deepcopy(base)
    params.update(config.parametros_alns)
    if params["selecao_operador"] != "selecao_reativa":
        raise ValueError("O ALNS UFES exige selecao_reativa.")
    if not re.fullmatch(r"[\w.-]+", run_id):
        raise ValueError("run_id inválido")
    pasta_resultados = (Path(config.diretorio_resultados) if config.diretorio_resultados
                        else Path(raiz) / "outputs/execucoes")
    destino = pasta_resultados / Path(caminho_instancia).stem / (run_id + ".json")
    if registro_existe(destino):
        raise FileExistsError(f"Registro já existe, use outro run_id: {destino}")
    conta = None
    prazo_monotonico = None
    t_alns = time.perf_counter()
    if config.tempo_total_s is not None:
        from .comparacao.orcamento import contabilidade
        if config.criterio_parada != "tempo":
            raise ValueError("Orçamento total exige critério tempo")
        custo_inicial = sum(v["tempo_s"] for v in origem["resultados_construtivos"].values())
        conta = contabilidade(config.tempo_total_s, t_alns - inicio, custo_inicial)
        params["tempo_max_s"] = conta["limite_busca_s"]
        prazo_monotonico = inicio + (config.tempo_total_s - custo_inicial)
    iteracoes = params["iters"]
    teto = params["tempo_max_s"]
    if isinstance(iteracoes, bool) or not isinstance(iteracoes, int):
        raise ValueError("O horizonte de iterações do ALNS deve ser inteiro")
    if isinstance(teto, bool) or (teto is not None and not isinstance(teto, (float, int))):
        raise ValueError("O teto de tempo do ALNS deve ser numérico ou None")
    orcamento_temporal = None
    if config.criterio_parada == "tempo":
        if teto is None:
            raise ValueError("Modo tempo exige teto de busca positivo")
        orcamento_temporal = Orcamento(
            limite_iteracoes=None, teto_tempo_s=teto, limite_sem_melhoria=None,
            inicio=t_alns, relogio=time.perf_counter,
            prazo_monotonico=t_alns + teto if prazo_monotonico is None else prazo_monotonico,
        )
    ultimo_aviso = t_alns

    def progresso(info):
        nonlocal ultimo_aviso
        agora = time.perf_counter()
        if info["iteracao"] == 1 or info["iteracao"] == info["total"] or agora - ultimo_aviso >= 10:
            passos = (str(info["iteracao"]) if config.criterio_parada == "tempo"
                      else f"{info['iteracao']}/{info['total']}")
            print(
                f"ALNS {passos} | melhor FO={info['fo_best']:.4f} "
                f"| factível={info['hard_ok']} | {info['tempo_s']:.1f}s",
                file=sys.stderr,
                flush=True,
            )
            ultimo_aviso = agora

    orcamento_descrito = (f"{teto:g} s, sem limite de iterações"
                         if orcamento_temporal is not None else f"{iteracoes} iterações")
    print(
        f"Inicial: FO={antes['avaliacao']['objetivo']:.4f}; orçamento={orcamento_descrito}. "
        "Ctrl+C salva a melhor solução e encerra.",
        file=sys.stderr,
        flush=True,
    )
    metricas_operadores = None
    if config.perfil_armazenamento == "diagnostico":
        from timetable.utils.operator_metrics import OperatorMetricsCollector

        metricas_operadores = OperatorMetricsCollector()
    resultado = SOLVERS["alns_proposto"](
        sol, ctx, params=params, rng=random.Random(seed_utilizada), progresso=progresso,
        criterio_parada=config.criterio_parada, operator_metrics=metricas_operadores,
        orcamento_temporal=orcamento_temporal,
    )
    tempo_alns = time.perf_counter() - t_alns
    depois = estado_solucao(sol, ctx)
    av = depois["avaliacao"]
    if any(not v.startswith("RF1: Aula não alocada:") for v in av["violacoes_hard"]):
        raise RuntimeError("ALNS devolveu uma solução inconsistente: " + str(av["violacoes_hard"]))
    if antes["avaliacao"]["hard_ok"] and not av["hard_ok"]:
        raise RuntimeError("ALNS perdeu a incumbente admissível.")
    snapshot = criar_config_snapshot(
        run_id=run_id,
        seed=seed_utilizada,
        args=args,
        raiz=Path(raiz),
        instancias=[Path(caminho_instancia)],
        construtivos_a_executar=[],
        cli_constants={"etapa": "alns", "variante_janelas": "periodos_vagos"},
        solver_params=params,
        pesos_soft=ctx.pesos_soft,
        extra={"perfil_pesos": ctx.perfil_pesos,
               "perfil_armazenamento": config.perfil_armazenamento},
    )
    if config.codigo is not None:
        snapshot["codigo"] = copy.deepcopy(config.codigo)
    bruto = resultado.resultado_bruto
    payload: RegistroALNS = {
        "versao": VERSAO_FORMATO,
        "tipo": "execucao_alns",
        "run_id": run_id,
        "instancia": str(Path(caminho_instancia).resolve()),
        "instancia_sha256": sha256_arquivo(caminho_instancia),
        "status": "admissivel" if av["hard_ok"] else "sem_solucao_admissivel",
        "execucao_status": "interrompida" if bruto.interrompido else "concluida",
        "seed_alns": seed_utilizada,
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "construcao": {
            "arquivo": str(inicial.resolve()),
            "arquivo_sha256": sha256_arquivo(inicial),
            "construtivo": origem["construtivo_escolhido"],
            "seed": origem["seed_construcao"],
            "modelo_sha256": origem["modelo_sha256"],
            "resultados_construtivos": origem["resultados_construtivos"],
        },
        "antes": antes,
        "depois": depois,
        "comparacao": comparar_estados(antes, depois),
        "configuracao": snapshot,
        "parametros_alns": params,
        "orcamento": {
            "iteracoes_solicitadas": iteracoes,
            "iteracoes_executadas": resultado.iteracoes,
            "teto_tempo_s": teto,
            "orcamento_completo": resultado.iteracoes == iteracoes,
            "motivo_parada": (
                "interrupcao"
                if bruto.interrompido
                else (
                    "iteracoes"
                    if resultado.iteracoes == iteracoes
                    else (
                        "tempo"
                        if teto is not None and tempo_alns >= teto
                        else "estagnacao"
                    )
                )
            ),
            "cronograma_efetivo": bruto.cronograma_efetivo,
        },
        "tempos_s": {"alns": tempo_alns, "total_sem_construcao": time.perf_counter() - inicio},
        "alns": {
            "versao_estatisticas": 2,
            "melhorias_best": bruto.melhorias_best_global,
            "aceitos": bruto.movimentos_aceitos,
            "trajetoria": asdict(bruto.trajetoria),
            "historico_fo": bruto.historico_fo,
            "operadores": [asdict(x) for x in bruto.estatisticas_operadores],
        },
    }
    if orcamento_temporal is not None:
        # A grade em "antes" já estava avaliada e copiada no marco inicial da busca.
        inicial_registrada = {
            **bruto.historico_fo[0], "tempo_s": 0.0,
            "disponivel_no_prazo": not orcamento_temporal.expirou(t_alns),
        }
        payload["alns"]["historico_fo"] = [inicial_registrada, *bruto.historico_fo[1:]]
        payload["alns"]["tentativa_interrompida"] = bruto.tentativa_interrompida
        payload["alns"]["primeiro_piso"] = bruto.primeiro_piso
        payload["orcamento"]["criterio"] = "tempo"
        payload["orcamento"]["motivo_parada"] = "interrupcao" if bruto.interrompido else "tempo"
        payload["orcamento"]["orcamento_completo"] = not bruto.interrompido
        payload["orcamento"]["horizonte_resfriamento_iteracoes"] = iteracoes
    if config.protocolo is not None:
        payload["protocolo"] = copy.deepcopy(config.protocolo)
    if metricas_operadores is not None:
        campos_tempo = ("nome_operador", "variante", "tentados", "tempo_total_s", "tempo_medio_ms")
        payload["alns"]["tempos_operadores"] = [
            {campo: linha[campo] for campo in campos_tempo}
            for linha in metricas_operadores.linhas_operadores_resumo()
        ]
    if conta is not None:
        payload["contabilidade"] = conta
        payload["tempos_s"]["total_contabilizado"] = (
            payload["tempos_s"]["total_sem_construcao"] + conta["construcao_creditada_s"])
    salvar_registro(destino, payload, perfil=config.perfil_armazenamento)
    c = payload["comparacao"]
    print(
        f"ALNS: FO {c['fo_antes']:.4f} -> {c['fo_depois']:.4f} | "
        f"aulas alteradas={c['aulas_alteradas']} | {payload['status']}\nRegistro: {destino}"
    )
    return payload
