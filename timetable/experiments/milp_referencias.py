"""Tabelas da campanha MILP UFES derivadas dos registros canônicos reavaliados."""

from __future__ import annotations

import csv
import io
import json
import math
from collections import defaultdict
from pathlib import Path

from .cplex import metricas_milp
from .persistencia import escrever_atomico, sha256_bytes
from .registros import ler_registro, listar_registros

IDENTIDADES = ("instancia_sha256", "modelo_sha256", "pesos_sha256", "referencia_sha256",
               "linear_sha256")


def linha_validada(tarefa: dict, registro: dict) -> dict:
    """Confere identidade da tarefa e factibilidade da incumbente do registro canônico."""
    entrada = registro["entrada"]
    config = registro["configuracao"]
    ambiente = config["ambiente"]
    solver = tarefa["solver"]
    if (registro["solver"] != solver or registro["seed_solver"] != tarefa["seed_solver"]
            or Path(registro["instancia"]).stem != tarefa["instancia"]):
        raise ValueError(f"Identidade do registro diverge da tarefa {tarefa}.")
    final = registro["depois"]
    if final and (not final["avaliacao"]["hard_ok"] or final["solucao"]["nao_alocadas"]):
        raise ValueError("A incumbente MILP precisa passar pela validação integral.")
    ref = entrada.get("referencia_fixas") or {}
    m = metricas_milp(registro)
    if m["otimo_comprovado"] and final is None:
        raise ValueError("Certificado ótimo sem grade factível.")
    return {
        **m, "factivel": final is not None, "execucao_status": registro["execucao_status"],
        "orcamento_completo": registro["orcamento"]["orcamento_completo"],
        "tempo_max_solver_s": registro["orcamento"]["tempo_max_s"],
        "tempo_total_sem_persistencia_s": registro["tempos_s"]["total_sem_persistencia"],
        "tempo_montagem_s": registro["tempos_s"]["montagem"],
        "threads": registro["parametros_solver"]["threads"],
        "gap_relativo_pct": 100 * m["gap_relativo"] if m["gap_relativo"] is not None else None,
        "instancia_sha256": registro["instancia_sha256"], "modelo_sha256": entrada["modelo_sha256"],
        "pesos_sha256": entrada["perfil_pesos"]["sha256"], "referencia_sha256": ref.get("sha256"),
        "referencia_fixas": ref.get("origem"), "formulacao": entrada["formulacao"],
        "commit": config["codigo"].get("commit", config["codigo"].get("commit_base")),
        "maquina": ambiente["maquina"], "versao_solver": ambiente[f"{solver}_runtime"],
        **{f"fo_{k}": v for k, v in (final["avaliacao"]["soft_custos"] if final else {}).items()},
    }


def _referencia(linhas: list[dict]) -> dict:
    # Registros incompletos ficam na tabela por execução, com seu motivo de parada.
    validas = [r for r in linhas if r.get("orcamento_completo") and not r["erro"]]
    identidade = {tuple(r[k] for k in IDENTIDADES) for r in validas}
    if len(identidade) > 1:
        raise ValueError(f"Modelos ou referências distintos para {linhas[0]['instancia']}.")
    if validas and not all(validas[0][k] for k in IDENTIDADES if k != "referencia_sha256"):
        raise ValueError("Registro MILP sem identidade de instância, modelo, pesos ou matriz.")
    fos = [r["fo"] for r in validas if r["factivel"]]
    lbs = [r["limite_inferior"] for r in validas if r["limite_inferior"] is not None]
    ub, lb = min(fos, default=None), max(lbs, default=None)
    provas = [r for r in validas if r["otimo_comprovado"]]
    inviavel = any(r["status"] == "inviavel_comprovado" for r in validas)
    if (inviavel and fos or any(abs(r["fo"] - ub) > 1e-6 for r in provas)
            or ub is not None and lb is not None and lb > ub + 1e-4):
        raise ValueError(f"Incumbentes e certificados incompatíveis para {linhas[0]['instancia']}.")
    return {
        "instancia": linhas[0]["instancia"], "grupo": linhas[0]["grupo"],
        "tarefas_previstas": len(linhas), "execucoes_completas": len(validas),
        "inviavel_comprovado": inviavel, "otimo_comprovado": bool(provas),
        "fo_otima": provas[0]["fo"] if provas else None,
        "solvers_que_provaram_otimo": ", ".join(dict.fromkeys(r["solver"] for r in provas)),
        "melhor_fo_factivel": ub, "maior_limite_inferior": lb,
        "registros_otimos": " | ".join(r["registro"] for r in provas),
        "registros_melhor_fo": " | ".join(r["registro"] for r in validas
                                          if ub is not None and r["fo"] == ub),
        "registros_maior_limite": " | ".join(r["registro"] for r in validas
                                             if lb is not None and r["limite_inferior"] == lb),
        **{k: validas[0][k] if validas else None for k in IDENTIDADES},
    }


def _medir_alvo(tarefa: dict, linha: dict, registro: dict | None) -> dict:
    """Compara os eventos cronometrados com o ótimo certificado da mesma matriz."""
    alvo = tarefa["fo_alvo"]
    dados = {
        "fo_alvo": alvo, "situacao_alvo": linha["status"],
        "atingiu_alvo_no_prazo": None, "tempo_ate_alvo_s": None,
        "tempo_ate_prova_s": None, "censurado_ao_limite": None,
        "melhor_fo_no_prazo": None, "tempo_melhor_fo_no_prazo_s": None,
        "fo_no_prazo_confere_com_grade_final": None,
        "desvio_absoluto_alvo": None, "excedente_tempo_solver_s": None,
        "tempo_parede_supervisionado_s": None,
    }
    if registro is None:
        return dados
    if any(linha[k] != tarefa[k] for k in ("modelo_sha256", "linear_sha256")):
        raise ValueError("Modelo ou matriz diverge da referência do alvo CPLEX.")

    milp = registro["milp"]
    tempo = linha["tempo_solver_s"]
    limite = linha["tempo_max_solver_s"]
    dados["tempo_parede_supervisionado_s"] = milp.get("tempo_parede_supervisionado_s")
    if tempo is not None:
        dados["excedente_tempo_solver_s"] = max(0.0, tempo - limite)
    if linha["erro"] or linha["execucao_status"] != "concluida" or not linha["orcamento_completo"]:
        dados["situacao_alvo"] = "execucao_incompleta"
        return dados

    fo = linha["fo"]
    provou = linha["otimo_comprovado"]
    lb = linha["limite_inferior"]
    tol = 1e-6
    if (linha["status"] == "inviavel_comprovado" or lb is not None and lb > alvo + 1e-4
            or fo is not None and fo < alvo - tol or provou and abs(fo - alvo) > tol):
        raise ValueError("Resultado incompatível com o ótimo certificado pelo CPLEX.")
    eventos = []
    for evento in milp.get("eventos_melhoria") or []:
        t, valor = evento["tempo_s"], evento["fo_solver"]
        if (not math.isfinite(t) or t < 0 or not math.isfinite(valor) or fo is None
                or valor < fo - tol):
            raise ValueError("Evento de incumbente incompatível com a grade final ou o relógio.")
        eventos.append((t, valor))
    no_prazo = [(t, valor) for t, valor in eventos if t <= limite]
    fim_no_prazo = tempo is not None and tempo <= limite
    melhor = min((valor for _, valor in no_prazo), default=None)
    if fo is not None and (fim_no_prazo or melhor is not None and abs(melhor - fo) <= tol):
        melhor = fo
    if melhor is not None:
        dados["melhor_fo_no_prazo"] = melhor
        dados["fo_no_prazo_confere_com_grade_final"] = fo is not None and abs(melhor - fo) <= tol
        dados["desvio_absoluto_alvo"] = max(0.0, melhor - alvo)
        dados["tempo_melhor_fo_no_prazo_s"] = min(
            (t for t, valor in no_prazo if abs(valor - melhor) <= tol), default=None,
        )
    if provou and fim_no_prazo:
        dados["tempo_ate_prova_s"] = tempo
    if melhor is not None and abs(melhor - alvo) <= tol:
        instante = dados["tempo_melhor_fo_no_prazo_s"]
        dados.update(situacao_alvo="atingido" if instante is not None else "atingido_sem_instante",
                     atingiu_alvo_no_prazo=True, tempo_ate_alvo_s=instante,
                     censurado_ao_limite=False)
    elif fo is not None and abs(fo - alvo) <= tol and not any(
        abs(valor - alvo) <= tol for _, valor in eventos
    ):
        dados["situacao_alvo"] = "instante_desconhecido"
    elif tempo is not None and tempo >= limite:
        dados.update(situacao_alvo="nao_atingido_no_prazo", atingiu_alvo_no_prazo=False,
                     censurado_ao_limite=True)
    else:
        dados["situacao_alvo"] = "observacao_incompleta"
    return dados


def _csv(destino: Path, linhas: list[dict]) -> None:
    campos = dict.fromkeys(chave for linha in linhas for chave in linha)
    texto = io.StringIO(newline="")
    gravador = csv.DictWriter(texto, fieldnames=list(campos))
    gravador.writeheader()
    gravador.writerows(linhas)
    escrever_atomico(destino, texto.getvalue().encode("utf-8-sig"))


def exportar_referencias(
    pasta: Path, tarefas: list[dict], *, falhas: dict[str, str] | None = None,
) -> None:
    """Inclui cada tarefa planejada e aponta seu identificador lógico na coleção."""
    pasta = pasta.resolve()
    manifesto = pasta / "manifesto.json"
    conteudo = manifesto.read_bytes() if manifesto.is_file() else b""
    plano = json.loads(conteudo) if conteudo else {}
    plano_sha = sha256_bytes(conteudo)
    estado = pasta / "estado.json"
    catalogadas = json.loads(estado.read_bytes()).get("tarefas", {}) if estado.is_file() else {}
    existentes = set(listar_registros(pasta / "resultados"))
    grupos: dict[str, list[dict]] = defaultdict(list)
    linhas = []
    for tarefa in tarefas:
        nome, solver, seed = tarefa["instancia"], tarefa["solver"], tarefa["seed_solver"]
        tarefa_id = tarefa.get("id", f"{nome}_{solver}_seed{seed}")
        anterior = catalogadas.get(tarefa_id, {})
        run_id = tarefa.get("run_id") or anterior.get("run_id") or f"{solver}_seed{seed}"
        path = pasta / "resultados" / nome / f"{run_id}.json"
        erro = (falhas or {}).get(tarefa_id, anterior.get("motivo"))
        linha = {"instancia": nome, "grupo": tarefa["grupo"], "solver": solver,
                 "seed_solver": seed, "run_id": run_id, "erro": erro,
                 "fo": None, "tempo_solver_s": None, "tempo_total_sem_persistencia_s": None,
                 "limite_inferior": None, "gap_relativo_pct": None, "otimo_comprovado": None}
        registro = None
        if path in existentes:
            registro = ler_registro(path, detalhar=True)
            if registro["run_id"] != run_id:
                raise ValueError(f"run_id divergente em {path}.")
            linha.update(registro=path.relative_to(pasta).as_posix(),
                         **linha_validada(tarefa, registro))
            protocolo = registro["protocolo"]
            if "entradas" in plano or "plano_sha256" in protocolo:
                entrada = plano["entradas"][nome]
                if (protocolo.get("plano_sha256") != plano_sha
                        or protocolo.get("tarefa_id") != tarefa["id"]
                        or registro["configuracao"]["codigo"] != plano["codigo"]
                        or registro["parametros_solver"] != plano["parametros"]
                        or linha["instancia_sha256"] != entrada["instancia_sha256"]
                        or linha["referencia_sha256"] != entrada["referencia_sha256"]
                        or linha["pesos_sha256"] != plano["pesos_sha256"]):
                    raise ValueError(f"A execução {path} diverge do plano e da revisão.")
        else:
            linha.update(registro=None, status="falhou" if erro else "pendente")
        if "fo_alvo" in tarefa:
            linha.update(_medir_alvo(tarefa, linha, registro))
            if erro and "tempo_parede_supervisionado_s" in anterior:
                linha["situacao_alvo"] = "interrompido_pelo_supervisor"
                linha["tempo_parede_supervisionado_s"] = anterior["tempo_parede_supervisionado_s"]
        linhas.append(linha)
        grupos[nome].append(linha)
    referencias = [_referencia(grupo) for grupo in grupos.values()]
    _csv(pasta / "analise" / "execucoes.csv", linhas)
    _csv(pasta / "analise" / "referencias.csv", referencias)
