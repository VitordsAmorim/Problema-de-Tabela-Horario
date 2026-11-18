"""Auditoria de entradas e planos com orçamento ainda por definir."""

import json
from pathlib import Path

from timetable.experiments.persistencia import sha256_bytes

from .exposicao import TREINO_UFES, protocolo_ufes, usos_locais
from .protocolo import identidade_ud2

NOVAS_UFES = ("ALG_20261", "ALG_20262", "VIX_20251", "VIX_20252", "VIX_20261", "VIX_20262")


def referencia_ufes_11() -> dict:
    """Referência exploratória e escolhas fixas, comuns ao plano e à validação."""
    arquivo = (Path(__file__).resolve().parents[3]
               / "tuning/irace/comparacao/alns_ufes_11_referencia.json")
    return json.loads(arquivo.read_text(encoding="utf-8"))


def auditar(raiz: Path, problema: str) -> dict:
    """Inspeciona entradas e exposição prévia, explicitando os limites da auditoria local."""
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
    exposicao = usos_locais(raiz, list(NOVAS_UFES))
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
                    "sha256": sha256_bytes(candidatos[0].read_bytes()),
                    "usos_locais": exposicao["instancias"][nome],
                    "aulas": len(ctx.aulas),
                    "dominios_vazios": sorted(k for k, v in ctx.doms.items() if not v),
                    "status": "Conferir aprovação por hash em config/ufes/protocolo.toml",
                }
            )
        except (ValueError, KeyError) as exc:
            saida.append({"instancia": nome, "erro_estrutural": str(exc)})
    return {
        "problema": problema,
        "entradas": saida,
        "fonte_pendencias": "data/pacotes_instancias/README.md",
        "erros_auditoria": exposicao["erros"],
        "alcance_auditoria": "Acervo local; confirmar uso não preservado e na outra máquina.",
        "limite": "Domínios não vazios não provam factibilidade nem validam dados institucionais.",
    }


def modelo(problema: str, metodo: str, *, espaco_parametros: str | None = None) -> dict:
    """Cria um plano-base com partições e referências, mantendo pendentes decisões não definidas."""
    novo_ufes = problema == "ufes" and metodo == "alns"
    espaco = espaco_parametros or ("alns_ufes_11" if novo_ufes else "padrao")
    if espaco not in {"padrao", "alns_ufes_11", "alns_ufes_selecao"}:
        raise ValueError("Espaço de parâmetros desconhecido")
    if espaco != "padrao" and not novo_ufes:
        raise ValueError("Espaço UFES pertence somente ao ALNS UFES")
    referencia = referencia_ufes_11() if espaco == "alns_ufes_11" else None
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
        nomes = list(TREINO_UFES)
        vigente = protocolo_ufes(Path(__file__).resolve().parents[3])
        particoes = {"treino": nomes, "validacao": [],
                     "avaliacao_final": vigente["avaliacao_final"], "descritivo": []}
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
        for n in particoes["avaliacao_final"]:
            entradas[n] = {
                "arquivo": vigente["instancias"][n]["arquivo"],
                "inicial": "PREENCHER_INICIAL_MEDIDA_NESTA_MAQUINA.json",
                "seed_construcao": 42, "maquina_construcao": "PREENCHER",
            }
    return {
        "versao": 1,
        "nome": f"piloto_{problema}_{metodo}",
        "problema": problema,
        "metodo": metodo,
        "etapa": "piloto",
        "dados_aprovados": problema == "ufes",
        "particoes_aprovadas": True,
        "escopo_selecao": "treino" if problema == "ufes" else "validacao",
        "aprovacoes_ufes": vigente["aprovacoes_ufes"] if problema == "ufes" else {},
        "equivalencias_declaradas": (
            [{"treino": "comp03", "avaliacao_final": "comp15"}]
            if problema == "itc2007_cbctt"
            else []
        ),
        "particoes": particoes,
        "entradas": entradas,
        "instancias": particoes["treino"],
        "instancias_sintonia": particoes["treino"].copy(),
        "espaco_parametros": espaco,
        "calibracao_temporal": None,
        "racing": {"firstTest": 5, "blockSize": 1, "eachTest": 1, "mu": 5,
                   "confidence": 0.95, "elitist": True, "postselection": False,
                   "testType": "friedman"},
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
                    {**referencia["parametros"], **referencia["fixos"]} if referencia else
                    {"razao_declinio": 0.0476} if novo_ufes else {}
                ),
            }
        ],
        "max_experiments": None,
        "seeds_irace": [],
        "notas": [
            "Rascunho: orçamento e horizonte devem ser decididos pelo piloto.",
            *([referencia["descricao"]] if referencia else []),
            *(
                ["comp15 equivale ao treino comp03; relatar análise sem comp15."]
                if problema == "itc2007_cbctt"
                else ["UFES: aprovações por hash; teste reservado sem escolha de parâmetros."]
            ),
        ],
    }
