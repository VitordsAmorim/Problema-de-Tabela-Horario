"""Nova sintonia e seleção ICCSA do BRKGA ITC de uma chave, sem avaliação final."""

import argparse
import os
import platform
import shutil
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

from .artefatos import sha256_arquivo
from .comparacao.analise import resumir
from .comparacao.campanha import codigo_atual, executar_plano, ler, preparar, resultados
from .comparacao.planejamento import sementes_validas
from .comparacao.protocolo import identidade, tarefas, validar_plano
from .comparacao.sintonia import conferir_orcamento_irace, plano_selecao, rodar_irace
from .execucao_dedicada import impedir_suspensao, proteger_processos
from .irace_sequencia import THREADS, conferir_ambiente, congelar
from .perfil_vix_24h import auditar_sementes
from .persistencia import travar_diretorio
from .revisoes import raiz_dados, relancar

MODULO = "timetable.experiments.revisao_comp05"
CONFIG = "config/itc2007/cb_ctt/iccsa_comp05.json"
AREA = Path("outputs/itc/brkga/irace")
ORIGINAL = "iccsa2027_itc_vix_78s_brkga_uma_chave"
DUAS = "iccsa2027_itc_vix_78s_brkga_duas_chaves_selecao"


def _manifesto(pasta: Path, esperado: str) -> dict:
    m = ler(pasta / "manifesto.json")
    if (m["sha256"] != esperado
            or identidade({k: v for k, v in m.items() if k != "sha256"}) != esperado):
        raise ValueError(f"Manifesto anterior divergente em {pasta}")
    return m


def plano_revisado(raiz: Path) -> dict:
    """Herdar a calibração e as regras do plano conferido, sem importar suas elites."""
    d = ler(raiz / CONFIG)
    origem = d["origem"]
    anterior = _manifesto(raiz / AREA / ORIGINAL, origem["racing_sha256"])
    pasta = raiz / AREA / f"{ORIGINAL}_selecao"
    selecao = _manifesto(pasta, origem["selecao_sha256"])
    resumo = ler(pasta / "resumo.json")
    if (sha256_arquivo(pasta / "resumo.json") != origem["resumo_sha256"]
            or anterior["codigo"]["commit"] != origem["revisao"]
            or selecao["codigo"] != anterior["codigo"]
            or selecao["plano"]["sintonia_origem"]["manifesto_sha256"] != anterior["sha256"]
            or resumo["manifesto_sha256"] != selecao["sha256"]
            or resumo["vencedor_sem_empate"] is not None):
        raise ValueError("Origem divergente da seleção inconclusiva de uma chave")
    plano = deepcopy(anterior["plano"])
    decisao = plano["decisoes_experimentais"]
    novas = d["seeds_irace"] + d["sementes_selecao"]
    prova = d["auditoria_brisingr"]
    usadas = set(selecao["plano"]["sementes_utilizadas"] + selecao["plano"]["sementes"]
                 + plano["seeds_irace"])
    sementes_validas(novas)
    if (len(d["seeds_irace"]) != 2 or len(d["sementes_selecao"]) != 5
            or identidade(novas) != prova["sementes_sha256"] or prova["colisoes"] != 0
            or set(novas) & (usadas | set(decisao["sementes_final"]))):
        raise ValueError("Reservas incompatíveis com a auditoria da revisão comp05")
    if (d["nome"] != ORIGINAL + "_rcl3" or plano["nome"] != ORIGINAL
            or plano["max_experiments"] != 300 or plano["tempo_total_s"] != 78
            or plano["parallel"] != 1 or plano["calibracao_temporal"]["dominio"] != [3, 16]
            or plano["instancias"] != [f"comp{i:02d}" for i in range(1, 15)]):
        raise ValueError("Nome, orçamento ou treino incompatível com o protocolo ICCSA")
    plano.update(nome=d["nome"], seeds_irace=d["seeds_irace"],
                 sementes_utilizadas=sorted(usadas - set(plano["sementes"])),
                 fontes_auxiliares_sha256={CONFIG: sha256_arquivo(raiz / CONFIG)})
    decisao.update(
        sementes_selecao=d["sementes_selecao"], decisao_treino=d["decisao_treino"],
        justificativa_orcamento=d["justificativa_orcamento"],
        revisao_comp05={"rcl_tamanho": d["rcl_tamanho"], "origem": origem},
    )
    return plano


def conferir_duas_chaves(raiz: Path) -> None:
    """Ler o lote anterior sem resumi-lo novamente nem escrever em suas pastas."""
    pasta = raiz / AREA / DUAS
    if not (pasta / "resumo.json").is_file():
        raise ValueError("Aguarde o resumo da seleção de duas chaves na VIX")
    m, linhas = resultados(pasta)
    p = m["plano"]
    if (p["nome"] != DUAS or p["etapa"] != "selecao" or p["genes_por_aula"] != 2
            or len(linhas) != 630 or m["tarefas"] != tarefas(p)
            or ler(pasta / "resumo.json")["manifesto_sha256"] != m["sha256"]):
        raise ValueError("Conferir os 630 recibos e o resumo de duas chaves")


def conferir_reservas(raiz: Path, plano: dict, controle: Path) -> dict:
    novas = plano["seeds_irace"] + plano["decisoes_experimentais"]["sementes_selecao"]
    arquivo = controle / "sementes_itc.json"
    if arquivo.exists():
        prova = ler(arquivo)
    else:
        prova = auditar_sementes(raiz, {"nome": plano["nome"], "sementes": novas},
                                 problema="itc", excluir_propria=False)
    if prova["colisoes"] or prova["sementes_sha256"] != identidade(novas):
        raise ValueError("Auditoria da VIX incompatível com a revisão comp05")
    return prova


def executar_treino(raiz: Path, plano: dict, rscript: str, etapa: str) -> None:
    if etapa not in ("racing", "selecao", "executar"):
        raise ValueError("Etapa fora do treino da revisão comp05")
    pasta = raiz / AREA / plano["nome"]
    if etapa == "selecao" and not (pasta / "manifesto.json").is_file():
        raise ValueError("Conclua o racing da revisão antes da seleção")
    preparar(plano, pasta)
    if etapa in ("racing", "executar"):
        rodar_irace(pasta, rscript)
    d = plano["decisoes_experimentais"]
    selecao = plano_selecao(pasta, nome=plano["nome"] + "_selecao",
                            sementes=d["sementes_selecao"])
    if set(selecao["sementes_utilizadas"]) & set(d["sementes_selecao"] + d["sementes_final"]):
        raise ValueError("Semente de seleção ou teste sorteada no racing. Suspender o treino.")
    n = len(selecao["configuracoes"])
    print(f"{n} candidatas, {70 * n} buscas e {91 * n} min nominais de seleção.", flush=True)
    if etapa == "racing":
        return
    destino = raiz / AREA / selecao["nome"]
    preparar(selecao, destino)
    executar_plano(destino)
    vencedora = resumir(destino)["vencedor_sem_empate"]
    if vencedora is None:
        raise ValueError("Seleção inconclusiva. Preservar o resumo e suspender a campanha.")
    print(f"Vencedora no treino: {vencedora}. Avaliação final não iniciada.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=("conferir", "racing", "selecao", "executar"))
    parser.add_argument("--rscript", default=os.environ.get("TT_RSCRIPT") or shutil.which("Rscript")
                        or "C:/Program Files/R/R-4.6.1/bin/Rscript.exe")
    argumentos = sys.argv[1:] if argv is None else argv
    args = parser.parse_args(argumentos)
    raiz = raiz_dados().resolve()
    vix = platform.node().casefold() == "vixnbk235659"
    if not vix and args.etapa != "conferir":
        raise ValueError("O treino revisado exige a VIXNBK235659")
    if vix:
        compilador = Path("C:/Strawberry/c/bin/g++.exe")
        if shutil.which("g++") is None and compilador.is_file():
            os.environ["PATH"] = str(compilador.parent) + os.pathsep + os.environ.get("PATH", "")
        ambiente = {"PYTHONHASHSEED": "0", "PYTHONUTF8": "1", **dict.fromkeys(THREADS, "1")}
        if any(os.environ.get(k) != v for k, v in ambiente.items()):
            return subprocess.call([sys.executable, "-B", "-u", "-m", MODULO, *argumentos],
                                   cwd=raiz, env={**os.environ, **ambiente})
        retorno = relancar(raiz, ["-m", MODULO, *argumentos], preservar=True)
        if retorno is not None:
            return retorno
        atual = conferir_ambiente(raiz, {"maquina": "VIXNBK235659"}, args.rscript)
        conferir_duas_chaves(raiz)
    plano = plano_revisado(raiz)
    validar_plano(plano, raiz, preservado=vix)
    orcamento = conferir_orcamento_irace(plano, args.rscript)
    print(f"{plano['nome']} | RCL 3 a 8 | 2 rodadas | {orcamento}", flush=True)
    if not vix:
        print("Plano e cenário R conferidos localmente. A VIX validará ambiente e reservas.")
        return 0
    controle = raiz / AREA / plano["nome"] / "revisao"
    if args.etapa == "conferir":
        print("Auditoria da VIX:", conferir_reservas(raiz, plano, controle))
        return 0
    with travar_diretorio(controle), impedir_suspensao():
        proteger_processos()
        prova = conferir_reservas(raiz, plano, controle)
        congelar(controle / "decisoes.json", {
            "codigo": codigo_atual(), "ambiente": atual, "orcamento": orcamento,
            "plano_sha256": identidade(plano),
        })
        congelar(controle / "sementes_itc.json", prova)
        executar_treino(raiz, plano, args.rscript, args.etapa)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
