"""Avaliação UFES após a escolha de campanha e prazo nas seis instâncias de treino."""

from pathlib import Path

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.diagnostico_pilotos_iccsa import DERIVADO
from timetable.experiments.fila_iccsa import congelar_plano
from timetable.experiments.irace_sequencia import congelar
from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.referencias_vix_24h import entradas_preparadas, preparar_referencias

from .campanha import codigo_atual, ler
from .dados import modelo
from .protocolo import caminho, identidade

NOME = "iccsa2027_ufes_vix_final_pos_treino"
CONTROLE = Path("outputs/ufes/alns/campanhas") / NOME / "controle_avaliacao"
DECISAO = (CONTROLE / "decisao.json").as_posix()
RESERVA = "config/ufes/iccsa_avaliacao.json"
AUDITORIA_VIX = "outputs/itc/alns/irace/iccsa2027_itc_vix_78s/fila/sementes_ufes.json"
METODOS = ("alns", "brkga")


def _verificar_escolha(recomendadas: dict, escolhidas: dict) -> None:
    if (set(recomendadas) != set(METODOS) or escolhidas != recomendadas
            or len(set(recomendadas.values())) != 1
            or recomendadas["alns"] not in ("vix", "professor")):
        raise ValueError("A avaliação exige que os dois métodos indiquem a mesma campanha")


def _decisao(raiz: Path, codigo: dict, politica: dict, escolhidas: dict) -> dict:
    from timetable.experiments.treino_ufes_iccsa import conferir_resultado, pasta_estudo

    origens = conferir_resultado(raiz, "origens", politica)
    _verificar_escolha(origens["recomendadas"], escolhidas)
    prazo = conferir_resultado(raiz, "prazo", politica, escolhidas)
    if (origens["codigo"] != codigo or prazo["codigo"] != codigo
            or origens["buscas"] != 240 or prazo["buscas"] != 36
            or prazo["tempo_total_s"] not in (480, 720, 960)
            or prazo["horizonte_resfriamento_iteracoes"] != 4757
            or set(prazo["configuracoes"]) != set(METODOS)
            or set(prazo["origens"]) != set(METODOS)):
        raise ValueError("Configurações, prazo, horizonte ou revisão divergentes do treino UFES")
    for metodo, cfg in prazo["configuracoes"].items():
        ficha = prazo["origens"][metodo]
        if (ficha["procedencia"] != escolhidas[metodo] or ficha["configuracao"] != cfg
                or ficha["parametros_sha256"] != identidade(cfg["parametros"])):
            raise ValueError(f"Ficha de origem divergente dos parâmetros treinados em {metodo}")

    fontes = {}
    for etapa, resumo in (("origens", origens), ("prazo", prazo)):
        pasta = pasta_estudo(raiz, etapa)
        for arq in (pasta / "manifesto.json", pasta / "resumo.json"):
            fontes[arq.relative_to(raiz).as_posix()] = sha256_arquivo(arq)
        if (ler(pasta / "resumo.json") != resumo or resumo["manifesto_sha256"]
                != fontes[(pasta / "manifesto.json").relative_to(raiz).as_posix()]):
            raise ValueError(f"Conferência de integridade do estudo de {etapa} divergente")
    auditoria = DERIVADO / "auditoria_sementes_brisingr.json"
    for relativo in (Path(RESERVA), auditoria, Path(AUDITORIA_VIX)):
        fontes[relativo.as_posix()] = sha256_arquivo(raiz / relativo)
    sementes = ler(raiz / RESERVA)["sementes"]
    brisingr = ler(raiz / auditoria)
    vix = ler(raiz / AUDITORIA_VIX)
    utilizadas = set(origens["sementes"]) | set(prazo["sementes"])
    if (brisingr["colisoes"] != 0 or brisingr["sementes"]["ufes_avaliacao"] != sementes
            or vix["colisoes"] != 0 or vix["sementes_sha256"] != identidade(sementes)
            or len(sementes) != 10 or len(set(sementes)) != 10
            or any(type(s) is not int or not 0 < s < 2**32 for s in sementes)
            or utilizadas.intersection(sementes)):
        raise ValueError("A matriz oficial exige as dez sementes exclusivas auditadas")
    return {
        "codigo": codigo, "politica": politica, "escolhidas": escolhidas,
        "tempo_total_s": prazo["tempo_total_s"], "configuracoes": prazo["configuracoes"],
        "origens": prazo["origens"], "compilacao_api": prazo["compilacao_api"],
        "horizonte_resfriamento_iteracoes": prazo["horizonte_resfriamento_iteracoes"],
        "sementes": sementes, "sementes_utilizadas": sorted(utilizadas),
        "fontes_treino_sha256": fontes,
    }


def _plano(raiz: Path, metodo: str, decisao: dict, entradas: dict) -> dict:
    if metodo not in METODOS:
        raise ValueError("Método fora da comparação oficial UFES")
    p = modelo("ufes", metodo)
    reservadas = p["particoes"]["avaliacao_final"]
    if len(reservadas) != 6 or set(entradas) != set(reservadas):
        raise ValueError("Prepare referências comuns para as seis reservadas UFES")
    custos = ler(raiz / CONTROLE / "referencias" / "medicao_construcao.json")["custos_s"]
    if (set(custos) != set(reservadas)
            or any(not 0 < custo < decisao["tempo_total_s"] for custo in custos.values())):
        raise ValueError("Custo medido da construção fora do orçamento final UFES")
    p.update(
        nome=NOME, etapa="avaliacao_final", avaliacao_ufes="prospectiva",
        instancias=reservadas, entradas={**p["entradas"], **entradas},
        configuracoes=[decisao["configuracoes"][metodo]], sementes=decisao["sementes"],
        sementes_utilizadas=decisao["sementes_utilizadas"], tempo_total_s=decisao["tempo_total_s"],
        horizonte_resfriamento_iteracoes=decisao["horizonte_resfriamento_iteracoes"], parallel=1,
        fontes_auxiliares_sha256={
            **decisao["fontes_treino_sha256"], DECISAO: sha256_arquivo(raiz / DECISAO),
        },
        selecao_origem={
            "tipo": "elites_iccsa_ufes", "estudo": "origens_e_prazo", "decisao": DECISAO,
            "elite": decisao["origens"][metodo], "campanha": decisao["escolhidas"][metodo],
        },
        notas=["Configurações e prazo comum escolhidos nas seis instâncias de treino da UFES."],
    )
    if metodo == "brkga":
        p.update(motor_brkga="api_cpp", genes_por_aula=1, compilacao_api=decisao["compilacao_api"],
                 espaco_parametros="brkga_api_ufes_uma_chave")
    return p


def conferir_origem(plano: dict, raiz: Path, codigo: dict) -> None:
    """Reconstitui a decisão e o plano inclusive na retomada de sua preparação."""
    raiz = raiz.resolve()
    if plano["selecao_origem"].get("decisao") != DECISAO:
        raise ValueError("A origem UFES deve apontar para a decisão dessa campanha")
    decisao = ler(raiz / DECISAO)
    if decisao != _decisao(raiz, codigo, decisao["politica"], decisao["escolhidas"]):
        raise ValueError("Decisão UFES diverge das duas etapas conferidas no treino")
    reservadas = modelo("ufes", plano["metodo"])["particoes"]["avaliacao_final"]
    entradas = entradas_preparadas(raiz, raiz / CONTROLE / "referencias", instancias=reservadas)
    if plano != _plano(raiz, plano["metodo"], decisao, entradas):
        raise ValueError("Plano UFES diverge da campanha, do prazo ou das referências aprovadas")


def preparar_avaliacao(raiz: Path, politica: dict, escolhidas: dict) -> list[Path]:
    """Congela os dois planos depois do treino, usando as pastas próprias da nova avaliação."""
    raiz = raiz.resolve()
    controle = caminho(raiz, CONTROLE.as_posix())
    with travar_diretorio(controle / "coordenador"):
        decisao = _decisao(raiz, codigo_atual(), politica, escolhidas)
        congelar(raiz / DECISAO, decisao)
        reservadas = modelo("ufes", "alns")["particoes"]["avaliacao_final"]
        entradas = preparar_referencias(raiz, controle / "referencias", instancias=reservadas)
        return [congelar_plano(raiz, _plano(raiz, m, decisao, entradas)) for m in METODOS]
