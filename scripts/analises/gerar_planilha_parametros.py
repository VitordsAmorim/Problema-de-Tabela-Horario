#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mantém a ficha de reprodução a 740 e preserva a revisão do espaço temporal."""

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

from openpyxl import Workbook, load_workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

from timetable.solver.alns.ufes.algoritmo import alns_search  # noqa: E402
from timetable.solver.alns.ufes.config import (  # noqa: E402
    PARAMETROS_ALNS_LEGADOS as PARAMETROS_ALNS,
)
from timetable.solver.alns.ufes.parametros import ParametrosALNS  # noqa: E402

CENARIO = RAIZ / "tuning" / "irace" / "scenarios" / "alns_reativo_740_4inst"
P_PARAMETERS = CENARIO / "parameters.txt"
P_DEFAULT = CENARIO / "default.txt"
P_SCENARIO = CENARIO / "scenario.txt"

# ---------------------------------------------------------------------------
# Leitura das fontes
# ---------------------------------------------------------------------------

_RE_PARAM = re.compile(
    r"^(?P<nome>[A-Za-z_][A-Za-z0-9_]*)\s+"
    r'"(?P<switch>[^"]*)"\s+'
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
    m = re.search(
        r"^\s*digits\s*=\s*(\d+)\s*$", caminho.read_text(encoding="utf-8", errors="replace"), re.M
    )
    return m.group(1) if m else "6"


# ---------------------------------------------------------------------------
# Prosa. Conferida contra o codigo em DATA_CONFERENCIA.
# ---------------------------------------------------------------------------

# Pontos de implementação; preferir nomes estáveis às linhas do arquivo.
ONDE_NO_CODIGO = {
    nome: "solver/alns/ufes/parametros.py; solver/alns/ufes/algoritmo.py"
    for nome in ler_default(P_DEFAULT)
}

# O que cada parametro sintonizado faz.
# (nome, o que faz, formula no codigo, por que esta no espaco, observacoes e riscos)
DESCRICOES: List[Tuple[str, str, str, str, str]] = [
    (
        "fracao_destroy",
        "Fração solicitada para destruição.",
        "k=max(3,round(f*|s|))",
        "Domínio 0,05–0,40; Røpke e Pisinger exploram limite 0,05–0,50 com regra distinta.",
        "worst_destroy remove no máximo 12. Removíveis e pedido diferem.",
    ),
    (
        "fracao_piora_inicial",
        "Piora relativa aceita inicialmente com probabilidade 0,5.",
        "T0=X*F0/ln(2)",
        "Kiefer: 0,04. Domínio próprio 0,01–0,30, log.",
        "Iniciais completas: FO 565 e 1685; lambda não participa de T0.",
    ),
    (
        "razao_declinio",
        "Razão final/inicial de temperatura.",
        "Tmin=rho*T0; beta=rho^(1/I)",
        "Três ordens de magnitude em escala log.",
        "Não garante busca fria nem transferência.",
    ),
    (
        "penalidade_nao_alocada",
        "Penalidade interna de exploração.",
        "F=FO+lambda*u",
        "100–10000 abrange 0,1–10 vezes o peso 1000 da sobrecarga.",
        "Preservação da melhor factível independe de lambda; custo externo fixo.",
    ),
    (
        "repair_k_regret",
        "Ordem do arrependimento na inserção.",
        "Soma(c_i-c_1), i=2..k",
        "Inclui regret-5 de Kiefer; domínio próprio 2–8.",
        "Código usa p_max_noise para alternativas faltantes; não é cópia integral do artigo.",
    ),
    (
        "repair_noise_insercao",
        "Ruído uniforme no custo de inserção.",
        "U(-mu*pmax,mu*pmax)",
        "Kiefer usa 0,04; domínio 0–0,20.",
        "pmax=550: amplitude 22 no padrão e 110 no teto.",
    ),
    (
        "repair_noise_prioridade",
        "Ruído inteiro na ordem de reinserção.",
        "randint(-nu,nu)",
        "Kiefer usa 6; domínio 0–12 inclui ausência de ruído.",
        "LD varia pouco no treino.",
    ),
    (
        "selecao_reativa_delta",
        "Concentração nas médias menores.",
        "Pi/Pj=(Mj/Mi)^delta",
        "Domínio próprio 0,5–12 log; verificar concentração no piloto.",
        "Sem precedente verificado para os limites exatos.",
    ),
    (
        "destroy_kappa",
        "Intensificação dentro de oito destrutivos.",
        "idx=floor(n*U^kappa)",
        "Kiefer usa 5; 1 é uniforme. Domínio próprio 1–10.",
        "Não confundir com delta reativo.",
    ),
    (
        "selecao_reativa_b",
        "Período de atualização reativa.",
        "B/16; floor((I-1)/B)",
        "80–140 dá 5–8,75 observações uniformes esperadas e 5–9 atualizações em 740.",
        "Critério de projeto, não garantia estatística; warm-up apenas inicial.",
    ),
]

# Derivados em tempo de execucao.
DERIVADOS = [
    (
        "taxa_resfriamento",
        str(PARAMETROS_ALNS["taxa_resfriamento"]),
        "rho^(1/I)",
        "Derivada quando rho é informado.",
    ),
    (
        "temperatura_minima",
        str(PARAMETROS_ALNS["temperatura_minima"]),
        "rho*T0",
        "Piso relativo na sintonia.",
    ),
]

ORCAMENTO = [
    ("iters", str(PARAMETROS_ALNS["iters"]), "740", "740", "Horizonte do protocolo."),
    ("tempo_max_s", str(PARAMETROS_ALNS["tempo_max_s"]), "1500", "2400", "Teto de segurança."),
    (
        "max_iters_sem_melhoria",
        str(PARAMETROS_ALNS["max_iters_sem_melhoria"]),
        "741",
        "741",
        "Desativado no protocolo a 740 iterações.",
    ),
]

# Fixos e ativos: governam a versao-base.
FIXOS_ATIVOS = [
    (
        n,
        str(PARAMETROS_ALNS[n]),
        "protocolo.toml / config.py",
        "Consulte docs/espaco_de_busca.md para o efeito e a procedência.",
    )
    for n in [
        "avaliacao_incremental",
        "selecao_operador",
        "destroy_ops_ativos",
        "repair_ops_ativos",
        "temperatura_inicial_modo",
        "resfriamento_modo",
        "worst_sample_size",
        "destroy_beta",
        "minimo_destroy",
    ]
]

# Inertes: nao tem efeito nenhum na versao-base.
INERTES = [
    (
        nome,
        str(PARAMETROS_ALNS[nome]),
        "Mecanismo desligado ou sem sobreposição",
        "Consulte docs/espaco_de_busca.md para as condições de ativação.",
    )
    for nome in [
        "destroy_limit_decrescente",
        "destroy_pct_inicial",
        "destroy_delta",
        "penalidade_adaptativa",
        "penalidade_alpha",
        "penalidade_p_max",
        "reheat_ativo",
        "reheat_iters",
        "reheat_psi",
        "reaction_factor",
        "tamanho_segmento",
        "peso_minimo",
        "usar_scores_kiefer",
        "sigma1",
        "sigma2",
        "sigma3",
        "reward_best",
        "reward_improve",
        "reward_accept",
        "reward_reject",
        "normalizar_pesos_por_tempo",
        "operador_referencia_tempo",
        "temperatura_inicial",
        "repair_p_max_noise",
        "debug",
        "debug_intervalo",
        "checar_regras_de_dominio",
    ]
]

# Existem na assinatura de alns_search e NAO em PARAMETROS_ALNS.
SO_ASSINATURA = [
    (
        "criterio_parada",
        "iteracoes",
        "Nao",
        "Protocolo de parada: iteracoes preserva o contrato antigo; tempo usa teto temporal.",
    ),
    (
        "orcamento_temporal",
        "None",
        "Nao",
        "Prazo absoluto e origem dos tempos fornecidos pelo executor no modo tempo.",
    ),
    (
        "progresso",
        "None",
        "Nao",
        "Callback de observabilidade. Não consome números aleatórios nem altera a seleção.",
    ),
    ("operator_metrics", "None", "Nao", "Gancho de instrumentação; não é parâmetro de busca."),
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
        f"Reprodução a 740 iterações: {len(params)} parâmetros do ALNS",
        f"Cenario {CENARIO.name}, ficha de {data_str}. Dominios e tipos: parameters.txt. "
        f"Defaults legados: config.py (PARAMETROS_ALNS_LEGADOS). Referência: default.txt. "
        f"Gerado por scripts/analises/gerar_planilha_parametros.py, que le os tres arquivos.",
        ncols,
    )
    cabecalho(
        ws,
        r,
        [
            "N",
            "Parametro",
            "Switch do irace",
            "Tipo irace",
            "Tipo Python",
            "Minimo",
            "Maximo",
            "Incremento",
            "Valores distintos",
            "Condicional",
            "Default do codigo",
            "Candidata inicial",
            "Onde no codigo",
        ],
    )
    linhas = []
    for i, p in enumerate(params, start=1):
        inteiro = p["tipo"].startswith("i")
        passo = 1 if inteiro else float(f"1e-{digits}")
        default = PARAMETROS_ALNS.get(p["nome"], "(fora do PARAMETROS_ALNS)")
        default = "None (não sobreposto)" if default is None else default
        linhas.append(
            [
                i,
                p["nome"],
                p["switch"],
                p["tipo"],
                "int" if inteiro else "float",
                float(p["minimo"]),
                float(p["maximo"]),
                passo,
                f'=IFERROR(ROUND((G{r + i}-F{r + i})/H{r + i},0)+1,"")',
                p["condicional"],
                default,
                defaults.get(p["nome"], ""),
                ONDE_NO_CODIGO.get(p["nome"], ""),
            ]
        )
    fim = corpo(ws, r + 1, linhas, [4, 26, 30, 10, 11, 10, 10, 12, 15, 14, 18, 16, 52])
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A{r}:M{fim - 1}"
    notas(
        ws,
        fim,
        [
            "Cenário alns_reativo_740_4inst: 10 parâmetros; piso de destruição fixo em 3.",
            "I=740; B é sintonizado entre 80 e 140, sem sobreposição nos wrappers.",
            "A referência rho=0,0476 difere do cronograma absoluto de produção.",
            "Fontes: parameters.txt, default.txt e protocolo.toml do cenário.",
            "Justificativas: docs/espaco_de_busca.md.",
        ],
        ncols,
    )


def aba_descricoes(wb, data_str):
    ws = wb.create_sheet("O que cada um faz")
    ncols = 6
    r = titulo(
        ws,
        "O papel de cada parametro no algoritmo",
        f"Descricoes derivadas dos modulos em timetable/solver/alns/ufes/ e "
        f"timetable/solver/alns/selecao/selecao_reativa.py, conferidas em {data_str}. "
        f"As formulas sao transcritas do codigo, nao do artigo.",
        ncols,
    )
    cabecalho(
        ws,
        r,
        [
            "N",
            "Parametro",
            "O que faz",
            "Formula no codigo",
            "Por que esta no espaco de busca",
            "Observacoes e riscos",
        ],
    )
    linhas = [
        [i, n, faz, form, por, obs]
        for i, (n, faz, form, por, obs) in enumerate(DESCRICOES, start=1)
    ]
    fim = corpo(ws, r + 1, linhas, [4, 26, 62, 46, 62, 70])
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A{r}:F{fim - 1}"


def aba_contagem(wb, cls, sintonizados):
    ws = wb.create_sheet("Contagem")
    ncols = 3
    contagens = {}
    for v in cls.values():
        contagens[v] = contagens.get(v, 0) + 1
    ordem = [
        "Sintonizado pelo irace",
        "Derivado dos sintonizados",
        "Orcamento, fixado por fora",
        "Fixo e ativo",
        "Inerte",
    ]
    efeito = {
        "Sintonizado pelo irace": "Sim",
        "Derivado dos sintonizados": "Sim (o valor do config.py e ignorado)",
        "Orcamento, fixado por fora": "Sim",
        "Fixo e ativo": "Sim; ver protocolo.toml e config.py",
        "Inerte": "Mecanismo desligado ou ausência de sobreposição",
    }
    r = titulo(
        ws,
        f"Reprodução: {len(PARAMETROS_ALNS)} parâmetros em PARAMETROS_ALNS_LEGADOS",
        "Conferida por trava automatica no script gerador: a classificacao precisa cobrir "
        "todas as chaves do dicionario, exatamente uma vez, ou a planilha nao e gerada.",
        ncols,
    )
    cabecalho(ws, r, ["Categoria", "Quantos", "Efeito na busca"])
    linhas = [[k, contagens.get(k, 0), efeito[k]] for k in ordem]
    linhas.append(["TOTAL em PARAMETROS_ALNS_LEGADOS", sum(contagens.values()), ""])
    linhas.append(
        [
            "So na assinatura de alns_search",
            len(SO_ASSINATURA),
            "Parada: criterio_parada e orcamento_temporal. "
            "Observabilidade: progresso e operator_metrics.",
        ]
    )
    fim = corpo(ws, r + 1, linhas, [40, 12, 60])
    for j in range(1, 4):  # linha de TOTAL em negrito
        ws.cell(row=r + len(ordem) + 1, column=j).font = Font(bold=True, size=10, color=AZUL)
    inertes = contagens.get("Inerte", 0)
    notas(
        ws,
        fim,
        [
            f"A categoria Inerte reúne {inertes} entradas com mecanismos desligados ou valores "
            "sem sobreposição. repair_p_max_noise=None solicita estimativa dos pesos, "
            "portanto não significa que o ruído esteja desligado.",
            "Contagens verificadas por scripts/manutencao/verificar_consistencia_docs.py; "
            f"Classificação do cenário {CENARIO.name}.",
        ],
        ncols,
    )


# ---------------------------------------------------------------------------
# Ficha corrente, sem versões anteriores
# ---------------------------------------------------------------------------


def _remover_fichas_anteriores(saida: Path) -> None:
    """Mantém só a ficha gerada em docs; saídas externas não alteram essa pasta."""
    pasta_docs = RAIZ / "docs"
    if saida.parent.resolve() != pasta_docs.resolve():
        return
    for antiga in pasta_docs.glob("parametros_espaco_busca_alns_proposto_*.xlsx"):
        if antiga.resolve() != saida.resolve():
            antiga.unlink()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--data", default=None, help="AAAAMMDD para a data interna da ficha (default: hoje)"
    )
    ap.add_argument("--saida", default=None, help="caminho completo do .xlsx")
    args = ap.parse_args()

    data = args.data or _dt.date.today().strftime("%Y%m%d")
    data_str = f"{data[6:8]}/{data[4:6]}/{data[0:4]}"
    saida = (
        Path(args.saida)
        if args.saida
        else (RAIZ / "docs" / "parametros_espaco_busca_alns_proposto_atual.xlsx")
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
    if ParametrosALNS.nomes_aceitos() != set(PARAMETROS_ALNS):
        raise SystemExit("TRAVA DE COERENCIA: campos de reprodução histórica divergentes.")
    # Parada e instrumentação ficam separadas dos parâmetros científicos na assinatura.
    sig = inspect.signature(alns_search)
    so_sig = [
        n
        for n in sig.parameters
        if n not in PARAMETROS_ALNS
        and sig.parameters[n].default is not inspect._empty
        and n not in ("rng", "parametros")
    ]
    declarados = {n for n, *_ in SO_ASSINATURA}
    if set(so_sig) != declarados:
        raise SystemExit(
            "TRAVA DE COERENCIA: os parametros so-da-assinatura mudaram.\n"
            f"  no codigo: {sorted(so_sig)}\n"
            f"  na planilha: {sorted(declarados)}"
        )

    opcoes = ", ".join(
        f"{k} = {ler_opcao_scenario(texto_cenario, k)}"
        for k in [
            "maxExperiments",
            "mu",
            "firstTest",
            "eachTest",
            "testType",
            "confidence",
            "elitist",
            "testNbElites",
            "testIterationElites",
            "targetRunnerRetries",
            "parallel",
            "seed",
            "debugLevel",
        ]
    )

    try:
        import subprocess

        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout.strip()
        sujo = subprocess.run(
            ["git", "status", "--porcelain"], cwd=RAIZ, capture_output=True, text=True, timeout=20
        ).stdout.strip()
        commit = f"{commit}{' mais alteracoes nao commitadas' if sujo else ' (arvore limpa)'}"
    except Exception:
        commit = "(nao foi possivel ler o git)"

    wb = Workbook()
    if saida.exists():
        existente = load_workbook(saida)
        if "Revisão dos 51" in existente.sheetnames:
            wb = existente
            for nome in ("Ficha tecnica", "O que cada um faz", "Contagem", "Protocolo"):
                if nome in wb.sheetnames:
                    wb.remove(wb[nome])
            # A ficha usa a aba ativa; a revisão do autor permanece intocada.
            wb.active = wb.create_sheet()
        else:
            existente.close()
    aba_ficha(wb, params, defaults, int(digits), forbidden, data_str)
    aba_descricoes(wb, data_str)
    aba_contagem(wb, cls, nomes_espaco)
    ws = wb.create_sheet("Protocolo")
    ws.append(["Cenário", CENARIO.name])
    ws.append(["Orçamento", "740 iterações; teto de segurança 2400 s"])
    ws.append(["Piloto", "12 configurações (referência + 11 sorteadas), 5 sementes, 4 instâncias"])
    ws.append(["Base", "Iniciais salvas; Python 3.11.9; PYTHONHASHSEED=0; periodos_vagos"])
    ws.append(["Referência", "rho=0,0476 a 740; distinta da nova parametrização T0/Tmin absolutos"])
    ws.append(["Justificativas", "docs/espaco_de_busca.md"])
    ws.append(["irace", opcoes])
    ws.append(["Código", commit])
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 100
    for row in ws:
        ws.row_dimensions[row[0].row].height = 44
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    if "Revisão dos 51" in wb.sheetnames:
        revisao = wb["Revisão dos 51"]
        wb.move_sheet(revisao, offset=-wb.index(revisao))
        wb.active = revisao

    saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(saida)
    print(f"OK  {saida}")
    _remover_fichas_anteriores(saida)
    print(f"    espaco de busca: {len(params)} parametros -> {', '.join(nomes_espaco)}")
    print(f"    PARAMETROS_ALNS_LEGADOS: {len(PARAMETROS_ALNS)} chaves classificadas")
    print(f"    so na assinatura: {', '.join(sorted(so_sig))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
