"""Worker: importa exclusivamente o pacote congelado da campanha selecionada."""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import platform
import random
import sys
import time
from dataclasses import asdict
from pathlib import Path


def main() -> None:
    """Reproduz a grade usando exclusivamente as fontes congeladas da campanha escolhida."""
    tarefa = json.loads(sys.stdin.read())
    campanha = Path(tarefa["campanha"])
    fontes = Path(tarefa.get("fontes", campanha / "fontes"))
    sys.path.insert(0, str(fontes))
    import timetable

    if not Path(timetable.__file__).resolve().is_relative_to(fontes.resolve()):
        raise ValueError("O worker não importou o pacote congelado.")
    if (fontes / "timetable/problems/ufes/contexto.py").is_file():
        from timetable.problems.ufes.contexto import montar_contexto
        from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos
    else:
        from timetable.evaluation.pesos import carregar_perfil_pesos

        from timetable.experiments.pipeline import montar_contexto
    from timetable.experiments.artefatos import (
        assinatura_modelo,
        carregar_inicial,
        estado_solucao,
        restaurar_solucao,
        sha256_arquivo,
    )
    from timetable.experiments.protocolo_irace import (
        carregar_protocolo,
        conferir_ambiente,
        parametros_protocolo,
    )
    from timetable.solver.base import SOLVERS

    selecao = tarefa["selecao"]
    original = tarefa.get("original")
    if original:
        manifesto = json.loads((campanha / "manifesto.json").read_text(encoding="utf-8"))
        if (platform.python_version() != manifesto["ambiente"]["python"]
                or os.environ.get("PYTHONHASHSEED") != manifesto["ambiente"]["pythonhashseed"]):
            raise ValueError("Ambiente diferente da execução original capturada.")
        params = original["parametros"]
        protocolo = {}
    else:
        protocolo = carregar_protocolo(fontes / tarefa["protocolo"])
        conferir_ambiente(protocolo)
        params = parametros_protocolo(protocolo, selecao["parametros"])
    perfil = carregar_perfil_pesos(fontes / tarefa["pesos"])
    instancia = fontes / tarefa["instancia"]
    ctx = montar_contexto(instancia, variante_janelas="periodos_vagos", perfil_pesos=perfil)
    inicial = campanha / "construtivos" / instancia.stem / "melhor.json"
    sol, _ = carregar_inicial(
        inicial, instancia, ctx, seed_esperada=protocolo.get("seed_construcao"),
        manifesto_obrigatorio=True,
    )
    antes = json.loads(json.dumps(estado_solucao(sol, ctx)))
    cache = Path(tarefa["cache"])
    if original:
        path = Path(original["arquivo"])
        if not path.resolve().is_relative_to(campanha.resolve()):
            raise ValueError("A captura original foi alterada antes da revalidação.")
        if original.get("formato") == "sqlite":
            from timetable.experiments.irace_colecao import carregar_melhor

            capturado = carregar_melhor(path.parent, original["chave"], original["sha256"])
        elif hashlib.sha256(path.read_bytes()).hexdigest() != original["sha256"]:
            raise ValueError("A captura original foi alterada antes da revalidação.")
        elif "chave" in original:
            capturado = json.loads(path.read_bytes())[original["chave"]]
        else:
            with gzip.open(path, "rt", encoding="utf-8") as arquivo:
                capturado = json.load(arquivo)
        if (capturado["registro"]["inicial_sha256"]
                != sha256_arquivo(inicial)
                or capturado["registro"]["instancia_sha256"]
                != hashlib.sha256(instancia.read_bytes()).hexdigest()):
            raise ValueError("Instância ou inicial diverge da captura original.")
        registro = {
            "selecao": selecao, "antes": antes,
            "depois": {"solucao": capturado["solucao"], "avaliacao": capturado["avaliacao"]},
            "parametros": params, "iteracoes": capturado["registro"]["iteracoes_executadas"],
            "tempo_reproducao_s": None, "python": platform.python_version(),
            "modelo_sha256": assinatura_modelo(), "problema": asdict(ctx.problema),
            "aulas": [asdict(a) for a in ctx.aulas], "original_sha256": original["sha256"],
        }
        modo = "revalidacao_da_grade_original"
    elif cache.is_file():
        registro = json.loads(cache.read_text(encoding="utf-8"))
        chaves = ("rodada", "configuration", "seed", "instancia", "cost", "parametros")
        if any(registro["selecao"][k] != selecao[k] for k in chaves):
            raise ValueError("Reprodução existente corresponde a outra seleção.")
        if (registro["parametros"] != params or registro["python"] != platform.python_version()
                or registro["modelo_sha256"] != assinatura_modelo()
                or registro["antes"] != antes):
            raise ValueError("Reprodução existente diverge do protocolo/modelo/inicial.")
        modo = "revalidacao_da_reproducao_existente"
    else:
        inicio = time.perf_counter()
        res = SOLVERS["alns_proposto"](
            sol, ctx, params=params, rng=random.Random(selecao["seed"]),
        )
        registro = {
            "selecao": selecao, "antes": antes,
            "depois": estado_solucao(res.solucao_best, ctx), "parametros": params,
            "iteracoes": res.iteracoes, "tempo_reproducao_s": time.perf_counter() - inicio,
            "python": platform.python_version(), "modelo_sha256": assinatura_modelo(),
            "problema": asdict(ctx.problema), "aulas": [asdict(a) for a in ctx.aulas],
        }
        modo = "nova_reproducao"
    restaurada = restaurar_solucao(registro["depois"]["solucao"], ctx)
    aval = asdict(ctx.avaliador.avaliar(restaurada))
    for campo in ("objetivo", "hard_ok", "soft_custos", "soft_penalidades", "stats"):
        if aval[campo] != registro["depois"]["avaliacao"][campo]:
            raise ValueError(f"Reavaliação diverge em {campo}.")
    if not aval["hard_ok"] or restaurada.total_alocadas() != len(ctx.aulas):
        raise ValueError("Não há grade completa e factível para exportação.")
    if aval["objetivo"] != selecao["cost"] or registro["iteracoes"] != params["iters"]:
        raise ValueError("Custo ou orçamento da reprodução diverge da observação histórica.")
    if (registro["problema"] != asdict(ctx.problema)
            or registro["aulas"] != [asdict(a) for a in ctx.aulas]):
        raise ValueError("Cadastros da reprodução não correspondem à instância congelada.")
    registro["depois"]["avaliacao"] = aval
    registro["pesos_soft"] = ctx.pesos_soft
    registro["custo_confere"] = True
    registro["modo_exportacao"] = modo
    registro["observacao"] = (
        "Grade original capturada durante o racing e revalidada com as fontes congeladas."
        if original else "Grade reproduzida com fontes, inicial e semente congeladas. "
        "O custo confere; a grade histórica não foi armazenada."
    )
    if not original and not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        with cache.open("x", encoding="utf-8") as arquivo:
            json.dump(registro, arquivo, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps(registro, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
