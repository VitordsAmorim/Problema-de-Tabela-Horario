"""Preparação explícita das seis iniciais e dos planos da sequência UFES."""

import copy
import json
import platform
from pathlib import Path

from timetable.experiments import estudo_construtivos, selecao_iniciais
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao import iniciais, piloto
from timetable.experiments.comparacao.protocolo import ambiente, identidade
from timetable.experiments.irace_vix import etapa_preservada


def preparar_iniciais(config: dict, plano: dict, pasta: Path, raiz: Path, codigo: dict) -> dict:
    """Preserva as quatro grades e seleciona as duas novas pelo procedimento vigente."""
    historico = copy.deepcopy(plano)
    historico["instancias"] = [n for n in config["instancias"]
                               if n not in config["novas_iniciais"]]
    medido = etapa_preservada(pasta, "remedicao", lambda d: selecao_iniciais.remedir(
        historico, d / "construtivos", raiz=raiz, codigo=codigo))
    estudo = pasta / "estudo_novas"
    # O estudo retoma por registro, inclusive se houve interrupção antes de completar o CSV.
    estudo_construtivos.executar(
        estudo, raiz, config["novas_iniciais"],
        list(range(config["sementes_construcao"][0], config["sementes_construcao"][1] + 1)),
        None, codigo, ambiente(),
    )

    def exportar(destino: Path) -> dict:
        conjunto = destino / "construtivos"
        selecao_iniciais.exportar(estudo, conjunto, raiz=raiz)
        return {n: {**plano["entradas"][n],
                    "inicial": (conjunto / n / "melhor.json").relative_to(raiz).as_posix(),
                    "inicial_sha256": sha256_arquivo(conjunto / n / "melhor.json"),
                    "seed_construcao": json.loads(
                        (conjunto / n / "melhor.json").read_bytes())["seed_construcao"],
                    "maquina_construcao": platform.node()}
                for n in config["novas_iniciais"]}

    novas = etapa_preservada(pasta, "selecao_novas", exportar)
    base = copy.deepcopy(plano)
    for n in config["instancias"]:
        base["entradas"][n] = novas[n] if n in novas else medido["entradas"][n]
    perfil = config.get("alns", config["brkga"])
    base.update(etapa="piloto", sementes=perfil["sementes_piloto"])
    if "alns" in config:
        base["horizonte_resfriamento_iteracoes"] = perfil["horizonte_piloto_provisorio"]
    return etapa_preservada(pasta, "iniciais", lambda d: iniciais.preparar_iniciais(
        base, d / "conjunto", d / "plano.json"))


def decisoes(perfil: dict) -> dict:
    return {
        "criterio_selecao": "menor posto médio por instância/semente; 100% factível",
        "empate": "registrar sem vencedora; não ampliar amostra automaticamente",
        "sementes_selecao": perfil["sementes_selecao"], "sementes_final": [],
        "decisao_treino": "Seis instâncias de treino; reservadas fora da escolha de parâmetros.",
        "justificativa_orcamento": "Duas rodadas independentes de 900 avaliações; 180 s; "
            "paralelo 1; cinco sementes por elite distinta e referência; previsão de cinco dias.",
    }


def configurar_sintonia(plano: dict, perfil: dict) -> dict:
    novo = copy.deepcopy(plano)
    novo.update(nome=perfil["nome"], etapa="sintonia", max_experiments=900,
                seeds_irace=perfil["seeds_irace"], sementes=perfil["sementes_piloto"],
                sementes_utilizadas=perfil.get("sementes_confirmacao", []) + [1234567],
                racing=perfil["racing"], decisoes_experimentais=decisoes(perfil),
                escopo_selecao="treino", instancias_sintonia=plano["instancias"].copy())
    return novo


def calibrar_alns(base: dict, resumo: dict, perfil: dict) -> dict:
    novo = piloto.calibrar(base, resumo)
    prova = novo["calibracao_temporal"]
    inferior, superior = perfil["dominio_b"]
    if prova["dominio"][0] > inferior or prova["dominio"][1] < superior:
        raise ValueError("Piloto VIX não sustenta B=80–140; analisar antes de iniciar irace")
    prova.update(dominio_tecnico=prova["dominio"], dominio=[inferior, superior],
                 decisao_dominio="Faixa aprovada contida no domínio medido na VIX")
    prova["sha256"] = identidade({k: v for k, v in prova.items() if k != "sha256"})
    novo = configurar_sintonia(novo, perfil)
    novo["notas"] = ["Onze parâmetros; horizonte medido na VIX; nenhuma avaliação final."]
    piloto.conferir_calibracao(novo)
    return novo


def plano_brkga(base: dict, perfil: dict, compilacao: dict) -> dict:
    """As iniciais são referências de fixas; nunca indivíduos da população."""
    novo = copy.deepcopy(base)
    genes = perfil.get("genes_por_aula", 2)
    espaco = "brkga_api_ufes_uma_chave" if genes == 1 else "brkga_api_ufes"
    for campo in ("calibracao_temporal", "horizonte_resfriamento_iteracoes", "iniciais_fixas"):
        novo.pop(campo, None)
    novo.update(metodo="brkga", etapa="piloto", nome=perfil["nome"] + "_calibracao",
                motor_brkga="api_cpp", genes_por_aula=genes, compilacao_api=compilacao,
                espaco_parametros=espaco, maquina_perfil="VIXNBK235659",
                sementes=perfil["sementes_piloto"], sementes_utilizadas=[],
                medir_desempenho=True, racing=perfil["racing"],
                configuracoes=[{"id": f"p{c['populacao']}_rcl{c['rcl_tamanho']}",
                                "parametros": {**perfil["referencia"], **c}}
                               for c in perfil["calibracao"]],
                notas=[("API C++; uma chave compartilhada por aula; referências somente de fixas."
                        if genes == 1 else
                        "API C++; dois genes por aula; sem busca local ou população inicial.")])
    return novo
