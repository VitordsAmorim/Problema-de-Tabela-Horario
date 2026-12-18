"""Matriz ALNS × BRKGA na VIX, com tentativas e registros dos executores canônicos."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.referencia_institucional import COMPONENTES

from .artefatos import assinatura_modelo_compativel, carregar_inicial, restaurar_solucao
from .catalogo import registrar_campanha, registrar_tarefa
from .comparacao import campanha
from .comparacao.analise import estatisticas, eventos
from .comparacao.estatistica import comparar_blocos
from .comparacao.protocolo import caminho, conferir_fontes, identidade, nome_seguro, tarefas
from .persistencia import escrever_atomico, sha256_bytes, travar_diretorio

METODOS = ("alns", "brkga")


def _pasta_metodo(raiz: Path, plano: dict) -> Path:
    return raiz / "outputs/ufes" / plano["metodo"] / "campanhas" / nome_seguro(plano["nome"])


def _ordem(planos: dict) -> list[tuple[str, dict]]:
    """Cada instância tem dez sementes com ALNS primeiro e dez com BRKGA primeiro."""
    alns, brkga = (planos[m] for m in METODOS)
    for campo in ("instancias", "sementes", "entradas", "particoes", "tempo_total_s"):
        if alns[campo] != brkga[campo]:
            raise ValueError(f"Os dois métodos exigem o mesmo campo {campo}")
    por_metodo = {}
    for metodo in METODOS:
        plano = planos[metodo]
        if plano["metodo"] != metodo or plano["parallel"] != 1 or len(plano["configuracoes"]) != 1:
            raise ValueError("Cada método exige uma configuração e execução sequencial")
        por_metodo[metodo] = {(t["seed"], t["instancia"]): t for t in tarefas(plano)}
    ordem = []
    for i, seed in enumerate(alns["sementes"]):
        for j, nome in enumerate(alns["instancias"]):
            primeiro, segundo = METODOS if (i + j) % 2 == 0 else METODOS[::-1]
            for metodo in (primeiro, segundo):
                ordem.append((metodo, por_metodo[metodo][seed, nome]))
    return ordem


def _manifesto_metodo(raiz: Path, manifesto: dict, plano: dict) -> dict:
    fontes = dict(plano.get("fontes_auxiliares_sha256", {}))
    for nome in ("config/ufes/pesos_soft.toml", "config/ufes/protocolo.toml"):
        fontes[nome] = sha256_bytes((raiz / nome).read_bytes())
    for entrada in plano["entradas"].values():
        fontes[entrada["arquivo"]] = entrada["instancia_sha256"]
        fontes[entrada["inicial"]] = entrada["inicial_sha256"]
        for campo in ("manifesto", "medicao_construcao"):
            if campo in entrada:
                nome = entrada[campo]
                fontes[nome] = sha256_bytes(caminho(raiz, nome).read_bytes())
    conferir_fontes(fontes, raiz)
    m = {"versao": 1, "plano": plano, "tarefas": tarefas(plano),
         "comparacao_sha256": manifesto["sha256"], "entradas_sha256": fontes,
         "codigo": manifesto["codigo"], "ambiente": manifesto["ambiente"],
         "preservado": manifesto["codigo"]["tipo"] == "revisao_git"}
    return {**m, "sha256": identidade(m)}


def _congelar(arquivo: Path, conteudo: dict) -> None:
    if arquivo.is_file():
        if campanha.ler(arquivo) != conteudo:
            raise ValueError(f"Retomada exige o plano original em {arquivo}")
    else:
        campanha.gravar(arquivo, conteudo)


def executar_campanha(raiz: Path, pasta: Path, manifesto: dict) -> dict:
    """Alterna buscas sequenciais e retoma somente tarefas com recibo íntegro."""
    planos = manifesto["planos"]
    ordem = _ordem(planos)
    with travar_diretorio(pasta / "coordenador"):
        manifestos = {}
        for metodo in METODOS:
            plano = planos[metodo]
            base = _pasta_metodo(raiz, plano)
            m = _manifesto_metodo(raiz, manifesto, plano)
            _congelar(base / "manifesto.json", m)
            catalogo = registrar_campanha(
                base, algoritmo=metodo, finalidade="desempenho", tarefas=m["tarefas"],
                metadados={"manifesto_sha256": m["sha256"]},
            )
            if not (base / "estado.json").exists():
                # Uma queda pode separar a publicação do catálogo e a do estado.
                # O laço abaixo recupera o estado de cada tarefa pelos recibos.
                campanha.gravar(base / "estado.json", {
                    "versao": 1, "campanha_id": catalogo["id"], "estado": "em_andamento",
                    "atualizado_em": datetime.now(timezone.utc).isoformat(), "tarefas": {},
                })
            manifestos[metodo] = m
        recibo_ordem = pasta / "execucao_pareada.json"
        if not recibo_ordem.exists() and any(
            next((_pasta_metodo(raiz, p) / "tentativas").glob("*/*/conclusao.json"), None)
            for p in planos.values()
        ):
            raise ValueError("Há resultados anteriores ao recibo da ordem da campanha")
        _congelar(recibo_ordem, {
            "manifesto_sha256": manifesto["sha256"],
            "ordem": [{"metodo": metodo, **tarefa} for metodo, tarefa in ordem],
        })
        for indice, (metodo, tarefa) in enumerate(ordem, 1):
            base = _pasta_metodo(raiz, planos[metodo])
            sha = manifestos[metodo]["sha256"]
            tid = tarefa["id"]
            resultado = campanha.resultado_tarefa(base, tarefa, sha)
            if resultado is None:
                registrar_tarefa(base, tid, estado="em_execucao", valido=False)
                print(f"{indice}/{len(ordem)} {metodo} {tid}", flush=True)
                try:
                    campanha.worker(base, tid)
                    resultado = campanha.resultado_tarefa(base, tarefa, sha)
                    if resultado is None:
                        raise RuntimeError(f"Tarefa sem recibo: {tid}")
                except (Exception, KeyboardInterrupt) as exc:
                    estado = "interrompida" if isinstance(exc, KeyboardInterrupt) else "falhou"
                    registrar_tarefa(base, tid, estado=estado, valido=False, motivo=str(exc))
                    raise
            obs = resultado["observacao"]
            registrar_tarefa(base, tid, valido=True, factivel=obs["factivel"], fo=obs["fo"])
        return resumir_campanha(raiz, pasta, manifesto, consolidar=True)


def _reavaliar(registro: dict, contexto, professores_fixos: dict) -> None:
    final = registro["depois"]
    if final is None:
        if registro["tipo"] != "execucao_brkga":
            raise ValueError("Grade final ALNS ausente")
        return
    sol = restaurar_solucao(final["solucao"], contexto)
    atual = contexto.avaliador.avaliar(sol)
    if (not atual.hard_ok or sol.professores_fixos != professores_fixos
            or any(getattr(atual, c) != final["avaliacao"][c]
                   for c in ("hard_ok", "objetivo", "soft_penalidades", "soft_custos"))):
        raise ValueError("A grade diverge das fixações ou da avaliação canônica UFES")


def _csv(path: Path, linhas: list[dict]) -> None:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(linhas[0]))
    writer.writeheader()
    writer.writerows(linhas)
    escrever_atomico(path, buffer.getvalue().encode("utf-8-sig"))


def _manual(raiz: Path, plano: dict) -> tuple[dict, str | None]:
    arq = raiz / "outputs/ufes/referencia_ufes/resultados/manifesto.json"
    if not arq.is_file():
        return {}, None
    manual = campanha.ler(arq)
    if (not assinatura_modelo_compativel(manual["assinatura_modelo"])
            or sha256_bytes((raiz / "config/ufes/pesos_soft.toml").read_bytes())
            != manual["pesos"]["sha256"]):
        return {}, None
    valores = {}
    for nome, entrada in plano["entradas"].items():
        fontes = manual["geracao"].get(nome, {}).get("entradas", {})
        av = manual["avaliacao"].get(nome, {})
        if av.get("hard_ok") and fontes.get(entrada["arquivo"]) == entrada["instancia_sha256"]:
            valores[nome] = av["fo"]
    return valores, sha256_bytes(arq.read_bytes())


def _comparacao(grupos: list[dict], instancias: list[str]) -> dict:
    """Compara médias por instância somente quando ambos completaram todos os pares."""
    por_grupo = {(g["metodo"], g["instancia"]): g for g in grupos}
    faltantes = [n for n in instancias if any(
        por_grupo[m, n]["factiveis"] < por_grupo[m, n]["execucoes"] for m in METODOS
    )]
    if faltantes or len(instancias) < 2:
        return {"instancias": instancias, "com_ausencia_de_fo": faltantes,
                "motivo": "Exigem-se duas ou mais instâncias e todos os pares factíveis no grupo"}
    medias = {m: [por_grupo[m, n]["media"] for n in instancias] for m in METODOS}
    return {"instancias": instancias, **comparar_blocos(medias)}


def _consolidar(raiz: Path, pasta: Path, manifesto: dict, contagem: dict) -> dict:
    linhas, grupos = [], []
    planos = manifesto["planos"]
    referencias = {}
    manual, manual_sha = _manual(raiz, planos["alns"])
    for metodo in METODOS:
        p = planos[metodo]
        base = _pasta_metodo(raiz, p)
        m = _manifesto_metodo(raiz, manifesto, p)
        if m != campanha.ler(base / "manifesto.json"):
            raise ValueError("As fontes divergem do manifesto da coleta")
        for t in m["tarefas"]:
            res = campanha.resultado_tarefa(base, t, m["sha256"])
            if res is None:
                raise ValueError(f"Matriz incompleta: {metodo} {t['id']}")
            nome = t["instancia"]
            entrada = p["entradas"][nome]
            if nome not in referencias:
                instancia = caminho(raiz, entrada["arquivo"])
                ctx = montar_contexto(instancia)
                inicial, _ = carregar_inicial(
                    caminho(raiz, entrada["inicial"]), instancia, ctx,
                    seed_esperada=entrada["seed_construcao"],
                    sha256_esperado=entrada["inicial_sha256"], manifesto_obrigatorio=True,
                )
                referencias[nome] = ctx, inicial.professores_fixos
            registro, obs = res["registro"], res["observacao"]
            ref_sha = (registro["construcao"]["arquivo_sha256"] if metodo == "alns"
                       else registro["entrada"]["referencia_fixas"]["sha256"])
            if (registro["instancia_sha256"] != entrada["instancia_sha256"]
                    or ref_sha != entrada["inicial_sha256"]
                    or registro[f"seed_{metodo}"] != t["seed"]
                    or registro["run_id"] != t["id"] or obs["limite_s"] != p["tempo_total_s"]):
                raise ValueError("Identidade ou orçamento do registro diferem da tarefa")
            _reavaliar(registro, *referencias[nome])
            linha = {
                "metodo": metodo, "instancia": nome, "semente": t["seed"],
                "configuracao": t["configuracao"],
                "particao": "treino" if nome in p["particoes"]["treino"] else "avaliacao_final",
                "reservada_exposta_na_selecao_alns": nome in p.get("exposicao_sintonia_alns", []),
                "factivel": obs["factivel"], "fo": obs["fo"], "tempo_total_s": obs["tempo"],
                "motivo_parada": registro["orcamento"]["motivo_parada"],
                "registro": Path(res["path"]).relative_to(raiz).as_posix(),
                "registro_sha256": identidade(registro),
            }
            evs = eventos(registro)
            for fracao in (0.25, 0.5, 0.75, 1):
                marco = p["tempo_total_s"] * fracao
                linha[f"fo_ate_{marco:g}s"] = min(
                    (fo for tempo, fo, _ in evs if 0 <= tempo <= marco), default=None,
                )
            linha.update({c: (obs["componentes"] or {}).get(c) for c in COMPONENTES})
            linhas.append(linha)
        for nome in p["instancias"]:
            amostra = [r for r in linhas if r["instancia"] == nome and r["metodo"] == metodo]
            stats = estatisticas([r["fo"] for r in amostra if r["factivel"]])
            grupo = {
                "metodo": metodo, "instancia": nome, "particao": amostra[0]["particao"],
                "reservada_exposta_na_selecao_alns": nome in p.get("exposicao_sintonia_alns", []),
                "execucoes": len(amostra), "factiveis": stats["n"],
                "taxa_factivel": stats["n"] / len(amostra),
                **{k: stats[k] for k in ("media", "mediana", "desvio", "melhor", "pior")},
                "tempo_total_medio_s": mean(r["tempo_total_s"] for r in amostra),
                "fo_manual": manual.get(nome), "gap_manual_melhor_pct": None,
            }
            if manual.get(nome, 0) > 0 and stats["melhor"] is not None:
                grupo["gap_manual_melhor_pct"] = 100 * (stats["melhor"] / manual[nome] - 1)
            grupos.append(grupo)
        factiveis = sum(g["factiveis"] for g in grupos if g["metodo"] == metodo)
        if factiveis != contagem["por_metodo"][metodo]["factiveis"]:
            raise ValueError("A factibilidade dos recibos diverge dos registros canônicos")
    reservadas = planos["alns"]["particoes"]["avaliacao_final"]
    expostas = planos["alns"].get("exposicao_sintonia_alns", [])
    resumo = {
        **contagem, "grupos": grupos, "manifesto_manual_sha256": manual_sha,
        "independencia_teste": planos["alns"].get("independencia_teste", "nao_declarada"),
        "comparacao_reservadas": _comparacao(grupos, reservadas),
        "sensibilidade_sem_expostas": _comparacao(
            grupos, [n for n in reservadas if n not in expostas]
        ),
    }
    _csv(pasta / "execucoes.csv", linhas)
    _csv(pasta / "resumo.csv", grupos)
    campanha.gravar(pasta / "resumo.json", resumo)
    return resumo


def resumir_campanha(raiz: Path, pasta: Path, manifesto: dict, *, consolidar: bool = False) -> dict:
    """O status consulta recibos pequenos; a consolidação reabre e valida cada grade."""
    por_metodo = {}
    for metodo in METODOS:
        p = manifesto["planos"][metodo]
        base = _pasta_metodo(raiz, p)
        previstas = len(p["sementes"]) * len(p["instancias"])
        concluidas = factiveis = 0
        if (base / "manifesto.json").exists():
            m = campanha.ler(base / "manifesto.json")
            if (m["comparacao_sha256"] != manifesto["sha256"]
                    or m["sha256"] != identidade({k: v for k, v in m.items() if k != "sha256"})):
                raise ValueError("Manifesto do método diverge da comparação")
            for t in m["tarefas"]:
                provas = list((base / "tentativas" / t["id"]).glob("*/conclusao.json"))
                if not provas:
                    continue
                if len(provas) > 1:
                    raise ValueError(f"Mais de uma conclusão para {t['id']}")
                prova = campanha.ler(provas[0])
                if prova["manifesto_sha256"] != m["sha256"] or prova["tarefa"] != t:
                    raise ValueError("Recibo pertence a outra campanha ou tarefa")
                concluidas += 1
                factiveis += int(prova["observacao"]["factivel"])
        por_metodo[metodo] = {"previstas": previstas, "concluidas": concluidas,
                              "pendentes": previstas - concluidas, "factiveis": factiveis}
    resumo = {k: sum(grupo[k] for grupo in por_metodo.values()) for k in por_metodo["alns"]}
    resumo.update(manifesto_sha256=manifesto["sha256"], por_metodo=por_metodo)
    if consolidar:
        if resumo["pendentes"]:
            raise ValueError(f"Matriz incompleta: {resumo['pendentes']} tarefas pendentes")
        return _consolidar(raiz, pasta, manifesto, resumo)
    return resumo
