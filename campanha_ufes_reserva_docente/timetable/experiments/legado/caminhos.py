"""Aliases de caminhos registrados em manifestos históricos."""
MIGRACOES = (
    ("outputs/campanhas/irace_final_vix_01",
     "outputs/completas/ufes/alns/irace_final_vix_01"),
    ("outputs/campanhas/irace_oficial_2400",
     "outputs/parciais/ufes/alns/irace_oficial_2400"),
    ("outputs/campanhas/iniciais_producao_20260909",
     "outputs/iniciais/ufes/iniciais_producao_20260909"),
    ("outputs/analises/irace_final_vix_01_20260917",
     "outputs/completas/ufes/alns/irace_final_vix_01/derivadas/"
     "irace_final_vix_01_20260917"),
)


def resolver_alias(raiz, relativo):
    from pathlib import Path

    from timetable.experiments.catalogo import (
        ALGORITMOS,
        CLASSES,
        FINALIDADES_CAMPANHA,
        caminho_grupo,
        caminho_output,
        pasta_finalidade,
        pasta_problema,
        resolver_campanha,
    )

    for origem, destino in MIGRACOES:
        if relativo == origem or relativo.startswith(origem + "/"):
            return caminho_output(raiz / (destino + relativo[len(origem):]), raiz=raiz)
    partes = Path(relativo).parts
    if (len(partes) >= 3 and partes[0] == "outputs"
            and partes[1] in ALGORITMOS and partes[2] == "iniciais"):
        return caminho_output(raiz.joinpath(
            "outputs", pasta_problema(partes[1]), "solucoes_construtivas", *partes[3:]),
            raiz=raiz)
    if (len(partes) >= 5 and partes[:2] == (".tmp", "testes")
            and partes[2] in ALGORITMOS and partes[4] == "sanidade"):
        metodo = "construtivo" if partes[3] == "iniciais" else partes[3]
        if metodo in ALGORITMOS[partes[2]]:
            return caminho_grupo(raiz, partes[2], metodo).joinpath("testes", *partes[5:])
    if len(partes) >= 3 and partes[:2] == ("outputs", "arquivo"):
        return raiz.joinpath("outputs/acervo/ufes", *partes[2:])
    if partes == ("outputs", "results", "indice_acervo.json"):
        return raiz / "outputs/acervo/indice.json"
    if len(partes) >= 3 and partes[:2] == ("outputs", "results"):
        return raiz.joinpath("outputs/acervo/ufes/derivados", *partes[2:])
    if len(partes) >= 3 and partes[:2] == ("outputs", "campanhas"):
        encontrada = resolver_campanha(raiz, partes[2])
        return encontrada.joinpath(*partes[3:])
    if len(partes) >= 5 and partes[0] == "outputs" and partes[1] in CLASSES:
        encontrada = resolver_campanha(raiz, partes[4], problema=partes[2], algoritmo=partes[3])
        return encontrada.joinpath(*partes[5:])
    if len(partes) >= 3 and partes[:2] == ("outputs", "iniciais"):
        return caminho_output(raiz.joinpath(
            "outputs", pasta_problema(partes[2]), "iniciais", *partes[3:]),
            raiz=raiz)
    if (len(partes) >= 4 and partes[:2] == ("outputs", "testes")
            and partes[2] in ALGORITMOS and partes[3] in ALGORITMOS[partes[2]]):
        return caminho_grupo(raiz, partes[2], partes[3]).joinpath("testes", *partes[4:])
    if (len(partes) >= 6 and partes[0] == "outputs"
            and partes[1] in ALGORITMOS and partes[3] in CLASSES
            and partes[4] in {pasta_finalidade(f) for f in FINALIDADES_CAMPANHA}):
        return None
    if (len(partes) >= 5 and partes[0] == "outputs"
            and partes[1] in ALGORITMOS and partes[3] in CLASSES):
        algoritmo = ("construtivo" if partes[2] in {"iniciais", "solucoes_construtivas"}
                     else partes[2])
        encontrada = resolver_campanha(raiz, partes[4], problema=partes[1], algoritmo=algoritmo)
        return encontrada.joinpath(*partes[5:])
    return None
