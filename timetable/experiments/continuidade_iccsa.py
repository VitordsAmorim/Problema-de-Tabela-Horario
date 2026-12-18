"""Fila da VIX após o treino ITC de uma chave com RCL 3–8."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from .comparacao.analise import resumo_resultados
from .comparacao.campanha import codigo_atual, gravar, ler, resultados
from .comparacao.protocolo import identidade, tarefas
from .execucao_dedicada import impedir_suspensao, proteger_processos
from .irace_sequencia import THREADS, conferir_ambiente, congelar
from .persistencia import travar_diretorio
from .revisoes import raiz_dados, relancar

MODULO = "timetable.experiments.continuidade_iccsa"
CONTROLE = Path("outputs/ufes/alns/campanhas/iccsa2027_continuidade_vix")
AUDITORIA = Path("outputs/acervo/ufes/derivados/pos_pilotos_iccsa_vix/selecionados") / (
    "sementes_ufes_origens_prazo.json"
)


def _estado(controle: Path, etapa: str, situacao: str, **campos) -> None:
    agora = datetime.now().astimezone().isoformat(timespec="seconds")
    estado = dict(etapa=etapa, situacao=situacao, atualizado_em=agora, pid=os.getpid(), **campos)
    gravar(controle / "estado.json", estado)
    print(json.dumps(estado, ensure_ascii=False), flush=True)


def _conferir_itc_encerrado(raiz: Path) -> None:
    from .comparacao.avaliacao_itc_iccsa import REVISAO_RCL3
    from .revisao_comp05 import AREA, CONFIG, conferir_duas_chaves

    conferir_duas_chaves(raiz)
    perfil = ler(raiz / CONFIG)
    nome = perfil["nome"] + "_selecao"
    pasta = raiz / AREA / nome
    resumo = ler(pasta / "resumo.json")
    m, linhas = resultados(pasta)
    p = m["plano"]
    if (m["codigo"]["commit"] != REVISAO_RCL3 or p["nome"] != nome or p["etapa"] != "selecao"
            or p["genes_por_aula"] != 1
            or p["instancias"] != [f"comp{i:02d}" for i in range(1, 15)]
            or p["sementes"] != perfil["sementes_selecao"]
            or len(linhas) != 70 * len(p["configuracoes"]) or m["tarefas"] != tarefas(p)
            or resumo_resultados(m, linhas) != resumo):
        raise ValueError("Seleção revisada de uma chave incompleta ou divergente do resumo")


def _reservas_finais(raiz: Path, controle: Path) -> None:
    from .fila_iccsa import sementes_da_fila
    from .perfil_vix_24h import _auditar_csv_irace
    from .registros import ler_semente_busca, listar_registros

    itc = ler(raiz / "config/itc2007/cb_ctt/itc.json")
    ufes = ler(raiz / "config/ufes/iccsa_avaliacao.json")
    fila = raiz / "outputs/itc/alns/irace" / itc["nome"] / "fila"
    for problema, lista in sementes_da_fila(itc, ufes).items():
        prova = ler(fila / f"sementes_{problema}.json")
        if prova["colisoes"] or prova["sementes_sha256"] != identidade(lista):
            raise ValueError(f"Auditoria de origem das sementes {problema} divergente")
        finais = itc["sementes_final"] if problema == "itc" else ufes["sementes"]
        arquivo = controle / f"auditoria_final_{problema}.json"
        if arquivo.exists():
            recibo = ler(arquivo)
            if recibo["sementes"] != finais or recibo["origem_sha256"] != identidade(prova):
                raise ValueError(f"A reserva final de {problema} foi alterada")
            continue
        reservadas = set(finais)
        base = raiz / "outputs" / problema
        registros = []
        sorteios = 0
        for metodo in ("alns", "brkga"):
            for acervo in (base / metodo, raiz / "outputs/acervo" / problema / "legacy" / metodo):
                registros.extend(listar_registros(acervo, estrito=True))
                for csv in acervo.rglob("sementes.csv"):
                    sorteios += _auditar_csv_irace(csv, reservadas)
        for r in registros:
            if ler_semente_busca(r) in reservadas:
                raise ValueError(f"Semente oficial usada em {r}")
        congelar(arquivo, dict(sementes=finais, origem_sha256=identidade(prova),
                               registros=len(registros), linhas_csv=sorteios))


def _avaliar(raiz: Path, controle: Path, politica: dict, escolhidas: dict) -> None:
    from .certificacao_iccsa import certificar_avaliacao
    from .comparacao.avaliacao_itc_iccsa import planos_finais_itc_iccsa
    from .comparacao.execucao_pareada import executar_comparacao
    from .comparacao.final_treino_ufes_iccsa import preparar_avaliacao
    from .fila_iccsa import congelar_plano
    from .pilotos_iccsa import preparar_itc

    # Verificar as três eleições antes de construir iniciais nas reservadas.
    itc = planos_finais_itc_iccsa(raiz)
    _reservas_finais(raiz, controle)
    if (len(itc) != 3 or itc[0]["metodo"] != "alns"
            or any(len(tarefas(p)) != 70 for p in itc)):
        raise ValueError("A avaliação ITC exige três braços com 70 buscas cada")
    entradas = preparar_itc(raiz, controle / "iniciais_itc", itc[0], codigo_atual())
    itc[0]["entradas"].update(entradas)
    pastas_itc = [congelar_plano(raiz, p) for p in itc]
    pastas_ufes = preparar_avaliacao(raiz, politica, escolhidas)
    if (len(pastas_ufes) != 2
            or any(len(ler(p / "manifesto.json")["tarefas"]) != 60 for p in pastas_ufes)):
        raise ValueError("A avaliação UFES exige dois braços com 60 buscas cada")
    matrizes = {"ufes": pastas_ufes, "itc": pastas_itc}
    congelar(controle / "planos_finais.json", {
        grupo: {p.relative_to(raiz).as_posix(): ler(p / "manifesto.json")["sha256"]
                for p in pastas} for grupo, pastas in matrizes.items()
    })
    for problema, pastas in matrizes.items():
        _estado(controle, f"avaliacao_{problema}", "em_andamento")
        executar_comparacao(pastas)
        certificar_avaliacao(raiz, pastas)
    _estado(controle, "avaliacao", "concluida", buscas_ufes=120, buscas_itc=210)


def executar(raiz: Path, rscript: str) -> int:
    from . import treino_ufes_iccsa as treino
    from .comparacao.avaliacao_itc_iccsa import SelecaoITCInconclusiva

    if platform.node().casefold() != "vixnbk235659":
        raise ValueError("A execução deste protocolo exige a VIXNBK235659")
    politica = treino.POLITICA_PADRAO
    prova = ler(raiz / AUDITORIA)
    reservadas = politica["sementes_origens"] + politica["sementes_prazo"]
    if prova["colisoes"] or prova["sementes_sha256"] != identidade(reservadas):
        raise ValueError("Reservas de treino divergentes da auditoria da Brisingr")
    controle = raiz / CONTROLE
    ambiente = conferir_ambiente(raiz, {"maquina": "VIXNBK235659"}, rscript)
    with travar_diretorio(controle / "coordenador"), impedir_suspensao():
        proteger_processos()
        congelar(controle / "protocolo.json", dict(politica=politica, codigo=codigo_atual(),
                                                  ambiente=ambiente, prova=identidade(prova)))
        try:
            _estado(controle, "verificacao_treino_itc", "em_andamento")
            _conferir_itc_encerrado(raiz)
            _estado(controle, "origens_ufes", "em_andamento")
            resultado = treino.executar(raiz, "origens", politica)
            escolhidas = resultado["escolhidas"]
            if escolhidas is None:
                _estado(controle, "origens_ufes", "aguardando_autor",
                        recomendadas=resultado["recomendadas"])
                return 2
            _estado(controle, "prazo_ufes", "em_andamento", escolhidas=escolhidas)
            prazo = treino.executar(raiz, "prazo", politica, escolhidas)
            _estado(controle, "congelamento", "em_andamento", tempo_total_s=prazo["tempo_total_s"])
            _avaliar(raiz, controle, politica, escolhidas)
        except SelecaoITCInconclusiva as erro:
            _estado(controle, "selecao_itc", "aguardando_autor", motivo=str(erro))
            return 2
        except Exception as erro:
            etapa = ler(controle / "estado.json")["etapa"]
            _estado(controle, etapa, "interrompida", motivo=str(erro))
            raise
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=("executar", "status"))
    argumentos = sys.argv[1:] if argv is None else argv
    args = parser.parse_args(argumentos)
    raiz = raiz_dados().resolve()
    if args.etapa == "status":
        arq = raiz / CONTROLE / "estado.json"
        print(arq.read_text(encoding="utf-8") if arq.exists() else "Fila ainda sem estado local.")
        return 0
    if platform.node().casefold() != "vixnbk235659":
        parser.error("A execução deste protocolo exige a VIXNBK235659")
    ambiente = {"PYTHONHASHSEED": "0", "PYTHONUTF8": "1", **dict.fromkeys(THREADS, "1")}
    if any(os.environ.get(k) != v for k, v in ambiente.items()):
        return subprocess.call([sys.executable, "-B", "-u", "-m", MODULO, *argumentos],
                               cwd=raiz, env={**os.environ, **ambiente})
    compilador = Path("C:/Strawberry/c/bin/g++.exe")
    if shutil.which("g++") is None and compilador.is_file():
        os.environ["PATH"] = str(compilador.parent) + os.pathsep + os.environ["PATH"]
    retorno = relancar(raiz, ["-m", MODULO, *argumentos], preservar=True)
    if retorno is not None:
        return retorno
    rscript = os.environ.get("TT_RSCRIPT") or shutil.which("Rscript")
    return executar(raiz, rscript or "C:/Program Files/R/R-4.6.1/bin/Rscript.exe")


if __name__ == "__main__":
    raise SystemExit(main())
