"""Primeira sintonia UFES na VIX: calibração local, racing e seleção no treino."""

import argparse
import copy
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao import analise, campanha, iniciais, piloto, sintonia
from timetable.experiments.comparacao.protocolo import ambiente, identidade, nome_seguro
from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.revisoes import raiz_dados
from timetable.experiments.selecao_iniciais import remedir

CONFIG = "config/ufes/alns_irace_11_vix_24h.json"


def conferir_config(config: dict, plano: dict) -> None:
    """Recusa alterações acidentais do protocolo autorizado de primeira versão."""
    nome_seguro(config["nome"])
    if (config["maquina"] != "VIXNBK235659" or config["max_experiments"] != 360
            or config["parallel"] != 1 or config["tempo_total_s"] != 180
            or config["dominio_b"] != [80, 140] or config["avaliacao_final"]
            or plano["espaco_parametros"] != "alns_ufes_11"
            or not plano["iniciais_fixas"]
            or set(plano["instancias"]) != set(plano["particoes"]["treino"])):
        raise ValueError("Configuração diverge da primeira versão autorizada")
    blocos = [config[k] for k in (
        "sementes_piloto", "sementes_confirmacao", "seeds_irace", "sementes_selecao")]
    sementes = [s for bloco in blocos for s in bloco]
    if ([len(b) for b in blocos] != [2, 2, 1, 3]
            or any(type(s) is not int or not 0 < s < 2147483647 for s in sementes)
            or len(sementes) != len(set(sementes)) or 1234567 in sementes):
        raise ValueError("Blocos de sementes devem ser distintos e ter tamanhos 2/2/1/3")


def inventario(pasta: Path) -> dict:
    """Identifica todos os arquivos produzidos por uma etapa pelos hashes de seus bytes."""
    return {p.relative_to(pasta).as_posix(): sha256_arquivo(p)
            for p in sorted(pasta.rglob("*")) if p.is_file()}


def etapa_preservada(base: Path, nome: str, acao: Callable[[Path], dict]) -> dict:
    """Retoma etapas concluídas; falhas ficam em tentativas separadas e intactas."""
    recibo = base / f"{nome}.json"
    if recibo.exists():
        r = campanha.ler(recibo)
        if inventario(base / r["pasta"]) != r["arquivos"]:
            raise ValueError(f"Artefatos alterados na etapa {nome}")
        return r["resultado"]
    tentativas = base / nome
    tentativas.mkdir(parents=True, exist_ok=True)
    pasta = tentativas / f"{len(list(tentativas.iterdir())) + 1:03d}"
    pasta.mkdir()
    print(f"Iniciando {nome}: {pasta}", flush=True)
    resultado = acao(pasta)
    campanha.gravar(recibo, {"pasta": pasta.relative_to(base).as_posix(),
                             "arquivos": inventario(pasta), "resultado": resultado})
    return resultado


def medir_piloto(plano: dict, pasta: Path, sementes: list[int], *,
                 representativas: bool) -> dict:
    """Usa o gerenciador e preserva a coleção completa antes de substituir o slot."""
    raiz = raiz_dados()
    arquivo = pasta / "plano_entrada.json"
    campanha.gravar(arquivo, plano)
    args = [sys.executable, "scripts/manutencao/teste_rapido.py", "--categoria",
            "piloto_temporal", "--problema", "ufes", "--algoritmo", "alns",
            "--finalidade", "desempenho", "--", "python", "-m",
            "timetable.experiments.comparacao.piloto", "executar", "--problema", "ufes",
            "--metodos", "alns", "--plano", str(arquivo), "--sementes",
            *map(str, sementes), "--maquina-ociosa", "--saida", "{saida}"]
    if representativas:
        args.append("--representativas")
    proc = subprocess.run(args, cwd=raiz, check=False)
    slot = raiz / ".tmp/testes/ufes/alns/desempenho" / (
        "atual" if proc.returncode == 0 else "falha")
    destino = pasta / "resultados"
    if slot.exists():
        shutil.copytree(slot, destino)
        if inventario(slot) != inventario(destino):
            raise ValueError("Falha na preservação integral do piloto")
    if proc.returncode:
        raise RuntimeError(f"Piloto falhou; diagnóstico preservado em {pasta}")
    resumo = campanha.ler(destino / "resumo.json")
    if (not resumo["completo"] or resumo["sementes"] != sementes
            or resumo["plano"].get("plano_referencia_sha256") != identidade(plano)
            or identidade({k: v for k, v in resumo.items() if k != "sha256"})
            != resumo["sha256"]):
        raise ValueError("Resultado não corresponde ao piloto solicitado")
    return resumo


def plano_calibrado(base: dict, resumo: dict, config: dict) -> dict:
    """Aplica a calibração local e exige sustentação para a faixa B previamente aprovada."""
    plano = piloto.calibrar(base, resumo)
    prova = plano["calibracao_temporal"]
    dominio = config["dominio_b"]
    if prova["dominio"][0] > dominio[0] or prova["dominio"][1] < dominio[1]:
        raise ValueError("Piloto VIX não sustenta B=80–140; interromper antes do racing")
    prova["dominio_tecnico"] = prova["dominio"]
    prova["dominio"] = dominio
    prova["decisao_dominio"] = "Faixa aprovada, contida no domínio sustentado pelo piloto local"
    prova["sha256"] = identidade({k: v for k, v in prova.items() if k != "sha256"})
    plano.update(
        nome=config["nome"], etapa="sintonia", max_experiments=config["max_experiments"],
        seeds_irace=config["seeds_irace"], sementes=config["sementes_piloto"],
        sementes_utilizadas=config["sementes_confirmacao"] + [1234567],
        decisoes_experimentais={
            "criterio_selecao": "menor posto médio por instância/semente; 100% factível",
            "empate": "interromper; novo bloco exige pergunta prévia de estabilidade",
            "sementes_selecao": config["sementes_selecao"], "sementes_final": [],
            "decisao_treino": "Primeira versão preliminar; somente as quatro instâncias de treino",
            "justificativa_orcamento": "360 avaliações e três sementes por elite/referência; "
                "180 s sequenciais; previsão de 24 horas incluindo calibração local",
        },
        notas=["Plano local VIX; onze parâmetros lineares; nenhuma avaliação final autorizada."],
    )
    piloto.conferir_calibracao(plano)
    return plano


def conferir_confirmacao(resumo: dict, plano: dict, config: dict) -> None:
    """Exige cobertura, factibilidade e esforço suficientes antes de liberar o racing."""
    esperados = {(n, s) for n in plano["instancias"] for s in config["sementes_confirmacao"]}
    linhas = resumo["medicoes"]
    if (len(linhas) != len(esperados)
            or {(r["instancia"], r["seed"]) for r in linhas} != esperados):
        raise ValueError("Confirmação não cobre quatro instâncias e duas sementes")
    for r in linhas:
        termico = r.get("cronograma_efetivo") or {}
        if (not r["factivel"] or r["faltantes"] != 0 or r["passos"] < 5 * 140
                or r["configuracao"] != "referencia"
                or termico.get("horizonte_iteracoes")
                != plano["horizonte_resfriamento_iteracoes"]
                or any(termico.get(k) != plano["configuracoes"][0]["parametros"][k]
                       for k in ("temperatura_inicial", "temperatura_minima"))):
            raise ValueError("Confirmação local não sustenta o plano; racing não iniciado")


def executar(config: dict, plano: dict, *, rscript: str, maquina_ociosa: bool) -> Path:
    """Coordena calibração, confirmação, racing e seleção na VIX com retomada verificada."""
    conferir_config(config, plano)
    if platform.node().casefold() != config["maquina"].casefold():
        raise ValueError("Execução exclusiva da VIXNBK235659; não iniciar na Brisingr")
    if not maquina_ociosa:
        raise ValueError("Executar com a VIX dedicada; declare --maquina-ociosa")
    atual = ambiente()
    if atual["python"] != "3.11.9" or atual["pythonhashseed"] != "0":
        raise ValueError("Use a .venv Python 3.11.9 com PYTHONHASHSEED=0")
    codigo = campanha.codigo_atual()
    raiz = raiz_dados()
    subprocess.run([rscript, "--vanilla", str(raiz / "tuning/irace/comparacao/conferir_vix.R")],
                   cwd=raiz, check=True)
    pasta = raiz / "outputs/ufes/alns/irace" / config["nome"]
    congelado = {"config": config, "plano_base": plano, "codigo": codigo, "ambiente": atual}
    with travar_diretorio(pasta / "fluxo"):
        manifesto = pasta / "fluxo.json"
        if manifesto.exists() and campanha.ler(manifesto) != congelado:
            raise ValueError("Retomada exige o mesmo código, plano e ambiente do início")
        if not manifesto.exists():
            campanha.gravar(manifesto, congelado)
        base = copy.deepcopy(plano)
        base.update(horizonte_resfriamento_iteracoes=config["horizonte_piloto_provisorio"])
        preparacao = pasta / "preparacao"
        base = etapa_preservada(preparacao, "remedicao", lambda d: remedir(
            base, d / "construtivos", raiz=raiz, codigo=codigo))
        resumo = etapa_preservada(preparacao, "piloto", lambda d: medir_piloto(
            base, d, config["sementes_piloto"], representativas=True))
        plano = plano_calibrado(base, resumo, config)
        confirmacao = etapa_preservada(preparacao, "confirmacao", lambda d: medir_piloto(
            plano, d, config["sementes_confirmacao"], representativas=False))
        conferir_confirmacao(confirmacao, plano, config)
        plano = etapa_preservada(preparacao, "iniciais", lambda d: iniciais.preparar_iniciais(
            plano, d / "conjunto", d / "plano.json"))
        if campanha.codigo_atual() != codigo:
            raise ValueError("Código mudou durante a preparação")
        corrida = pasta / "sintonia"
        campanha.preparar(plano, corrida)
        print("Calibração confirmada. Verificando target e iniciando 360 avaliações.", flush=True)
        sintonia.rodar_irace(corrida, rscript, check=True)
        sintonia.rodar_irace(corrida, rscript, numero_rodada=1)
        selecao = sintonia.plano_selecao(
            corrida, nome=config["nome"] + "_elites", sementes=config["sementes_selecao"])
        print(f"Reavaliando {len(selecao['configuracoes'])} configurações, incluindo referência.",
              flush=True)
        destino = pasta / "selecao"
        campanha.preparar(selecao, destino)
        campanha.executar_plano(destino)
        resultado = analise.resumir(destino)
        campanha.gravar(pasta / "concluido.json", {
            "codigo": codigo, "resumo": str(destino / "resumo.json"),
            "vencedor_sem_empate": resultado["vencedor_sem_empate"],
            "avaliacao_final": False,
        })
    return pasta


def main() -> int:
    """Confere o plano e inicia o fluxo somente quando a etapa executar é solicitada."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=["conferir", "executar"], default="conferir", nargs="?")
    ap.add_argument("--rscript", default="Rscript")
    ap.add_argument("--maquina-ociosa", action="store_true")
    args = ap.parse_args()
    raiz = raiz_dados()
    config = campanha.ler(raiz / CONFIG)
    plano = campanha.ler(raiz / config["plano_base"])
    conferir_config(config, plano)
    print(f"Máquina atual: {platform.node()}; destino: {config['maquina']}", flush=True)
    print("24 piloto + 8 confirmação + 3 check + 360 racing + até 72 seleção; "
          "180 s, paralelo 1; previsão 23h21 mais overhead.", flush=True)
    if args.etapa == "executar":
        pasta = executar(config, plano, rscript=args.rscript, maquina_ociosa=args.maquina_ociosa)
        print(f"Concluído. Resultados: {pasta}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
