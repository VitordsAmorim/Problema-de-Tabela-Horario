"""Tabelas da campanha MILP UFES derivadas dos registros canônicos reavaliados."""

from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from pathlib import Path

from .cplex import metricas_milp
from .persistencia import escrever_atomico, sha256_bytes
from .registros import ler_registro, listar_registros

IDENTIDADES = ("instancia_sha256", "modelo_sha256", "pesos_sha256", "referencia_sha256",
               "linear_sha256")


def _linha(tarefa: dict, registro: dict) -> dict:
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
        if path in existentes:
            registro = ler_registro(path, detalhar=True)
            if registro["run_id"] != run_id:
                raise ValueError(f"run_id divergente em {path}.")
            linha.update(registro=path.relative_to(pasta).as_posix(), **_linha(tarefa, registro))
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
        linhas.append(linha)
        grupos[nome].append(linha)
    referencias = [_referencia(grupo) for grupo in grupos.values()]
    _csv(pasta / "analise" / "execucoes.csv", linhas)
    _csv(pasta / "analise" / "referencias.csv", referencias)
