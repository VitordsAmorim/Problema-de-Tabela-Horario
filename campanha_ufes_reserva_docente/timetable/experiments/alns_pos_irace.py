"""Execução descritiva UFES com configuração congelada, sem nova seleção."""

from __future__ import annotations

import argparse
import copy
import json
import platform
from pathlib import Path

from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo
from timetable.experiments.chaves_brkga import ambiente_execucao
from timetable.experiments.comparacao import campanha
from timetable.experiments.comparacao.analise import estatisticas, salvar_csv
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.exposicao import protocolo_ufes
from timetable.experiments.comparacao.protocolo import ambiente, caminho, identidade, nome_seguro
from timetable.experiments.construcao import CONSTRUTIVOS, preparar_construtivos
from timetable.experiments.iniciais import registrar_manifesto, resolver_inicial
from timetable.experiments.irace_vix import etapa_preservada
from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.experiments.revisoes import identificar, raiz_dados
from timetable.experiments.selecao_iniciais import remedir
from timetable.problems.ufes.contexto import montar_contexto

CONFIG = "config/ufes/alns_pos_irace.json"
PERFIL_R02 = "r02-brisingr"
CONFIGS = {"20sementes": CONFIG, "5h": CONFIG, PERFIL_R02: "config/ufes/alns_r02_brisingr.json"}
ETAPAS = ("conferir", "preparar", "executar", "completo", "status", "resumir")


def carregar(raiz: Path, perfil: str = "20sementes") -> dict:
    if perfil not in CONFIGS:
        raise ValueError(f"Perfil desconhecido: {perfil}")
    c = campanha.ler(raiz / CONFIGS[perfil])
    if perfil == "5h":
        c.update(copy.deepcopy(c["perfil_5h"]))
    c["perfil_execucao"] = perfil
    quantidade = 10 if perfil == "5h" else 20
    origem = c["origem"]
    evidencias = ("manifesto", "resumo", "concluido") if perfil == PERFIL_R02 else (
        "manifesto", "resumo")
    for k in evidencias:
        if sha256_arquivo(caminho(raiz, origem[k])) != origem[k + "_arquivo_sha256"]:
            raise ValueError("Evidência da seleção alterada")
    m = campanha.ler(raiz / origem["manifesto"])
    r = campanha.ler(raiz / origem["resumo"])
    if (identidade({k: v for k, v in m.items() if k != "sha256"}) != m["sha256"]
            or r["manifesto_sha256"] != m["sha256"]
            or m["codigo"]["commit"] != origem["commit"]):
        raise ValueError("Identidade da seleção divergente")
    escolhida = next(x for x in m["plano"]["configuracoes"]
                     if x["id"] == r["vencedor_sem_empate"])
    if perfil == PERFIL_R02:
        conclusao = campanha.ler(raiz / origem["concluido"])
        if (escolhida["id"] != "r02_elite004" or conclusao["configuracao"] != escolhida
                or conclusao["vencedor_sem_empate"] != escolhida["id"]
                or conclusao["decisao_pendente"]):
            raise ValueError("Recibo de conclusão diverge da configuração selecionada")
    if (c["configuracao"] != escolhida
            or c["horizonte_resfriamento_iteracoes"]
            != m["plano"]["horizonte_resfriamento_iteracoes"]
            or c["tempo_total_s"] != m["plano"]["tempo_total_s"]
            or c["espaco_parametros"] != m["plano"]["espaco_parametros"]):
        raise ValueError("Parâmetros diferem da configuração selecionada")
    usadas = set(m["plano"]["sementes"] + m["plano"].get("sementes_utilizadas", []))
    if (c["versao"] != 1 or c["maquina"] != "Brisingr" or c["parallel"] != 1
            or c["tempo_total_s"] != 180 or len(c["sementes"]) != quantidade
            or len(set(c["sementes"])) != quantidade
            or any(type(s) is not int or s <= 0 for s in c["sementes"])
            or usadas.intersection(c["sementes"])
            or c["construtivos_novas"] != list(CONSTRUTIVOS)
            or c["seed_construcao_novas"] != 42):
        raise ValueError(
            f"Campanha exige {quantidade} sementes novas, 180 s e execução sequencial")
    p = m["plano"]
    c["instancias_sintonia"] = p["particoes"]["treino"]
    c["particoes"] = p["particoes"]
    if perfil == PERFIL_R02:
        vigente = protocolo_ufes(raiz)
        c["particoes"] = {k: vigente.get(k, []) for k in p["particoes"]}
        if set(c["particoes"]["treino"]) - set(c["instancias_sintonia"]) != {"VIX_20251"}:
            raise ValueError("O treino atual diverge do previsto para a preparação de VIX_20251")
        c["referencias"] = {n: p["entradas"][n] for n in c["instancias_sintonia"]}
    nomes = c["particoes"]["treino"] + c["particoes"]["avaliacao_final"]
    quantidade_instancias = 12 if perfil == PERFIL_R02 else 10
    if set(c["instancias_sha256"]) != set(nomes) or len(nomes) != quantidade_instancias:
        raise ValueError(f"Exigir as {quantidade_instancias} instâncias reais UFES, sem a Toy")
    for nome, sha in c["instancias_sha256"].items():
        relativo = p["entradas"][nome]["arquivo"]
        if sha != m["entradas_sha256"][relativo] or sha256_arquivo(raiz / relativo) != sha:
            raise ValueError(f"Instância alterada desde a sintonia: {nome}")
    if (c["pesos_sha256"] != m["entradas_sha256"]["config/ufes/pesos_soft.toml"]
            or sha256_arquivo(raiz / "config/ufes/pesos_soft.toml") != c["pesos_sha256"]):
        raise ValueError("Pesos alterados desde a sintonia")
    nome_seguro(c["nome"])
    return c


def pastas(raiz: Path, c: dict) -> Path:
    return raiz / "outputs/ufes/alns/campanhas" / c["nome"]


def fontes_estudo_vix(raiz: Path, preparacao: Path) -> dict[str, str]:
    arquivos = [preparacao / "selecao_vix_20251.json",
                preparacao / "estudo_vix_20251/manifesto_estudo.json",
                preparacao / "estudo_vix_20251/execucoes.csv"]
    return {arq.relative_to(raiz).as_posix(): sha256_arquivo(arq) for arq in arquivos}


def plano_base(raiz: Path, c: dict) -> dict:
    p = modelo("ufes", "alns")
    particoes = copy.deepcopy(c["particoes"])
    nomes = particoes["treino"] + particoes["avaliacao_final"]
    p["entradas"] = {n: p["entradas"][n] for n in nomes}
    p.update(nome=c["nome"], etapa="execucao_congelada", parallel=1, tempo_total_s=180,
             particoes=particoes, instancias=nomes, instancias_sintonia=c["instancias_sintonia"],
             configuracoes=[copy.deepcopy(c["configuracao"])], sementes=c["sementes"],
             horizonte_resfriamento_iteracoes=c["horizonte_resfriamento_iteracoes"],
             espaco_parametros=c["espaco_parametros"], notas=[c["uso"]],
             configuracao_congelada=CONFIGS[c["perfil_execucao"]],
             independencia_teste="nao_declarada", perfil_execucao=c["perfil_execucao"])
    fontes = [p["configuracao_congelada"], c["origem"]["manifesto"], c["origem"]["resumo"]]
    if c["perfil_execucao"] == PERFIL_R02:
        refs = c["referencias"]
        fontes.extend([c["origem"]["concluido"], "config/ufes/protocolo.toml"])
        p["entradas"]["VIX_20251"]["seed_construcao"] = None
    else:
        refs = campanha.ler(raiz / c["referencias_treino"])["entradas"]
        fontes.append(c["referencias_treino"])
    for n in p["instancias_sintonia"]:
        p["entradas"][n] = copy.deepcopy(refs[n])
    p["fontes_auxiliares_sha256"] = {s: sha256_arquivo(raiz / s) for s in fontes}
    return p


def conferir_plano_congelado(p: dict, raiz: Path) -> None:
    """Esta etapa descritiva não autoriza alterar parâmetros ou escolher nas reservadas."""
    c = carregar(raiz, p.get("perfil_execucao", "20sementes"))
    esperado = plano_base(raiz, c)
    if c["perfil_execucao"] == PERFIL_R02 and p["entradas"]["VIX_20251"].get("medicao_construcao"):
        esperado["fontes_auxiliares_sha256"].update(fontes_estudo_vix(
            raiz, pastas(raiz, c) / "preparacao"))
    for k in ("problema", "metodo", "nome", "configuracoes", "sementes", "instancias",
              "particoes", "parallel", "tempo_total_s", "horizonte_resfriamento_iteracoes",
              "espaco_parametros", "configuracao_congelada", "independencia_teste",
              "fontes_auxiliares_sha256", "perfil_execucao", "instancias_sintonia"):
        if p.get(k) != esperado[k]:
            raise ValueError(f"Execução difere do protocolo congelado: {k}")
    for n in p["instancias"]:
        entrada, base = p["entradas"][n], esperado["entradas"][n]
        if entrada["arquivo"] != base["arquivo"]:
            raise ValueError(f"Origem da inicial difere do protocolo: {n}")
        if c["perfil_execucao"] == PERFIL_R02 and n == "VIX_20251" and entrada != base:
            from timetable.experiments.referencias_alns_r02 import conferir_vix_20251

            conferir_vix_20251(entrada, pastas(raiz, c) / "preparacao", raiz=raiz)
        elif entrada["seed_construcao"] != base["seed_construcao"]:
            raise ValueError(f"Origem da inicial difere do protocolo: {n}")


def conferir(raiz: Path, c: dict) -> dict:
    pendencias = []
    for checar in (lambda: ambiente_execucao(c), lambda: identificar(raiz)):
        try:
            checar()
        except (ValueError, OSError, RuntimeError) as exc:
            pendencias.append(str(exc))
    p = plano_base(raiz, c)
    for n in p["instancias_sintonia"]:
        e = p["entradas"][n]
        try:
            carregar_inicial(raiz / e["inicial"], raiz / e["arquivo"],
                             montar_contexto(raiz / e["arquivo"]),
                             seed_esperada=e["seed_construcao"],
                             sha256_esperado=e["inicial_sha256"], manifesto_obrigatorio=True)
        except (ValueError, OSError) as exc:
            pendencias.append(f"Inicial usada na sintonia {n}: {exc}")
    n = len(p["instancias"]) * len(c["sementes"])
    resultado = {"maquina": c["maquina"], "configuracao": c["configuracao"]["id"],
                 "perfil": c["perfil_execucao"], "execucoes": n,
                 "tempo_total_por_execucao_s": 180, "horas_nominais": n * 180 / 3600,
                 "horizonte_termico": c["horizonte_resfriamento_iteracoes"],
                 "saida": str(pastas(raiz, c)), "buscas_executadas": 0, "pendencias": pendencias}
    if c["perfil_execucao"] == PERFIL_R02:
        resultado.update(sementes_alns=p["sementes"], particoes=p["particoes"],
                         instancias_sintonia=p["instancias_sintonia"])
    return resultado


def inicial_nova(raiz: Path, entrada: dict, destino: Path, c: dict) -> dict:
    arquivo = raiz / entrada["arquivo"]
    inicial = destino / Path(arquivo).stem / "melhor.json"
    r = preparar_construtivos(montar_contexto(arquivo), arquivo, inicial,
                             seed=c["seed_construcao_novas"],
                             construtivos=tuple(c["construtivos_novas"]), exclusivo=True)
    if not r["melhor"]["avaliacao"]["hard_ok"]:
        raise ValueError("Inicial incompleta: registro preservado; nenhuma busca ALNS iniciada")
    registrar_manifesto(destino)
    carregar_inicial(inicial, arquivo, montar_contexto(arquivo),
                     seed_esperada=c["seed_construcao_novas"], manifesto_obrigatorio=True)
    return {**entrada, "inicial": inicial.relative_to(raiz).as_posix(),
            "inicial_sha256": sha256_arquivo(inicial), "maquina_construcao": platform.node(),
            "seed_construcao": c["seed_construcao_novas"]}


def preparar(raiz: Path, c: dict, pasta: Path) -> dict:
    if (pasta / "manifesto.json").exists():
        return campanha.conferir(pasta)
    p = plano_base(raiz, c)
    codigo = identificar(raiz)
    prep = pasta / "preparacao"
    pedido = {"codigo": codigo, "ambiente": ambiente(), "plano": p}
    recibo = prep / "pedido.json"
    if recibo.exists():
        if campanha.ler(recibo) != pedido:
            raise ValueError("Preparação exige a mesma revisão, ambiente e plano")
    else:
        for path in listar_registros(raiz / "outputs/ufes/alns"):
            if ler_registro(path).get("seed_alns") in c["sementes"]:
                raise ValueError("Semente já usada no acervo ALNS local")
        campanha.gravar(recibo, pedido)
    selecao = copy.deepcopy(p)
    selecao.update(instancias=p["instancias_sintonia"], iniciais_fixas=True)
    medir = remedir
    if c["perfil_execucao"] == PERFIL_R02:
        from timetable.experiments.referencias_alns_r02 import preparar_vix_20251, remedir_selecao

        medir = remedir_selecao
        p["entradas"]["VIX_20251"] = preparar_vix_20251(
            p["entradas"]["VIX_20251"], prep, raiz=raiz, codigo=codigo)
        p["fontes_auxiliares_sha256"].update(fontes_estudo_vix(raiz, prep))
    medido = etapa_preservada(prep, "treino", lambda d: medir(
        selecao, d / "construtivos", raiz=raiz, codigo=codigo))
    for nome in selecao["instancias"]:
        p["entradas"][nome] = medido["entradas"][nome]
    for nome in p["particoes"]["avaliacao_final"]:
        if nome in selecao["instancias"]:
            continue
        p["entradas"][nome] = etapa_preservada(
            prep, nome, lambda d, n=nome: inicial_nova(raiz, p["entradas"][n], d, c))
    custos, iniciais = {}, {}
    for n in p["instancias"]:
        e = p["entradas"][n]
        r = campanha.ler(resolver_inicial(raiz / e["inicial"]))
        custos[n] = sum(x["tempo_s"] for x in r["resultados_construtivos"].values())
        if custos[n] >= c["tempo_total_s"]:
            raise ValueError(f"Construção de {n} esgota o orçamento; não iniciar ALNS")
        iniciais[e["inicial"]] = sha256_arquivo(raiz / e["inicial"])
    prova = prep / "medicao_construcao.json"
    conteudo = {"codigo": codigo, "ambiente": ambiente(), "custos_s": custos,
                "entradas_sha256": {**p["fontes_auxiliares_sha256"],
                    **{p["entradas"][n]["arquivo"]: sha for n, sha
                       in c["instancias_sha256"].items()},
                    "config/ufes/pesos_soft.toml": c["pesos_sha256"]},
                "iniciais_sha256": iniciais,
                "seeds_construcao": {n: p["entradas"][n]["seed_construcao"]
                                     for n in p["instancias"]}}
    if prova.exists() and campanha.ler(prova) != conteudo:
        raise ValueError("Comprovante de construção diverge; não sobrescrever")
    if not prova.exists():
        campanha.gravar(prova, conteudo)
    for n in p["instancias"]:
        p["entradas"][n]["medicao_construcao"] = prova.relative_to(raiz).as_posix()
    return campanha.preparar(p, pasta)


def resumir(pasta: Path) -> dict:
    m, linhas = campanha.resultados(pasta)
    grupos = []
    plano = m["plano"]
    for n in plano["instancias"]:
        rs = [r for r in linhas if r["tarefa"]["instancia"] == n]
        validos = [r["observacao"]["fo"] for r in rs if r["observacao"]["factivel"]]
        grupo = {"instancia": n, "particao": "treino" if n in plano["particoes"]["treino"]
                 else "avaliacao_final", "execucoes": len(rs), "factiveis": len(validos),
                 **estatisticas(validos)}
        if plano.get("perfil_execucao") == PERFIL_R02:
            grupo["usada_na_sintonia_alns"] = n in plano["instancias_sintonia"]
        grupos.append(grupo)
    r = {"manifesto_sha256": m["sha256"], "grupos": grupos,
         "uso": "Descrição da configuração congelada; não seleciona nem compara configurações",
         "independencia_teste": "nao_declarada"}
    campanha.gravar(pasta / "resumo.json", r)
    salvar_csv(pasta / "resumo.csv", grupos)
    return r


def status(pasta: Path, previstas: int = 200) -> dict:
    if not (pasta / "manifesto.json").exists():
        return {"etapa": "preparacao" if (pasta / "preparacao/pedido.json").exists()
                else "nao_iniciada", "buscas_alns_planejadas": previstas}
    m = campanha.ler(pasta / "manifesto.json")
    if identidade({k: v for k, v in m.items() if k != "sha256"}) != m["sha256"]:
        raise ValueError("Manifesto alterado")
    completas = sum(campanha.resultado_tarefa(pasta, t, m["sha256"]) is not None
                    for t in m["tarefas"])
    return {"concluidas": completas, "previstas": len(m["tarefas"]),
            "pendentes": len(m["tarefas"]) - completas, "pasta": str(pasta)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=ETAPAS, default="conferir", nargs="?")
    ap.add_argument("--perfil", choices=CONFIGS, default="20sementes")
    ap.add_argument("--maquina-ociosa", action="store_true")
    args = ap.parse_args()
    raiz = raiz_dados().resolve()
    c = carregar(raiz, args.perfil)
    pasta = pastas(raiz, c)
    if args.etapa in {"status", "resumir"}:
        print(json.dumps(status(pasta, len(c["instancias_sha256"]) * len(c["sementes"]))
                         if args.etapa == "status" else resumir(pasta),
                         ensure_ascii=False, indent=2))
        return
    verificacao = conferir(raiz, c)
    print(json.dumps(verificacao, ensure_ascii=False, indent=2), flush=True)
    if verificacao["pendencias"]:
        raise ValueError("Resolva as pendências antes da campanha")
    if args.etapa == "conferir":
        return
    if not args.maquina_ociosa:
        ap.error("Declare --maquina-ociosa após encerrar outras cargas nesta máquina")
    with travar_diretorio(pasta / "fluxo"):
        if args.etapa in {"preparar", "completo"}:
            preparar(raiz, c, pasta)
        if args.etapa in {"executar", "completo"}:
            campanha.executar_plano(pasta)
            print(json.dumps(resumir(pasta), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
