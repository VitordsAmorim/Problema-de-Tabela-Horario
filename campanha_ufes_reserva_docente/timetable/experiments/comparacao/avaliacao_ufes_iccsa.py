"""Avaliação prospectiva das elites UFES depois do piloto de treino na VIX."""

import math
from pathlib import Path

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.compatibilidade_pilotos_iccsa import conferir_codigo_piloto
from timetable.experiments.perfil_vix_24h import PERFIL, carregar_perfil

from .campanha import ler
from .dados import modelo
from .protocolo import caminho, nome_seguro


def _ler_decisao(raiz: Path, decisao: Path) -> tuple[dict, dict, dict, list[Path]]:
    from timetable.experiments.pilotos_iccsa import pasta_braco

    raiz = raiz.resolve()
    decisao = (raiz / decisao).resolve()
    if not decisao.is_relative_to(raiz / "outputs"):
        raise ValueError("A decisão pós-piloto deve estar nos outputs da campanha")
    perfil = carregar_perfil(raiz)
    d = ler(decisao)
    controle = pasta_braco(raiz, "ufes", "alns")
    manifesto = controle / "manifesto.json"
    resumo = controle / "resumo_pilotos.json"
    if (d["manifesto_piloto_sha256"] != sha256_arquivo(manifesto)
            or d["resumo_pilotos_sha256"] != sha256_arquivo(resumo)):
        raise ValueError("A decisão diverge do manifesto ou do relatório de treino")
    m, r = ler(manifesto), ler(resumo)
    treino = perfil["particoes"]["treino"]
    if m["ambiente"]["maquina"].casefold() != perfil["maquina"].casefold():
        raise ValueError("O piloto que fundamenta a decisão deve ser o da VIX")
    sementes_piloto = m["planos"]["ufes"]["alns"]["sementes"]
    if len(sementes_piloto) != 3 or len(set(sementes_piloto)) != 3:
        raise ValueError("O piloto UFES exige três sementes")
    bracos = {"alns": "alns", "brkga_uma_chave": "brkga"}
    for braco, algoritmo in bracos.items():
        p = m["planos"]["ufes"][braco]
        if (p["instancias"] != treino or p["sementes"] != sementes_piloto
                or p["tempo_total_s"] != 480 or p["metodo"] != algoritmo
                or p["configuracoes"] != [perfil["configuracoes"][algoritmo]]
                or p["origem"] != perfil["origens"][algoritmo]):
            raise ValueError("As elites ou o treino divergem do piloto UFES ICCSA")
    matriz = {(n, b, s) for n in treino for b in bracos for s in sementes_piloto}
    linhas = r["marcos_ufes"]
    observada = {(linha["instancia"], linha["braco"], linha["seed"]) for linha in linhas}
    if len(linhas) != len(matriz) or observada != matriz:
        raise ValueError("Faltam resultados do piloto UFES para a decisão de prazo")
    prazo, horizonte = d["tempo_total_s"], d["horizonte_resfriamento_iteracoes"]
    fontes = [decisao, manifesto, resumo]
    esperado = perfil["horizonte_resfriamento_iteracoes"]
    utilizadas = set(sementes_piloto + perfil["sementes"])
    if "estudo_termico" in d:
        from timetable.experiments.horizontes_iccsa import conferir_resultado

        estudo = d["estudo_termico"]
        base = raiz / "outputs/ufes/alns/campanhas/horizontes_iccsa_vix"
        provas = [base / nome for nome in ("manifesto.json", "resumo_horizontes.json")]
        if [sha256_arquivo(p) for p in provas] != [estudo["manifesto_sha256"],
                                                   estudo["resumo_sha256"]]:
            raise ValueError("A decisão diverge dos arquivos do estudo térmico")
        resultado = conferir_resultado(raiz, estudo["codigo"])
        if (resultado["manifesto_piloto_sha256"] != d["manifesto_piloto_sha256"]
                or prazo != 480):
            raise ValueError("O estudo térmico exige o mesmo piloto e prazo de 480 s")
        esperado = resultado["horizonte_selecionado"]
        utilizadas.update(resultado["sementes"])
        fontes.extend(provas)
    horizonte_piloto = m["planos"]["ufes"]["alns"]["horizonte_resfriamento_iteracoes"]
    if (type(prazo) not in (int, float) or not math.isfinite(prazo) or prazo <= 0
            or type(horizonte) is not int or horizonte != esperado
            or perfil["horizonte_resfriamento_iteracoes"] != horizonte_piloto
            or not isinstance(d["justificativa"], str) or not d["justificativa"].strip()):
        raise ValueError("A decisão exige prazo, justificativa e horizonte confirmado no treino")
    sementes = d["sementes"]
    if (len(sementes) != 10 or any(type(s) is not int or not 0 < s < 2**32 for s in sementes)
            or len(set(sementes)) != 10 or set(sementes) & utilizadas):
        raise ValueError("A avaliação exige dez sementes distintas e inéditas")
    brkga = m["planos"]["ufes"]["brkga_uma_chave"]
    compilacao = brkga["compilacao_api"]
    if (brkga["genes_por_aula"] != 1 or brkga["motor_brkga"] != "api_cpp"
            or compilacao["api"]["commit"] != perfil["origens"]["brkga"]["api_commit"]
            or compilacao["threads"] != 1 or compilacao["populacoes"] != 1):
        raise ValueError("A avaliação requer a API BRKGA de uma chave homologada no piloto")
    return perfil, d, m, fontes


def conferir_decisao_ufes(raiz: Path, decisao: Path, codigo: dict) -> None:
    """Confere a decisão ainda antes da preparação das referências finais."""
    _, d, m, _ = _ler_decisao(raiz, decisao)
    if "estudo_termico" in d:
        if d["estudo_termico"]["codigo"] != codigo:
            raise ValueError("A revisão da fila diverge da do estudo térmico")
        conferir_codigo_piloto(raiz, m["codigo"], codigo)
    elif m["codigo"] != codigo:
        raise ValueError("A revisão do piloto UFES diverge da revisão da fila")


def plano_final_ufes_iccsa(
    raiz: Path, *, metodo: str, nome: str, entradas: dict, decisao: Path,
) -> dict:
    """Congela o prazo decidido no treino e conserva as duas origens de sintonia."""
    raiz = raiz.resolve()
    nome_seguro(nome)
    if metodo not in ("alns", "brkga"):
        raise ValueError("Método fora da avaliação UFES")
    perfil, d, m, fontes = _ler_decisao(raiz, decisao)
    reservadas = perfil["particoes"]["avaliacao_final"]
    if set(entradas) != set(reservadas):
        raise ValueError("A avaliação ICCSA exige referências das seis reservadas UFES")
    origem = perfil["origens"][metodo]
    fontes.extend((raiz / PERFIL, raiz / origem["arquivo"]))
    piloto = m["planos"]["ufes"]
    utilizadas = set(perfil["sementes"]) | set(piloto["alns"]["sementes"])
    if "estudo_termico" in d:
        utilizadas.update(ler(raiz / "config/ufes/iccsa_horizontes.json")["sementes"])
    plano = modelo("ufes", metodo)
    plano.update(
        nome=nome, etapa="avaliacao_final", avaliacao_ufes="prospectiva",
        instancias=reservadas, particoes=perfil["particoes"],
        entradas={**plano["entradas"], **entradas},
        configuracoes=[perfil["configuracoes"][metodo]], sementes=d["sementes"],
        sementes_utilizadas=sorted(utilizadas),
        tempo_total_s=d["tempo_total_s"],
        horizonte_resfriamento_iteracoes=d["horizonte_resfriamento_iteracoes"], parallel=1,
        fontes_auxiliares_sha256={
            p.relative_to(raiz).as_posix(): sha256_arquivo(p) for p in fontes
        },
        selecao_origem={
            "tipo": "elites_iccsa_ufes", "elite": origem,
            "decisao": (raiz / decisao).resolve().relative_to(raiz).as_posix(),
            "codigo_piloto": m["codigo"],
        },
        notas=[d["justificativa"]],
    )
    if metodo == "brkga":
        plano.update(motor_brkga="api_cpp", genes_por_aula=1,
                     compilacao_api=piloto["brkga_uma_chave"]["compilacao_api"],
                     espaco_parametros="brkga_api_ufes_uma_chave")
    return plano


def conferir_origem_ufes_iccsa(plano: dict, raiz: Path, codigo: dict) -> None:
    """Reconstitui o plano a partir da decisão, das elites e do piloto com revisão congelada."""
    from timetable.experiments.referencias_vix_24h import entradas_preparadas

    origem = plano["selecao_origem"]
    if (plano["problema"] != "ufes" or plano["etapa"] != "avaliacao_final"
            or plano.get("avaliacao_ufes") != "prospectiva"):
        raise ValueError("Origem ICCSA incompatível com etapa, revisão ou modalidade")
    conferir_decisao_ufes(raiz, caminho(raiz, origem["decisao"]), codigo)
    esperado = plano_final_ufes_iccsa(
        raiz, metodo=plano["metodo"], nome=plano["nome"],
        entradas={n: plano["entradas"][n] for n in plano["instancias"]},
        decisao=caminho(raiz, origem["decisao"]),
    )
    if plano != esperado:
        raise ValueError("Plano UFES diverge das elites ou da decisão pós-piloto")
    entradas = {n: plano["entradas"][n] for n in plano["instancias"]}
    medicoes = {e.get("medicao_construcao") for e in entradas.values()}
    if len(medicoes) != 1 or None in medicoes:
        raise ValueError("As duas elites exigem as referências comuns medidas na VIX")
    pasta = caminho(raiz, medicoes.pop()).parent
    if entradas != entradas_preparadas(raiz, pasta, instancias=plano["instancias"]):
        raise ValueError("A referência difere das receitas e medições da avaliação UFES")
