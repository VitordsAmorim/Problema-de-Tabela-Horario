"""Comparação pareada do BRKGA de uma e duas chaves nas instâncias do ITC-2007/UD2."""

import argparse
import csv
import io
import math
import subprocess
import sys
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from timetable.solver.brkga import compilar_api
from timetable.solver.brkga.itc2007 import decodificador_itc

from . import itc_lote
from .armazenamento import area_preservada, area_teste, caminho_teste
from .brkga import assinatura_execucao
from .brkga_cli import carregar
from .catalogo import registrar_tarefa
from .comparacao.protocolo import ambiente
from .itc_iniciais import identidade_modelo
from .itc_lote_metodos import CONFIG, PROBLEMA, conferir_perfil_brkga, executar_metodo
from .itc_lote_validacao import avaliar_execucao, compilar_validador, ler_referencias
from .persistencia import escrever_atomico, serializar_json, sha256_bytes, travar_diretorio
from .revisoes import codigo_em_execucao, raiz_dados

INSTANCIAS_OFICIAIS = tuple(f"comp{i:02d}" for i in range(1, 22))
INSTANCIAS = ("toy", *INSTANCIAS_OFICIAIS)
BRACOS = {1: "1_chave", 2: "2_chaves"}


class _TesteIncompleto(RuntimeError):
    """Preserva a saída de um teste incompleto no slot de falha."""


def _csv(pasta: Path, linhas: list[dict]) -> None:
    campos = dict.fromkeys(chave for linha in linhas for chave in linha)
    conteudo = io.StringIO(newline="")
    writer = csv.DictWriter(conteudo, fieldnames=list(campos), delimiter=";")
    writer.writeheader()
    writer.writerows(linhas)
    escrever_atomico(pasta / "comparacao.csv", conteudo.getvalue().encode("utf-8-sig"))


def _avaliar(raiz: Path, pasta: Path, linha: dict, plano: dict, entrada: Path, validador: Path,
             referencias: dict) -> None:
    genes = linha["genes_por_aula"]
    destino = pasta / BRACOS[genes]
    log = destino / "validador.log"
    seed = linha["semente"]
    registro, grade = executar_metodo(
        "brkga", entrada, None, seed, 42, linha["limite_s"], plano["codigo"], destino,
        genes_por_aula=genes,
    )
    path = destino / "resultados" / entrada.stem / f"seed{seed}.json"
    linha["registro"] = path.relative_to(pasta).as_posix()
    if grade is not None:
        linha["grade"] = grade.relative_to(pasta).as_posix()
    if registro["execucao_status"] == "interrompida":
        raise KeyboardInterrupt
    conferir_perfil_brkga(registro, plano, plano["instancia_sha256"], genes)
    try:
        resultado = avaliar_execucao(registro, entrada, grade, validador, referencias, log)
    finally:
        if log.is_file():
            linha["log_validador"] = log.relative_to(pasta).as_posix()
    if plano["codigo"]["tipo"] == "revisao_git" and codigo_em_execucao(raiz) != plano["codigo"]:
        raise ValueError("A revisão executada mudou durante a comparação")
    linha.update(resultado)
    linha["estado"] = {"certificada": "aprovada", "sem_solucao": "sem_solucao",
                       "invalida": "falha_validacao"}[linha["status_validacao"]]
    linha["erro"] = linha.get("erro_validacao") or ""


def executar(raiz: Path, instancia: str, *, semente: int = 7, tempo_s: float = 180,
             teste: bool = False) -> Path:
    """Publica dois registros e o CSV na pasta retornada, com caminhos relativos ao CSV."""
    raiz = raiz.resolve()
    if instancia not in INSTANCIAS:
        raise ValueError("Escolha toy ou comp01 a comp21")
    if type(semente) is not int or not 0 < semente < 2**32:
        raise ValueError("A semente deve ser um inteiro entre 1 e 2**32 - 1")
    if isinstance(tempo_s, bool) or not math.isfinite(tempo_s) or tempo_s <= 0:
        raise ValueError("O tempo por versão precisa ser positivo e finito")
    tempo_s = float(tempo_s)
    ambiente_local = ambiente()
    if ambiente_local["python"] != "3.11.9" or ambiente_local["pythonhashseed"] != "0":
        raise ValueError("Use a .venv Python 3.11.9 e PYTHONHASHSEED=0")
    codigo = ({"tipo": "checkout_descartavel", "raiz": str(raiz),
               "fontes_sha256": assinatura_execucao()} if teste else codigo_em_execucao(raiz))
    entrada = raiz / "data/instances/itc2007/cb_ctt" / (instancia + ".ctt")
    sha_instancia = sha256_bytes(entrada.read_bytes())
    if instancia != "toy":
        itc_lote._instancias(raiz)  # Confere os bytes no manifesto oficial.
    config = CONFIG / "brkga.toml"
    base, rcl = carregar(config, PROBLEMA)
    refs = raiz / "config/itc2007/cb_ctt/referencias_publicadas.json"
    referencias = ler_referencias(refs, {instancia: entrada})
    if not (compilar_api.DESTINO / "compilacao.json").exists():
        with travar_diretorio(compilar_api.DESTINO):
            if not (compilar_api.DESTINO / "compilacao.json").exists():
                compilar_api.compilar()
    compilacao = compilar_api.conferir_binario()[1]
    plano = {
        "tipo": "comparacao_chaves_itc", "problema": PROBLEMA, "instancia": instancia,
        "instancia_sha256": sha_instancia, "semente": semente,
        "tempo_s_por_versao": tempo_s, "ambiente": ambiente_local, "codigo": codigo,
        "motor_brkga": "api_cpp", "compilacao_api": compilacao, "rcl_tamanho": rcl,
        "modelo_sha256": identidade_modelo(),
        "parametros_brkga": asdict(replace(base, populacao=30, criterio_parada="tempo",
                                           tempo_max_s=tempo_s)),
        "configuracao_sha256": sha256_bytes(config.read_bytes()),
        "referencias_sha256": sha256_bytes(refs.read_bytes()),
        "versoes": {str(g): decodificador_itc(g).versao for g in BRACOS},
    }
    momento = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    nome = f"chaves_{instancia}_{momento}_{uuid4().hex[:12]}"
    tarefas = [{"id": v, "instancia": instancia, "configuracao": v} for v in BRACOS.values()]
    area = (area_teste(raiz, "comparacao_chaves", problema="itc", algoritmo="brkga",
                       finalidade="diagnostico", interno=True) if teste else
            area_preservada(raiz, nome, problema="itc", algoritmo="brkga",
                            finalidade="diagnostico", tarefas=tarefas))
    linhas: list[dict] = [
        dict(instancia=instancia, genes_por_aula=g, semente=semente, limite_s=tempo_s,
             estado="pendente", status_validacao="", fo=None, tempo_primeira_melhor_s=None,
             registro="", grade="", log_validador="", erro="") for g in BRACOS
    ]
    slot = "atual"
    try:
        with TemporaryDirectory() as tmp, area as pasta:
            print(f"Comparação de chaves ITC em {pasta}", flush=True)
            _csv(pasta, linhas)
            validador = compilar_validador(raiz, Path(tmp))
            plano["validador_sha256"] = sha256_bytes(validador.read_bytes())
            escrever_atomico(pasta / "manifesto.json", serializar_json(plano))
            for linha in linhas:
                genes = linha["genes_por_aula"]
                print(f"{instancia} | {genes} chave(s) por aula | {tempo_s:g} s", flush=True)
                try:
                    _avaliar(raiz, pasta, linha, plano, entrada, validador, referencias)
                except KeyboardInterrupt:
                    linha.update(estado="interrompida", erro="Execução interrompida")
                    raise
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                    linha.update(estado="erro", status_validacao="erro_tecnico", fo=None,
                                 tempo_primeira_melhor_s=None,
                                 erro=f"{type(exc).__name__}: {exc}")
                finally:
                    _csv(pasta, linhas)
                    if not teste:
                        concluida = linha["estado"] in {"aprovada", "sem_solucao"}
                        factivel = {"aprovada": True, "sem_solucao": False}.get(linha["estado"])
                        registrar_tarefa(pasta, BRACOS[genes],
                                         estado="concluida" if concluida else "falhou",
                                         valido=concluida, factivel=factivel,
                                         fo=linha["fo"], motivo=linha["erro"])
                if linha["estado"] == "aprovada":
                    tempo = linha["tempo_primeira_melhor_s"]
                    print(f"  Aprovada | FO {linha['fo']} | primeira ocorrência {tempo:.2f} s",
                          flush=True)
                else:
                    print(f"  {linha['estado']} {linha['erro']}", flush=True)
            if teste and any(linha["estado"] != "aprovada" for linha in linhas):
                raise _TesteIncompleto("Uma ou ambas as versões terminaram sem grade certificada")
    except _TesteIncompleto:
        slot = "falha"
    if teste:
        return caminho_teste(raiz, "comparacao_chaves", problema="itc", algoritmo="brkga",
                             finalidade="diagnostico", interno=True) / slot
    return pasta


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    n_sementes = len(itc_lote.SEMENTES_CHAVES)
    ap.add_argument("instancia", choices=(*INSTANCIAS, "todas"),
                    help=f"Use 'todas' para as 21 instâncias com {n_sementes} sementes pareadas")
    ap.add_argument("--semente", type=int, help="Semente do par em instância única (padrão: 7)")
    ap.add_argument("--tempo-s", type=float, default=180, help="Segundos totais por versão")
    ap.add_argument("--teste", action="store_true", help="Usar o slot de teste substituível")
    ap.add_argument("--conferir", action="store_true",
                    help="Conferir o plano de 'todas' sem iniciar a campanha")
    args = ap.parse_args(argv)
    lote = args.instancia == "todas"
    if lote and (args.teste or args.semente is not None or args.tempo_s != 180):
        ap.error(f"'todas' usa {n_sementes} sementes pareadas e 180 s por versão")
    if args.conferir and not lote:
        ap.error("--conferir requer 'todas'")
    raiz = raiz_dados()
    try:
        if args.conferir:
            plano = itc_lote.conferir_chaves(raiz)
            total = plano["total_tarefas"]
            horas, minutos = divmod(int(total * plano["tempo_s"] / 60), 60)
            print(f"{total} execuções de {plano['tempo_s']:g} s "
                  f"({horas} h {minutos} min de orçamento sequencial).")
            return 0
        if lote:
            pasta = itc_lote.executar_chaves(raiz)
            previstas = len(INSTANCIAS_OFICIAIS) * n_sementes * len(BRACOS)
        else:
            seed = 7 if args.semente is None else args.semente
            pasta = executar(raiz, args.instancia, semente=seed, tempo_s=args.tempo_s,
                             teste=args.teste)
            previstas = len(BRACOS)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    csv_path = pasta / "comparacao.csv"
    print(f"Resumo: {csv_path}")
    with csv_path.open(encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    aprovadas = sum(linha["estado"] == "aprovada" for linha in linhas)
    print(f"{aprovadas}/{previstas} execuções com grade aprovada pelo validador oficial.")
    if lote:
        sem_solucao = sum(linha["estado"] == "sem_solucao" for linha in linhas)
        print(f"Sem grade factível = {sem_solucao} | "
              f"Pendentes ou com falha = {previstas - aprovadas - sem_solucao}")
        return 0 if len(linhas) == previstas == aprovadas + sem_solucao else 1
    return 0 if len(linhas) == previstas == aprovadas else 1


if __name__ == "__main__":
    raise SystemExit(main())
