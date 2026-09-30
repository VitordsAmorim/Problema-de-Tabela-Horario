"""Auditoria de entradas sem reescrita e modelos de planos ainda não aprovados."""

from pathlib import Path

from .protocolo import identidade_ud2

NOVAS_UFES = ("ALG_20261", "ALG_20262", "VIX_20251", "VIX_20252", "VIX_20261", "VIX_20262")


def auditar(raiz: Path, problema: str) -> dict:
    if problema == "itc2007_cbctt":
        grupos = {}
        for arq in sorted((raiz / "data/instances/itc2007/cb_ctt").glob("comp*.ctt")):
            grupos.setdefault(identidade_ud2(arq), []).append(arq.stem)
        return {
            "problema": problema,
            "equivalencias_ud2": [v for v in grupos.values() if len(v) > 1],
            "limite": "Teste de equivalência sob nomes de salas; não é isomorfismo geral.",
        }
    from timetable.problems.ufes.contexto import montar_contexto

    saida = []
    for nome in NOVAS_UFES:
        candidatos = list((raiz / "data/instances/ufes").glob(nome + ".*"))
        if len(candidatos) != 1:
            saida.append({"instancia": nome, "status": "entrada não localizada univocamente"})
            continue
        try:
            ctx = montar_contexto(candidatos[0])
            saida.append(
                {
                    "instancia": nome,
                    "aulas": len(ctx.aulas),
                    "dominios_vazios": sorted(k for k, v in ctx.doms.items() if not v),
                    "status": "preliminar; aprovação institucional pendente",
                }
            )
        except (ValueError, KeyError) as exc:
            saida.append({"instancia": nome, "erro_estrutural": str(exc)})
    return {
        "problema": problema,
        "entradas": saida,
        "fonte_pendencias": "data/pacotes_instancias/README.md",
        "limite": "Domínios não vazios não provam factibilidade nem validam dados institucionais.",
    }


def modelo(problema: str, metodo: str) -> dict:
    if problema == "itc2007_cbctt":
        particoes = {
            "treino": [f"comp{i:02d}" for i in range(1, 8)],
            "validacao": [f"comp{i:02d}" for i in range(8, 15)],
            "avaliacao_final": [f"comp{i:02d}" for i in range(15, 22)],
            "descritivo": [],
        }
        entradas = {
            f"comp{i:02d}": {
                "arquivo": f"data/instances/itc2007/cb_ctt/comp{i:02d}.ctt",
                "manifesto": "PREENCHER_MANIFESTO_ITC.json",
                "seed_construcao": 42,
                "maquina_construcao": "PREENCHER",
            }
            for i in range(1, 22)
        }
    else:
        nomes = ["ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241"]
        particoes = {"treino": nomes, "validacao": [], "avaliacao_final": [], "descritivo": []}
        base = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos"
        entradas = {
            n: {
                "arquivo": f"data/instances/ufes/{n}.txt",
                "inicial": f"{base}/{n}/melhor.json",
                "seed_construcao": 42,
                "maquina_construcao": "PREENCHER",
            }
            for n in nomes
        }
    return {
        "versao": 1,
        "nome": f"piloto_{problema}_{metodo}",
        "problema": problema,
        "metodo": metodo,
        "etapa": "piloto",
        "dados_aprovados": False,
        "particoes_aprovadas": problema == "itc2007_cbctt",
        "equivalencias_declaradas": (
            [{"treino": "comp03", "avaliacao_final": "comp15"}]
            if problema == "itc2007_cbctt"
            else []
        ),
        "particoes": particoes,
        "entradas": entradas,
        "instancias": particoes["treino"],
        "sementes": [101, 211, 307],
        "sementes_utilizadas": [],
        "parallel": 1,
        "tempo_total_s": None,
        "horizonte_resfriamento_iteracoes": 740 if problema == "ufes" else 360,
        "configuracoes": [
            {
                "id": "referencia",
                "referencia": True,
                "parametros": (
                    {"razao_declinio": 0.0476} if problema == "ufes" and metodo == "alns" else {}
                ),
            }
        ],
        "max_experiments": None,
        "seeds_irace": [],
        "notas": [
            "Rascunho: orçamento e horizonte devem ser decididos pelo piloto.",
            "comp15 integra a avaliação final por decisão do autor; é equivalente ao treino comp03.",
            "Novos dados UFES ainda não constituem conjunto final aprovado.",
        ],
    }
