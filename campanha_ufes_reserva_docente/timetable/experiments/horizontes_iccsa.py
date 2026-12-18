"""Estudo pareado do horizonte térmico da elite ALNS no treino UFES da VIX."""

import argparse
import json
import math
import os
import platform
import subprocess
import sys
from copy import deepcopy
from functools import partial
from pathlib import Path
from statistics import median

from .artefatos import sha256_arquivo
from .comparacao.campanha import gravar, ler
from .comparacao.protocolo import caminho, conferir_fontes, identidade
from .comparacao_vix_24h import ambiente_vix
from .execucao_dedicada import VARIAVEL_JOB, impedir_suspensao, proteger_processos, vincular_worker
from .irace_sequencia import THREADS, congelar
from .irace_vix import etapa_preservada, inventario
from .perfil_vix_24h import PERFIL_HORIZONTES, auditar_sementes, carregar_perfil
from .persistencia import travar_diretorio
from .pilotos_iccsa import RAIZ, _medir, fila, pasta_braco
from .referencias_vix_24h import preparar_referencias
from .resumo_pilotos_iccsa import MARCOS, trajetoria
from .revisoes import identificar


def pasta_estudo(raiz: Path) -> Path:
    return raiz / "outputs/ufes/alns/campanhas/horizontes_iccsa_vix"


def planos_estudo(config: dict, piloto: dict, perfil: dict) -> dict:
    base = piloto["planos"]["ufes"]["alns"]
    sementes = config["sementes"]
    if (config["nome"] != "horizontes_iccsa_vix" or config["tempo_total_s"] != 480
            or config["horizontes"] != [4757, 9514] or config["ganho_minimo_pct"] != 5
            or config["minimo_instancias_com_ganho"] != 2
            or len(sementes) != 3 or len(set(sementes)) != 3
            or any(type(s) is not int or not 0 < s < 2**32 for s in sementes)
            or set(sementes) & set(base["sementes"] + perfil["sementes"])):
        raise ValueError("Configuração do estudo térmico incompatível com a matriz registrada")
    if (base["instancias"] != perfil["particoes"]["treino"] or len(base["instancias"]) != 6
            or base["horizonte_resfriamento_iteracoes"] != config["horizontes"][0]
            or base["tempo_total_s"] != 480 or base["parallel"] != 1
            or base["configuracoes"] != [perfil["configuracoes"]["alns"]]
            or base["origem"] != perfil["origens"]["alns"]
            or base["espaco_parametros"] != "alns_ufes_11"
            or piloto["ambiente"]["maquina"].casefold() != "vixnbk235659"):
        raise ValueError("O estudo exige a elite, as seis instâncias e o piloto de treino da VIX")
    planos = {}
    for h in config["horizontes"]:
        p = deepcopy(base)
        p.update(nome=config["nome"], sementes=sementes, horizonte_resfriamento_iteracoes=h)
        planos[f"h{h}"] = p
    return planos


def _origem(raiz: Path) -> tuple[dict, dict, dict]:
    config = ler(raiz / PERFIL_HORIZONTES)
    origem = pasta_braco(raiz, "ufes", "alns") / "manifesto.json"
    if sha256_arquivo(origem) != config["manifesto_piloto_sha256"]:
        raise ValueError("Hash do manifesto original dos pilotos divergente")
    piloto = ler(origem)
    return config, piloto, planos_estudo(config, piloto, carregar_perfil(raiz))


def resumir(config: dict, planos: dict, medicoes: list[dict]) -> dict:
    """Aplica a regra registrada à matriz completa e expõe os pares e os marcos."""
    tarefas = fila({"ufes": planos})
    if len(medicoes) != len(tarefas):
        raise ValueError("Matriz térmica incompleta")
    marcos, pares = [], {}
    for t, m in zip(tarefas, medicoes, strict=True):
        p = planos[t["braco"]]
        h = p["horizonte_resfriamento_iteracoes"]
        esperado = {k: t[k] for k in ("id", "problema", "braco", "instancia", "metodo",
                                        "seed", "parallel", "limite_s")}
        termico = m["cronograma_efetivo"]
        if (any(m[k] != v for k, v in esperado.items()) or m["configuracao"] != t["cfg"]["id"]
                or termico["horizonte_iteracoes"] != h or termico["parametrizacao"] != "absoluta"
                or any(termico[k] != t["cfg"]["parametros"][k]
                       for k in ("temperatura_inicial", "temperatura_minima"))):
            raise ValueError(f"Medição fora da ordem, da configuração ou do horizonte: {t['id']}")
        curva = trajetoria(m)
        fo = curva[480]
        if (m["fo"] != fo or m["factivel"] != (fo is not None)
                or fo is not None and (not math.isfinite(fo) or fo < 0)):
            raise ValueError("A FO no prazo diverge da trajetória ou da factibilidade")
        pares.setdefault((m["instancia"], m["seed"]), {})[h] = fo
        marcos.append({**esperado, "horizonte": h, "factivel": m["factivel"],
                       **{f"fo_{n}s": curva[n] for n in MARCOS},
                       "primeiro_piso": m["primeiro_piso"], "iteracoes": m["passos"],
                       "registro": m["registro"], "registro_sha256": m["registro_sha256"]})

    base, longo = config["horizontes"]
    blocos, individuais = [], []
    for nome in planos[f"h{base}"]["instancias"]:
        ganhos = []
        for s in config["sementes"]:
            antes, depois = (pares[nome, s][h] for h in (base, longo))
            absoluto = antes - depois if None not in (antes, depois) else None
            ganho = 100 * absoluto / antes if absoluto is not None and antes > 0 else None
            if ganho is not None:
                ganhos.append(ganho)
            individuais.append({"instancia": nome, "seed": s, "fo_base": antes, "fo_longo": depois,
                                "ganho_fo": absoluto, "ganho_pct": ganho})
        blocos.append({"instancia": nome, "pares_com_percentual": len(ganhos),
                       "mediana_ganho_pct": median(ganhos) if len(ganhos) == 3 else None})

    medianas = [b["mediana_ganho_pct"] for b in blocos if b["mediana_ganho_pct"] is not None]
    global_pct = median(medianas) if len(medianas) == 6 else None
    atingiram = sum(v >= config["ganho_minimo_pct"] for v in medianas)
    adotar = (global_pct is not None and global_pct > 0
              and atingiram >= config["minimo_instancias_com_ganho"])
    return {"horizonte_selecionado": longo if adotar else base,
            "mediana_das_medianas_pct": global_pct, "instancias_com_ganho_minimo": atingiram,
            "factiveis_por_horizonte": {str(h): sum(p[h] is not None for p in pares.values())
                                        for h in (base, longo)},
            "marcos": marcos, "pares": individuais, "por_instancia": blocos}


def _medir_worker(raiz: Path, pasta: Path) -> None:
    """Cada busca inicia um processo novo, como no piloto."""
    if not os.environ.get(VARIAVEL_JOB):
        raise ValueError("Worker térmico exige o coordenador dedicado")
    vincular_worker()
    pasta = pasta.resolve()
    manifesto = ler(pasta_estudo(raiz) / "manifesto.json")
    pedido = ler(pasta / "pedido.json")
    t = pedido["tarefa"]
    tarefas = pasta_estudo(raiz) / "tarefas"
    if (not pasta.name.isdigit() or pasta.parent != tarefas / t["id"]
            or t not in manifesto["ordem"] or (tarefas / f"{t['id']}.json").exists()
            or {p.name for p in pasta.iterdir()} != {"pedido.json", "busca.log"}
            or pedido != _pedido(manifesto, t) or identificar(raiz) != manifesto["codigo"]
            or ambiente_vix(raiz, {"maquina": "VIXNBK235659"}) != manifesto["ambiente"]):
        raise ValueError("Tentativa divergente da fila congelada do estudo térmico")
    m = _medir(raiz, pedido, pasta)
    if m["factivel"] and m["componentes"] is None:
        raise ValueError("A melhor FO no prazo diverge da grade certificada")
    gravar(pasta / "medicao.json", m)


def _buscar(raiz: Path, pedido: dict, pasta: Path) -> dict:
    gravar(pasta / "pedido.json", pedido)
    with (pasta / "busca.log").open("xb") as log:
        subprocess.run(
            [sys.executable, "-B", "-u", "-m", "timetable.experiments.horizontes_iccsa",
             "worker", str(pasta)], cwd=raiz, stdout=log, stderr=subprocess.STDOUT, check=True,
        )
    return ler(pasta / "medicao.json")


def _consolidar(raiz: Path, manifesto: dict, config: dict) -> dict:
    pasta = pasta_estudo(raiz)
    medidas = []
    for t in manifesto["ordem"]:
        base = pasta / "tarefas"
        recibo = ler(base / f"{t['id']}.json")
        tentativa = caminho(base, recibo["pasta"])
        if (tentativa.parent != base / t["id"] or not tentativa.name.isdigit()
                or inventario(tentativa) != recibo["arquivos"]):
            raise ValueError(f"Tentativa ou artefatos divergentes na tarefa {t['id']}")
        m = ler(tentativa / "medicao.json")
        prova = ler(tentativa / "validacao.json")
        pedido = _pedido(manifesto, t)
        if (ler(tentativa / "pedido.json") != pedido or recibo["resultado"] != m
                or prova["registro_sha256"] != m["registro_sha256"]
                or prova["registro"] != m["registro"]
                or m["factivel"] and prova["status_validacao"] != "certificada"):
            raise ValueError(f"Recibo ou validação da medição divergente na tarefa {t['id']}")
        medidas.append(m)
    return {**resumir(config, manifesto["planos"], medidas),
            "codigo": manifesto["codigo"], "sementes": config["sementes"],
            "manifesto_sha256": sha256_arquivo(pasta / "manifesto.json"),
            "manifesto_piloto_sha256": config["manifesto_piloto_sha256"]}


def _pedido(manifesto: dict, t: dict) -> dict:
    return {"tarefa": t, "plano": manifesto["planos"][t["braco"]], "codigo": manifesto["codigo"],
            "validador": manifesto["validador"]}


def conferir_resultado(raiz: Path, codigo: dict) -> dict:
    """Reconstrói a decisão a partir dos recibos verificados no checkout da campanha."""
    pasta = pasta_estudo(raiz)
    config, piloto, planos = _origem(raiz)
    manifesto = ler(pasta / "manifesto.json")
    conferir_fontes(manifesto["fontes_sha256"], raiz)
    if (manifesto["codigo"] != codigo or manifesto["codigo_piloto"] != piloto["codigo"]
            or manifesto["config"] != config or manifesto["ordem"] != fila({"ufes": planos})):
        raise ValueError("Revisão, protocolo ou matriz divergentes no estudo térmico")
    from .referencias_vix_24h import entradas_preparadas

    treino = planos["h4757"]["instancias"]
    entradas = entradas_preparadas(raiz, pasta / "referencias", instancias=treino)
    for p in planos.values():
        p["entradas"] = entradas
    if planos != manifesto["planos"]:
        raise ValueError("Os planos do estudo térmico divergem do treino, das iniciais ou da elite")
    resumo = _consolidar(raiz, manifesto, config)
    if resumo != ler(pasta / "resumo_horizontes.json"):
        raise ValueError("Resultado do estudo térmico diverge das medições certificadas")
    return resumo


def executar(raiz: Path) -> dict:
    from .compatibilidade_pilotos_iccsa import conferir_codigo_piloto

    config, piloto, planos = _origem(raiz)
    codigo = identificar(raiz)
    conferir_codigo_piloto(raiz, piloto["codigo"], codigo)
    ambiente = ambiente_vix(raiz, {"maquina": "VIXNBK235659"})
    if ambiente != piloto["ambiente"]:
        raise ValueError("Ambiente da VIX divergente do piloto")
    pasta = pasta_estudo(raiz)
    with travar_diretorio(pasta / "coordenador"), impedir_suspensao():
        proteger_processos()
        auditoria = pasta / "auditoria_vix.json"
        if not auditoria.exists():
            gravar(auditoria, auditar_sementes(raiz, config))
        for prova in (ler(auditoria), config["auditoria_brisingr"]):
            if prova["colisoes"] != 0 or prova["sementes_sha256"] != identidade(config["sementes"]):
                raise ValueError("Auditoria de sementes divergente no estudo térmico")
        treino = planos["h4757"]["instancias"]
        entradas = preparar_referencias(raiz, pasta / "referencias", instancias=treino)
        custos = ler(pasta / "referencias/medicao_construcao.json")["custos_s"]
        if any(not 0 < custos[n] < config["tempo_total_s"] for n in treino):
            raise ValueError("Custo da inicial incompatível com o prazo do estudo térmico")
        for p in planos.values():
            p["entradas"] = entradas
        ordem = fila({"ufes": planos})
        fontes = {PERFIL_HORIZONTES, "config/ufes/pesos_soft.toml",
                  auditoria.relative_to(raiz).as_posix()}
        for e in entradas.values():
            fontes.update(e[k] for k in ("arquivo", "inicial", "manifesto", "medicao_construcao"))
        manifesto = {"config": config, "codigo": codigo, "codigo_piloto": piloto["codigo"],
                     "ambiente": ambiente, "ordem": ordem, "planos": planos,
                     "validador": piloto["validador"],
                     "fontes_sha256": {f: sha256_arquivo(raiz / f) for f in sorted(fontes)}}
        congelar(pasta / "manifesto.json", manifesto)
        for t in ordem:
            acao = partial(_buscar, raiz, _pedido(manifesto, t))
            etapa_preservada(pasta / "tarefas", t["id"], acao)
        conferir_fontes(manifesto["fontes_sha256"], raiz)
        if identificar(raiz) != codigo:
            raise ValueError("A revisão mudou durante o estudo térmico")
        resumo = _consolidar(raiz, manifesto, config)
        congelar(pasta / "resumo_horizontes.json", resumo)
        return resumo


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=("conferir", "auditar-sementes", "executar",
                                          "status", "worker"))
    parser.add_argument("tentativa", type=Path, nargs="?")
    args = parser.parse_args(argv)
    if args.etapa == "worker":
        if args.tentativa is None:
            parser.error("Worker requer a pasta da tentativa")
        _medir_worker(RAIZ, args.tentativa)
        return 0
    if args.etapa == "auditar-sementes":
        config = ler(RAIZ / PERFIL_HORIZONTES)
        prova = auditar_sementes(RAIZ, config)
        print(json.dumps({"maquina": platform.node(), **prova}, indent=2, ensure_ascii=False))
        return 0
    if args.etapa == "executar":
        ambiente = {"PYTHONHASHSEED": "0", "PYTHONUTF8": "1", **dict.fromkeys(THREADS, "1")}
        if any(os.environ.get(k) != v for k, v in ambiente.items()):
            return subprocess.call(
                [sys.executable, "-B", "-u", "-m", "timetable.experiments.horizontes_iccsa",
                 "executar"], cwd=RAIZ, env={**os.environ, **ambiente},
            )
        resumo = executar(RAIZ)
        print(f"Horizonte selecionado no treino: {resumo['horizonte_selecionado']}")
    else:
        _, _, planos = _origem(RAIZ)
        tarefas = fila({"ufes": planos})
        pasta = pasta_estudo(RAIZ) / "tarefas"
        feitos = sum((pasta / f"{t['id']}.json").exists() for t in tarefas)
        print(f"{len(tarefas)} buscas de 480 s, {feitos} recibos publicados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
