"""Pilotos sequenciais de treino na VIX, com uma tentativa preservada por busca."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from functools import partial
from pathlib import Path

from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.brkga import compilar_api
from timetable.solver.brkga.itc2007 import decodificador_itc

from .artefatos import carregar_inicial, sha256_arquivo
from .brkga import assinatura_execucao
from .comparacao import piloto
from .comparacao.adaptadores import parametros
from .comparacao.campanha import gravar, ler
from .comparacao.execucao_pareada import identificar_braco
from .comparacao.protocolo import (
    PROTOCOLO_ITC_ICCSA,
    conferir_fontes,
    identidade,
    protocolo_itc_iccsa,
)
from .comparacao.protocolo import ambiente as ambiente_atual
from .comparacao_vix_24h import ambiente_vix, verificar_api
from .execucao_dedicada import VARIAVEL_JOB, impedir_suspensao, proteger_processos, vincular_worker
from .execucao_vix_24h import _reavaliar
from .irace_sequencia import congelar
from .irace_vix import etapa_preservada
from .itc import exportar_oficial
from .itc_lote_metodos import preparar_iniciais as construir_itc
from .itc_lote_validacao import (
    SHA256_FONTE_VALIDADOR,
    avaliar_execucao,
    compilar_validador,
    ler_referencias,
)
from .perfil_vix_24h import auditar_sementes, carregar_perfil
from .persistencia import travar_diretorio
from .referencias_vix_24h import preparar_referencias
from .registros import ler_registro, listar_registros
from .revisoes import identificar

RAIZ = Path(__file__).resolve().parents[2]
NOME = "pilotos_iccsa_vix"
ITC = "itc2007_cbctt"
REFERENCIAS_ITC = "config/itc2007/cb_ctt/referencias_publicadas.json"
VALIDADOR = "tests/fixtures/itc2007/validator.cc"


def pasta_braco(raiz: Path, problema: str, braco: str) -> Path:
    metodo = "alns" if braco == "alns" else "brkga"
    grupo = "itc" if problema == ITC else "ufes"
    base = raiz / "outputs" / grupo / metodo / "campanhas" / NOME
    return base / braco if metodo == "brkga" else base


def planos_pilotos(raiz: Path) -> dict[str, dict[str, dict]]:
    perfil = carregar_perfil(raiz)
    _, tempo_itc = protocolo_itc_iccsa(raiz)
    planos: dict[str, dict[str, dict]] = {"ufes": {}, ITC: {}}
    for problema, metodo, genes in (
        ("ufes", "alns", None), ("ufes", "brkga", 1),
        (ITC, "alns", None), (ITC, "brkga", 1), (ITC, "brkga", 2),
    ):
        itc = problema == ITC
        seeds = [862601, 862602] if itc else [76381011, 76381012, 76381013]
        horizonte = None if itc else perfil["horizonte_resfriamento_iteracoes"]
        p = piloto.plano_piloto(
            problema, tempo_itc if itc else 480, seeds, metodos=[metodo], iccsa=itc,
            representativas=itc, horizonte=horizonte,
        )
        p.update(nome=NOME, metodo=metodo, sem_carga_externa=True)
        p["entradas"] = {n: p["entradas"][n] for n in p["instancias"]}
        if not itc:
            p["configuracoes_piloto"][metodo] = [perfil["configuracoes"][metodo]]
            p["origem"] = perfil["origens"][metodo]
        if genes is not None:
            motor = {"genes_por_aula": genes, "motor_brkga": "api_cpp"}
            if itc:
                motor.update(decodificador_brkga=decodificador_itc(genes).versao,
                             espaco_parametros="padrao")
            else:
                motor["espaco_parametros"] = "brkga_api_ufes_uma_chave"
            p["perfil_brkga"] = motor
            p.update(motor)
        p["configuracoes"] = p["configuracoes_piloto"][metodo]
        for cfg in p["configuracoes"]:
            parametros(p, cfg)
        planos[problema][identificar_braco(p)] = p
    return planos


def fila(planos: dict[str, dict[str, dict]]) -> list[dict]:
    """Alterna a posição de partida entre instâncias e sementes de cada problema."""
    tarefas = []
    for problema, grupo in planos.items():
        bracos = list(grupo)
        base = grupo[bracos[0]]
        for i, seed in enumerate(base["sementes"]):
            for j, nome in enumerate(base["instancias"]):
                inicio = (i + j) % len(bracos)
                for braco in bracos[inicio:] + bracos[:inicio]:
                    p = grupo[braco]
                    for cfg in p["configuracoes"]:
                        tarefas.append({
                            "id": f"p{len(tarefas) + 1:03d}", "problema": problema,
                            "instancia": nome, "metodo": p["metodo"], "braco": braco,
                            "seed": seed, "cfg": cfg, "parallel": 1, "limite_s": p["tempo_total_s"],
                        })
    return tarefas


def preparar_itc(raiz: Path, pasta: Path, plano: dict, codigo: dict) -> dict:
    def construir(nome: str, tentativa: Path) -> dict:
        entrada = plano["entradas"][nome]["arquivo"]
        manifesto = construir_itc(raiz, tentativa, {nome: raiz / entrada}, 42, codigo)
        ref = ler(manifesto)["iniciais"][nome]
        custo = ref["tempo_construcao_s"]
        relativo = manifesto.relative_to(raiz).as_posix()
        prova = tentativa / "medicao_construcao.json"
        gravar(prova, {
            "codigo": codigo, "ambiente": ambiente_atual(), "operacao": "construcao",
            "entradas_sha256": {entrada: ref["instancia_sha256"]},
            "iniciais_sha256": {relativo: sha256_arquivo(manifesto)},
            "custos_s": {nome: custo}, "seeds_construcao": {nome: 42},
        })
        return {"arquivo": entrada, "manifesto": relativo, "seed_construcao": 42,
                "maquina_construcao": platform.node(), "custo_construcao_s": custo,
                "medicao_construcao": prova.relative_to(raiz).as_posix()}

    medidas = {
        nome: etapa_preservada(pasta, nome, partial(construir, nome))
        for nome in plano["instancias"]
    }
    limite = plano["tempo_total_s"]
    for nome, entrada in medidas.items():
        custo = entrada["custo_construcao_s"]
        if not 0 < custo < limite:
            raise ValueError(f"Construção de {nome} consome {custo:.3f} s dos {limite} s")
    return medidas


def _certificar(raiz: Path, plano: dict, tarefa: dict, pasta: Path, validador: Path) -> dict:
    registros = listar_registros(pasta / tarefa["id"] / "resultado")
    if len(registros) != 1:
        raise ValueError("A tarefa deve produzir um registro canônico")
    r = ler_registro(registros[0])
    if r["execucao_status"] != "concluida" or not r["orcamento"]["orcamento_completo"]:
        raise ValueError("Execução interrompida ou incompleta não pode receber certificado")
    nome, metodo = tarefa["instancia"], tarefa["metodo"]
    entrada = plano["entradas"][nome]
    instancia = raiz / entrada["arquivo"]
    if (r["run_id"] != tarefa["id"] or r[f"seed_{metodo}"] != tarefa["seed"]
            or r["contabilidade"]["limite_s"] != tarefa["limite_s"]
            or r["instancia_sha256"] != sha256_arquivo(instancia)):
        raise ValueError("Identidade, semente, instância ou prazo divergentes da tarefa")
    registro_sha = identidade(r)
    if plano["problema"] == ITC:
        grade = None
        if r["depois"] is not None:
            grade = pasta / "grade.txt"
            exportar_oficial(r, grade)
        refs = ler_referencias(raiz / REFERENCIAS_ITC, {nome: instancia})
        prova = avaliar_execucao(r, instancia, grade, validador, refs, pasta / "validador.log")
        if prova["status_validacao"] not in {"certificada", "sem_solucao"}:
            raise ValueError(prova["erro_validacao"])
    else:
        ctx = montar_contexto(instancia)
        inicial, _ = carregar_inicial(
            raiz / entrada["inicial"], instancia, ctx, seed_esperada=entrada["seed_construcao"],
            sha256_esperado=entrada["inicial_sha256"], manifesto_obrigatorio=True,
        )
        ref_sha = (r["construcao"]["arquivo_sha256"] if metodo == "alns"
                   else r["entrada"]["referencia_fixas"]["sha256"])
        if ref_sha != entrada["inicial_sha256"]:
            raise ValueError("A busca UFES usou uma grade diferente da inicial congelada")
        _reavaliar(r, ctx, inicial.professores_fixos)
        prova = {"status_validacao": "certificada" if r["depois"] else "sem_solucao"}
    return {**prova, "registro": registros[0].relative_to(raiz).as_posix(),
            "registro_sha256": registro_sha}


def _medir(raiz: Path, pedido: dict, pasta: Path) -> dict:
    p, t = pedido["plano"], pedido["tarefa"]
    if p["metodo"] == "brkga":
        if compilar_api.conferir_binario()[1] != p["compilacao_api"]:
            raise ValueError("A compilação da API diverge do plano do piloto")
    linha = piloto.medir_tarefa(p, t, pedido["codigo"], pasta)
    prova = _certificar(raiz, p, t, pasta, raiz / pedido["validador"])
    gravar(pasta / "validacao.json", prova)
    return {**linha, "id": t["id"], "braco": t["braco"], "problema": t["problema"],
            "registro": prova["registro"], "registro_sha256": prova["registro_sha256"]}


def _worker(pedido: dict, tentativa: Path) -> dict:
    gravar(tentativa / "pedido.json", pedido)
    with (tentativa / "busca.log").open("wb") as log:
        subprocess.run(
            [sys.executable, "-B", "-u", "-m", "timetable.experiments.pilotos_iccsa",
             "worker", str(tentativa)],
            stdout=log, stderr=subprocess.STDOUT, check=True, cwd=RAIZ,
        )
    return ler(tentativa / "medicao.json")


def _executar_worker(tentativa: Path) -> None:
    if not os.environ.get(VARIAVEL_JOB):
        raise ValueError("Worker requer o coordenador ativo dos pilotos na VIX")
    vincular_worker()
    tentativa = tentativa.resolve()
    controle = pasta_braco(RAIZ, "ufes", "alns")
    manifesto = ler(controle / "manifesto.json")
    pedido = ler(tentativa / "pedido.json")
    t = pedido["tarefa"]
    tarefas = pasta_braco(RAIZ, t["problema"], t["braco"]) / "tarefas"
    if (not tentativa.name.isdigit() or tentativa.parent != tarefas / t["id"]
            or t not in manifesto["ordem"] or (tarefas / f"{t['id']}.json").exists()
            or set(a.name for a in tentativa.iterdir()) != {"pedido.json", "busca.log"}):
        raise ValueError("Worker exige uma tentativa nova da fila congelada")
    if (pedido["plano"] != manifesto["planos"][t["problema"]][t["braco"]]
            or pedido["validador"] != manifesto["validador"]
            or pedido["codigo"] != manifesto["codigo"] or identificar(RAIZ) != pedido["codigo"]
            or ambiente_vix(RAIZ, {"maquina": "VIXNBK235659"}) != manifesto["ambiente"]):
        raise ValueError("A tentativa diverge do plano, da revisão ou do ambiente do piloto")
    gravar(tentativa / "medicao.json", _medir(RAIZ, pedido, tentativa))


def preparar_validador(raiz: Path, tentativa: Path) -> dict:
    arquivo = compilar_validador(raiz, tentativa)
    return {"arquivo": arquivo.relative_to(raiz).as_posix()}


def executar(raiz: Path, planos: dict, tarefas: list[dict], codigo: dict, ambiente: dict) -> None:
    from .resumo_pilotos_iccsa import resumir

    controle = pasta_braco(raiz, "ufes", "alns")
    itc = pasta_braco(raiz, ITC, "alns")
    with travar_diretorio(controle / "coordenador"), impedir_suspensao():
        proteger_processos()
        arquivos = (PROTOCOLO_ITC_ICCSA, REFERENCIAS_ITC, VALIDADOR)
        fontes = {p: sha256_arquivo(raiz / p) for p in arquivos}
        for grupo in planos.values():
            for p in grupo.values():
                for e in p["entradas"].values():
                    fontes[e["arquivo"]] = sha256_arquivo(raiz / e["arquivo"])
        congelar(controle / "origem.json", {
            "codigo": codigo, "ambiente": ambiente, "matriz": tarefas, "fontes_sha256": fontes,
        })
        auditoria = controle / "auditoria_sementes.json"
        if not auditoria.exists():
            gravar(auditoria, {
                problema: auditar_sementes(
                    raiz, grupo["alns"], problema="itc" if problema == ITC else "ufes",
                )
                for problema, grupo in planos.items()
            })
        provas = ler(auditoria)
        for problema, grupo in planos.items():
            if (provas[problema]["sementes_sha256"] != identidade(grupo["alns"]["sementes"])
                    or provas[problema]["colisoes"] != 0):
                raise ValueError(f"Auditoria de sementes incompatível com o lote {problema}")
        compilacao = verificar_api(preparar=True, congelada=(controle / "manifesto.json").exists())
        if compilacao["api"]["commit"] != planos["ufes"]["brkga_uma_chave"]["origem"]["api_commit"]:
            raise ValueError("A API diverge da versão da elite BRKGA UFES")
        validador = etapa_preservada(itc, "validador", partial(preparar_validador, raiz))["arquivo"]
        treino = planos["ufes"]["alns"]["instancias"]
        ufes = preparar_referencias(raiz, controle / "referencias", instancias=treino)
        custos = ler(controle / "referencias/medicao_construcao.json")["custos_s"]
        if any(not 0 < custos[n] < planos["ufes"]["alns"]["tempo_total_s"] for n in treino):
            raise ValueError("Uma inicial UFES consome todo o orçamento de 480 s")
        iniciais_itc = preparar_itc(raiz, itc / "referencias", planos[ITC]["alns"], codigo)
        for problema, grupo in planos.items():
            for p in grupo.values():
                if problema == "ufes":
                    p["entradas"] = ufes
                elif p["metodo"] == "alns":
                    p["entradas"] = iniciais_itc
                if p["metodo"] == "brkga":
                    p["compilacao_api"] = p["perfil_brkga"]["compilacao_api"] = compilacao
        manifesto = {"codigo": codigo, "ambiente": ambiente, "planos": planos,
                     "auditoria_sementes_sha256": identidade(provas),
                     "validador": validador, "ordem": tarefas, "fontes_sha256": fontes}
        congelar(controle / "manifesto.json", manifesto)
        medicoes = []
        for t in tarefas:
            p = planos[t["problema"]][t["braco"]]
            base = pasta_braco(raiz, t["problema"], t["braco"])
            pedido = {"plano": p, "tarefa": t, "codigo": codigo, "validador": validador}
            lotes = base / "tarefas"
            resultado = etapa_preservada(lotes, t["id"], partial(_worker, pedido))
            tentativa = lotes / ler(lotes / f"{t['id']}.json")["pasta"]
            if (ler(tentativa / "pedido.json") != pedido
                    or ler(tentativa / "medicao.json") != resultado):
                raise ValueError(f"Medição divergente do recibo de {t['id']}")
            medicoes.append(resultado)
        conferir_fontes(fontes, raiz)
        if identificar(raiz) != codigo:
            raise ValueError("A revisão mudou durante os pilotos")
        for braco, p in planos[ITC].items():
            linhas = [r for r in medicoes if r["problema"] == ITC and r["braco"] == braco]
            resumo = {
                "problema": ITC, "plano": p, "perfil_piloto": "vazao", "completo": True,
                "sem_carga_externa": True, "representativas": True, "sementes": p["sementes"],
                "instancias_treino": p["instancias"], "espaco_parametros": p["espaco_parametros"],
                "ambiente": ambiente, "codigo": {**codigo, "fontes_sha256": assinatura_execucao()},
                "entradas_sha256": fontes, "medicoes": linhas,
                "recomendacoes": piloto.recomendacoes(p, linhas),
            }
            congelar(pasta_braco(raiz, ITC, braco) / "resumo.json",
                     {**resumo, "sha256": identidade(resumo)})
        gravar(controle / "resumo_pilotos.json", resumir(medicoes, pasta=controle))
        print(f"Pilotos concluídos. Relatório em {controle / 'resumo_pilotos.json'}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=("conferir", "executar", "status", "worker"))
    ap.add_argument("tentativa", type=Path, nargs="?")
    args = ap.parse_args(argv)
    if args.etapa == "worker":
        if args.tentativa is None:
            ap.error("Worker exige o diretório da tentativa")
        _executar_worker(args.tentativa)
        return 0
    planos = planos_pilotos(RAIZ)
    tarefas = fila(planos)
    for problema in planos:
        grupo = [t for t in tarefas if t["problema"] == problema]
        recibos = sum((pasta_braco(RAIZ, problema, t["braco"]) / "tarefas"
                       / f"{t['id']}.json").is_file() for t in grupo)
        print(f"{problema}: {len(grupo)} buscas de {grupo[0]['limite_s']} s; "
              f"{recibos} com recibo publicado.")
    if args.etapa == "status":
        return 0
    if sha256_arquivo(RAIZ / VALIDADOR) != SHA256_FONTE_VALIDADOR:
        raise ValueError("Fonte do validador oficial ITC divergente")
    caminhos_itc = {n: RAIZ / e["arquivo"] for n, e in planos[ITC]["alns"]["entradas"].items()}
    ler_referencias(RAIZ / REFERENCIAS_ITC, caminhos_itc)
    if args.etapa == "conferir" and platform.node().casefold() != "vixnbk235659":
        print("Matriz conferida. O ambiente, o compilador e a revisão serão conferidos na VIX.")
        return 0
    atual = ambiente_vix(RAIZ, {"maquina": "VIXNBK235659"})
    codigo = identificar(RAIZ)
    if args.etapa == "conferir":
        if shutil.which("g++") is None:
            raise ValueError("Inclua g++ no PATH para o validador ITC")
        verificar_api(preparar=False, congelada=False)
        print(f"Revisão {codigo['commit']} conferida. Use executar em uma janela dedicada.")
    else:
        executar(RAIZ, planos, tarefas, codigo, atual)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
