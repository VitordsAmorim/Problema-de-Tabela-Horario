"""Confirma o efeito da sintonia contra a referência congelada, nos dados finais."""

import copy
import statistics
from pathlib import Path

from .adaptadores import parametros_canonicos
from .protocolo import identidade


def controles(plano: dict, selecionada: dict, referencias: list[dict]) -> list[dict]:
    """Reúne escolhida e referência, deduplicando quando seus parâmetros efetivos coincidem."""
    if len(referencias) != 1:
        raise ValueError("Controle exige exatamente uma referência congelada na seleção")
    escolhida = copy.deepcopy(selecionada)
    referencia = copy.deepcopy(referencias[0])
    escolhida.update(id="selecionado", referencia=False)
    referencia.update(id="referencia", referencia=True)
    if identidade(parametros_canonicos(plano, escolhida)) == identidade(
        parametros_canonicos(plano, referencia)
    ):
        escolhida["referencia"] = True
        return [escolhida]
    return [escolhida, referencia]


def conferir_configuracoes(plano: dict) -> None:
    """Exige os papéis previstos e as sementes finais congeladas antes do racing."""
    from .planejamento import conferir_sementes_planejadas

    if plano["metodo"] != "alns" or not plano.get("decisoes_experimentais"):
        raise ValueError("Controle exige ALNS e decisões anteriores ao racing")
    conferir_sementes_planejadas(plano, "avaliacao_final", plano["sementes"])
    cfgs = plano["configuracoes"]
    papeis = {c["id"]: bool(c.get("referencia")) for c in cfgs}
    if papeis not in ({"selecionado": True}, {"selecionado": False, "referencia": True}):
        raise ValueError("Controle exige selecionado e referência, deduplicados")


def plano_controle(final: dict, nome: str) -> dict:
    """Substitui a execução final isolada; não cria um novo bloco de sementes."""
    from timetable.experiments.revisoes import raiz_dados

    from .campanha import ler
    from .protocolo import conferir_origem

    if final["etapa"] != "avaliacao_final" or len(final["configuracoes"]) != 1:
        raise ValueError("Controle deriva do plano final com uma configuração congelada")
    pasta = Path(final["selecao_origem"]["pasta"])
    if not pasta.is_absolute():
        pasta = raiz_dados() / pasta
    origem = ler(pasta / "manifesto.json")
    conferir_origem(final, origem["codigo"])
    referencias = [c for c in origem["plano"]["configuracoes"] if c.get("referencia")]
    p = copy.deepcopy(final)
    p.update(nome=nome, etapa="controle_referencia", parallel=1,
             configuracoes=controles(final, final["configuracoes"][0], referencias))
    conferir_configuracoes(p)
    return p


def resumir_controle(plano: dict, linhas: list[dict]) -> dict:
    """Compara escolhida e referência por instância, distinguindo ganhos e falhas de
    factibilidade.
    """
    from .analise import estatisticas
    from .estatistica import comparar_blocos

    if len(plano["configuracoes"]) == 1:
        return {
            "configuracoes_identicas": True,
            "inferencia_por_instancia": {
                "motivo": "A configuração selecionada é a referência; não há contraste de sintonia"
            },
        }
    pares = []
    medias = {c: [] for c in ("selecionado", "referencia")}
    for nome in plano["instancias"]:
        por_seed = {
            (r["tarefa"]["seed"], r["tarefa"]["configuracao"]): r["observacao"]
            for r in linhas if r["tarefa"]["instancia"] == nome
        }
        completos = all(o["factivel"] for o in por_seed.values())
        difs = [por_seed[s, "referencia"]["fo"] - por_seed[s, "selecionado"]["fo"]
                for s in plano["sementes"]] if completos else []
        pares.append({
            "instancia": nome, "todos_pares_factiveis": completos,
            "diferenca_referencia_menos_selecionado": estatisticas(difs),
            "vitorias_selecionado": sum(d > 0 for d in difs),
            "empates": sum(d == 0 for d in difs),
            "derrotas_selecionado": sum(d < 0 for d in difs),
        })
        for c in medias:
            medias[c].append(statistics.mean(por_seed[s, c]["fo"] for s in plano["sementes"])
                             if completos else None)

    def inferir(nomes: list[str]) -> dict:
        """Compara blocos apenas quando há instâncias e pares factíveis suficientes."""
        filtradas = {
            c: [v for n, v in zip(plano["instancias"], valores, strict=True) if n in nomes]
            for c, valores in medias.items()
        }
        if len(nomes) < 2 or any(v is None for vs in filtradas.values() for v in vs):
            return {"motivo": "Poucas instâncias ou pares inviáveis"}
        return comparar_blocos(filtradas)

    equivalentes = {e["avaliacao_final"] for e in plano.get("equivalencias_declaradas", [])}
    independentes = [n for n in plano["instancias"] if n not in equivalentes]
    return {
        "configuracoes_identicas": False,
        "pares": pares,
        "efeito": "Diferença positiva favorece a configuração selecionada.",
        "inferencia_por_instancia": inferir(plano["instancias"]),
        "sensibilidade_sem_equivalentes_ao_treino": (
            {"instancias": independentes, "inferencia": inferir(independentes)}
            if equivalentes.intersection(plano["instancias"]) else None
        ),
        "alcance": "Efeito da sintonia; configuração e sementes congeladas antes do teste final.",
        "limites": ["Sementes não constituem instâncias independentes.",
                    "Resultados finais não autorizam escolher outra configuração."],
    }
