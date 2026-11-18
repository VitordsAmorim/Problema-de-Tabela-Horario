"""Ablação UFES pareada: retira apenas a adaptação das probabilidades."""

import copy

from .adaptadores import parametros_canonicos


def controles(configuracao: dict) -> list[dict]:
    """Cria os braços reativo e uniforme alterando apenas a regra de seleção dos operadores."""
    if configuracao["parametros"].get("selecao_operador", "selecao_reativa") != "selecao_reativa":
        raise ValueError("Ablação exige configuração reativa congelada, com δ e B definidos")
    saida = []
    for nome, modo in (("reativa", "selecao_reativa"), ("uniforme", "uniforme")):
        c = copy.deepcopy(configuracao)
        c.update(id=nome, referencia=nome == "reativa")
        c["parametros"]["selecao_operador"] = modo
        saida.append(c)
    return saida


def conferir_configuracoes(plano: dict) -> None:
    """Exige que os dois braços difiram exclusivamente em selecao_operador."""
    if plano["problema"] != "ufes" or plano["metodo"] != "alns":
        raise ValueError("Ablação reativa/uniforme usa o ALNS UFES")
    configs = plano["configuracoes"]
    if len(configs) != 2 or {c["id"] for c in configs} != {"reativa", "uniforme"}:
        raise ValueError("Ablação exige os controles reativa e uniforme")
    valores = {c["id"]: parametros_canonicos(plano, c) for c in configs}
    for nome, modo in (("reativa", "selecao_reativa"), ("uniforme", "uniforme")):
        if valores[nome].pop("selecao_operador") != modo:
            raise ValueError("Modo de seleção incompatível com o controle")
    if valores["reativa"] != valores["uniforme"]:
        raise ValueError("Ablação altera somente selecao_operador")


def plano_ablacao(final: dict, nome: str, sementes: list[int]) -> dict:
    """Deriva a ablação da configuração final congelada e registra as sementes já usadas."""
    if final["etapa"] != "avaliacao_final" or len(final["configuracoes"]) != 1:
        raise ValueError("Ablação deriva do plano final com configuração congelada")
    p = copy.deepcopy(final)
    p.update(
        nome=nome, etapa="ablacao", parallel=1,
        configuracoes=controles(final["configuracoes"][0]), sementes=sementes,
        sementes_utilizadas=sorted(set(final.get("sementes_utilizadas", []) + final["sementes"])),
    )
    conferir_configuracoes(p)
    return p
