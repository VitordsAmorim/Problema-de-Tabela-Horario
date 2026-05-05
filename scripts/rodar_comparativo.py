"""
scripts/rodar_comparativo.py
============================

Executa o pipeline completo para TODAS as instâncias configuradas e gera:

  outputs/experimentos/<run_id>/
    comparativo_instancias.xlsx   ← 3 abas comparativas (todas instâncias)
    <instancia>/
      experimento.xlsx            ← abas detalhadas do ExperimentLogger
      saida_melhor_<c>.txt        ← solução em formato C++

Como executar (da raiz do projeto):

    python scripts/rodar_comparativo.py
    python scripts/rodar_comparativo.py --seed 123

Configuração:
  Edite a seção "CONFIGURAÇÃO" abaixo para ativar/desativar instâncias,
  construtivos e variantes sem precisar alterar o restante do código.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# ── Garante que o pacote timetable é encontrado ───────────────────────────────
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios
from timetable.evaluation.avaliador import Avaliador
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.parsing.parser_ctt import load_ctt
from timetable.solver.config import PARAMETROS_EXPLOSAO
from timetable.solver.construtivo import construir_solucao
from timetable.utils.experiment_exporter import exportar_experimento_xlsx
from timetable.utils.experiment_logger import ExperimentLogger
from timetable.utils.random_utils import configurar_seed
from timetable.utils.run_logger import gerar_run_id
from timetable.utils.solution_writer import salvar_solucao_txt

# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURAÇÃO — edite aqui sem precisar mexer no restante do script
# ══════════════════════════════════════════════════════════════════════════════

# Instâncias a executar (caminhos relativos à raiz do projeto)
INSTANCIAS = [
    "data/instances/ALG_20232.txt",
    "data/instances/ALG_20241.txt",
    "data/instances/toy_UFES.ctt",
]

# Construtivos a executar
CONSTRUTIVOS = {
    "guloso":        True,   # MRV + LCV determinístico
    "aleatorio":     True,   # MRV + seleção aleatória
    "fo_gulosa_cpp": True,   # MRV + menor ΔFO (equivalente ao C++)
    "fo_elite":      True,   # MRV + top-N% pela FO
}

# Variantes da restrição janelas_professor
VARIANTES = {
    "v1": True,   # gaps internos: span − qtd_aulas
    "v2": True,   # aulas isoladas — todos os dias penalizados
    "v3": True,   # aulas isoladas — dias com aula única isentos
}

# Parâmetros gerais
SEED             = 42
PERCENTUAL_ELITE = 0.50   # fração elite para o construtivo fo_elite (0 < x ≤ 1)

# Pesos soft usados como fallback quando a instância não define os seus
PESOS_SOFT_PADRAO = {
    "estabilidade_sala":     2.0,
    "janelas_professor":     1.0,
    "estabilidade_horario":  3.0,
    "compactacao_curriculo": 1.0,
    "optativas_turno":       1.0,
}

# ══════════════════════════════════════════════════════════════════════════════
# Descrições (usadas nas tabelas — não precisa editar)
# ══════════════════════════════════════════════════════════════════════════════

DESC_VARIANTE = {
    "v1": "gaps internos (span - qtd_aulas)",
    "v2": "aulas isoladas - todos os dias penalizados",
    "v3": "aulas isoladas - dias com aula unica isentos",
}
DESC_CONSTRUTIVO = {
    "guloso":        "MRV + LCV deterministico",
    "aleatorio":     "MRV + selecao aleatoria",
    "fo_gulosa_cpp": "MRV + menor DeltaFO (equiv. C++)",
    "fo_elite":      f"MRV + top-{int(PERCENTUAL_ELITE*100)}% pela FO (elite)",
}

# ══════════════════════════════════════════════════════════════════════════════
# Estilos Excel
# ══════════════════════════════════════════════════════════════════════════════

_COR_CAB    = "1F3864"
_COR_V1     = "D6E4F0"
_COR_V2     = "E8F5E9"
_COR_V3     = "FFF8E1"
_COR_MELHOR = "C6EFCE"
_COR_PIOR   = "FFCCCC"
_COR_INV    = "FFD700"
_COR_BRANCO = "FFFFFF"
_COR_VAR    = {"v1": _COR_V1, "v2": _COR_V2, "v3": _COR_V3}

_BFINA = Border(
    left=Side(style="thin"),  right=Side(style="thin"),
    top=Side(style="thin"),   bottom=Side(style="thin"),
)

def _fill(c: str) -> PatternFill:
    return PatternFill("solid", fgColor=c)

def _escrever_cabecalho(ws, row: int, col: int, texto: str, largura: float | None = None) -> None:
    cel = ws.cell(row=row, column=col, value=texto)
    cel.font      = Font(bold=True, color="FFFFFF", size=10)
    cel.fill      = _fill(_COR_CAB)
    cel.border    = _BFINA
    cel.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if largura:
        ws.column_dimensions[get_column_letter(col)].width = largura

def _escrever_celula(ws, row: int, col: int, valor, cor: str = _COR_BRANCO) -> None:
    cel = ws.cell(row=row, column=col, value=valor)
    cel.fill      = _fill(cor)
    cel.border    = _BFINA
    cel.alignment = Alignment(horizontal="center", vertical="center")
    if isinstance(valor, float):
        cel.number_format = "0.0000"

# ══════════════════════════════════════════════════════════════════════════════
# Pipeline por instância
# ══════════════════════════════════════════════════════════════════════════════

def _construir_base(caminho: Path, seed: int) -> tuple:
    """Parse, expansão e domínios — compartilhados entre variantes/construtivos."""
    configurar_seed(seed=seed)
    problema   = load_ctt(caminho, debug=False)
    pesos      = problema.pesos_soft if problema.pesos_soft else PESOS_SOFT_PADRAO
    aulas      = expandir_aulas(problema)
    doms       = dominios(problema, aulas)
    cache      = construir_cache_hard(problema)
    return problema, pesos, aulas, doms, cache


def rodar_instancia(
    caminho: Path,
    construtivos_ativos: list[str],
    variantes_ativas: list[str],
    seed: int,
    run_id: str,
    dir_saida_instancia: Path,
) -> list[dict]:
    """
    Executa todas as combinações (variante × construtivo) para uma instância.
    Gera o Excel individual do ExperimentLogger e os TXTs da melhor solução.
    Retorna lista de dicts para o comparativo global.
    """
    nome_inst = caminho.stem
    print(f"\n{'='*64}")
    print(f"  INSTANCIA: {caminho.name}")
    print(f"{'='*64}")

    problema, pesos, aulas, doms, cache = _construir_base(caminho, seed)
    total = len(aulas)
    aula_por_id = {a.id_aula: a for a in aulas}

    experimento = ExperimentLogger(
        run_id=f"{run_id}_{nome_inst}",
        seed=seed,
        instancia=caminho,
        algoritmo_principal="Comparacao multi-construtivo multi-instancia",
        observacoes=(
            f"Pipeline automatico: {len(variantes_ativas)} variantes x "
            f"{len(construtivos_ativos)} construtivos. seed={seed}."
        ),
    )

    linhas_globais: list[dict] = []
    todos: dict[str, dict[str, dict]] = {}   # variante -> construtivo -> info

    for variante in variantes_ativas:
        av = Avaliador(
            problema, aulas,
            cache_hard=cache,
            pesos_soft=pesos,
            variante_janelas=variante,
        )
        todos[variante] = {}
        eh_principal = (variante == variantes_ativas[0])

        for nome_c in construtivos_ativos:
            rng = random.Random(seed)
            t0  = time.perf_counter()

            res_c = construir_solucao(
                nome_c, problema, aulas, doms,
                cache=cache,
                avaliador=av,
                operator_metrics=experimento.operator_metrics if eh_principal else None,
                rng=rng,
                percentual_elite=PERCENTUAL_ELITE,
                snapshot_collector=None,
                explosao_config=PARAMETROS_EXPLOSAO,
            )

            tempo    = time.perf_counter() - t0
            sol      = res_c.solucao
            res      = av.avaliar(sol)
            aloc     = sol.total_alocadas()
            pens     = res.soft_penalidades or {}
            custos   = res.soft_custos      or {}

            # Registra no ExperimentLogger (aba comparacao_variantes_janelas)
            experimento.registrar_resultado_variante(
                variante=variante,
                construtivo=nome_c,
                res=res,
                alocadas=aloc,
                nao_alocadas=total - aloc,
                tempo_s=tempo,
            )
            experimento.registrar_comparacao_metodo(
                metodo=nome_c,
                variante_janelas=variante,
                objetivo_inicial=0.0,
                objetivo_final=res.objetivo,
                tempo_total_s=tempo,
                iteracoes=0,
                melhorias=0,
                alocadas_finais=aloc,
                nao_alocadas_finais=total - aloc,
                observacoes=f"hard_ok={res.hard_ok}; falhas={len(res_c.falhas)}",
            )

            if eh_principal:
                experimento.registrar_solucao(origem=nome_c, sol=sol, aulas=aulas)
                experimento.registrar_falhas_guloso(res_c.falhas, aulas)

            todos[variante][nome_c] = {
                "sol": sol, "res": res,
                "alocadas": aloc, "nao_alocadas": total - aloc,
                "falhas": res_c.falhas,
            }

            linha = {
                "instancia":                  caminho.name,
                "variante_janelas":           variante,
                "construtivo":                nome_c,
                "FO_total":                   round(res.objetivo, 4),
                "hard_ok":                    res.hard_ok,
                "alocadas":                   aloc,
                "nao_alocadas":               total - aloc,
                "total_aulas":                total,
                "n_falhas":                   len(res_c.falhas),
                "tempo_s":                    round(tempo, 3),
                "pen_janelas_professor":      round(pens.get("janelas_professor", 0), 4),
                "pen_estabilidade_sala":      round(pens.get("estabilidade_sala", 0), 4),
                "pen_estabilidade_horario":   round(pens.get("estabilidade_horario", 0), 4),
                "pen_compactacao_curriculo":  round(pens.get("compactacao_curriculo", 0), 4),
                "pen_optativas_turno":        round(pens.get("optativas_turno", 0), 4),
                "custo_janelas_professor":    round(custos.get("janelas_professor", 0), 4),
                "custo_estabilidade_sala":    round(custos.get("estabilidade_sala", 0), 4),
                "custo_estabilidade_horario": round(custos.get("estabilidade_horario", 0), 4),
                "custo_compactacao":          round(custos.get("compactacao_curriculo", 0), 4),
                "custo_optativas_turno":      round(custos.get("optativas_turno", 0), 4),
            }
            linhas_globais.append(linha)

            print(
                f"  {variante} | {nome_c:<15} | FO={res.objetivo:9.4f} | "
                f"hard={str(res.hard_ok):<5} | aloc={aloc}/{total} | "
                f"pen_jan={pens.get('janelas_professor',0):.1f} | t={tempo:.2f}s"
            )

    # ── Melhor solução (variante v1, critério: viável → menos falhas → menor FO) ──
    v_ref = variantes_ativas[0]
    melhor_nome = min(
        construtivos_ativos,
        key=lambda n: (
            not todos[v_ref][n]["res"].hard_ok,
            todos[v_ref][n]["nao_alocadas"],
            todos[v_ref][n]["res"].objetivo,
        ),
    )
    melhor = todos[v_ref][melhor_nome]
    ref    = todos[v_ref][construtivos_ativos[0]]

    experimento.definir_resumo_execucao(
        total_aulas=total,
        alocadas_guloso=ref["alocadas"],
        nao_alocadas_guloso=ref["nao_alocadas"],
        alocadas_final=melhor["alocadas"],
        nao_alocadas_final=melhor["nao_alocadas"],
        objetivo_guloso=ref["res"].objetivo,
        objetivo_final=melhor["res"].objetivo,
    )

    # ── Salva TXT da melhor solução ──────────────────────────────────────────
    dir_saida_instancia.mkdir(parents=True, exist_ok=True)
    path_txt = salvar_solucao_txt(
        sol=melhor["sol"],
        aula_por_id=aula_por_id,
        fo=melhor["res"].objetivo,
        nome_construtivo=melhor_nome,
        nome_instancia=nome_inst,
        dir_saida=dir_saida_instancia,
    )
    print(f"\n  Melhor construtivo ({v_ref}): {melhor_nome} | FO={melhor['res'].objetivo:.4f}")
    print(f"  TXT salvo em: {path_txt}")

    # ── Exporta Excel individual da instância ────────────────────────────────
    path_xlsx_inst = exportar_experimento_xlsx(
        experimento,
        dir_saida_instancia,
        caminho_arquivo=dir_saida_instancia / "experimento.xlsx",
        max_arquivos=5,
    )
    print(f"  XLSX instancia: {path_xlsx_inst}")

    return linhas_globais


# ══════════════════════════════════════════════════════════════════════════════
# Abas do comparativo global
# ══════════════════════════════════════════════════════════════════════════════

_COLS_DADOS = [
    ("instancia",                  "Instancia",               20),
    ("variante_janelas",           "Var.",                     7),
    ("construtivo",                "Construtivo",             16),
    ("FO_total",                   "FO Total",                10),
    ("hard_ok",                    "Hard OK",                  9),
    ("alocadas",                   "Alocadas",                10),
    ("nao_alocadas",               "Nao Aloc.",                9),
    ("total_aulas",                "Total Aulas",             11),
    ("n_falhas",                   "Falhas",                   8),
    ("tempo_s",                    "Tempo (s)",               10),
    ("pen_janelas_professor",      "Pen.Janelas",             12),
    ("pen_estabilidade_sala",      "Pen.EstSala",             12),
    ("pen_estabilidade_horario",   "Pen.EstHor",              11),
    ("pen_compactacao_curriculo",  "Pen.Compact",             11),
    ("pen_optativas_turno",        "Pen.Optativ",             11),
    ("custo_janelas_professor",    "Custo Jan.(xpeso)",       18),
    ("custo_estabilidade_sala",    "Custo EstSala(xpeso)",    20),
    ("custo_estabilidade_horario", "Custo EstHor(xpeso)",     19),
    ("custo_compactacao",          "Custo Compact(xpeso)",    20),
    ("custo_optativas_turno",      "Custo Optativ(xpeso)",    19),
]


def _melhor_pior_por_grupo(linhas: list[dict]) -> tuple[dict, dict]:
    grupos: dict[tuple, list[float]] = defaultdict(list)
    for l in linhas:
        grupos[(l["instancia"], l["variante_janelas"])].append(l["FO_total"])
    return (
        {k: min(vs) for k, vs in grupos.items()},
        {k: max(vs) for k, vs in grupos.items()},
    )


def _aba_comparativo(ws, linhas: list[dict]) -> None:
    """Aba 1 — todos os resultados brutos com destaque melhor/pior."""
    for c, (_, txt, larg) in enumerate(_COLS_DADOS, 1):
        _escrever_cabecalho(ws, 1, c, txt, larg)
    ws.row_dimensions[1].height = 30

    mf, pf = _melhor_pior_por_grupo(linhas)
    for r, linha in enumerate(linhas, 2):
        chave = (linha["instancia"], linha["variante_janelas"])
        fo    = linha["FO_total"]
        cor   = _COR_VAR.get(linha["variante_janelas"], _COR_BRANCO)
        if fo == mf[chave]:       cor = _COR_MELHOR
        elif fo == pf[chave]:     cor = _COR_PIOR
        if not linha["hard_ok"]:  cor = _COR_INV
        for c, (campo, _, _) in enumerate(_COLS_DADOS, 1):
            _escrever_celula(ws, r, c, linha.get(campo), cor)

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False


def _aba_resumo(ws, linhas: list[dict], variantes_ativas: list[str]) -> None:
    """Aba 2 — ranking por (instância, variante)."""
    cab = [
        ("Instancia", 20), ("Variante", 9), ("Desc. Variante", 44),
        ("Rank", 6), ("Construtivo", 16), ("Desc. Construtivo", 34),
        ("FO Total", 10), ("Hard OK", 9), ("Alocadas", 10),
        ("Nao Aloc.", 9), ("Falhas", 8), ("Pen. Janelas (bruta)", 20),
    ]
    for c, (t, w) in enumerate(cab, 1):
        _escrever_cabecalho(ws, 1, c, t, w)
    ws.row_dimensions[1].height = 30

    grupos: dict[tuple, list[dict]] = defaultdict(list)
    for l in linhas:
        grupos[(l["instancia"], l["variante_janelas"])].append(l)

    row = 2
    for chave in sorted(grupos.keys()):
        grupo = sorted(grupos[chave], key=lambda l: (not l["hard_ok"], l["FO_total"]))
        for rank, linha in enumerate(grupo, 1):
            var = linha["variante_janelas"]
            cor = _COR_VAR.get(var, _COR_BRANCO)
            if rank == 1:           cor = _COR_MELHOR
            if not linha["hard_ok"]: cor = _COR_INV
            vals = [
                linha["instancia"], var, DESC_VARIANTE.get(var, var),
                rank, linha["construtivo"],
                DESC_CONSTRUTIVO.get(linha["construtivo"], linha["construtivo"]),
                linha["FO_total"], linha["hard_ok"],
                linha["alocadas"], linha["nao_alocadas"],
                linha["n_falhas"], linha["pen_janelas_professor"],
            ]
            for c, v in enumerate(vals, 1):
                _escrever_celula(ws, row, c, v, cor)
            row += 1

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False


def _aba_melhor_variante(
    ws,
    linhas: list[dict],
    construtivos_ativos: list[str],
    variantes_ativas: list[str],
) -> None:
    """Aba 3 — qual variante venceu para cada (instância, construtivo)."""
    cab_base = [("Instancia", 20), ("Construtivo", 16), ("Desc. Construtivo", 32)]
    cab_vars  = [(f"FO {v}", 10) for v in variantes_ativas] + \
                [(f"Pen.Jan {v}", 12) for v in variantes_ativas]
    cab_fim   = [("Melhor Variante (menor FO)", 26)]
    cab = cab_base + cab_vars + cab_fim
    for c, (t, w) in enumerate(cab, 1):
        _escrever_cabecalho(ws, 1, c, t, w)
    ws.row_dimensions[1].height = 30

    idx: dict[tuple, dict] = {}
    for l in linhas:
        idx[(l["instancia"], l["variante_janelas"], l["construtivo"])] = l

    insts = sorted({l["instancia"] for l in linhas})
    row = 2
    fo_col  = {v: 4 + i              for i, v in enumerate(variantes_ativas)}
    pen_col = {v: 4 + len(variantes_ativas) + i for i, v in enumerate(variantes_ativas)}

    for inst in insts:
        for nome_c in construtivos_ativos:
            fos  = {v: idx[(inst, v, nome_c)]["FO_total"]             for v in variantes_ativas if (inst, v, nome_c) in idx}
            pens = {v: idx[(inst, v, nome_c)]["pen_janelas_professor"] for v in variantes_ativas if (inst, v, nome_c) in idx}
            mv   = min(fos, key=lambda v: fos[v]) if fos else "--"

            vals = [inst, nome_c, DESC_CONSTRUTIVO.get(nome_c, nome_c)]
            vals += [fos.get(v, "") for v in variantes_ativas]
            vals += [pens.get(v, "") for v in variantes_ativas]
            vals += [mv]

            total_cols = len(cab)
            for c, v in enumerate(vals, 1):
                cor = _COR_BRANCO
                if c == fo_col.get(mv): cor = _COR_MELHOR
                if c == total_cols:     cor = _COR_MELHOR
                _escrever_celula(ws, row, c, v, cor)
            row += 1

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False


def gerar_comparativo_xlsx(
    linhas: list[dict],
    caminho_saida: Path,
    construtivos_ativos: list[str],
    variantes_ativas: list[str],
) -> None:
    """Cria (ou sobrescreve) as 3 abas comparativas no arquivo indicado."""
    if caminho_saida.exists():
        wb = openpyxl.load_workbook(caminho_saida)
    else:
        wb = openpyxl.Workbook()
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]

    for nome in ["Comparativo Instancias", "Resumo por Variante", "Melhor Variante"]:
        if nome in wb.sheetnames:
            del wb[nome]

    _aba_comparativo(wb.create_sheet("Comparativo Instancias"), linhas)
    _aba_resumo(wb.create_sheet("Resumo por Variante"), linhas, variantes_ativas)
    _aba_melhor_variante(wb.create_sheet("Melhor Variante"), linhas, construtivos_ativos, variantes_ativas)

    wb.save(caminho_saida)
    print(f"\n  Comparativo XLSX: {caminho_saida}")


# ══════════════════════════════════════════════════════════════════════════════
# Ponto de entrada
# ══════════════════════════════════════════════════════════════════════════════

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Roda todas as instancias configuradas e gera o comparativo Excel."
    )
    parser.add_argument(
        "--seed", type=int, default=SEED,
        help=f"Seed para reproducibilidade (padrao: {SEED}).",
    )
    return parser.parse_args()


def main() -> None:
    args   = _parse_args()
    seed   = args.seed

    construtivos_ativos = [n for n, ativo in CONSTRUTIVOS.items() if ativo]
    variantes_ativas    = [v for v, ativo in VARIANTES.items()     if ativo]

    if not construtivos_ativos:
        raise RuntimeError("Nenhum construtivo ativado em CONSTRUTIVOS.")
    if not variantes_ativas:
        raise RuntimeError("Nenhuma variante ativada em VARIANTES.")

    # Gera run_id e diretório de saída com timestamp
    run_id    = gerar_run_id(seed)
    dir_run   = RAIZ / "outputs" / "experimentos" / run_id
    dir_run.mkdir(parents=True, exist_ok=True)

    t_inicio = time.perf_counter()

    print("=" * 64)
    print(f"  PIPELINE MULTI-INSTANCIA")
    print(f"  Run ID         : {run_id}")
    print(f"  Seed           : {seed}")
    print(f"  Construtivos   : {', '.join(construtivos_ativos)}")
    print(f"  Variantes      : {', '.join(variantes_ativas)}")
    print(f"  Instancias     : {len(INSTANCIAS)}")
    print(f"  Saida          : {dir_run}")
    print("=" * 64)

    todas_linhas: list[dict] = []

    for caminho_str in INSTANCIAS:
        caminho = (RAIZ / caminho_str).resolve()
        if not caminho.exists():
            print(f"\n[AVISO] Instancia nao encontrada, pulando: {caminho}")
            continue

        dir_inst = dir_run / caminho.stem
        linhas   = rodar_instancia(
            caminho=caminho,
            construtivos_ativos=construtivos_ativos,
            variantes_ativas=variantes_ativas,
            seed=seed,
            run_id=run_id,
            dir_saida_instancia=dir_inst,
        )
        todas_linhas.extend(linhas)

    # Gera comparativo global
    caminho_comp = dir_run / "comparativo_instancias.xlsx"
    gerar_comparativo_xlsx(todas_linhas, caminho_comp, construtivos_ativos, variantes_ativas)

    t_total = time.perf_counter() - t_inicio

    # Resumo final no terminal
    print("\n" + "=" * 64)
    print(f"  RESUMO FINAL  (seed={seed}  |  tempo total={t_total:.1f}s)")
    print("=" * 64)
    col_i = max(len(l["instancia"]) for l in todas_linhas)
    col_c = max(len(l["construtivo"]) for l in todas_linhas)
    print(f"  {'instancia':<{col_i}}  {'var':<4}  {'construtivo':<{col_c}}  {'FO':>9}  {'hard':<5}  {'aloc':>6}")
    print(f"  {'-'*col_i}  {'-'*4}  {'-'*col_c}  {'-'*9}  {'-'*5}  {'-'*6}")
    for l in todas_linhas:
        print(
            f"  {l['instancia']:<{col_i}}  {l['variante_janelas']:<4}  "
            f"{l['construtivo']:<{col_c}}  {l['FO_total']:9.4f}  "
            f"{str(l['hard_ok']):<5}  {l['alocadas']:>3}/{l['total_aulas']}"
        )

    print(f"\n  Saida completa em: {dir_run}")
    print("\nConcluido.")


if __name__ == "__main__":
    main()
