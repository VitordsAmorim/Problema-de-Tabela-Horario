#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/analises/gerar_planilha_parametros.py

Gera a planilha de parametros do ALNS proposto:
    docs/parametros_espaco_busca_alns_proposto_<AAAAMMDD>.xlsx

POR QUE ESTE SCRIPT EXISTE
--------------------------
As versoes anteriores da planilha foram escritas a mao e vencerem em silencio:
em 2026-09-05 a de 01/09 ainda descrevia `taxa_resfriamento` e
`temperatura_minima` como sintonizados (sairam na decisao D9, em 02/09) e
`selecao_reativa_delta` como fixado (entrou no espaco em 04/09). O diagnostico
esta em docs/espaco_de_busca.md: "tres descricoes paralelas do espaco de busca
fora do controle de versao (duas planilhas e tres PDFs, todos vencidos)".

Aqui, TUDO QUE E NUMERO VEM DO CODIGO:
  - dominios e tipos ....... tuning/irace/scenarios/alns_proposto/parameters.txt
  - candidata inicial ...... tuning/irace/scenarios/alns_proposto/default.txt
  - defaults do projeto .... timetable/solver/alns/ufes/config.py (PARAMETROS_ALNS)
  - opcoes do irace ........ tuning/irace/scenarios/alns_proposto/scenario.txt
  - parametros so da assinatura .. inspect.signature(alns_search)
So a PROSA e escrita aqui, e cada bloco de prosa declara a data em que foi
conferido contra o codigo.

TRAVA DE COERENCIA
------------------
A classificacao (CLASSIFICACAO, abaixo) precisa cobrir TODAS as chaves de
PARAMETROS_ALNS, exatamente uma vez. Se alguem acrescentar uma chave ao
dicionario e nao classificar aqui, o script ABORTA em vez de gerar planilha
incompleta. Foi assim que se detectou, em 05/09, que `repair_ops_ativos` tinha
entrado no dicionario em 04/09 e que a contagem de docs/espaco_de_busca.md
(47) ficara defasada em um.

USO
---
    python scripts/analises/gerar_planilha_parametros.py            # data de hoje

A data do nome do arquivo vem do RELOGIO DA MAQUINA que roda o script. Rode-o
na maquina do projeto: rodar em uma maquina em UTC gera nome com a data do dia
seguinte durante a noite de Brasilia, e ai ficam duas fichas para o mesmo dia.
    python scripts/analises/gerar_planilha_parametros.py --data 20260905
    python scripts/analises/gerar_planilha_parametros.py --saida docs/outra.xlsx
"""

from __future__ import annotations

import argparse
import datetime as _dt
import inspect
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

from timetable.solver.alns.ufes.algoritmo import alns_search  # noqa: E402
from timetable.solver.alns.ufes.config import PARAMETROS_ALNS  # noqa: E402
from timetable.solver.alns.ufes.parametros import ParametrosALNS  # noqa: E402

CENARIO = RAIZ / "tuning" / "irace" / "scenarios" / "alns_reativo_740"
P_PARAMETERS = CENARIO / "parameters.txt"
P_DEFAULT = CENARIO / "default.txt"
P_SCENARIO = CENARIO / "scenario.txt"

DATA_CONFERENCIA = "2026-09-10"

# ---------------------------------------------------------------------------
# Leitura das fontes
# ---------------------------------------------------------------------------

_RE_PARAM = re.compile(
    r"^(?P<nome>[A-Za-z_][A-Za-z0-9_]*)\s+"
    r'"(?P<switch>[^"]+)"\s+'
    r"(?P<tipo>[a-z](?:,\s*log)?)\s+"
    r"\((?P<dom>[^)]*)\)\s*"
    r"(?:\|\s*(?P<cond>.+))?$"
)


def ler_parameters(caminho: Path) -> Tuple[List[dict], List[str]]:
    """Devolve (parametros declarados, restricoes da secao [forbidden])."""
    params: List[dict] = []
    forbidden: List[str] = []
    secao = None
    for linha in caminho.read_text(encoding="utf-8", errors="replace").splitlines():
        bruto = linha.rstrip()
        if not bruto.strip() or bruto.lstrip().startswith("#"):
            continue
        if bruto.strip().startswith("["):
            secao = bruto.strip().strip("[]").lower()
            continue
        if secao == "forbidden":
            forbidden.append(bruto.strip())
            continue
        if secao == "global":
            continue
        m = _RE_PARAM.match(bruto.strip())
        if not m:
            continue
        dom = [t.strip() for t in m.group("dom").split(",")]
        params.append(
            {
                "nome": m.group("nome"),
                "switch": m.group("switch").strip(),
                "tipo": m.group("tipo").replace(",", ", "),
                "minimo": dom[0],
                "maximo": dom[-1],
                "condicional": (m.group("cond") or "").strip() or "sempre ativo",
            }
        )
    return params, forbidden


def ler_default(caminho: Path) -> Dict[str, str]:
    """default.txt e POSICIONAL: ultima linha de nomes + a linha de valores."""
    nomes: Optional[List[str]] = None
    for linha in caminho.read_text(encoding="utf-8", errors="replace").splitlines():
        s = linha.strip()
        if not s or s.startswith("#"):
            continue
        campos = s.split()
        if all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", c) for c in campos):
            nomes = campos
        elif nomes is not None:
            return dict(zip(nomes, campos, strict=False))
    raise RuntimeError(f"nao achei a linha de valores em {caminho}")


def ler_opcao_scenario(texto: str, chave: str) -> str:
    m = re.search(rf"^\s*{re.escape(chave)}\s*=\s*(.+?)\s*(?:#.*)?$", texto, re.M)
    return m.group(1).strip().strip('"') if m else "(nao declarado)"


def ler_digits(caminho: Path) -> str:
    m = re.search(r"^\s*digits\s*=\s*(\d+)\s*$", caminho.read_text(encoding="utf-8", errors="replace"), re.M)
    return m.group(1) if m else "6"


# ---------------------------------------------------------------------------
# Prosa. Conferida contra o codigo em DATA_CONFERENCIA.
# ---------------------------------------------------------------------------

# Pontos de implementação; preferir nomes estáveis às linhas do arquivo.
ONDE_NO_CODIGO = {
    "minimo_destroy": "alns.py:1499 (assinatura), 2058-2060 (piso de k)",
    "fracao_destroy": "alns.py:1498 (assinatura), 2060 (formula de k)",
    "fracao_piora_inicial": "alns.py:1518 (assinatura), 1820 (T0 no modo auto)",
    "razao_declinio": "alns.py:1547 (assinatura), 1829-1842 (derivacao de T_min e beta)",
    "penalidade_nao_alocada": "alns.py:1552 (assinatura), 451-454 (_score), 2121 (uso)",
    "repair_k_regret": "alns.py:1592 (assinatura), 688 (_repair_regret), 1313 e 1342 (repasse)",
    "repair_noise_insercao": "alns.py:1593 (assinatura), 662, 718 e 897 (amplitude do ruido)",
    "repair_noise_prioridade": "alns.py:1595 (assinatura), 858 (_repair_2stage)",
    "selecao_reativa_delta": "alns.py:1515 (assinatura), 1786 e 1792 (injecao); selecao/selecao_reativa.py:152 (q_i)",
    "destroy_kappa": "alns_destroy_ops.py: _indice_potencia e destrutivos por ranking",
    "selecao_reativa_b": "selecao/selecao_reativa.py: fechamento dos segmentos",
}

# O que cada parametro sintonizado faz.
# (nome, o que faz, formula no codigo, por que esta no espaco, observacoes e riscos)
DESCRICOES: List[Tuple[str, str, str, str, str]] = [
    ("fracao_destroy", "Fração solicitada para destruição.", "k=max(3,round(f*|s|))",
     "Domínio 0,05–0,40; Røpke e Pisinger exploram limite 0,05–0,50 com regra distinta.",
     "worst_destroy remove no máximo 12. Removíveis e pedido diferem."),
    ("fracao_piora_inicial", "Piora relativa aceita inicialmente com probabilidade 0,5.",
     "T0=X*F0/ln(2)", "Kiefer: 0,04. Domínio próprio 0,01–0,30, log.",
     "Iniciais completas: FO 565 e 1685; lambda não participa de T0."),
    ("razao_declinio", "Razão final/inicial de temperatura.", "Tmin=rho*T0; beta=rho^(1/I)",
     "Três ordens de magnitude em escala log.", "Não garante busca fria nem transferência."),
    ("penalidade_nao_alocada", "Penalidade interna de exploração.", "F=FO+lambda*u",
     "100–10000 abrange 0,1–10 vezes o peso 1000 da sobrecarga.",
     "Preservação da melhor factível independe de lambda; custo externo fixo."),
    ("repair_k_regret", "Ordem do arrependimento na inserção.", "Soma(c_i-c_1), i=2..k",
     "Inclui regret-5 de Kiefer; domínio próprio 2–8.",
     "Código usa p_max_noise para alternativas faltantes; não é cópia integral do artigo."),
    ("repair_noise_insercao", "Ruído uniforme no custo de inserção.", "U(-mu*pmax,mu*pmax)",
     "Kiefer usa 0,04; domínio 0–0,20.", "pmax=550: amplitude 22 no padrão e 110 no teto."),
    ("repair_noise_prioridade", "Ruído inteiro na ordem de reinserção.", "randint(-nu,nu)",
     "Kiefer usa 6; domínio 0–12 inclui ausência de ruído.", "LD varia pouco no treino."),
    ("selecao_reativa_delta", "Concentração nas médias menores.", "Pi/Pj=(Mj/Mi)^delta",
     "Domínio próprio 0,5–12 log; verificar concentração no piloto.",
     "Sem precedente verificado para os limites exatos."),
    ("destroy_kappa", "Intensificação dentro de oito destrutivos.", "idx=floor(n*U^kappa)",
     "Kiefer usa 5; 1 é uniforme. Domínio próprio 1–10.", "Não confundir com delta reativo."),
    ("selecao_reativa_b", "Período de atualização reativa.", "B/16; floor((I-1)/B)",
     "80–140 dá 5–8,75 observações uniformes esperadas e 5–9 atualizações em 740.",
     "Critério de projeto, não garantia estatística; warm-up apenas inicial."),
]

# Derivados em tempo de execucao.
DERIVADOS = [
    (
        "taxa_resfriamento",
        "0,97",
        "beta = rho^(1/I), derivado de razao_declinio e do orcamento em iteracoes I (alns.py:1842)",
        "O valor do config.py e IGNORADO sempre que razao_declinio vem informado, o que na campanha "
        "e sempre. Com rho = 0,0476: beta = 0,970010 em I = 100 e 0,98489 em I = 200, ou seja o "
        "declinio continua terminando no fim do orcamento sem recalibrar nada.",
    ),
    (
        "temperatura_minima",
        "0,05",
        "T_min = rho x T_0 (alns.py:1841)",
        "Era ABSOLUTA e por isso incompativel com T_0 derivada da FO: 1,0 valia 73% de T_0 em VIX e "
        "0,77% em ALG. Passou a ser proporcional a T_0.",
    ),
]

# Orcamento: um dono por linha (regra adotada em 2026-09-04).
ORCAMENTO = [
    ("iters", "1500", "740", "740", "Orcamento da avaliacao. Nao e sintonizavel: o irace escolheria simplesmente rodar mais."),
    ("tempo_max_s", "3600", "1500 (teto de 25 min)", "2400 (teto)", "Teto de seguranca, nunca o orcamento operativo. O teto de 04/09 subiu de 300 para 3600 s no config.py porque com 300 s as 1500 iteracoes declaradas nunca aconteciam (a busca parava perto da iteracao 185)."),
    ("max_iters_sem_melhoria", "500", "741 (desativado)", "iters + 1 (desativado, target_runner.py:272)", "PRECISA sair do caminho: se disparasse, uma avaliacao rodaria menos iteracoes que as outras e a igualdade de orcamento se perderia."),
]

# Fixos e ativos: governam a versao-base.
FIXOS_ATIVOS = [
    (n, str(PARAMETROS_ALNS[n]), "protocolo.toml / config.py",
     "Consulte docs/espaco_de_busca.md para o efeito e a procedência.")
    for n in ['avaliacao_incremental', 'selecao_operador', 'destroy_ops_ativos', 'repair_ops_ativos', 'temperatura_inicial_modo', 'resfriamento_modo', 'checar_regras_de_dominio', 'worst_sample_size', 'destroy_beta', 'minimo_destroy']
]

# Inertes: nao tem efeito nenhum na versao-base.
INERTES = [
    ("destroy_limit_decrescente", "False", "Feature desligada", "Fixado em 0 pelos DOIS wrappers (mais forte que o default: mesmo voltando ao parameters.txt, o wrapper sobreporia). Feature de Kiefer et al. (2017), Sec. 3.1.3, ausente dos pseudocodigos A1 e A2."),
    ("destroy_pct_inicial", "0,30", "Depende do anterior", "Inerte: so opera com o limite decrescente ligado."),
    ("destroy_delta", "3", "Depende do primeiro", "Inerte: so opera com o limite decrescente ligado."),
    ("penalidade_adaptativa", "False", "Feature desligada", "Fixado em 0 pelos DOIS wrappers. Alem de ausente do pseudocodigo, foi medido que nao funciona neste orcamento: em ALG_20232 o ALNS recebia grade completa e devolvia melhor solucao com 3 aulas fora."),
    ("penalidade_alpha", "1,001", "Depende do anterior", "Inerte: so opera com a penalidade adaptativa ligada."),
    ("penalidade_p_max", "None", "Depende do anterior", "Inerte: so opera com a penalidade adaptativa ligada."),
    ("reheat_ativo", "False", "Feature desligada", "Default do config.py. O pseudocodigo aprovado OMITE o reheat de proposito e declara a omissao."),
    ("reheat_iters", "1500", "Depende do anterior", "Inerte. Mesmo com reheat ligado nunca dispararia: exige 1500 iteracoes sem melhoria, mas max_iters_sem_melhoria = 500 aborta antes."),
    ("reheat_psi", "0,04", "Depende do reheat", "Inerte: so opera com reheat ligado."),
    ("reaction_factor", "0,20", "Esquema de pesos R&P desligado", "pesos_rp_ativos = sel_reativa_d is None (alns.py:1894). Com selecao_reativa no comando, e falso, e a atualizacao dos pesos nunca acontece (alns.py:2294)."),
    ("tamanho_segmento", "100", "Esquema de pesos R&P desligado", "Idem. Nao confundir com selecao_reativa_b, que e o B da selecao reativa e ESSE opera."),
    ("peso_minimo", "0,0", "Esquema de pesos R&P desligado", "Idem."),
    ("usar_scores_kiefer", "True", "Esquema de pesos R&P desligado", "Idem. A recompensa continua sendo CALCULADA a cada iteracao e depois descartada: nao altera a busca, mas e trabalho inutil e fonte de confusao ao ler o codigo."),
    ("sigma1", "30,0", "Esquema de pesos R&P desligado", "Idem."),
    ("sigma2", "15,0", "Esquema de pesos R&P desligado", "Idem."),
    ("sigma3", "18,0", "Esquema de pesos R&P desligado", "Idem."),
    ("reward_best", "8,0", "Esquema de pesos R&P desligado", "Idem."),
    ("reward_improve", "4,0", "Esquema de pesos R&P desligado", "Idem."),
    ("reward_accept", "1,5", "Esquema de pesos R&P desligado", "Idem."),
    ("reward_reject", "0,5", "Esquema de pesos R&P desligado", "Idem."),
    ("normalizar_pesos_por_tempo", "True", "Esquema de pesos R&P desligado", "Aparece como ligada no divergencias_codigo_vs_pseudocodigo.md, mas NAO opera: depende de pesos_rp_ativos (alns.py:1964). Importa mais do que parece: se operasse, a trajetoria da busca dependeria de tempo de parede e portanto da carga da maquina, e nenhuma medicao sob paralelismo seria confiavel."),
    ("operador_referencia_tempo", "2stage_best_repair", "Esquema de pesos R&P desligado", "Idem."),
    ("temperatura_inicial", "5,0", "Motivo proprio", "Inerte porque o modo e auto: no ramo auto ela nao e lida em lugar nenhum (alns.py:1808-1820)."),
    ("repair_p_max_noise", "None", "Motivo proprio", "None significa estimar dos pesos das softs por estimar_p_max (alns.py:1985). Nao e valor fixo, e ausencia de sobreposicao."),
    ("debug", "False", "Motivo proprio", "Forcado pelo target_runner."),
    ("debug_intervalo", "10", "Motivo proprio", "Inerte com debug desligado."),
]

# Existem na assinatura de alns_search e NAO em PARAMETROS_ALNS.
SO_ASSINATURA = [
    ("criterio_parada", "iteracoes", "Nao",
     "Protocolo de parada: iteracoes preserva o contrato antigo; tempo usa teto temporal."),
    ("progresso", "None", "Nao", "Callback de observabilidade. Não consome números aleatórios nem altera a seleção."),
    ("operator_metrics", "None", "Nao", "Gancho de instrumentação; não é parâmetro de busca."),
]

# Fixo fora do PARAMETROS_ALNS.
FORA_DO_DICIONARIO = [
    ("Construtivo", "fo_gulosa_cpp", "CONSTRUTIVO_PADRAO, target_runner.py; --construtivo nos wrappers", "O objeto da sintonia e o ALNS, nao o construtivo. Toda avaliacao parte da mesma solucao inicial para que a comparacao seja sobre os parametros."),
    ("Variante de janelas", "periodos_vagos", "VARIANTE_JANELAS, target_runner.py", ""),
    ("Explosao (construtivo)", "ativada, profundidade ilimitada, fator_limite = 0,5", "PARAMETROS_EXPLOSAO, config.py", ""),
    ("Portfolio de operadores", "16 destrutivos, 11 reparos", "alns_destroy_ops.py, REPAIR_OPERATOR_STATES", "NAO e parametro do irace: cortar operador nao reduz o espaco de busca. Mas e o que decide se a selecao reativa opera (ver a aba Selecao reativa)."),
    ("rng", "um unico random.Random(seed) alimenta construtivo E ALNS", "target_runner.py", ""),
    ("PYTHONHASHSEED", "0", "export nos dois wrappers (target-runner:65, target-runner.bat:93), desde 04/09/2026", "Fixado em 04/09 nos dois wrappers e nos dois launchers, sempre na forma \"so define se ainda nao estiver definida\", e gravado no manifesto.txt e no JSON de run (runner.py:1032). Medido em 04/09: responde por 64% da variancia residual, mas fixar NAO reduz o desvio residual, so torna a trajetoria repetivel (retratacao de 04/09). Resta a causa raiz, a ordem de iteracao de set/dict."),
]

# Selecao reativa: por que o mecanismo nao opera no orcamento da sintonia.
SELECAO_REATIVA_TABELA = [
    ("100 iteracoes", "16", "1, na ultima iteracao", "Uniforme de ponta a ponta"),
    ("200 iteracoes (orcamento atual)", "16", "2", "Uniforme na 1a metade; distribuicao adaptada, estimada de ~6 amostras por operador, na 2a"),
    ("740 iteracoes (avaliacao final)", "16", "7", "O mecanismo opera"),
    ("1500 iteracoes (default de producao)", "16", "15", "O regime que o mecanismo pressupoe"),
]

SELECAO_REATIVA_PORTFOLIO = [
    ("16 (hoje)", "80", "400", "146 h, seis dias"),
    ("11", "55", "275", "100 h"),
    ("8", "40", "200", "73 h (o orcamento atual)"),
    ("6", "30", "150", "55 h"),
    ("4", "20", "100", "37 h"),
]

MUDANCAS = [
    ("razao_declinio", "Nao existia", "SINTONIZADO, r,log, (0,0001; 0,1)", "Decisao D9, 02/09/2026. Entrou no lugar de dois parametros absolutos do cronograma."),
    ("taxa_resfriamento", "SINTONIZADO, r, (0,900; 0,999)", "DERIVADO de razao_declinio e de I", "Decisao D9. 46,9% da amplitude do dominio antigo nao completava o declinio em I = 100."),
    ("temperatura_minima", "SINTONIZADO, r, (0,001; 1,0)", "DERIVADO: T_min = rho x T_0", "Decisao D9. Era absoluta enquanto T_0 ja era relativa a FO."),
    ("selecao_reativa_delta", "FIXADO em 2,0 pelos wrappers", "SINTONIZADO, r,log, (0,5; 12,0)", "04/09/2026. A fixacao foi removida dos dois wrappers; selecao_reativa_b continua fixado."),
    ("repair_ops_ativos", "So na assinatura do alns_search", "No PARAMETROS_ALNS, fixo ativo (None)", "04/09/2026. Sem ele a campanha nunca conseguiria cortar o portfolio de reparos."),
    ("iters (sintonia)", "100 por avaliacao", "200 por avaliacao", "Decisao de 03/09/2026. Dobra o numero de recalculos da selecao reativa, de 1 para 2."),
    ("tempo_max_s (teto da sintonia)", "600 s", "2400 s", "03/09/2026. Com teto 600 e I = 100, o teto CORTOU 31 avaliacoes antes das 100 iteracoes, quebrando a igualdade de orcamento em 2,6% delas."),
    ("maxExperiments", "1200", "2400", "03/09/2026. Com 8 parametros dava 300 por parametro; com os 9 de hoje da 267, ainda acima dos 200 da regra de bolso."),
    ("PYTHONHASHSEED", "nao fixado", "fixado em 0 e gravado no JSON de run", "04/09/2026. Medido: responde por 64% da variancia residual."),
    ("tempo_max_s (config.py)", "300 s", "3600 s", "04/09/2026. Com 300 s as 1500 iteracoes declaradas no proprio config.py nunca aconteciam."),
]

# ---------------------------------------------------------------------------
# Classificacao: precisa cobrir PARAMETROS_ALNS por inteiro
# ---------------------------------------------------------------------------

def montar_classificacao(sintonizados: List[str]) -> Dict[str, str]:
    cls: Dict[str, str] = {}
    for n in sintonizados:
        cls[n] = "Sintonizado pelo irace"
    for n, *_ in DERIVADOS:
        cls[n] = "Derivado dos sintonizados"
    for n, *_ in ORCAMENTO:
        cls[n] = "Orcamento, fixado por fora"
    for n, *_ in FIXOS_ATIVOS:
        cls[n] = "Fixo e ativo"
    for n, *_ in INERTES:
        cls[n] = "Inerte"
    return cls


def conferir_cobertura(cls: Dict[str, str]) -> None:
    chaves = set(PARAMETROS_ALNS)
    faltando = sorted(chaves - set(cls))
    sobrando = sorted(set(cls) - chaves)
    if faltando or sobrando:
        raise SystemExit(
            "TRAVA DE COERENCIA: a classificacao nao bate com PARAMETROS_ALNS.\n"
            f"  no dicionario e nao classificados: {faltando}\n"
            f"  classificados e fora do dicionario: {sobrando}\n"
            "Classifique a chave nova neste script antes de gerar a planilha."
        )


# ---------------------------------------------------------------------------
# Estilo
# ---------------------------------------------------------------------------

AZUL = "1F3864"
AZUL_CLARO = "D9E2F3"
CINZA = "F2F2F2"
BORDA = Border(*[Side(style="thin", color="BFBFBF")] * 4)

F_TITULO = Font(bold=True, size=14, color=AZUL)
F_SUB = Font(size=9, italic=True, color="595959")
F_CAB = Font(bold=True, size=10, color="FFFFFF")
F_NOTA = Font(size=9, italic=True, color="595959")
F_MONO = Font(name="Consolas", size=10)

A_WRAP = Alignment(wrap_text=True, vertical="top")
A_CAB = Alignment(wrap_text=True, vertical="center", horizontal="center")


def _altura(texto: str, ncols: int) -> float:
    """Excel nao auto-ajusta altura de celula mesclada: calcula na mao."""
    chars_por_linha = max(60, 16 * ncols)
    linhas = max(1, -(-len(texto) // chars_por_linha))
    return 14.0 * linhas + 4.0


def titulo(ws, texto: str, sub: str, ncols: int) -> int:
    ws.cell(row=1, column=1, value=texto).font = F_TITULO
    ws.cell(row=2, column=1, value=sub).font = F_SUB
    ws.cell(row=2, column=1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    ws.row_dimensions[2].height = _altura(sub, ncols)
    return 4


def cabecalho(ws, linha: int, nomes: List[str]) -> None:
    for j, nome in enumerate(nomes, start=1):
        c = ws.cell(row=linha, column=j, value=nome)
        c.font = F_CAB
        c.fill = PatternFill("solid", fgColor=AZUL)
        c.alignment = A_CAB
        c.border = BORDA
    ws.row_dimensions[linha].height = 30


def corpo(ws, linha0: int, linhas: List[list], larguras: List[float], zebra: bool = True) -> int:
    for i, dados in enumerate(linhas):
        r = linha0 + i
        for j, v in enumerate(dados, start=1):
            c = ws.cell(row=r, column=j, value=v)
            c.alignment = A_WRAP
            c.border = BORDA
            if zebra and i % 2 == 1:
                c.fill = PatternFill("solid", fgColor=CINZA)
    for j, w in enumerate(larguras, start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    return linha0 + len(linhas)


def notas(ws, linha: int, textos: List[str], ncols: int) -> int:
    r = linha + 1
    for t in textos:
        ws.cell(row=r, column=1, value=t).font = F_NOTA
        ws.cell(row=r, column=1).alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncols)
        ws.row_dimensions[r].height = _altura(t, ncols)
        r += 1
    return r


# ---------------------------------------------------------------------------
# Abas
# ---------------------------------------------------------------------------

def aba_ficha(wb, params, defaults, digits, forbidden, data_str):
    ws = wb.active
    ws.title = "Ficha tecnica"
    ncols = 13
    r = titulo(
        ws,
        f"Espaco de busca do irace: {len(params)} parametros do ALNS proposto",
        f"Cenario alns_reativo_740, estado de {data_str}. Dominios e tipos: parameters.txt. "
        f"Defaults: timetable/solver/alns/ufes/config.py (PARAMETROS_ALNS). Candidata inicial: default.txt. "
        f"Gerado por scripts/analises/gerar_planilha_parametros.py, que le os tres arquivos.",
        ncols,
    )
    cabecalho(ws, r, ["N", "Parametro", "Switch do irace", "Tipo irace", "Tipo Python",
                      "Minimo", "Maximo", "Incremento", "Valores distintos", "Condicional",
                      "Default do codigo", "Candidata inicial", "Onde no codigo"])
    linhas = []
    for i, p in enumerate(params, start=1):
        inteiro = p["tipo"].startswith("i")
        passo = 1 if inteiro else float(f"1e-{digits}")
        default = PARAMETROS_ALNS.get(p["nome"], "(fora do PARAMETROS_ALNS)")
        default = "None (não sobreposto)" if default is None else default
        linhas.append([
            i, p["nome"], p["switch"], p["tipo"], "int" if inteiro else "float",
            float(p["minimo"]), float(p["maximo"]), passo,
            f'=IFERROR(ROUND((G{r + i}-F{r + i})/H{r + i},0)+1,"")',
            p["condicional"], default, defaults.get(p["nome"], ""),
            ONDE_NO_CODIGO.get(p["nome"], ""),
        ])
    fim = corpo(ws, r + 1, linhas,
                [4, 26, 30, 10, 11, 10, 10, 12, 15, 14, 18, 16, 52])
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A{r}:M{fim - 1}"
    notas(ws, fim, [
        "Cenário alns_reativo_740: 10 parâmetros; piso de destruição fixo em 3.",
        "I=740; B é sintonizado entre 80 e 140, sem sobreposição nos wrappers.",
        "A referência rho=0,0476 difere do cronograma absoluto de produção.",
        "Fontes: parameters.txt, default.txt e protocolo.toml do cenário.",
        "Justificativas: docs/espaco_de_busca.md.",
    ], ncols)


def aba_descricoes(wb, data_str):
    ws = wb.create_sheet("O que cada um faz")
    ncols = 6
    r = titulo(ws, "O papel de cada parametro no algoritmo",
               f"Descricoes derivadas dos modulos em timetable/solver/alns/ufes/ e "
               f"timetable/solver/alns/selecao/selecao_reativa.py, conferidas em {data_str}. "
               f"As formulas sao transcritas do codigo, nao do artigo.", ncols)
    cabecalho(ws, r, ["N", "Parametro", "O que faz", "Formula no codigo",
                      "Por que esta no espaco de busca", "Observacoes e riscos"])
    linhas = [[i, n, faz, form, por, obs]
              for i, (n, faz, form, por, obs) in enumerate(DESCRICOES, start=1)]
    fim = corpo(ws, r + 1, linhas, [4, 26, 62, 46, 62, 70])
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A{r}:F{fim - 1}"


def aba_derivados(wb, data_str):
    ws = wb.create_sheet("Derivados e orcamento")
    ncols = 5
    r = titulo(ws, "Derivados em tempo de execucao, e os tres orcamentos",
               "Derivado nao e o mesmo que fixado: derivado e calculado dentro do alns.py a partir "
               "de outros parametros, e ninguem o sobrepoe, nem o config.py. Orcamento tem um dono "
               "por coluna, regra adotada em 2026-09-04.", ncols)
    cabecalho(ws, r, ["Parametro", "Valor em config.py", "O que vale de fato", "Observacao"])
    linhas = [[n, v, f, obs] for n, v, f, obs in DERIVADOS]
    fim = corpo(ws, r + 1, linhas, [])
    for rr in range(r, fim):  # a observacao ocupa D:E, para nao ficar espremida
        ws.merge_cells(start_row=rr, start_column=4, end_row=rr, end_column=5)

    r2 = fim + 2
    ws.cell(row=r2, column=1, value="Orcamento: um dono por linha").font = F_TITULO
    r2 += 1
    cabecalho(ws, r2, ["Parametro", "config.py (ultimo recurso)",
                       "experimento.toml (avaliacao final)", "Wrappers do irace (sintonia)",
                       "Por que nao sao iguais"])
    linhas2 = [[n, a, b, c, obs] for n, a, b, c, obs in ORCAMENTO]
    fim2 = corpo(ws, r2 + 1, linhas2, [30, 22, 32, 36, 74])
    notas(ws, fim2, [
        "Igualar os tres seria ERRADO: sintonizar em orcamento curto e avaliar em orcamento longo "
        "e a decisao D1. O 740 do experimento.toml sao os 20 min da D1 divididos por 1,62 s por "
        "iteracao, medido na ALG_20232 com a configuracao default em 04/09, e e PROVISORIO ate a "
        "configuracao sintonizada existir.",
        "O JSON de run grava o bloco orcamento_alns com o valor efetivo e o PYTHONHASHSEED, para "
        "que nao se dependa de adivinhar qual dos tres valeu.",
        "DESCASAMENTO DE REGIME A DECLARAR: a configuracao e sintonizada com 200 iteracoes, onde a "
        "selecao reativa quase nao opera, e aplicada com 740, onde opera. E uma ameaca a validade, "
        "e e o que o teste pareado default contra sintonizado a 20 min mede.",
    ], ncols)


def aba_fixos(wb, data_str):
    ws = wb.create_sheet("Fixos ativos")
    ncols = 4
    r = titulo(ws, f"Fixos e ativos: {len(FIXOS_ATIVOS)} parametros que governam a versao-base",
               "Nao entram no espaco de busca, mas mudam a busca. Fixado pelo wrapper e uma "
               "SOBREPOSICAO FINAL: vem depois do \"$@\" / %*, entao nada que o irace mande a "
               "altera. O sintoma de esquecer isso e silencioso: o irace sorteia o valor, registra "
               "nos logs e nas elites, e nenhuma avaliacao o executa (piloto de 25/08).", ncols)
    cabecalho(ws, r, ["Parametro", "Valor fixado", "Quem fixa", "Por que esta fora do espaco"])
    fim = corpo(ws, r + 1, [[a, b, c, d] for a, b, c, d in FIXOS_ATIVOS], [28, 22, 40, 100])
    ws.freeze_panes = "A5"

    r2 = fim + 2
    ws.cell(row=r2, column=1, value="Fixo fora do PARAMETROS_ALNS").font = F_TITULO
    r2 += 1
    cabecalho(ws, r2, ["O que", "Valor", "Onde", "Observacao"])
    corpo(ws, r2 + 1, [[a, b, c, d] for a, b, c, d in FORA_DO_DICIONARIO], [28, 22, 40, 100])


def aba_inertes(wb, data_str):
    ws = wb.create_sheet("Inertes")
    ncols = 4
    r = titulo(ws, f"Inertes: {len(INERTES)} parametros sem efeito nenhum na versao-base",
               "Nao atrapalham a busca, atrapalham a leitura: qualquer tabela de parametros gerada "
               "a partir do PARAMETROS_ALNS sem esta classificacao descreve um algoritmo que nao e "
               "o que roda.", ncols)
    cabecalho(ws, r, ["Parametro", "Valor", "Motivo da inercia", "Detalhe"])
    fim = corpo(ws, r + 1, [[a, b, c, d] for a, b, c, d in INERTES], [30, 22, 34, 104])
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A{r}:D{fim - 1}"

    r2 = fim + 2
    ws.cell(row=r2, column=1, value="So na assinatura de alns_search, invisiveis ao config.py").font = F_TITULO
    r2 += 1
    cabecalho(ws, r2, ["Parametro", "Default", "Tem efeito?", "O que faz"])
    corpo(ws, r2 + 1, [[a, b, c, d] for a, b, c, d in SO_ASSINATURA], [30, 22, 34, 104])


def aba_selecao(wb, data_str):
    ws = wb.create_sheet("Selecao reativa")
    ncols = 4
    r = titulo(ws, "No orcamento da sintonia, a selecao reativa opera como selecao uniforme",
               "E o ponto mais importante do levantamento de 04/09 e precisa entrar na leitura de "
               "qualquer resultado: o mecanismo que e a contribuicao central da dissertacao esta "
               "quase inerte no regime em que os parametros sao sintonizados.", ncols)
    cabecalho(ws, r, ["Orcamento", "Iteracoes de warm-up (destroy)", "Recalculos uteis",
                      "Regime efetivo"])
    fim = corpo(ws, r + 1, [list(t) for t in SELECAO_REATIVA_TABELA], [34, 30, 22, 70])
    notas(ws, fim, [
        "O recalculo roda em `if iteracao % selecao_reativa_b == 0` (alns.py:2144) com B = 100, "
        "entao sao floor(I/B) recalculos. O escolher() da classe (selecao_reativa.py:114-121) "
        "comeca com warm-up: enquanto houver operador nunca escolhido, ele e sorteado da fila de "
        "pendentes, sem consultar probabilidade nenhuma. O portfolio tem 16 destrutivos e 11 "
        "reparos.",
        "Agravante que a nota do parameters.txt nao menciona: no atualizar(), operador NAO usado no "
        "segmento recebe mi = media_global (selecao_reativa.py:151), isto e, e puxado de volta para "
        "o neutro. Com B/P < 1 a maioria dos operadores fica sem amostra e tem a probabilidade "
        "reneutralizada a cada recalculo: o mecanismo nao e so ruidoso, ele churna.",
    ], ncols)

    r2 = fim + 4
    ws.cell(row=r2, column=1, value="O que impede o mecanismo de operar e o TAMANHO DO PORTFOLIO").font = F_TITULO
    r2 += 1
    ws.cell(row=r2, column=1, value="Condicoes: B = m x P e I >= S x B, com m >= 5 amostras por "
                                    "operador por segmento e S >= 5 recalculos. m e S sao escolhas "
                                    "de julgamento, NAO medicoes. Parede calculada sobre 316 s por "
                                    "avaliacao medidos a I = 100 e concorrencia de 5,77x medida em "
                                    "04/09, para 2400 avaliacoes.").font = F_NOTA
    ws.cell(row=r2, column=1).alignment = A_WRAP
    ws.merge_cells(start_row=r2, start_column=1, end_row=r2, end_column=ncols)
    ws.row_dimensions[r2].height = 42
    r2 += 1
    cabecalho(ws, r2, ["P = max(|D|, |R|)", "B = 5P", "I minimo", "Parede da campanha nesse I"])
    fim2 = corpo(ws, r2 + 1, [list(t) for t in SELECAO_REATIVA_PORTFOLIO], [34, 30, 22, 70])
    notas(ws, fim2, [
        "Leitura: com 27 operadores, fazer o mecanismo funcionar custa seis dias de maquina. "
        "Cortar o portfolio para 6 a 8 por distribuicao traz a exigencia para dentro do orcamento "
        "que ja esta em uso. Isso reposiciona a triagem de sensibilidade (decisao D8): ela nao e so "
        "parcimonia, e o que torna a contribuicao central operacional.",
        "Para reativar selecao_reativa_b no espaco: cortar AS DUAS listas em config.py, remover as "
        "linhas de fixacao dos DOIS wrappers, acrescentar a coluna ao default.txt (que e "
        "POSICIONAL) e conferir o orcamento. So reescrever o parameters.txt nao basta.",
    ], ncols)


def aba_mudancas(wb, data_str):
    ws = wb.create_sheet("Mudancas desde 01-09")
    ncols = 4
    r = titulo(ws, "O que mudou entre a ficha de 01/09/2026 e esta",
               "A planilha anterior descrevia nove parametros que ja nao sao os de hoje. Esta aba "
               "existe para que ninguem cite a ficha velha por engano.", ncols)
    cabecalho(ws, r, ["Item", "Estado em 01/09/2026", "Estado atual", "Motivo e data"])
    corpo(ws, r + 1, [list(t) for t in MUDANCAS], [30, 34, 40, 90])
    ws.freeze_panes = "A5"


def aba_contagem(wb, cls, sintonizados):
    ws = wb.create_sheet("Contagem")
    ncols = 3
    contagens = {}
    for v in cls.values():
        contagens[v] = contagens.get(v, 0) + 1
    ordem = ["Sintonizado pelo irace", "Derivado dos sintonizados", "Orcamento, fixado por fora",
             "Fixo e ativo", "Inerte"]
    efeito = {
        "Sintonizado pelo irace": "Sim",
        "Derivado dos sintonizados": "Sim (o valor do config.py e ignorado)",
        "Orcamento, fixado por fora": "Sim",
        "Fixo e ativo": "Sim; ver protocolo.toml e config.py",
        "Inerte": "Mecanismo desligado ou ausência de sobreposição",
    }
    r = titulo(ws, f"Contagem final: {len(PARAMETROS_ALNS)} parametros em PARAMETROS_ALNS",
               "Conferida por trava automatica no script gerador: a classificacao precisa cobrir "
               "todas as chaves do dicionario, exatamente uma vez, ou a planilha nao e gerada.",
               ncols)
    cabecalho(ws, r, ["Categoria", "Quantos", "Efeito na busca"])
    linhas = [[k, contagens.get(k, 0), efeito[k]] for k in ordem]
    linhas.append(["TOTAL em PARAMETROS_ALNS", sum(contagens.values()), ""])
    linhas.append(["So na assinatura de alns_search", len(SO_ASSINATURA),
                   "Observabilidade: progresso e operator_metrics"])
    fim = corpo(ws, r + 1, linhas, [40, 12, 60])
    for j in range(1, 4):  # linha de TOTAL em negrito
        ws.cell(row=r + len(ordem) + 1, column=j).font = Font(bold=True, size=10, color=AZUL)
    inertes = contagens.get("Inerte", 0)
    notas(ws, fim, [
        f"A categoria Inerte reúne {inertes} entradas com mecanismos desligados ou valores "
        "sem sobreposição. repair_p_max_noise=None solicita estimativa dos pesos, "
        "portanto não significa que o ruído esteja desligado.",
        "Contagens verificadas por scripts/manutencao/verificar_consistencia_docs.py; "
        "a classificação refere-se ao cenário alns_reativo_740, de 10/09/2026.",
    ], ncols)


def aba_notas(wb, texto_scenario, data_str, commit):
    ws = wb.create_sheet("Notas e fontes")
    ncols = 2
    r = titulo(ws, "Como ler esta planilha", "", ncols)
    itens = [
        ("Escopo", f"Todos os {len(PARAMETROS_ALNS)} parametros de PARAMETROS_ALNS, classificados "
                   f"por efeito na versao-base, mais os que existem so na assinatura de "
                   f"alns_search. Estado de {data_str}."),
        ("Vocabulario", "DEFAULT e o valor em config.py, que qualquer camada acima sobrepoe. "
                        "FIXADO PELO WRAPPER e passado na linha de comando depois do \"$@\" / %*, "
                        "e ninguem o sobrepoe sem editar os dois wrappers. DERIVADO e calculado "
                        "dentro do alns.py a partir de outros parametros e nao e configuracao. "
                        "Confundir os tres ja causou defeito silencioso neste projeto."),
        ("Tipo irace", "i = inteiro, r = real, c = categorico. O sufixo log indica transform = "
                       "log: o irace amostra uniformemente em ln(x), o que da o mesmo peso a cada "
                       "ordem de grandeza. No irace 4.x o sufixo vai no TIPO, nao no dominio."),
        ("Condicional", "Nao ha parametro condicional desde 01/09/2026."),
        ("Instancias", "Treino: ALG_20232 e VIX_20232, 6 repeticoes cada, 12 linhas em "
                       "tuning/irace/instances/train.txt. Teste: ALG_20241 e VIX_20241, 5 cada, 10 "
                       "linhas em test.txt. Os conjuntos sao DISJUNTOS: nenhuma instancia do tuning "
                       "entra na avaliacao final."),
        ("Opcoes do irace", texto_scenario),
        ("Regeneracao", "python scripts/analises/gerar_planilha_parametros.py. Le parameters.txt, "
                        "default.txt, scenario.txt e PARAMETROS_ALNS; so a prosa e escrita no "
                        "script. Rode-o de novo a cada mudanca do espaco de busca em vez de editar "
                        "a planilha a mao."),
        ("Arquivos de origem", "tuning/irace/scenarios/alns_proposto/{parameters,default,scenario}.txt; "
                               "tuning/irace/{target-runner,target-runner.bat,target_runner.py}; "
                               "timetable/solver/{alns.py,config.py}; "
                               "timetable/solver/alns/selecao/selecao_reativa.py; "
                               "config/ufes/experimento.toml; docs/espaco_de_busca.md."),
        ("Commit", commit),
        ("Pendencia aberta", "Enquanto _custo_insercao_alns reavaliar a grade inteira em vez de "
                             "calcular delta, o orcamento por avaliacao continua sendo o teto "
                             "pratico, e com ele a selecao reativa nao opera. O caminho de maior "
                             "retorno e o profiling do ALNS, nao o ajuste do numero de "
                             "experimentos."),
    ]
    fim = corpo(ws, r, [[a, b] for a, b in itens], [26, 118], zebra=False)
    for i in range(r, fim):
        ws.cell(row=i, column=1).font = Font(bold=True, size=10, color=AZUL)
        ws.cell(row=i, column=1).fill = PatternFill("solid", fgColor=AZUL_CLARO)


# ---------------------------------------------------------------------------
# Arquivamento da ficha anterior
# ---------------------------------------------------------------------------

def _arquivar_fichas_anteriores(saida: Path) -> None:
    """Move para docs/historico/ toda ficha em docs/ que nao seja a recem-gerada.

    POR QUE ISTO EXISTE
    -------------------
    O nome da ficha carrega a data (`date.today()`), e
    `scripts/manutencao/verificar_consistencia_docs.py` FALHA quando ha mais de uma ficha em
    `docs/`, por decisao deliberada: ficha paralela e o defeito que aquele
    verificador existe para impedir. As duas coisas juntas significam que gerar a
    ficha em um dia novo derruba a suite ate alguem mover a anterior a mao.

    Aconteceu duas vezes em dois dias: 09/09/2026 na maquina do experimento e
    10/09/2026 no segundo computador, nas duas vezes durante a validacao de
    ambiente, porque o proprio bloco de testes do README manda rodar este
    gerador antes do pytest.

    A política de manter uma ficha corrente e arquivar as anteriores em
    `docs/historico/` está consolidada em `docs/ACERVO_RESULTADOS.md`.
    O gerador aplica essa política sem depender de movimentação manual.

    Garantias: nada e apagado; nada em `docs/historico/` e sobrescrito (colisao
    de nome recebe sufixo numerico); e o arquivamento so roda quando a saida esta
    em `docs/`, para que um `--saida` apontando para fora nao mexa em `docs/`.
    """
    pasta_docs = RAIZ / "docs"
    if saida.parent.resolve() != pasta_docs.resolve():
        return
    historico = pasta_docs / "historico"
    for antiga in sorted(pasta_docs.glob("parametros_espaco_busca_alns_proposto_*.xlsx")):
        if antiga.resolve() == saida.resolve():
            continue
        historico.mkdir(parents=True, exist_ok=True)
        destino = historico / antiga.name
        contador = 1
        while destino.exists():
            destino = historico / f"{antiga.stem}_{contador}{antiga.suffix}"
            contador += 1
        antiga.replace(destino)
        print(f"    ficha anterior arquivada: docs/historico/{destino.name}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default=None, help="AAAAMMDD para o nome do arquivo (default: hoje)")
    ap.add_argument("--saida", default=None, help="caminho completo do .xlsx")
    args = ap.parse_args()

    data = args.data or _dt.date.today().strftime("%Y%m%d")
    data_str = f"{data[6:8]}/{data[4:6]}/{data[0:4]}"
    saida = Path(args.saida) if args.saida else (
        RAIZ / "docs" / f"parametros_espaco_busca_alns_proposto_{data}.xlsx"
    )

    params, forbidden = ler_parameters(P_PARAMETERS)
    defaults = ler_default(P_DEFAULT)
    digits = ler_digits(P_PARAMETERS)
    texto_cenario = P_SCENARIO.read_text(encoding="utf-8", errors="replace")

    nomes_espaco = [p["nome"] for p in params]
    if set(nomes_espaco) != set(defaults):
        raise SystemExit(
            "TRAVA DE COERENCIA: parameters.txt e default.txt divergem.\n"
            f"  parameters.txt: {sorted(nomes_espaco)}\n"
            f"  default.txt   : {sorted(defaults)}\n"
            "O default.txt e POSICIONAL: precisa ter exatamente as colunas do espaco."
        )
    if nomes_espaco != list(defaults):
        raise SystemExit(
            "TRAVA DE COERENCIA: a ORDEM das colunas do default.txt nao bate com o parameters.txt."
        )

    cls = montar_classificacao(nomes_espaco)
    conferir_cobertura(cls)

    # A configuração tipada deve preservar todos os nomes dos registros planos.
    if ParametrosALNS.nomes() != set(PARAMETROS_ALNS):
        raise SystemExit("TRAVA DE COERENCIA: ParametrosALNS diverge de PARAMETROS_ALNS.")
    # Instrumentação é separada dos parâmetros científicos na assinatura.
    sig = inspect.signature(alns_search)
    so_sig = [n for n in sig.parameters
              if n not in PARAMETROS_ALNS and sig.parameters[n].default is not inspect._empty
              and n not in ("rng", "parametros")]
    declarados = {n for n, *_ in SO_ASSINATURA}
    if set(so_sig) != declarados:
        raise SystemExit(
            "TRAVA DE COERENCIA: os parametros so-da-assinatura mudaram.\n"
            f"  no codigo: {sorted(so_sig)}\n"
            f"  na planilha: {sorted(declarados)}"
        )

    opcoes = ", ".join(
        f"{k} = {ler_opcao_scenario(texto_cenario, k)}"
        for k in ["maxExperiments", "mu", "firstTest", "eachTest", "testType", "confidence",
                  "elitist", "testNbElites", "testIterationElites", "targetRunnerRetries",
                  "parallel", "seed", "debugLevel"]
    )

    try:
        import subprocess
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ,
                                capture_output=True, text=True, timeout=20).stdout.strip()
        sujo = subprocess.run(["git", "status", "--porcelain"], cwd=RAIZ,
                              capture_output=True, text=True, timeout=20).stdout.strip()
        commit = f"{commit}{' mais alteracoes nao commitadas' if sujo else ' (arvore limpa)'}"
    except Exception:
        commit = "(nao foi possivel ler o git)"

    wb = Workbook()
    aba_ficha(wb, params, defaults, int(digits), forbidden, data_str)
    aba_descricoes(wb, data_str)
    aba_contagem(wb, cls, nomes_espaco)
    ws = wb.create_sheet("Protocolo")
    ws.append(["Cenário", "alns_reativo_740"])
    ws.append(["Orçamento", "740 iterações; teto de segurança 2400 s"])
    ws.append(["Piloto", "12 configurações (referência + 11 sorteadas), 5 sementes, 2 instâncias"])
    ws.append(["Base", "Iniciais salvas; Python 3.11.9; PYTHONHASHSEED=0; periodos_vagos"])
    ws.append(["Referência", "rho=0,0476; distinta do padrão de produção beta=0,97/Tmin=0,05"])
    ws.append(["Justificativas", "docs/espaco_de_busca.md"])
    ws.append(["irace", opcoes])
    ws.append(["Código", commit])
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 100
    for row in ws:
        ws.row_dimensions[row[0].row].height = 44
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(saida)
    print(f"OK  {saida}")
    _arquivar_fichas_anteriores(saida)
    print(f"    espaco de busca: {len(params)} parametros -> {', '.join(nomes_espaco)}")
    print(f"    PARAMETROS_ALNS: {len(PARAMETROS_ALNS)} chaves, todas classificadas")
    print(f"    so na assinatura: {', '.join(sorted(so_sig))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
