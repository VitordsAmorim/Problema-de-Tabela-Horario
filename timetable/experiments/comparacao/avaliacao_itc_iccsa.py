"""Avaliação ITC do ICCSA a partir das três seleções preservadas na VIX."""

import re
import subprocess
from pathlib import Path, PureWindowsPath

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.fila_iccsa import BRACOS
from timetable.experiments.revisao_comp05 import CONFIG, plano_revisado

from .adaptadores import parametros_canonicos
from .analise import resumo_resultados
from .campanha import codigo_atual, ler, resultados
from .execucao_pareada import identificar_braco
from .planejamento import conferir_sementes_planejadas, sementes_validas
from .protocolo import conferir_fontes, identidade, protocolo_itc_iccsa, tarefas
from .sintonia import plano_selecao

DECISAO = "config/itc2007/cb_ctt/itc.json"
REVISAO_RCL3 = "0166e80d4177798a76a5ee71f4211836beb43e56"
# Manifestos originais conferidos na Brisingr, da revisão b61c3076 na VIX.
RACINGS_ORIGINAIS = {
    "alns": "eea66605d00b84554977c4a82b6b34d93614940f9f78dc4fada9830c41998a56",
    "brkga_duas_chaves": "2145456363fcabb4adfb1c5f134fdc2cec10a8a92c698d47bd914956fffb16fe",
}
FONTES_BUSCA = (
    "timetable/core", "timetable/problems/itc2007", "timetable/solver",
    "timetable/experiments/itc.py", "timetable/experiments/itc_iniciais.py",
    "timetable/experiments/brkga.py", "timetable/experiments/comparacao/adaptadores.py",
    "timetable/experiments/comparacao/orcamento.py", "requirements-lock.txt",
    "data/instances/itc2007", "config/itc2007/cb_ctt/protocolo_iccsa.toml",
)


class SelecaoITCInconclusiva(ValueError):
    """Seleção completa sem uma vencedora elegível para a avaliação."""


def _conferir_codigo(raiz: Path, anterior: dict, atual: dict) -> None:
    for codigo in (anterior, atual):
        if (codigo.get("tipo") != "revisao_git" or codigo.get("estado_working_tree") != "limpo"
                or not re.fullmatch(r"[0-9a-f]{40}", codigo.get("commit", ""))):
            raise ValueError("A avaliação ITC exige revisões Git preservadas")
    mudancas = subprocess.check_output(
        ["git", "diff", "--name-only", anterior["commit"], atual["commit"], "--", *FONTES_BUSCA],
        cwd=raiz, timeout=60,
    )
    if mudancas:
        raise ValueError("Fontes de busca ITC alteradas desde a seleção: " + mudancas.decode())


def _plano_final(raiz: Path, braco: str, codigo: dict) -> dict:
    if braco not in BRACOS:
        raise ValueError("Braço fora da avaliação ITC ICCSA")
    protocolo, tempo = protocolo_itc_iccsa(raiz)
    decisao, revisao = ler(raiz / DECISAO), ler(raiz / CONFIG)
    revisado = braco == "brkga_uma_chave"
    nome = revisao["nome"] if revisado else f"{decisao['nome']}_{braco}"
    metodo = "alns" if braco == "alns" else "brkga"
    area = raiz / "outputs" / "itc" / metodo / "irace"
    sintonia, selecao = area / nome, area / (nome + "_selecao")
    racing = ler(sintonia / "manifesto.json")
    if revisado:
        if racing["codigo"]["commit"] != REVISAO_RCL3 or racing["plano"] != plano_revisado(raiz):
            raise ValueError("Racing de uma chave diverge da revisão aprovada de comp05")
    elif racing["sha256"] != RACINGS_ORIGINAIS[braco]:
        raise ValueError(f"Manifesto divergente do racing original de {braco}")

    sementes = revisao["sementes_selecao"] if revisado else decisao["sementes_selecao"]
    # plano_selecao autentica o racing e os arquivos das rodadas, inclusive os sorteios.
    esperado = plano_selecao(sintonia, nome=selecao.name, sementes=sementes)
    manifesto, linhas = resultados(selecao)
    p = manifesto["plano"]
    # A origem gravada na VIX é absoluta. Conferir a pasta e o manifesto também nas cópias.
    if PureWindowsPath(p["sintonia_origem"]["pasta"]).name != sintonia.name:
        raise ValueError("Pasta de origem da seleção ITC divergente")
    esperado["sintonia_origem"]["pasta"] = p["sintonia_origem"]["pasta"]
    if (p != esperado or p["problema"] != "itc2007_cbctt" or not p["protocolo_iccsa"]
            or p["particoes"] != protocolo or p["instancias"] != protocolo["treino"]
            or p["tempo_total_s"] != tempo or p["parallel"] != 1 or identificar_braco(p) != braco
            or not racing["preservado"] or not manifesto["preservado"]
            or manifesto["ambiente"] != racing["ambiente"]
            or manifesto["ambiente"]["maquina"].upper() != "VIXNBK235659"
            or manifesto["codigo"] != racing["codigo"] or manifesto["tarefas"] != tarefas(p)):
        raise ValueError(f"Seleção de {braco} incompatível com o racing e o protocolo ICCSA")
    _conferir_codigo(raiz, manifesto["codigo"], codigo)
    entradas = {entrada["arquivo"]: manifesto["entradas_sha256"][entrada["arquivo"]]
                for entrada in p["entradas"].values()}
    conferir_fontes(entradas, raiz)
    resumo = resumo_resultados(manifesto, linhas)
    if resumo != ler(selecao / "resumo.json"):
        raise ValueError(f"Resumo de {braco} divergente dos recibos de seleção")
    vencedora = resumo["vencedor_sem_empate"]
    if vencedora is None:
        raise SelecaoITCInconclusiva(
            f"Seleção inconclusiva de {braco}: exigir vencedora única com 70/70"
        )
    cfg = next(c for c in p["configuracoes"] if c["id"] == vencedora)
    finais = decisao["sementes_final"]
    sementes_validas(finais, minimo=10)
    conferir_sementes_planejadas(p, "avaliacao_final", finais)
    usadas = sorted(set(p["sementes_utilizadas"] + p["sementes"] + p["seeds_irace"]))
    if len(finais) != 10 or set(finais).intersection(usadas):
        raise ValueError("A avaliação ITC exige as dez sementes reservadas inéditas")
    return {
        **p, "nome": nome + "_final_pos_comp05", "etapa": "avaliacao_final",
        "instancias": protocolo["avaliacao_final"], "configuracoes": [cfg],
        "sementes": finais, "sementes_utilizadas": usadas,
        "selecao_origem": {
            "tipo": "selecoes_iccsa_itc", "braco": braco,
            "pasta": selecao.relative_to(raiz).as_posix(), "codigo": manifesto["codigo"],
            "manifesto_sha256": manifesto["sha256"], "racing_sha256": racing["sha256"],
            "resumo_sha256": sha256_arquivo(selecao / "resumo.json"),
            "vencedora": vencedora, "parametros_sha256": identidade(parametros_canonicos(p, cfg)),
        },
    }


def planos_finais_itc_iccsa(raiz: Path) -> list[dict]:
    """Confere todas as seleções antes da construção das iniciais das reservadas."""
    codigo = codigo_atual()
    return [_plano_final(raiz, braco, codigo) for braco in BRACOS]


def conferir_origem_itc_iccsa(plano: dict, raiz: Path, codigo: dict) -> None:
    esperado = _plano_final(raiz, identificar_braco(plano), codigo)
    # O ALNS recebe as medições e os manifestos da etapa explícita preparar_itc.
    if esperado["metodo"] == "alns":
        for nome in esperado["instancias"]:
            entrada = plano["entradas"][nome]
            for campo in ("manifesto", "maquina_construcao", "custo_construcao_s",
                          "medicao_construcao"):
                if campo in entrada:
                    esperado["entradas"][nome][campo] = entrada[campo]
    if plano != esperado:
        raise ValueError("Plano final ITC diverge da seleção, das sementes ou do protocolo")
