"""Análise pareada do piloto dos motores, sem iniciar buscas."""

from __future__ import annotations

import statistics as st
from pathlib import Path

from timetable.experiments import chaves_brkga_analise as comum
from timetable.experiments.lote_ufes import csv_atomico
from timetable.experiments.motores_brkga import MOTORES, TIPO
from timetable.experiments.persistencia import escrever_atomico, serializar_json, sha256_bytes
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.experiments.selecao_resumo import estatisticas


def selecionar_pares(registros: list[dict], plano: dict) -> tuple[list[dict], dict]:
    for r in registros:
        motor = r["configuracao"].get("motor_brkga", {"nome": "python"})
        if motor["nome"] != r["protocolo"]["variante"]:
            raise ValueError("Motor registrado diverge da tarefa")
        if motor["nome"] == "api_cpp" and motor.get("compilacao") != plano["compilacao_api"]:
            raise ValueError("Compilação nativa diverge do plano")
        if r["entrada"]["decodificador"]["versao"] != "ufes_prioridades_mrv_rcl_v1":
            raise ValueError("O piloto exige o mesmo decodificador de duas chaves")
        if r["protocolo"].get("maquina") != plano["ambiente"]["maquina"]:
            raise ValueError("Máquina diverge do plano")
    return comum.selecionar_pares(registros, plano, variantes=MOTORES, tipo=TIPO)


def resumir_registros(registros: list[dict], plano: dict) -> dict:
    selecionados, diagnostico = selecionar_pares(registros, plano)
    execucoes, marcos, eventos, alvos = [], [], [], []
    for registro in selecionados:
        linha, curva = comum.observacao(registro, plano)
        execucoes.append(linha)
        chave = {k: linha[k] for k in ("instancia", "seed", "variante", "par_id")}
        eventos.extend({**chave, **e} for e in curva)
        for marco in plano["marcos_s"]:
            anteriores = [e for e in curva if e["tempo_s"] <= marco]
            marcos.append({**chave, "marco_s": marco, "factivel": bool(anteriores),
                           "fo": anteriores[-1]["fo"] if anteriores else None})
        for relativo in plano["alvos_relativos"]:
            alvo = plano["instancias"][linha["instancia"]]["fo_referencia"] * relativo
            atingiu = next((e for e in curva if e["fo"] <= alvo
                           and e["tempo_s"] <= plano["limite_total_s"]), None)
            alvos.append({**chave, "alvo_relativo": relativo, "alvo_fo": alvo,
                          "atingiu": atingiu is not None,
                          "tempo_s": atingiu["tempo_s"] if atingiu else None,
                          "tempo_limitado_s": atingiu["tempo_s"] if atingiu
                          else plano["limite_total_s"]})
    grupos, comparacoes, pares = [], [], []
    for nome in plano["instancias"]:
        locais = [r for r in execucoes if r["instancia"] == nome]
        for motor in MOTORES:
            rs = [r for r in locais if r["variante"] == motor]
            grupos.append({
                "instancia": nome, "motor": motor, "concluidas_em_pares": len(rs),
                "factiveis": sum(r["factivel"] for r in rs),
                "taxa_factivel": st.mean(r["factivel"] for r in rs) if rs else None,
                **{f"fo_condicional_{k}": v for k, v in
                   estatisticas([r["fo"] for r in rs if r["factivel"]]).items()},
                **{"avaliacoes_por_s_" + {"melhor": "minimo", "pior": "maximo"}.get(k, k): v
                   for k, v in
                   estatisticas([r["avaliacoes_por_s"] for r in rs]).items()},
            })
        por_par = {r["par_id"]: {} for r in locais}
        for r in locais:
            por_par[r["par_id"]][r["variante"]] = r
        completos = [(p["python"], p["api_cpp"]) for p in por_par.values()]
        difs, vazao = [], []
        for py, api in completos:
            ambos = py["factivel"] and api["factivel"]
            delta = api["fo"] - py["fo"] if ambos else None
            if ambos:
                difs.append(delta)
            vazao.append(api["avaliacoes_por_s"] - py["avaliacoes_por_s"])
            pares.append({"instancia": nome, "seed": py["seed"], "par_id": py["par_id"],
                          "ambos_factiveis": ambos, "fo_python": py["fo"], "fo_api": api["fo"],
                          "delta_fo_api_menos_python": delta,
                          "razao_vazao_api_python": api["avaliacoes_por_s"]
                          / py["avaliacoes_por_s"] if py["avaliacoes_por_s"] else None})
        cfg = plano["estatistica"]
        intervalo = comum.intervalo_media(difs, cfg["bootstrap_replicas"], cfg["seed_bootstrap"])
        completo = diagnostico["completo"]
        comparacoes.append({
            "instancia": nome, "pares": len(completos), "ambos_factiveis": len(difs),
            "so_python_factivel": sum(a["factivel"] and not b["factivel"] for a, b in completos),
            "so_api_factivel": sum(b["factivel"] and not a["factivel"] for a, b in completos),
            "nenhum_factivel": sum(not a["factivel"] and not b["factivel"] for a, b in completos),
            "api_melhor": sum(d < 0 for d in difs), "python_melhor": sum(d > 0 for d in difs),
            "empates": sum(d == 0 for d in difs),
            **{f"delta_fo_{k}": v for k, v in estatisticas(difs).items()},
            "ic95_media_delta_inferior": intervalo[0] if completo and intervalo else None,
            "ic95_media_delta_superior": intervalo[1] if completo and intervalo else None,
            "p_fo": comum.wilcoxon_exato(difs) if completo else None,
            "p_vazao": comum.wilcoxon_exato(vazao) if completo else None,
            "p_factibilidade": comum.sinais_exato(
                [int(b["factivel"]) - int(a["factivel"]) for a, b in completos]
            ) if completo else None,
        })
    for familia in ("fo", "vazao", "factibilidade"):
        corrigidos = comum.holm([r[f"p_{familia}"] for r in comparacoes])
        for linha, p in zip(comparacoes, corrigidos, strict=True):
            linha[f"p_{familia}_holm"] = p
    return {**diagnostico, "plano_sha256": sha256_bytes(serializar_json(plano)),
            "execucoes": execucoes, "grupos": grupos, "pares": pares, "comparacoes": comparacoes,
            "marcos": marcos, "eventos": eventos, "alvos": alvos,
            "interpretacao": [
                "Piloto exploratório em quatro instâncias de treino; não é avaliação final.",
                "Delta FO = API menos Python: negativo favorece a API. Apenas pares factíveis.",
                "FO condicional não substitui taxa de factibilidade; pendentes não são falhas.",
                "Vazão = avaliações concluídas / tempo total observado, inclusive overhead final.",
                "Wilcoxon bilateral exato, postos médios, zeros removidos; requer simetria sob H0.",
                "Holm nas quatro instâncias, por família; FO primária, "
                "vazão e factibilidade apoio.",
                "Factibilidade: McNemar exato. IC95 bootstrap de pares "
                "não simultâneo, condicional.",
                "Testes e IC só após a matriz completa; não parar por significância.",
                "Mesma semente identifica um bloco; os RNGs não produzem a mesma trajetória.",
                "Ausência de significância não prova equivalência; sementes não são instâncias.",
            ]}


def resumir(pasta: Path, plano: dict) -> dict:
    registros = [ler_registro(p) for p in listar_registros(pasta / "resultados")]
    resultado = resumir_registros(registros, plano)
    destino = pasta / "analise"
    for nome in ("execucoes", "grupos", "pares", "comparacoes", "marcos", "eventos", "alvos"):
        if resultado[nome]:
            csv_atomico(destino / f"{nome}.csv", resultado[nome])
        else:
            escrever_atomico(destino / f"{nome}.csv", b"")
    escrever_atomico(destino / "resumo.json", serializar_json(resultado))
    return resultado
