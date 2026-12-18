"""Promove grades factíveis de um estudo completo, sem executar construtivos."""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import platform
from datetime import datetime, timezone
from pathlib import Path

from timetable.experiments.artefatos import (
    assinatura_modelo,
    carregar_inicial,
    escrever_json,
    estado_solucao,
    restaurar_solucao,
    sha256_arquivo,
)
from timetable.experiments.estudo_construtivos import COMPONENTES, _ler_csv, particoes
from timetable.experiments.iniciais import registrar_manifesto, resolver_inicial
from timetable.experiments.persistencia import serializar_json, sha256_bytes
from timetable.experiments.registros import ler_registro
from timetable.problems.ufes.contexto import montar_contexto

CONSTRUTIVO = "fo_gulosa_cpp"


def selecionar(linhas: list[dict], instancias: list[str]) -> dict[str, dict]:
    """Menor FO factível; a menor semente desempata, independentemente do tempo."""
    escolhidas = {}
    for nome in instancias:
        candidatas = [r for r in linhas if r["instancia"] == nome
                      and r["construtivo"] == CONSTRUTIVO and not r["referencia"]
                      and r["factivel"] and r["nao_alocadas"] == 0]
        if not candidatas:
            raise ValueError(f"Nenhuma solução factível de {CONSTRUTIVO} em {nome}")
        escolhidas[nome] = min(candidatas, key=lambda r: (r["fo"], r["semente"]))
    return escolhidas


def exportar(estudo: Path, destino: Path, *, raiz: Path) -> dict:
    """Cria um conjunto novo após conferir a matriz, as fontes e todas as selecionadas."""
    estudo, destino, raiz = estudo.resolve(), destino.resolve(), raiz.resolve()
    if destino.exists():
        raise FileExistsError("Conjunto já existe; não sobrescrever iniciais nem manifesto")
    m = json.loads((estudo / "manifesto_estudo.json").read_bytes())
    if m.get("versao") != 2 or m.get("tipo") != "estudo_construtivos_ufes":
        raise ValueError("Exige estudo UFES v2 com grades e hashes preservados")
    treino = {n for n, p in particoes(raiz).items() if p == "treino"}
    nomes = list(m["instancias"])
    if not nomes or not set(nomes) <= treino or any(
        d["particao"] != "treino" for d in m["instancias"].values()
    ):
        raise ValueError("Seleção de iniciais aceita somente instâncias de treino")
    if m["modelo_sha256"] != assinatura_modelo():
        raise ValueError("Modelo/construtivos diferem do estudo; não promover grades")
    if m["ambiente"]["python"] != platform.python_version():
        raise ValueError("Use a mesma versão Python do estudo")
    for relativo, esperado in (
        ("config/ufes/pesos_soft.toml", m["perfil_pesos"]["sha256"]),
        ("config/ufes/protocolo.toml", m["protocolo_sha256"]),
    ):
        if sha256_arquivo(raiz / relativo) != esperado:
            raise ValueError(f"Fonte diferente do estudo: {relativo}")
    linhas = _ler_csv(estudo / "execucoes.csv")
    sementes = list(m["sementes"])
    if m["semente_referencia"] is not None:
        sementes.append(m["semente_referencia"])
    matriz = {(n, s, c) for n in nomes for s in sementes for c in m["construtivos"]}
    if len(linhas) != len(matriz) or {
        (r["instancia"], r["semente"], r["construtivo"]) for r in linhas
    } != matriz:
        raise ValueError("Estudo incompleto; não selecionar iniciais")
    escolhidas = selecionar(linhas, nomes)
    manifesto_sha = sha256_bytes(serializar_json(m))
    payloads, selecao = {}, {}
    for nome, r in escolhidas.items():
        entrada = raiz / m["instancias"][nome]["arquivo"]
        if sha256_arquivo(entrada) != m["instancias"][nome]["sha256"]:
            raise ValueError(f"Instância diferente do estudo: {nome}")
        reg = ler_registro(estudo / r["registro"])
        if (reg["manifesto_sha256"] != manifesto_sha
                or (reg["instancia"], reg["seed_construcao"], reg["construtivo"])
                != (nome, r["semente"], CONSTRUTIVO)):
            raise ValueError("Identidade do registro selecionado divergente")
        ctx = montar_contexto(entrada, perfil_pesos=m["perfil_pesos"],
                             variante_janelas=m["variante_janelas"])
        sol = restaurar_solucao(reg["depois"]["solucao"], ctx)
        atual = estado_solucao(sol, ctx)
        a = atual["avaliacao"]
        if (not a["hard_ok"] or atual["solucao"]["nao_alocadas"]
                or a["objetivo"] != r["fo"] or any(
                    a["soft_custos"][c] != float(r[c]) for c in COMPONENTES)):
            raise ValueError(f"Reavaliação diverge do estudo: {nome}")
        # A grade é a que foi salva; somente o detalhe da avaliação é reconstruído.
        atual["solucao"] = copy.deepcopy(reg["depois"]["solucao"])
        custo = r["tempo_construcao_s"] + r["tempo_avaliacao_s"]
        if not math.isfinite(custo) or custo <= 0:
            raise ValueError("Tempo de construção inválido")
        origem = {
            "campanha": estudo.name, "manifesto_sha256": manifesto_sha,
            "registro": r["registro"], "registro_sha256": r["registro_sha256"],
            "codigo": m["codigo"], "ambiente": m["ambiente"],
            "tempo_construcao_s": r["tempo_construcao_s"],
            "tempo_avaliacao_s": r["tempo_avaliacao_s"],
        }
        payloads[nome] = {
            "tipo": "melhor_construtivo", "versao": 2,
            "criado_em": datetime.now(timezone.utc).isoformat(),
            "instancia": m["instancias"][nome]["arquivo"],
            "instancia_sha256": m["instancias"][nome]["sha256"],
            "modelo_sha256": m["modelo_sha256"], "seed_construcao": r["semente"],
            "python": m["ambiente"]["python"],
            "pythonhashseed": m["ambiente"]["pythonhashseed"],
            "elite": m["elite"], "explosao": m["explosao"],
            "variante_janelas": m["variante_janelas"],
            "pesos_soft": m["perfil_pesos"]["pesos_soft"], "perfil_pesos": m["perfil_pesos"],
            "construtivo_escolhido": CONSTRUTIVO, "origem_estudo": origem,
            "resultados_construtivos": {CONSTRUTIVO: {
                **{k: v for k, v in a.items() if k != "soft_detalhes"},
                "nao_alocadas": 0, "tempo_s": custo,
                "explosoes_tentadas": reg["medidas"]["explosoes_tentadas"],
                "explosoes_sucesso": reg["medidas"]["explosoes_sucesso"],
            }},
            "melhor": atual,
        }
        selecao[nome] = {"seed_construcao": r["semente"], "fo": r["fo"],
                         "arquivo": f"{nome}/melhor.json", "origem": origem,
                         "sementes_empatadas": sorted(x["semente"] for x in linhas
                             if x["instancia"] == nome and x["construtivo"] == CONSTRUTIVO
                             and not x["referencia"] and x["factivel"] and x["fo"] == r["fo"])}
    destino.mkdir(parents=True)
    for nome, payload in payloads.items():
        escrever_json(destino / nome / "melhor.json", payload, exclusivo=True, compacto=True)
    manifesto = registrar_manifesto(destino)
    prova = {"tipo": "selecao_iniciais_estudo", "versao": 1, "construtivo": CONSTRUTIVO,
             "criterio": "menor FO factível; empate pela menor seed; somente amostra de treino",
             "estudo": m, "iniciais": selecao,
             "manifesto_iniciais_sha256": sha256_arquivo(destino / "manifesto.json")}
    escrever_json(destino / "selecao.json", prova, exclusivo=True)
    for nome in nomes:
        carregar_inicial(destino / nome / "melhor.json",
                         raiz / m["instancias"][nome]["arquivo"],
                         montar_contexto(raiz / m["instancias"][nome]["arquivo"]),
                         seed_esperada=escolhidas[nome]["semente"], manifesto_obrigatorio=True)
    return {"manifesto": manifesto, "selecao": selecao}


def carregar_selecionada(entrada: dict, *, raiz: Path) -> tuple[dict, bytes]:
    """Confere a inicial e a origem do tempo sem gerar outra grade."""
    fonte = raiz / entrada["inicial"]
    if not fonte.resolve().is_relative_to(raiz.resolve()):
        raise ValueError("Inicial selecionada fora do repositório")
    ctx = montar_contexto(raiz / entrada["arquivo"])
    _, payload = carregar_inicial(fonte, raiz / entrada["arquivo"], ctx,
                                  seed_esperada=entrada["seed_construcao"],
                                  manifesto_obrigatorio=True)
    if not payload["melhor"]["avaliacao"]["hard_ok"]:
        raise ValueError("Inicial selecionada não factível")
    medicao = payload.get("origem_medicao", payload.get("origem_estudo", {}))
    ambiente = medicao.get("ambiente", {})
    if (entrada.get("maquina_construcao") != platform.node()
            or ambiente.get("maquina") != platform.node()
            or ambiente.get("python") != platform.python_version()
            or ambiente.get("processador") != platform.processor()
            or ambiente.get("cpu_logicas") != os.cpu_count()
            or ambiente.get("lock_sha256") != sha256_bytes(
                (raiz / "requirements-lock.txt").read_bytes().replace(b"\r\n", b"\n"))):
        raise ValueError("Inicial medida em outra máquina/ambiente; remedir custo explicitamente")
    dados = resolver_inicial(fonte).read_bytes()
    if sha256_bytes(dados) != entrada["inicial_sha256"]:
        raise ValueError("Inicial difere do hash congelado no plano")
    return payload, dados


def copiar_para_execucao(entrada: dict, destino: Path, *, raiz: Path) -> dict:
    """Reusa a grade e o custo registrados; recusa mudança de máquina/ambiente."""
    payload, dados = carregar_selecionada(entrada, raiz=raiz)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("xb") as arquivo:
        arquivo.write(dados)
    return payload


def remedir(plano: dict, destino: Path, *, raiz: Path, codigo: dict) -> dict:
    """Mede as sementes escolhidas e publica outro conjunto, exigindo a mesma grade."""
    if not plano.get("iniciais_fixas") or set(plano["instancias"]) - {
        n for n, grupo in particoes(raiz).items() if grupo == "treino"
    }:
        raise ValueError("Remedição aceita somente iniciais selecionadas do treino")
    return _remedir_grades(plano, destino, raiz=raiz, codigo=codigo)


def _remedir_grades(plano: dict, destino: Path, *, raiz: Path, codigo: dict) -> dict:
    """Reproduz grades identificadas pelo chamador e mede seus custos no host atual."""
    from timetable.experiments.comparacao.protocolo import ambiente
    from timetable.experiments.estudo_construtivos import ELITE, _uma_execucao
    from timetable.solver.construtivos.ufes.config import PARAMETROS_EXPLOSAO

    raiz, destino = raiz.resolve(), destino.resolve()
    if destino.exists():
        raise FileExistsError("Remedição exige conjunto novo, sem sobrescrever iniciais")
    if not destino.is_relative_to(raiz / "outputs"):
        raise ValueError("Remedição deve ficar em outputs")
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Remedição exige Python 3.11.9 e PYTHONHASHSEED=0")
    payloads, fontes = {}, {}
    for nome in plano["instancias"]:
        entrada = plano["entradas"][nome]
        fonte = raiz / entrada["inicial"]
        if not fonte.resolve().is_relative_to(raiz):
            raise ValueError("Inicial selecionada fora do repositório")
        ctx = montar_contexto(raiz / entrada["arquivo"])
        _, original = carregar_inicial(
            fonte, raiz / entrada["arquivo"], ctx, seed_esperada=entrada["seed_construcao"],
            sha256_esperado=entrada["inicial_sha256"], manifesto_obrigatorio=True,
        )
        if (original["construtivo_escolhido"] != CONSTRUTIVO
                or original["elite"] != ELITE or original["explosao"] != PARAMETROS_EXPLOSAO):
            raise ValueError("Parâmetros de construção diferem do estudo selecionado")
        medidas = _uma_execucao(ctx, CONSTRUTIVO, entrada["seed_construcao"])
        atual = medidas.pop("_estado")
        if (atual["solucao"] != original["melhor"]["solucao"]
                or not atual["avaliacao"]["hard_ok"]
                or atual["avaliacao"]["soft_custos"] != original["melhor"]["avaliacao"][
                    "soft_custos"]):
            raise ValueError(f"Remedição produziu outra grade ou avaliação: {nome}")
        custo = medidas["tempo_construcao_s"] + medidas["tempo_avaliacao_s"]
        if not math.isfinite(custo) or custo <= 0:
            raise ValueError("Tempo remedido inválido")
        novo = copy.deepcopy(original)
        novo["criado_em"] = datetime.now(timezone.utc).isoformat()
        novo["origem_medicao"] = {
            "operacao": "remedicao_mesma_seed_mesma_grade", "codigo": codigo,
            "ambiente": ambiente(), "inicial_origem": entrada["inicial"],
            "inicial_origem_sha256": entrada["inicial_sha256"], "medidas": medidas,
        }
        novo["resultados_construtivos"][CONSTRUTIVO]["tempo_s"] = custo
        payloads[nome] = novo
        fontes[entrada["inicial"]] = entrada["inicial_sha256"]
    if any(sha256_arquivo(raiz / n) != sha for n, sha in fontes.items()):
        raise ValueError("Inicial de origem mudou durante a medição")
    novo_plano = copy.deepcopy(plano)
    for nome, payload in payloads.items():
        arquivo = destino / nome / "melhor.json"
        escrever_json(arquivo, payload, exclusivo=True, compacto=True)
        novo_plano["entradas"][nome].update(
            inicial=arquivo.relative_to(raiz).as_posix(),
            inicial_sha256=sha256_arquivo(arquivo), maquina_construcao=platform.node(),
        )
    registrar_manifesto(destino)
    for nome in plano["instancias"]:
        carregar_selecionada(novo_plano["entradas"][nome], raiz=raiz)
    return novo_plano


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--estudo", type=Path, required=True)
    p.add_argument("--destino", type=Path, required=True)
    args = p.parse_args()
    resultado = exportar(args.estudo, args.destino, raiz=Path(__file__).resolve().parents[2])
    for nome, item in resultado["selecao"].items():
        print(f"{nome}: seed={item['seed_construcao']}; FO={item['fo']:g}; factível")


if __name__ == "__main__":
    main()
