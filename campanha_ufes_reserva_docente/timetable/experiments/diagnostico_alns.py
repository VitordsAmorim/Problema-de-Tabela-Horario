"""Diagnóstico do ALNS reativo e sensibilidade no treino UFES."""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import platform
import random
import subprocess
import time
import tomllib
from dataclasses import asdict
from pathlib import Path

from timetable.experiments.artefatos import carregar_inicial, comparar_estados, estado_solucao
from timetable.experiments.brkga import assinatura_execucao
from timetable.experiments.catalogo import encerrar_campanha, registrar_campanha, registrar_tarefa
from timetable.experiments.comparacao.campanha import gravar
from timetable.experiments.comparacao.exposicao import (
    TREINO_UFES,
    TREINO_UFES_HISTORICO,
    protocolo_ufes,
)
from timetable.experiments.comparacao.protocolo import ambiente, nome_seguro
from timetable.experiments.iniciais import resolver_inicial
from timetable.experiments.persistencia import sha256_bytes
from timetable.experiments.revisoes import codigo_em_execucao, raiz_dados, relancar
from timetable.experiments.selecao_resumo import estatisticas
from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.alns.mecanismos import preparar_cronograma
from timetable.solver.alns.ufes.resultado import ResultadoALNS
from timetable.solver.base import SOLVERS

RAIZ = Path(__file__).resolve().parents[2]
INICIAIS = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos"


def conferir(config: Path, raiz: Path, *, estudo: bool = False) -> tuple[dict, dict, dict]:
    p = tomllib.loads(config.read_text(encoding="utf-8"))
    if p.get("versao") != 1 or type(p.get("iters")) is not int or p["iters"] < 1:
        raise ValueError("Versão ou horizonte de diagnóstico inválido")
    if estudo:
        p = {**p, **p["estudo"]}
        p.pop("estudo")
    nomes, sementes, modos = p["instancias"], p["sementes"], p["modos"]
    if (not nomes or len(nomes) != len(set(nomes)) or set(nomes) - set(TREINO_UFES)):
        raise ValueError("Diagnóstico admite somente instâncias únicas do treino UFES")
    vigente = protocolo_ufes(raiz)
    if set(nomes) & set(vigente["avaliacao_final"]):
        raise ValueError("Diagnóstico não pode acessar o teste reservado")
    if (len(sementes) < 2 or len(sementes) != len(set(sementes))
            or any(type(s) is not int or s < 1 for s in sementes)):
        raise ValueError("Diagnóstico exige várias sementes positivas distintas")
    if modos != ["selecao_reativa"]:
        raise ValueError("Diagnóstico exige selecao_reativa")
    fonte = Path(p["configuracao"])
    if fonte.is_absolute() or ".." in fonte.parts:
        raise ValueError("Configuração deve pertencer ao projeto")
    cfg = json.loads((raiz / fonte).read_bytes())
    if cfg.get("tipo") != "configuracao_selecionada_ufes":
        raise ValueError("Diagnóstico exige configuração selecionada identificada")
    if set(sementes) & set(cfg["sementes_alns"]):
        raise ValueError("Não reutilizar sementes da seleção no diagnóstico")
    if estudo:
        original = tomllib.loads(config.read_text(encoding="utf-8"))
        if set(sementes) & set(original["sementes"]):
            raise ValueError("Estudo exige sementes inéditas em relação ao diagnóstico")
        if set(nomes) != set(TREINO_UFES_HISTORICO) or not p.get("maquina"):
            raise ValueError("Estudo exige as quatro instâncias históricas e máquina declarada")
        p["variantes"] = variantes_estudo(p, cfg["parametros"])
        p["modos"] = [v["nome"] for v in p["variantes"]]
    hashes = {
        p["configuracao"]: sha256_bytes((raiz / fonte).read_bytes()),
        "config/ufes/protocolo.toml": sha256_bytes(
            (raiz / "config/ufes/protocolo.toml").read_bytes()),
        "config/ufes/pesos_soft.toml": sha256_bytes(
            (raiz / "config/ufes/pesos_soft.toml").read_bytes()),
        f"{INICIAIS}/manifesto.json": sha256_bytes(
            (raiz / INICIAIS / "manifesto.json").read_bytes()),
    }
    for nome in nomes:
        for relativo in (f"data/instances/ufes/{nome}.txt", f"{INICIAIS}/{nome}/melhor.json"):
            path = raiz / relativo
            dados = resolver_inicial(path).read_bytes() if path.name == "melhor.json" else (
                path.read_bytes())
            hashes[relativo] = sha256_bytes(dados)
    return p, cfg, hashes


def variantes_estudo(p: dict, base: dict) -> list[dict]:
    if p["iters"] != base["iters"] or p["iters_ampliado"] != 2 * p["iters"]:
        raise ValueError("Estudo compara o horizonte selecionado com seu dobro")
    controles = [{"nome": "referencia", "alteracoes": {}, "iters": p["iters"],
                  "horizonte_termico": p["iters"]}]
    for campo, valores in (("repair_noise_insercao", p["ruidos"]),
                           ("penalidade_nao_alocada", p["penalidades"])):
        if (not valores or len(valores) != len(set(valores))
                or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0
                       or v == base[campo] for v in valores)):
            raise ValueError(f"Domínio de sensibilidade inválido: {campo}")
        for i, valor in enumerate(valores):
            controles.append({"nome": f"{campo}_{i + 1}", "alteracoes": {campo: valor},
                              "iters": p["iters"], "horizonte_termico": p["iters"]})
    for horizonte in (p["iters"], p["iters_ampliado"]):
        controles.append({"nome": f"orcamento_{p['iters_ampliado']}_termico_{horizonte}",
                          "alteracoes": {}, "iters": p["iters_ampliado"],
                          "horizonte_termico": horizonte})
    return controles


def parametros_controle(base: dict, controle: dict, fo_inicial: float) -> tuple[dict, dict]:
    p = {**base, **controle["alteracoes"], "iters": controle["iters"],
         "max_iters_sem_melhoria": controle["iters"] + 1}
    _, piso, taxa, cronograma = preparar_cronograma(
        score_atual=fo_inicial, temperatura_inicial_modo=p["temperatura_inicial_modo"],
        temperatura_inicial=p["temperatura_inicial"], fracao_piora_inicial=p["fracao_piora_inicial"],
        temperatura_minima=p["temperatura_minima"], taxa_resfriamento=p["taxa_resfriamento"],
        razao_declinio=p["razao_declinio"], iters=controle["horizonte_termico"],
    )
    p.update(razao_declinio=None, taxa_resfriamento=taxa, temperatura_minima=piso)
    return p, cronograma


def validar_caminhos_estudo(config: Path, saida: Path, raiz: Path) -> None:
    if not config.resolve().is_relative_to((RAIZ / "config").resolve()):
        raise ValueError("Configuração do estudo deve estar em config/ da revisão commitada")
    base = raiz.resolve() / "outputs/ufes/alns/campanhas"
    if saida.resolve().parent != base:
        raise ValueError("Estudo exige destino direto outputs/ufes/alns/campanhas/<nome>")
    nome_seguro(saida.name)


def metricas_trajetoria(res: ResultadoALNS) -> dict:
    """Reconstrói faltantes da candidata a partir das operações já registradas."""
    t = res.trajetoria
    if any(len(v) != res.iteracoes for v in vars(t).values()):
        raise ValueError("Trajetória incompleta")
    faltantes_antes = 0
    fo_antes = res.avaliacao_inicial.objetivo
    parciais = aceitas_parciais = pioras = pioras_aceitas = sem_remocao = 0
    faltantes_max = 0
    for j in range(res.iteracoes):
        faltantes = faltantes_antes + t.n_removidas[j] - t.n_inseridas[j]
        if faltantes < 0:
            raise ValueError("Contagem de inserções contradiz a candidata")
        score_antes = fo_antes + t.penalidade_inviavel[j] * faltantes_antes
        piora = t.pontuacao_candidata[j] > score_antes + 1e-9
        parciais += faltantes > 0
        aceitas_parciais += faltantes > 0 and t.aceito[j]
        faltantes_max = max(faltantes_max, faltantes)
        pioras += piora
        pioras_aceitas += piora and t.aceito[j]
        sem_remocao += t.n_removidas[j] == 0
        faltantes_antes, fo_antes = t.n_aulas_inviaveis[j], t.fo_corrente[j]
    if (parciais != res.n_inviaveis_geradas or aceitas_parciais != res.n_inviaveis_aceitas):
        raise ValueError("Reconstrução contradiz os contadores canônicos de candidatas")
    probabilidades: dict[str, dict[str, float | None]] = {}
    for tipo in {s.tipo_operador for s in res.estatisticas_operadores}:
        grupo = [s for s in res.estatisticas_operadores if s.tipo_operador == tipo]
        ps = [s.prob_selecao for s in grupo if s.prob_selecao is not None]
        if len(ps) != len(grupo):
            # Só calculo as duas métricas se conheço a distribuição do grupo inteiro.
            probabilidades[tipo] = dict(entropia_normalizada_final=None,
                                        probabilidade_maxima_final=None)
            continue
        entropia = -sum(p * math.log(p) for p in ps if p)
        probabilidades[tipo] = {
            "entropia_normalizada_final": entropia / math.log(len(ps)) if len(ps) > 1 else 0,
            "probabilidade_maxima_final": max(ps),
        }
    melhorias = [h["iteracao"] for h in res.historico_fo if h["tipo"] == "melhoria"]
    return {
        "candidatas_parciais": parciais, "parciais_aceitas": aceitas_parciais,
        "max_faltantes_candidata": faltantes_max,
        "pioras_pontuacao": pioras, "pioras_aceitas": pioras_aceitas,
        "destruicoes_sem_remocao": sem_remocao,
        "movimentos_aceitos": res.movimentos_aceitos,
        "ultima_melhoria_iteracao": max(melhorias, default=0),
        "iteracoes_sem_melhorar_best": res.iteracoes - max(melhorias, default=0),
        "temperatura_final": t.temperatura[-1] if t.temperatura else None,
        "distribuicoes": probabilidades,
    }


def resumir(linhas: list[dict], p: dict) -> dict:
    chaves = {(r["instancia"], r["seed"], r["modo"]) for r in linhas}
    esperado = {(n, s, m) for n in p["instancias"] for s in p["sementes"] for m in p["modos"]}
    if len(chaves) != len(linhas) or not chaves <= esperado:
        raise ValueError("Observação duplicada ou fora do diagnóstico")
    grupos, pares = [], []
    for nome in p["instancias"]:
        for modo in p["modos"]:
            execucoes = [r for r in linhas if r["instancia"] == nome and r["modo"] == modo]
            grupos.append({"instancia": nome, "modo": modo,
                           "fo": estatisticas([r["fo_final"] for r in execucoes]),
                           "candidatas_parciais": sum(r["diagnostico"]["candidatas_parciais"]
                                                      for r in execucoes)})
        rs = {(r["seed"], r["modo"]): r for r in linhas if r["instancia"] == nome}
        if "variantes" in p:
            for modo in p["modos"][1:]:
                difs = [rs[s, modo]["fo_final"] - rs[s, "referencia"]["fo_final"]
                        for s in p["sementes"] if (s, modo) in rs and (s, "referencia") in rs]
                pares.append({"instancia": nome, "variante": modo,
                              "variante_menos_referencia": estatisticas(difs)})
        elif "uniforme" in p["modos"]:  # Resumos de diagnósticos históricos.
            difs = [rs[s, "uniforme"]["fo_final"] - rs[s, "selecao_reativa"]["fo_final"]
                    for s in p["sementes"] if all((s, m) in rs for m in p["modos"])]
            pares.append({"instancia": nome, "uniforme_menos_reativa": estatisticas(difs)})
    return {"completo": chaves == esperado, "grupos": grupos, "pares": pares}


def executar(config: Path, saida: Path, *, raiz: Path = RAIZ, estudo: bool = False,
             maquina_livre: bool = False) -> dict:
    if estudo:
        validar_caminhos_estudo(config, saida, raiz)
    p, cfg, hashes = conferir(config, raiz, estudo=estudo)
    codigo = None
    if estudo:
        if platform.node().casefold() != p["maquina"].casefold() or not maquina_livre:
            raise ValueError("Estudo exige a máquina declarada sem outras cargas intensivas")
        codigo = codigo_em_execucao(RAIZ)
        saida.mkdir(parents=True, exist_ok=False)
    if saida.exists() and (saida / "resumo.json").exists():
        raise FileExistsError("Diagnóstico não sobrescreve resultados no mesmo slot em execução")
    assinatura = assinatura_execucao()
    inicio = time.perf_counter()
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=raiz,
                                     stderr=subprocess.PIPE).decode().strip()
    resultado = {
        "tipo": "sensibilidade_treino" if estudo else "diagnostico_treino_descartavel",
        "plano": p, "ambiente": ambiente(),
        "codigo": {"commit_base": commit, "assinatura_checkout": assinatura},
        "config_sha256": sha256_bytes(config.read_bytes()), "entradas_sha256": hashes,
        "configuracao_origem": cfg["configuracao"], "execucoes": [],
        "limites": ["Diagnóstico exploratório no treino.",
                    "Não prova a causa da estagnação; não certifica ótimo sem referência MILP.",
                    "Tempo de busca descritivo, sem igualdade de tempo entre controles."],
    }
    if estudo:
        resultado.update(codigo=codigo, parametros_base=cfg["parametros"], maquina_livre=True)
        registrar_campanha(saida, finalidade="piloto", tarefas=[
            {"id": f"{n}_{s}_{m}", "instancia": n, "seed": s, "variante": m}
            for n in p["instancias"] for s in p["sementes"] for m in p["modos"]
        ], metadados={"tipo": resultado["tipo"], "config_sha256": resultado["config_sha256"]})
    gravar(saida / "resumo.json", {**resultado, **resumir([], p)})
    bloco = 0
    for nome in p["instancias"]:
        instancia = raiz / f"data/instances/ufes/{nome}.txt"
        ctx = montar_contexto(instancia)
        inicial = raiz / INICIAIS / nome / "melhor.json"
        original, _ = carregar_inicial(inicial, instancia, ctx, seed_esperada=42,
                                      manifesto_obrigatorio=True)
        antes = estado_solucao(original, ctx)
        for seed in p["sementes"]:
            offset = bloco % len(p["modos"])
            modos = p["modos"][offset:] + p["modos"][:offset]
            bloco += 1
            for modo in modos:
                params = {**cfg["parametros"], "iters": p["iters"],
                          "max_iters_sem_melhoria": p["iters"] + 1, "selecao_operador": modo}
                cronograma = None
                if estudo:
                    controle = next(v for v in p["variantes"] if v["nome"] == modo)
                    params, cronograma = parametros_controle(
                        cfg["parametros"], controle, ctx.avaliador.avaliar(original).objetivo,
                    )
                sol = copy.deepcopy(original)
                print(f"{nome} seed={seed} {modo}: {params['iters']} iterações", flush=True)
                start = time.perf_counter()
                r = SOLVERS["alns_proposto"](sol, ctx, params=params, rng=random.Random(seed))
                tempo_busca = time.perf_counter() - start
                depois = estado_solucao(sol, ctx)
                if r.iteracoes != params["iters"] or not ctx.avaliador.avaliar(sol).hard_ok:
                    raise ValueError("Diagnóstico interrompido ou solução final não factível")
                mudancas = comparar_estados(antes, depois)["aulas_alteradas"]
                linha = {
                    "instancia": nome, "seed": seed, "modo": modo,
                    "parametros": params,
                    "fo_inicial": r.resultado_bruto.avaliacao_inicial.objetivo,
                    "fo_final": r.avaliacao_final.objetivo,
                    "componentes_iniciais": r.resultado_bruto.avaliacao_inicial.soft_custos,
                    "componentes_finais": r.avaliacao_final.soft_custos,
                    "factivel": True, "iteracoes": r.iteracoes, "aulas_alteradas": mudancas,
                    "tempo_busca_s": tempo_busca,
                    "diagnostico": metricas_trajetoria(r.resultado_bruto),
                    "operadores": [asdict(s) for s in r.resultado_bruto.estatisticas_operadores],
                    "melhorias": [h for h in r.resultado_bruto.historico_fo
                                  if h["tipo"] != "final"],
                }
                if estudo:
                    linha.pop("parametros")
                    linha.update(alteracoes=controle["alteracoes"], cronograma=cronograma,
                                 selecao_operador=params["selecao_operador"])
                    registrar_tarefa(saida, f"{nome}_{seed}_{modo}", valido=True,
                                     factivel=True, fo=linha["fo_final"])
                resultado["execucoes"].append(linha)
                gravar(saida / "resumo.json", {
                    **resultado, **resumir(resultado["execucoes"], p), "completo": False,
                })
                print(f"FO {linha['fo_inicial']} -> {linha['fo_final']}; "
                      f"parciais={linha['diagnostico']['candidatas_parciais']}", flush=True)
    _, _, atuais = conferir(config, raiz, estudo=estudo)
    if (atuais != hashes or assinatura_execucao() != assinatura
            or sha256_bytes(config.read_bytes()) != resultado["config_sha256"]):
        raise ValueError("Código ou entradas mudaram durante o diagnóstico")
    if estudo and codigo_em_execucao(RAIZ) != codigo:
        raise ValueError("Revisão mudou durante o estudo")
    resultado.update(resumir(resultado["execucoes"], p), duracao_s=time.perf_counter() - inicio)
    gravar(saida / "resumo.json", resultado)
    if estudo:
        encerrar_campanha(raiz, saida)
    return resultado


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=["conferir", "executar", "conferir-estudo", "estudar",
                                     "resumir"])
    ap.add_argument("--config", type=Path, default=RAIZ / "config/ufes/diagnostico_alns.toml")
    ap.add_argument("--saida", type=Path)
    ap.add_argument("--maquina-livre", action="store_true")
    args = ap.parse_args()
    if args.etapa == "resumir":
        if args.saida is None:
            ap.error("resumir exige --saida")
        r = json.loads((args.saida / "resumo.json").read_bytes())
        for grupo in r["grupos"]:
            print(f"{grupo['instancia']} {grupo['modo']}: "
                  f"FO média={grupo['fo']['media']}; parciais={grupo['candidatas_parciais']}")
        return
    estudo = args.etapa in {"conferir-estudo", "estudar"}
    p, _, _ = conferir(args.config, raiz_dados(), estudo=estudo)
    if args.etapa.startswith("conferir"):
        print(f"Treino: {p['instancias']}; {len(p['sementes'])} sementes; "
              f"{len(p['instancias']) * len(p['sementes']) * len(p['modos'])} execuções.")
        return
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        ap.error("Use a .venv Python 3.11.9 e PYTHONHASHSEED=0")
    if args.saida is None:
        ap.error("Informe --saida")
    area = "outputs/ufes/alns/campanhas" if estudo else ".tmp/testes"
    if not args.saida.resolve().is_relative_to(raiz_dados() / area):
        ap.error(f"Esta execução exige --saida em {area}")
    if estudo:
        import sys

        validar_caminhos_estudo(args.config, args.saida, raiz_dados())
        retorno = relancar(RAIZ, ["-m", "timetable.experiments.diagnostico_alns", *sys.argv[1:]],
                           preservar=True)
        if retorno is not None:
            raise SystemExit(retorno)
    executar(args.config, args.saida, raiz=raiz_dados(), estudo=estudo,
             maquina_livre=args.maquina_livre)


if __name__ == "__main__":
    main()
