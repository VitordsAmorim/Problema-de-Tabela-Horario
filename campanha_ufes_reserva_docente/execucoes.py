"""Adaptadores dos motores canônicos para as entradas e saídas privadas desta revisão."""
from __future__ import annotations

import argparse
import contextlib
import sys
from functools import lru_cache

from comum import (PLANO, RAIZ, TOY, codigo, gravar, hash_arq, instancia, ler, produto)
from timetable.experiments.artefatos import carregar_inicial, restaurar_solucao
from timetable.experiments.comparacao.adaptadores import observacao
from timetable.experiments.comparacao.analise import eventos
from timetable.experiments.construcao import CONSTRUTIVOS, preparar_construtivos
from timetable.experiments.iniciais import registrar_manifesto
from timetable.problems.ufes.contexto import montar_contexto


@lru_cache(maxsize=2)
def contexto(nome):
    return montar_contexto(instancia(nome))


def construir(pasta, nome, seed, metodos):
    def tarefa(destino):
        arq = destino / nome / "melhor.json"
        dados = preparar_construtivos(contexto(nome), instancia(nome), arq, seed=seed,
                                      construtivos=metodos, exclusivo=True)
        av = dados["melhor"]["avaliacao"]
        return {"arquivo": arq.relative_to(RAIZ).as_posix(), "sha256": hash_arq(arq),
                "seed": seed, "metodo": dados["construtivo_escolhido"],
                "factivel": av["hard_ok"], "fo": av["objetivo"] if av["hard_ok"] else None,
                "faltantes": dados["melhor"]["solucao"]["nao_alocadas"],
                "tempo_s": sum(r["tempo_s"] for r in dados["resultados_construtivos"].values())}

    return produto(pasta, [nome, seed, list(metodos)], tarefa)


def estudo(base, nome, sementes=range(1001, 1101)):
    candidatos = []
    for seed in sementes:
        for metodo in CONSTRUTIVOS:
            item = construir(base / "estudo" / nome / str(seed) / metodo, nome, seed, [metodo])
            if metodo == "fo_gulosa_cpp" and item["factivel"]:
                candidatos.append(item)
    if not candidatos:
        raise ValueError(f"{nome}: nenhuma inicial fo_gulosa_cpp factível no estudo.")
    return min(candidatos, key=lambda i: (i["fo"], i["seed"]))


def inicial(base, nome, treino=None):
    if nome in PLANO["reservadas"] and not (base / "congelamento.json").is_file():
        raise ValueError("Construção reservada exige seleção congelada.")
    if treino:
        seed, metodos = treino["seed"], ["fo_gulosa_cpp"]
    else:
        seed = 42 if nome == TOY else PLANO["construcao_reservadas"][nome]
        metodos = CONSTRUTIVOS
    item = construir(base / "iniciais" / nome, nome, seed, metodos)
    arq = RAIZ / item["arquivo"]
    if not item["factivel"] or hash_arq(arq) != item["sha256"]:
        raise ValueError(f"{nome}: inicial indisponível ou corrompida, consulte {arq}")
    if treino:
        original = RAIZ / treino["arquivo"]
        if hash_arq(original) != treino["sha256"] or (
                ler(original)["melhor"]["solucao"] != ler(arq)["melhor"]["solucao"]):
            raise ValueError(f"Grade selecionada não reproduzida na máquina: {nome}")
    registrar_manifesto(arq.parent.parent)
    carregar_inicial(arq, instancia(nome), contexto(nome), seed_esperada=seed,
                     sha256_esperado=item["sha256"], manifesto_obrigatorio=True)
    gravar(base / "referencias" / (nome + ".json"), item)
    return item


def referencia(base, nome):
    item = ler(base / "referencias" / (nome + ".json"))
    arq = RAIZ / item["arquivo"]
    if hash_arq(arq) != item["sha256"]:
        raise ValueError(f"Inicial divergente para {nome}")
    return item, arq


def conferir_grade(registro, nome):
    final = registro.get("depois")
    if final is None:
        return
    ctx = contexto(nome)
    sol = restaurar_solucao(final["solucao"], ctx)
    av = ctx.avaliador.avaliar(sol)
    esperado = final["avaliacao"]
    if av.hard_ok != esperado["hard_ok"] or av.soft_custos != esperado["soft_custos"]:
        raise ValueError(f"Reavaliação independente da grade divergiu: {nome}")


def busca(base, pasta, metodo, nome, seed, parametros, segundos, fase, identificador):
    from timetable.experiments.brkga import executar as brkga
    from timetable.experiments.runner import ExperimentConfig, run_instance
    from timetable.solver.brkga.motor import ParametrosBRKGA

    item, arq = referencia(base, nome)
    protocolo = {"etapa": fase, "configuracao": identificador, "metodo": metodo,
                 "modelo": codigo()["regra"], "escopo_orcamento": "total_contabilizado"}
    if nome in PLANO["reservadas"]:
        if not (base / "congelamento.json").is_file() or fase != "final":
            raise ValueError("Busca reservada exige seleção concluída.")
        protocolo.update(PLANO["metadados_reservadas"][nome].get("aprovacao", {}))

    piloto = base / "calibracao.json"
    horizonte = ler(piloto)["horizonte"] if piloto.exists() and fase != "piloto" else PLANO["horizonte"]

    def executar(destino):
        p = parametros.copy()
        with contextlib.redirect_stdout(sys.stderr):
            if metodo == "alns":
                p.update(iters=horizonte, max_iters_sem_melhoria=None)
                registro = run_instance(
                    caminho_instancia=instancia(nome), run_id="busca", args=argparse.Namespace(),
                    raiz=RAIZ, seed_utilizada=seed, construtivos_a_executar=[],
                    config=ExperimentConfig(parametros_alns=p, criterio_parada="tempo",
                                            solucao_inicial=str(arq),
                                            seed_construcao_esperada=item["seed"],
                                            inicial_sha256_esperado=item["sha256"],
                                            manifesto_iniciais_obrigatorio=True,
                                            diretorio_resultados=str(destino),
                                            tempo_total_s=segundos, codigo=codigo(),
                                            protocolo=protocolo))
            elif metodo == "brkga":
                rcl = p.pop("rcl_tamanho")
                registro = brkga(
                    "ufes", instancia(nome), seed=seed, codigo=codigo(), destino=destino,
                    run_id="busca", referencia=arq, seed_referencia=item["seed"], rcl_tamanho=rcl,
                    parametros=ParametrosBRKGA(**p, criterio_parada="tempo", tempo_max_s=segundos),
                    motor="api_cpp", chave_compartilhada=True, tempo_total_s=segundos,
                    medir_desempenho=(fase == "piloto"),
                    protocolo=protocolo)
            else:
                raise ValueError(metodo)
        conferir_grade(registro, nome)
        obs = observacao(registro)
        detalhe = registro.get("desempenho") or {}
        return {"passos": registro["orcamento"].get("iteracoes_executadas",
                                                    registro["orcamento"].get("geracoes_completas")),
                "limite_busca_s": registro["contabilidade"]["limite_busca_s"],
                "pior_avaliacao_s": detalhe.get("fases", {}).get("avaliacao", {}).get("max_s"),
                **obs, "instancia": nome, "seed": seed, "metodo": metodo, "etapa": fase,
                "id": identificador, "inicial_sha256": item["sha256"], "eventos": eventos(registro),
                "registro": (destino / nome / "busca.json").relative_to(RAIZ).as_posix()}

    return produto(pasta, [protocolo, item["sha256"], nome, seed, segundos, parametros, horizonte], executar)


def _resolver_milp(base, nome, solver, limite, papel, destino, emissor):
    from timetable.experiments.cplex import executar, linha_csv
    from timetable.experiments.milp_supervisao import RelogioResolucao
    from timetable.solver.cplex.ufes.busca import ParametrosCPLEX

    item, arq = referencia(base, nome)
    registro = executar(instancia(nome), parametros=ParametrosCPLEX(tempo_max_s=limite),
                        codigo=codigo(), destino=destino, run_id="milp", referencia=arq,
                        seed_referencia=item["seed"], solver=solver, protocolo={"papel": papel},
                        relogio=RelogioResolucao(emissor, limite))
    if registro["execucao_status"] != "concluida" or not registro["orcamento"]["orcamento_completo"]:
        raise RuntimeError(f"{solver} em {nome}: {registro['status']}")
    conferir_grade(registro, nome)
    linha = linha_csv(registro)
    linha["registro"] = (destino / nome / "milp.json").relative_to(RAIZ).as_posix()
    gravar(destino / "medicao.json", linha)


def milp(base, nome, solver, limite, papel="base"):
    from timetable.experiments.milp_supervisao import supervisionar

    if solver not in PLANO["solvers"]:
        raise ValueError(solver)
    if nome in PLANO["reservadas"] and not (base / "congelamento.json").is_file():
        raise ValueError("Bloco reservado fechado.")
    item, _ = referencia(base, nome)

    def tarefa(destino):
        codigo_saida = supervisionar(_resolver_milp, (base, nome, solver, limite, papel, destino),
                                     limite)
        if codigo_saida:
            raise RuntimeError(f"{solver} em {nome}: processo terminou com código {codigo_saida}")
        return ler(destino / "medicao.json")

    return produto(base / "milp" / papel / nome / solver,
                   [nome, solver, limite, papel, item["sha256"]], tarefa)


def manual(nome):
    from timetable.experiments.referencia_ufes.manual_txt import avaliar_manual_txt

    arquivo = RAIZ / "manuais" / (nome + ".txt")
    if not arquivo.exists():
        return {"instancia": nome, "situacao": "sem grade fornecida", "fo": None}
    r = avaliar_manual_txt(arquivo, contexto(nome))
    a = r["atribuicoes"][0]
    return {"instancia": nome, "situacao": "factível" if a["factivel"] else "inviável",
            "aulas": r["aulas_no_txt"], "fo": r["fo_manual"], "sha256": hash_arq(arquivo),
            "componentes": a["custos_ponderados"], "violacoes": a["violacoes_hard"]}
