"""Etapas da campanha ICCSA na VIX com o Python da venv, a partir do treino concluído."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from .artefatos import sha256_arquivo
from .comparacao.campanha import codigo_atual, ler
from .comparacao.protocolo import conferir_fontes as verificar_hashes
from .compatibilidade_pilotos_iccsa import MANIFESTO, conferir_codigo_piloto
from .diagnostico_pilotos_iccsa import DERIVADO, diagnosticar
from .fila_iccsa import BRACOS, conferir_decisoes, executar_fila, planos_itc
from .horizontes_iccsa import conferir_resultado, pasta_estudo
from .irace_sequencia import THREADS, conferir_ambiente, congelar
from .itc import ler_inicial
from .revisoes import raiz_dados, relancar

ITC = "config/itc2007/cb_ctt/itc.json"
UFES = "config/ufes/iccsa_avaliacao.json"
MODULO = "timetable.experiments.pos_pilotos_iccsa"


def conferir_fontes(raiz: Path, ufes: dict, itc: dict) -> None:
    auditoria = ler(raiz / DERIVADO / "auditoria_sementes_brisingr.json")
    listas = {
        "ufes_horizontes": ler(raiz / "config/ufes/iccsa_horizontes.json")["sementes"],
        "ufes_avaliacao": ufes["sementes"], "itc_avaliacao": itc["sementes_final"],
        "itc_selecao": itc["sementes_selecao"],
        "itc_irace": [s for b in BRACOS for s in itc["seeds_irace"][b]],
    }
    if auditoria["colisoes"] != 0 or listas != auditoria["sementes"]:
        raise ValueError("As sementes divergem da auditoria da Brisingr")
    fontes = {MANIFESTO: ufes["manifesto_piloto_sha256"],
              DERIVADO / "resumo_pilotos.json": ufes["resumo_consolidado_sha256"]}
    from .pilotos_iccsa import ITC as PROBLEMA_ITC
    from .pilotos_iccsa import pasta_braco

    for braco in BRACOS:
        arquivo = pasta_braco(raiz, PROBLEMA_ITC, braco) / "resumo.json"
        fontes[arquivo] = itc["resumos_piloto_sha256"][braco]
    for arquivo, esperado in fontes.items():
        if sha256_arquivo(raiz / arquivo) != esperado:
            raise ValueError(f"Fonte original dos pilotos divergente: {arquivo}")


def congelar_decisoes(raiz: Path, codigo: dict, itc: dict, ufes: dict) -> Path:
    resultado = conferir_resultado(raiz, codigo)
    pasta = pasta_estudo(raiz)
    original = (raiz / MANIFESTO).with_name("resumo_pilotos.json")
    if ler(original) != ler(raiz / DERIVADO / "resumo_pilotos.json"):
        raise ValueError("O consolidado da VIX diverge da cópia recebida na Brisingr")
    decisao = {
        **ufes, "resumo_pilotos_sha256": sha256_arquivo(original),
        "horizonte_resfriamento_iteracoes": resultado["horizonte_selecionado"],
        "estudo_termico": {
            "codigo": codigo, "manifesto_sha256": resultado["manifesto_sha256"],
            "resumo_sha256": sha256_arquivo(pasta / "resumo_horizontes.json"),
        },
        "justificativa": "Prazo comum de 480 s. Horizonte escolhido pela regra registrada "
                         "antes das 36 buscas pareadas de treino.",
    }
    destino = raiz / "outputs/itc/alns/irace" / itc["nome"] / "decisoes"
    congelar(destino / "ufes.json", decisao)
    congelar(destino / "itc.json", itc)
    return destino


def conferir_iniciais_treino(raiz: Path, plano: dict, piloto: dict) -> None:
    for nome in plano["instancias"]:
        entrada = plano["entradas"][nome]
        prova = ler(raiz / entrada["medicao_construcao"])
        if (prova["codigo"] != piloto["codigo"] or prova["ambiente"] != piloto["ambiente"]
                or prova["custos_s"][nome] != entrada["custo_construcao_s"]
                or prova["seeds_construcao"][nome] != entrada["seed_construcao"]):
            raise ValueError(f"A construção de {nome} diverge da medição do piloto")
        verificar_hashes(prova["iniciais_sha256"], raiz)
        verificar_hashes(prova["entradas_sha256"], raiz)
        ler_inicial(raiz / entrada["manifesto"], raiz / entrada["arquivo"],
                    entrada["seed_construcao"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=("conferir", "termico", "racing", "selecao", "avaliacao"))
    parser.add_argument("--braco", choices=BRACOS, help="Executar o bloco deste cenário ITC")
    parser.add_argument("--rscript", default=os.environ.get("TT_RSCRIPT") or shutil.which("Rscript")
                        or "C:/Program Files/R/R-4.6.1/bin/Rscript.exe")
    argumentos = sys.argv[1:] if argv is None else argv
    args = parser.parse_args(argumentos)
    if args.braco and args.etapa not in ("racing", "selecao"):
        parser.error("--braco se aplica ao racing e à seleção ITC")
    raiz = raiz_dados().resolve()
    itc, ufes = ler(raiz / ITC), ler(raiz / UFES)
    conferir_decisoes(itc, ufes)
    conferir_fontes(raiz, ufes, itc)
    vix = platform.node().casefold() == "vixnbk235659"
    if not vix:
        if args.etapa != "conferir":
            raise ValueError("As buscas deste protocolo exigem a VIXNBK235659")
        d = diagnosticar(raiz)
        print(f"288 buscas de treino conferidas. Ausências ITC: {', '.join(d['itc_sem_grade'])}."
              " A conferência do ambiente de execução ocorre na VIX.")
        return 0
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
    codigo = codigo_atual()
    conferir_codigo_piloto(raiz, ler(raiz / MANIFESTO)["codigo"], codigo)
    conferir_ambiente(raiz, {"maquina": "VIXNBK235659"}, args.rscript)
    diagnostico = diagnosticar(raiz, certificados=True)
    if args.etapa in ("conferir", "termico"):
        from .comparacao.sintonia import conferir_orcamento_irace

        for braco, plano in zip(BRACOS, planos_itc(raiz, itc), strict=True):
            if braco == "alns":
                conferir_iniciais_treino(raiz, plano, ler(raiz / MANIFESTO))
            print(braco, conferir_orcamento_irace(plano, args.rscript), flush=True)
        print(json.dumps(diagnostico["certificados_sem_grade_conferidos"], ensure_ascii=False))
        if args.etapa == "termico":
            from .horizontes_iccsa import executar

            congelar(pasta_estudo(raiz) / "certificados_piloto.json",
                     diagnostico["certificados_sem_grade_conferidos"])
            print("Horizonte selecionado:", executar(raiz)["horizonte_selecionado"])
        return 0
    decisoes = congelar_decisoes(raiz, codigo, itc, ufes)
    executar_fila(raiz, decisoes, args.rscript, etapa=args.etapa, braco=args.braco)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
