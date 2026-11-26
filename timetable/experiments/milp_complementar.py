"""Prepara o estudo de tempo até os ótimos certificados da campanha de uma hora."""

from __future__ import annotations

import json
from pathlib import Path

from timetable.solver.cplex.ufes.modelo import construir, dados_lineares

from .artefatos import assinatura_modelo
from .cplex_cli import ambiente_solver
from .milp_referencias import IDENTIDADES, linha_validada
from .persistencia import sha256_bytes
from .registros import ler_registro
from .revisoes import raiz_dados

NOME_CAMPANHA = "tempo_ate_otimo_milp_ufes_10800s"
LIMITE_S = 10_800


def _linhas_origem(pasta: Path, origem: dict, sha: str) -> dict:
    estado = json.loads((pasta / "estado.json").read_bytes())
    if estado["estado"] != "completa":
        raise ValueError("A campanha de origem precisa estar completa.")
    linhas = {}
    for tarefa in origem["tarefas"]:
        nome, solver = tarefa["instancia"], tarefa["solver"]
        run_id = estado["tarefas"][tarefa["id"]]["run_id"]
        path = pasta / "resultados" / nome / f"{run_id}.json"
        registro = ler_registro(path, detalhar=True)
        linha = linha_validada(tarefa, registro)
        entrada = origem["entradas"][nome]
        if (registro["run_id"] != run_id or registro["protocolo"]["plano_sha256"] != sha
                or registro["protocolo"]["tarefa_id"] != tarefa["id"]
                or registro["configuracao"]["codigo"] != origem["codigo"]
                or registro["configuracao"]["ambiente"] != origem["ambientes"][solver]
                or registro["parametros_solver"] != origem["parametros"]
                or linha["execucao_status"] != "concluida" or not linha["orcamento_completo"]
                or linha["tempo_max_solver_s"] != 3600 or linha["inicio_mip"]
                or linha["instancia_sha256"] != entrada["instancia_sha256"]
                or linha["referencia_sha256"] != entrada["referencia_sha256"]
                or linha["pesos_sha256"] != origem["pesos_sha256"]):
            raise ValueError(f"Registro divergente da campanha de origem: {path}")
        linhas[nome, solver] = {**linha, "registro": path.relative_to(pasta).as_posix()}
    return linhas


def selecionar_pares(linhas: dict, pares: dict) -> dict:
    """Confere os pares pré-especificados pela FO e pelos certificados de cada instância."""
    selecionados = {}
    for (nome, solver), linha in linhas.items():
        otimo = linhas[nome, "cplex"]
        if (not otimo["otimo_comprovado"] or not otimo["factivel"]
                or not all(otimo[k] for k in IDENTIDADES)
                or any(linha[k] != otimo[k] for k in IDENTIDADES)):
            raise ValueError(f"Certificado ou identidade incompatível para {nome}, {solver}.")
        alvo = otimo["fo"]
        if linha["fo"] is not None and linha["fo"] < alvo - 1e-6:
            raise ValueError(f"FO inferior ao ótimo certificado para {nome}, {solver}.")
        if linha["fo"] is None or linha["fo"] > alvo + 1e-6:
            selecionados[nome, solver] = {
                "fo_alvo": alvo, "modelo_sha256": otimo["modelo_sha256"],
                "linear_sha256": otimo["linear_sha256"], "fo_1h": linha["fo"],
                "registro_certificado": otimo["registro"], "registro_1h": linha["registro"],
            }
    previstos = [(nome, solver) for solver, nomes in pares.items() for nome in nomes]
    if len(previstos) != len(set(previstos)) or set(previstos) != selecionados.keys():
        raise ValueError("Pares previstos divergem dos valores pendentes na campanha de origem.")
    return {par: selecionados[par] for par in previstos}


def carregar_complemento(config: Path, mapa: dict, parametros: dict) -> tuple[dict, dict, dict]:
    especificacao = json.loads((config / "milp_tempo_ate_otimo.json").read_bytes())
    pasta = raiz_dados() / especificacao["campanha_origem"]
    dados = (pasta / "manifesto.json").read_bytes()
    sha = sha256_bytes(dados)
    if sha != especificacao["manifesto_sha256"]:
        raise ValueError("Manifesto divergente da referência MILP de uma hora.")
    origem = json.loads(dados)
    if (origem["entradas"] != mapa["instancias"] or origem["pesos_sha256"] != mapa["pesos_sha256"]
            or parametros != {**origem["parametros"], "tempo_max_s": LIMITE_S}):
        raise ValueError("Entradas, pesos ou parâmetros divergentes da campanha de origem.")
    ambientes = {}
    for solver in especificacao["pares"]:
        atual = ambiente_solver(solver)
        if any(atual.get(k) != v for k, v in origem["ambientes"][solver].items()):
            raise ValueError(f"Máquina ou ambiente do {solver} divergente da referência.")
        ambientes[solver] = atual
    linhas = _linhas_origem(pasta, origem, sha)
    pares = selecionar_pares(linhas, especificacao["pares"])
    proveniencia = {"campanha_origem": especificacao["campanha_origem"],
                    "manifesto_sha256": sha, "commit": origem["codigo"]["commit"]}
    return pares, ambientes, proveniencia


def conferir_matriz(nome: str, contexto, grade, esperado: dict) -> None:
    if assinatura_modelo() != esperado["modelo_sha256"]:
        raise ValueError(f"{nome}: assinatura do modelo diverge do certificado.")
    modelo = construir(contexto, referencia=grade).modelo
    try:
        if dados_lineares(modelo)["sha256"] != esperado["linear_sha256"]:
            raise ValueError(f"{nome}: matriz linear diverge do certificado.")
    finally:
        modelo.end()
