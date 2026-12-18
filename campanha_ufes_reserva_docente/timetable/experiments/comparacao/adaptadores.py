"""Adaptação dos quatro casos aos executores e avaliadores canônicos."""

import argparse
import contextlib
import sys
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

from timetable.experiments.contratos import RegistroALNS, RegistroBRKGA
from timetable.experiments.revisoes import raiz_dados
from timetable.solver.alns.itc2007.config import ParametrosALNS as ParametrosALNSITC
from timetable.solver.brkga.motor import ParametrosBRKGA

from .protocolo import caminho


def parametros(
    plano: dict, configuracao: dict
) -> tuple[ParametrosBRKGA | ParametrosALNSITC | dict[str, Any], int]:
    from .motor_brkga import conferir_motor

    conferir_motor({**plano, "configuracoes": [configuracao]})
    p = dict(configuracao["parametros"])
    rcl = p.pop("rcl_tamanho", 3)
    if type(rcl) is not int or rcl < 1:
        raise ValueError("RCL deve ser inteiro positivo")
    if any(k in p for k in ("criterio_parada", "tempo_max_s", "geracoes", "iters")):
        raise ValueError("Critério e orçamento pertencem ao protocolo, não à sintonia")
    if plano["metodo"] == "brkga":
        brkga = ParametrosBRKGA(**p, criterio_parada="tempo", tempo_max_s=plano["tempo_total_s"])
        brkga.validar()
        return brkga, rcl
    if "rcl_tamanho" in configuracao["parametros"]:
        raise ValueError("ALNS não possui RCL de decodificador")
    horizonte = plano["horizonte_resfriamento_iteracoes"]
    if type(horizonte) is not int or horizonte < 1:
        raise ValueError("Declare o horizonte geométrico escolhido no piloto")
    p.update(criterio_parada="tempo", tempo_max_s=plano["tempo_total_s"])
    if plano["problema"] == "itc2007_cbctt":
        if plano.get("espaco_parametros") != "alns_itc_absoluto" or (
                {"fracao_piora_inicial", "razao_declinio"}.intersection(p)):
            raise ValueError("Plano histórico ALNS-ITC: use a revisão da coleta")
        if "horizonte_resfriamento_iteracoes" in p:
            raise ValueError("O horizonte térmico pertence ao protocolo, não à sintonia")
        itc = ParametrosALNSITC(**p, horizonte_resfriamento_iteracoes=horizonte)
        itc.validar()
        return itc, rcl
    p["iters"] = horizonte
    from timetable.solver.alns.ufes.config import PARAMETROS_ALNS, PARAMETROS_ALNS_LEGADOS
    from timetable.solver.alns.ufes.parametros import (
        CAMPOS_TEMPERATURA_LEGADA,
        ParametrosALNS,
    )

    if plano.get("espaco_parametros") == "alns_ufes_11":
        from .dados import referencia_ufes_11

        if CAMPOS_TEMPERATURA_LEGADA.intersection(p):
            raise ValueError("O cenário de 11 parâmetros exige temperaturas absolutas")
        fixos = referencia_ufes_11()["fixos"]
        for nome, valor in fixos.items():
            if nome in p and p[nome] != valor:
                raise ValueError(f"Parâmetro fixo do cenário de 11 diverge: {nome}")
        p.update(fixos)

    base = dict(PARAMETROS_ALNS_LEGADOS
                if CAMPOS_TEMPERATURA_LEGADA.intersection(p) else PARAMETROS_ALNS)
    base.update(p)
    base["max_iters_sem_melhoria"] = None
    ParametrosALNS.de_mapeamento({k: v for k, v in base.items() if k != "criterio_parada"})
    return base, rcl


def executar(
    plano: dict, tarefa: dict, cfg: dict, *, codigo: dict, destino: Path
) -> RegistroALNS | RegistroBRKGA:
    raiz = raiz_dados()
    entrada = plano["entradas"][tarefa["instancia"]]
    fontes = Path(__file__).resolve().parents[3]
    instancia = caminho(fontes, entrada["arquivo"])
    params, rcl = parametros(plano, cfg)
    protocolo = {
        "etapa": plano["etapa"],
        "plano": plano["nome"],
        "configuracao": cfg["id"],
        "escopo_orcamento": "total_contabilizado",
    }
    if plano.get("avaliacao_ufes") == "prospectiva":
        aprovacao = plano["aprovacoes_ufes"][tarefa["instancia"]]
        protocolo.update(avaliacao_ufes="prospectiva",
                         instancia_aprovada_sha256=aprovacao["sha256"])
        if "independencia_historica" in aprovacao:
            protocolo["independencia_historica"] = aprovacao["independencia_historica"]
    for campo in ("seed_irace", "rodada_irace"):
        if campo in tarefa:
            protocolo[campo] = tarefa[campo]
    with contextlib.redirect_stdout(sys.stderr):
        if isinstance(params, ParametrosBRKGA):
            from timetable.experiments.brkga import executar as rodar_brkga

            if plano["problema"] == "itc2007_cbctt":
                protocolo.update({k: plano[k] for k in (
                    "motor_brkga", "genes_por_aula", "decodificador_brkga", "compilacao_api"
                ) if k in plano})
            return rodar_brkga(
                plano["problema"],
                instancia,
                seed=tarefa["seed"],
                parametros=params,
                codigo=codigo,
                destino=destino,
                run_id=tarefa["id"],
                referencia=(
                    caminho(raiz, entrada["inicial"]) if plano["problema"] == "ufes" else None
                ),
                seed_referencia=entrada.get("seed_construcao"),
                rcl_tamanho=rcl,
                protocolo=protocolo,
                tempo_total_s=plano["tempo_total_s"],
                medir_desempenho=plano.get("medir_desempenho", False),
                motor=plano.get("motor_brkga", "python"),
                # Planos legados sem o campo usavam dois genes; não reinterpretá-los.
                chave_compartilhada=plano.get("genes_por_aula", 2) == 1,
            )
        if isinstance(params, ParametrosALNSITC):
            from timetable.experiments.itc import executar as rodar_alns_itc

            return rodar_alns_itc(
                instancia,
                caminho(raiz, entrada["manifesto"]),
                seed=tarefa["seed"],
                seed_construcao=entrada["seed_construcao"],
                parametros=params,
                codigo=codigo,
                destino=destino,
                run_id=tarefa["id"],
                protocolo=protocolo,
                tempo_total_s=plano["tempo_total_s"],
            )
        from timetable.experiments.runner import ExperimentConfig, run_instance

        return run_instance(
            caminho_instancia=instancia,
            run_id=tarefa["id"],
            args=argparse.Namespace(),
            raiz=raiz,
            seed_utilizada=tarefa["seed"],
            construtivos_a_executar=[],
            config=ExperimentConfig(
                parametros_alns={k: v for k, v in params.items() if k != "criterio_parada"},
                criterio_parada="tempo",
                solucao_inicial=str(caminho(raiz, entrada["inicial"])),
                seed_construcao_esperada=entrada["seed_construcao"],
                manifesto_iniciais_obrigatorio=True,
                diretorio_resultados=str(destino),
                tempo_total_s=plano["tempo_total_s"],
                perfil_armazenamento=(
                    "diagnostico" if plano.get("espaco_parametros") == "alns_ufes_11"
                    else "compacto"
                ),
                codigo=codigo,
                protocolo=protocolo,
            ),
        )


def observacao(registro: Mapping[str, Any]) -> dict:
    if not registro["orcamento"]["orcamento_completo"]:
        raise ValueError("Execução interrompida não pode entrar no ranking")
    final = registro.get("depois")
    factivel = final is not None and final["avaliacao"]["hard_ok"]
    av = final["avaliacao"] if final else {}
    faltantes = final["solucao"].get("nao_alocadas", 0) if final else None
    violacoes = av.get("violacoes_hard", [])
    tem_violacoes = any(violacoes.values()) if isinstance(violacoes, dict) else bool(violacoes)
    if factivel and (faltantes or tem_violacoes):
        raise ValueError("Registro inconsistente: factibilidade contraditória")
    from .analise import eventos

    limite = registro["contabilidade"]["limite_s"]
    disponiveis = [fo for tempo, fo, _ in eventos(registro) if 0 <= tempo <= limite]
    fo_prazo = min(disponiveis) if disponiveis else None
    if fo_prazo is not None and not factivel:
        raise ValueError("Histórico factível contradiz a avaliação final")
    return {
        "factivel": fo_prazo is not None,
        "fo": fo_prazo,
        "fo_encerramento": av["objetivo"] if factivel else None,
        "faltantes": faltantes,
        "tempo": registro["tempos_s"]["total_contabilizado"],
        "componentes": av.get("soft_custos") if factivel and av["objetivo"] == fo_prazo else None,
        "limite_s": limite,
        "excesso_tempo_s": max(0.0, registro["tempos_s"]["total_contabilizado"] - limite),
    }


def custo_irace(registro: Mapping[str, Any]) -> float:
    obs = observacao(registro)
    # Ausência de incumbente factível é resultado válido, distinto de falha técnica.
    return float(obs["fo"]) if obs["factivel"] else 1e12


def parametros_canonicos(plano: dict, cfg: dict) -> dict:
    p, rcl = parametros(plano, cfg)
    valores = dict(p) if isinstance(p, dict) else asdict(p)
    for k in ("criterio_parada", "iters", "horizonte_resfriamento_iteracoes", "geracoes",
              "tempo_max_s"):
        valores.pop(k, None)
    if plano["metodo"] == "brkga":
        valores["rcl_tamanho"] = rcl
    return valores
