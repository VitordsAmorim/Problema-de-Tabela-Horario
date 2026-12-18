"""Auditoria de entradas e planos com orçamento ainda por definir."""

import json
from pathlib import Path

from timetable.experiments.persistencia import sha256_bytes

from .exposicao import TREINO_UFES_HISTORICO, protocolo_ufes, usos_locais
from .protocolo import identidade_ud2, protocolo_itc_iccsa


def referencia_ufes_11() -> dict:
    """Referência exploratória e escolhas fixas, comuns ao plano e à validação."""
    arquivo = (Path(__file__).resolve().parents[3]
               / "tuning/irace/comparacao/alns_ufes_11_referencia.json")
    return json.loads(arquivo.read_text(encoding="utf-8"))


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
    vigente = protocolo_ufes(raiz)
    nomes = vigente["treino"] + vigente["avaliacao_final"] + vigente.get("descritivo", [])
    exposicao = usos_locais(raiz, nomes)
    for nome in nomes:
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
                    "particao": "treino" if nome in vigente["treino"] else "avaliacao_final",
                    "status": ("Treino: preservar bytes e verificar factibilidade"
                               if nome in vigente["treino"] else
                               "Conferir aprovação por hash em config/ufes/protocolo.toml"),
                }
            )
        except (ValueError, KeyError) as exc:
            saida.append({"instancia": nome,
                          "sha256": sha256_bytes(candidatos[0].read_bytes()),
                          "erro_estrutural": str(exc)})
    return {
        "problema": problema,
        "entradas": saida,
        "fonte_pendencias": "data/pacotes_instancias/README.md",
        "erros_auditoria": exposicao["erros"],
        "alcance_auditoria": "Acervo local; confirmar uso não preservado e na outra máquina.",
        "limite": "Domínios não vazios não provam factibilidade nem validam dados institucionais.",
    }


def modelo(
    problema: str, metodo: str, *, espaco_parametros: str | None = None, iccsa: bool = False
) -> dict:
    if iccsa and problema != "itc2007_cbctt":
        raise ValueError("O protocolo ICCSA de duas partições se refere ao ITC")
    novo_ufes = problema == "ufes" and metodo == "alns"
    alns_itc = problema == "itc2007_cbctt" and metodo == "alns"
    tempo = 180.0 if alns_itc else None
    espaco = espaco_parametros or ("alns_ufes_11" if novo_ufes else "padrao")
    if alns_itc and espaco_parametros is None:
        espaco = "alns_itc_absoluto"
    if espaco not in {"padrao", "alns_ufes_11", "alns_itc_absoluto"}:
        raise ValueError("Espaço de parâmetros desconhecido")
    if espaco.startswith("alns_ufes_") and not novo_ufes:
        raise ValueError("Espaço UFES pertence somente ao ALNS UFES")
    if alns_itc != (espaco == "alns_itc_absoluto"):
        raise ValueError("ALNS-ITC exige o espaço absoluto; use a revisão para planos históricos")
    referencia = referencia_ufes_11() if espaco == "alns_ufes_11" else None
    if problema == "itc2007_cbctt":
        particoes = {
            "treino": [f"comp{i:02d}" for i in range(1, 8)],
            "validacao": [f"comp{i:02d}" for i in range(8, 15)],
            "avaliacao_final": [f"comp{i:02d}" for i in range(15, 22)],
            "descritivo": [],
        }
        if iccsa:
            particoes, tempo = protocolo_itc_iccsa(Path(__file__).resolve().parents[3])
        entradas = {
            f"comp{i:02d}": {
                "arquivo": f"data/instances/itc2007/cb_ctt/comp{i:02d}.ctt",
                **({"manifesto": "PREENCHER_MANIFESTO_ITC.json", "seed_construcao": 42,
                    "maquina_construcao": "PREENCHER"} if metodo == "alns" else {}),
            }
            for i in range(1, 22)
        }
    else:
        vigente = protocolo_ufes(Path(__file__).resolve().parents[3])
        nomes = list(vigente["treino"])
        particoes = {"treino": nomes, "validacao": [],
                     "avaliacao_final": vigente["avaliacao_final"],
                     "descritivo": vigente.get("descritivo", [])}
        base = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos"
        entradas = {
            n: {
                "arquivo": f"data/instances/ufes/{n}.txt",
                "inicial": (f"{base}/{n}/melhor.json" if n in TREINO_UFES_HISTORICO
                            else "PREENCHER_INICIAL_MEDIDA_NESTA_MAQUINA.json"),
                "seed_construcao": 42,
                "maquina_construcao": "PREENCHER",
            }
            for n in nomes
        }
        for n in particoes["avaliacao_final"] + particoes["descritivo"]:
            entradas[n] = {
                "arquivo": vigente["instancias"][n]["arquivo"],
                "inicial": "PREENCHER_INICIAL_MEDIDA_NESTA_MAQUINA.json",
                "seed_construcao": 42, "maquina_construcao": "PREENCHER",
            }
    identidade_brkga = {}
    if metodo == "brkga":
        identidade_brkga["genes_por_aula"] = 1
        if problema == "itc2007_cbctt":
            from timetable.solver.brkga.itc2007 import DecodificadorITC

            identidade_brkga.update(motor_brkga="api_cpp",
                                    decodificador_brkga=DecodificadorITC.versao)
    return {
        "versao": 1,
        "nome": f"piloto_{problema}_{metodo}",
        "problema": problema,
        "metodo": metodo,
        **identidade_brkga,
        "etapa": "piloto",
        "dados_aprovados": problema == "ufes",
        "particoes_aprovadas": True,
        **({"protocolo_iccsa": True} if iccsa else {}),
        "escopo_selecao": "treino" if problema == "ufes" or iccsa else "validacao",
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
        "tempo_total_s": tempo,
        "horizonte_resfriamento_iteracoes": 740,
        "configuracoes": [
            {
                "id": "referencia",
                "referencia": True,
                "parametros": (
                    {**referencia["parametros"], **referencia["fixos"]} if referencia else
                    {"razao_declinio": 0.0476} if novo_ufes else
                    {"temperatura_inicial": 50.0, "temperatura_minima": 0.05} if alns_itc else {}
                ),
            }
        ],
        "max_experiments": None,
        "seeds_irace": [],
        "notas": [
            ("ICCSA: calibrar o horizonte no treino a 78 s." if iccsa else
             "Rascunho: orçamento e horizonte devem ser decididos pelo piloto."),
            *([referencia["descricao"]] if referencia else []),
            *(
                ["comp15 equivale ao treino comp03; relatar análise sem comp15."]
                if problema == "itc2007_cbctt"
                else ["UFES: aprovações por hash; teste reservado sem escolha de parâmetros."]
            ),
        ],
    }
