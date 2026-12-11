"""Sintonia, seleção e avaliação do ICCSA após a decisão baseada nos pilotos."""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from .artefatos import sha256_arquivo
from .comparacao.campanha import codigo_atual, executar_plano, ler, preparar
from .comparacao.execucao_pareada import executar_comparacao, identificar_braco
from .comparacao.exposicao import protocolo_ufes
from .comparacao.planejamento import montar_plano, sementes_validas
from .comparacao.protocolo import identidade, nome_seguro
from .comparacao.sintonia import conferir_orcamento_irace, plano_selecao, rodar_irace
from .execucao_dedicada import impedir_suspensao, proteger_processos
from .irace_sequencia import conferir_ambiente, congelar
from .perfil_vix_24h import auditar_sementes
from .persistencia import travar_diretorio
from .pilotos_iccsa import ITC, pasta_braco, preparar_itc
from .referencias_vix_24h import preparar_referencias
from .revisoes import raiz_dados, relancar

BRACOS = ("alns", "brkga_uma_chave", "brkga_duas_chaves")


def conferir_decisoes(itc: dict, ufes: dict) -> None:
    nome_seguro(itc["nome"])
    if set(itc["seeds_irace"]) != set(BRACOS):
        raise ValueError("Declare as rodadas de cada um dos três braços ITC")
    rodadas = [itc["seeds_irace"][braco] for braco in BRACOS]
    for sementes in rodadas:
        sementes_validas(sementes, minimo=1)
    if len({len(ss) for ss in rodadas}) != 1:
        raise ValueError("O número de rodadas deve ser comum aos três braços")
    for decisao, campo in ((itc, "sementes_final"), (ufes, "sementes")):
        sementes_validas(decisao[campo], minimo=10)
        if len(decisao[campo]) != 10:
            raise ValueError("A avaliação exige dez sementes por problema")
    sementes_validas(itc["sementes_selecao"])
    if set(itc["sementes_selecao"]) & set(itc["sementes_final"]):
        raise ValueError("Seleção e avaliação ITC precisam de sementes distintas")
    if type(itc["max_experiments"]) is not int or itc["max_experiments"] <= 0:
        raise ValueError("O teto por rodada deve ser um inteiro positivo")


def planos_itc(raiz: Path, decisao: dict) -> list[dict]:
    planos = []
    for braco in BRACOS:
        arquivo = pasta_braco(raiz, ITC, braco) / "resumo.json"
        if ("resumos_piloto_sha256" in decisao
                and sha256_arquivo(arquivo) != decisao["resumos_piloto_sha256"][braco]):
            raise ValueError(f"Bytes do resumo original da VIX divergentes: {braco}")
        resumo = ler(arquivo)
        metodo = resumo["plano"]["metodo"]
        if identificar_braco(resumo["plano"]) != braco:
            raise ValueError(f"O resumo do piloto pertence a outro cenário: {braco}")
        plano = montar_plano(
            problema=ITC, metodo=metodo, nome=f"{decisao['nome']}_{braco}", resumo=resumo,
            tempo_total_s=78, parallel=1, max_experiments=decisao["max_experiments"],
            seeds_irace=decisao["seeds_irace"][braco],
            sementes_selecao=decisao["sementes_selecao"], sementes_final=decisao["sementes_final"],
            decisao_treino=decisao["decisao_treino"],
            justificativa_orcamento=decisao["justificativa_orcamento"], dados_aprovados=True,
        )
        if metodo == "alns":
            for nome in plano["instancias"]:
                plano["entradas"][nome] = resumo["plano"]["entradas"][nome]
        planos.append(plano)
    return planos


def sementes_da_fila(itc: dict, ufes: dict) -> dict:
    sementes = itc["sementes_selecao"] + itc["sementes_final"]
    if "resumos_piloto_sha256" in itc:
        sementes += [s for braco in BRACOS for s in itc["seeds_irace"][braco]]
        sementes_validas(sementes)
    return {"ufes": ufes["sementes"], "itc": sementes}


def congelar_plano(raiz: Path, plano: dict) -> Path:
    grupo = "itc" if plano["problema"] == ITC else "ufes"
    area = "campanhas" if plano["etapa"] == "avaliacao_final" else "irace"
    pasta = raiz / "outputs" / grupo / plano["metodo"] / area / plano["nome"]
    preparar(plano, pasta)
    return pasta


def selecionar_itc(
    raiz: Path, planos: list[dict], rscript: str, etapa: str, braco: str | None,
) -> list[dict]:
    from .comparacao.sintonia import coletar_elites, plano_final

    sintonias = [congelar_plano(raiz, p) for p in planos]
    if etapa in ("selecao", "avaliacao"):
        for p, sintonia in zip(planos, sintonias, strict=True):
            _, usadas = coletar_elites(sintonia)
            d = p["decisoes_experimentais"]
            if set(usadas) & set(d["sementes_selecao"] + d["sementes_final"]):
                raise ValueError("Semente futura sorteada no racing")
    finais = []
    for nome, p, sintonia in zip(BRACOS, planos, sintonias, strict=True):
        if etapa == "racing":
            if braco is None or braco == nome:
                rodar_irace(sintonia, rscript)
                candidatas, usadas = coletar_elites(sintonia)
                d = p["decisoes_experimentais"]
                if set(usadas) & set(d["sementes_selecao"] + d["sementes_final"]):
                    raise ValueError("Semente futura sorteada no racing")
                print(f"{nome}: {len(candidatas)} configurações na seleção, "
                      f"{91 * len(candidatas)} min nominais.", flush=True)
            continue
        if etapa == "executar":
            rodar_irace(sintonia, rscript)
        decisao = p["decisoes_experimentais"]
        selecao = plano_selecao(
            sintonia, nome=f"{p['nome']}_selecao", sementes=decisao["sementes_selecao"]
        )
        if set(decisao["sementes_final"]) & set(selecao["sementes_utilizadas"]):
            raise ValueError("Semente reservada à avaliação foi sorteada pelo irace")
        if braco is not None and braco != nome:
            continue
        pasta = congelar_plano(raiz, selecao)
        if etapa != "avaliacao":
            executar_plano(pasta)
        finais.append(plano_final(
            pasta, nome=f"{p['nome']}_final", sementes=decisao["sementes_final"]
        ))
    return finais


def executar_fila(
    raiz: Path, decisoes: Path, rscript: str, *, etapa: str = "executar", braco: str | None = None,
) -> None:
    from .certificacao_iccsa import certificar_avaliacao
    from .comparacao.avaliacao_ufes_iccsa import conferir_decisao_ufes, plano_final_ufes_iccsa

    if etapa not in ("racing", "selecao", "avaliacao", "executar") or (
            braco is not None and (braco not in BRACOS or etapa not in ("racing", "selecao"))):
        raise ValueError("Etapa ou braço inválido para a fila ICCSA")
    itc, ufes = ler(decisoes / "itc.json"), ler(decisoes / "ufes.json")
    conferir_decisoes(itc, ufes)
    atual = conferir_ambiente(raiz, {"maquina": "VIXNBK235659"}, rscript)
    codigo = codigo_atual()
    conferir_decisao_ufes(raiz, decisoes / "ufes.json", codigo)
    planos = planos_itc(raiz, itc)
    controle = raiz / "outputs/itc/alns/irace" / itc["nome"] / "fila"
    with travar_diretorio(controle / "coordenador"), impedir_suspensao():
        proteger_processos()
        congelar(controle / "decisoes.json", {
            "itc": itc, "ufes": ufes, "codigo": codigo, "ambiente": atual,
            "planos_itc_sha256": [identidade(p) for p in planos],
        })
        # O primeiro inventário antecede os manifestos que contêm essas mesmas sementes.
        for grupo, sementes in sementes_da_fila(itc, ufes).items():
            recibo = controle / f"sementes_{grupo}.json"
            if not recibo.exists():
                prova = auditar_sementes(raiz, {"nome": itc["nome"], "sementes": sementes},
                                         problema=grupo, excluir_propria=False)
                congelar(recibo, prova)
            prova = ler(recibo)
            if prova["colisoes"] or prova["sementes_sha256"] != identidade(sementes):
                raise ValueError(f"Auditoria incompatível com as sementes da fila {grupo}")

        if "resumos_piloto_sha256" in itc:
            orcamentos = {b: conferir_orcamento_irace(p, rscript)
                          for b, p in zip(BRACOS, planos, strict=True)}
            congelar(controle / "orcamentos.json", orcamentos)
        finais = selecionar_itc(raiz, planos, rscript, etapa, braco)
        if etapa in ("racing", "selecao"):
            return
        # Somente depois de obter uma vencedora elegível nos três cenários, abrir o teste.
        alns = finais[0]
        alns["entradas"].update(preparar_itc(raiz, controle / "iniciais_itc", alns, codigo))
        reservadas = protocolo_ufes(raiz)["avaliacao_final"]
        entradas = preparar_referencias(raiz, controle / "referencias_ufes", instancias=reservadas)
        if ler(decisoes / "ufes.json") != ufes:
            raise ValueError("Decisão UFES alterada durante a fila")
        planos_ufes = [plano_final_ufes_iccsa(
            raiz, metodo=metodo, nome=f"{itc['nome']}_{metodo}_final",
            entradas=entradas, decisao=decisoes / "ufes.json",
        ) for metodo in ("alns", "brkga")]
        matrizes = [[congelar_plano(raiz, p) for p in grupo] for grupo in (planos_ufes, finais)]
        for pastas in matrizes:
            executar_comparacao(pastas)
            certificar_avaliacao(raiz, pastas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=("conferir", "auditar-sementes", "executar"))
    parser.add_argument("decisoes", type=Path, help="Pasta com as decisões ufes.json e itc.json")
    parser.add_argument("--rscript", default=os.environ.get("TT_RSCRIPT") or shutil.which("Rscript")
                        or "C:/Program Files/R/R-4.6.1/bin/Rscript.exe")
    args = parser.parse_args(argv)
    pasta = args.decisoes.resolve()
    if args.etapa != "executar":
        itc, ufes = ler(pasta / "itc.json"), ler(pasta / "ufes.json")
        conferir_decisoes(itc, ufes)
        if args.etapa == "auditar-sementes":
            for grupo, sementes in sementes_da_fila(itc, ufes).items():
                prova = auditar_sementes(raiz_dados(), {"nome": itc["nome"], "sementes": sementes},
                                         problema=grupo, excluir_propria=False)
                print(json.dumps({grupo: prova}, ensure_ascii=False))
        else:
            print("Sementes, braços e número de rodadas conferidos. Nenhuma busca iniciada.")
        return 0
    retorno = relancar(Path(__file__).resolve().parents[2],
                       ["-m", "timetable.experiments.fila_iccsa", "executar", str(pasta),
                        "--rscript", args.rscript], preservar=True)
    if retorno is not None:
        return retorno
    executar_fila(raiz_dados(), pasta, args.rscript)
    return 0


if __name__ == "__main__":
    sys.exit(main())
