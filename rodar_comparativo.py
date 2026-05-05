"""
Script: rodar_comparativo.py
============================
Roda todas as 3 instancias x 3 variantes de janela_professor x 4 construtivos
e gera uma tabela comparativa em Excel.
"""

from __future__ import annotations
import random, sys, time
from pathlib import Path
from collections import defaultdict

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios
from timetable.evaluation.avaliador import Avaliador
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.parsing.parser_ctt import load_ctt
from timetable.solver.config import PARAMETROS_EXPLOSAO
from timetable.solver.construtivo import construir_solucao
from timetable.utils.random_utils import configurar_seed

INSTANCIAS = [
    RAIZ / "data" / "instances" / "ALG_20232.txt",
    RAIZ / "data" / "instances" / "ALG_20241.txt",
    RAIZ / "data" / "instances" / "toy_UFES.ctt",
]
CONSTRUTIVOS = ["guloso", "aleatorio", "fo_gulosa_cpp", "fo_elite"]
VARIANTES    = ["v1", "v2", "v3"]
DESC_VARIANTE = {
    "v1": "gaps internos (span - qtd_aulas)",
    "v2": "aulas isoladas - todos os dias penalizados",
    "v3": "aulas isoladas - dias com aula unica isentos",
}
DESC_CONSTRUTIVO = {
    "guloso":        "MRV + LCV deterministico",
    "aleatorio":     "MRV + selecao aleatoria",
    "fo_gulosa_cpp": "MRV + menor DeltaFO (equiv. C++)",
    "fo_elite":      "MRV + top-50% pela FO (elite)",
}
SEED = 42
PERCENTUAL_ELITE = 0.5
_PESOS_PADRAO = {
    "estabilidade_sala": 2.0, "janelas_professor": 1.0,
    "estabilidade_horario": 3.0, "compactacao_curriculo": 1.0, "optativas_turno": 1.0,
}

def rodar_instancia(caminho):
    print(f"\n{'='*60}\nINSTANCIA: {caminho.name}\n{'='*60}")
    configurar_seed(seed=SEED)
    problema   = load_ctt(caminho, debug=False)
    pesos      = problema.pesos_soft if problema.pesos_soft else _PESOS_PADRAO
    aulas      = expandir_aulas(problema)
    doms       = dominios(problema, aulas)
    cache      = construir_cache_hard(problema)
    total      = len(aulas)
    linhas     = []
    for variante in VARIANTES:
        av = Avaliador(problema, aulas, cache_hard=cache, pesos_soft=pesos, variante_janelas=variante)
        for nome_c in CONSTRUTIVOS:
            rng = random.Random(SEED)
            t0  = time.perf_counter()
            res_c = construir_solucao(nome_c, problema, aulas, doms, cache=cache, avaliador=av,
                        operator_metrics=None, rng=rng, percentual_elite=PERCENTUAL_ELITE,
                        snapshot_collector=None, explosao_config=PARAMETROS_EXPLOSAO)
            tempo  = time.perf_counter() - t0
            sol    = res_c.solucao
            res    = av.avaliar(sol)
            aloc   = sol.total_alocadas()
            pens   = res.soft_penalidades or {}
            custos = res.soft_custos      or {}
            linha  = {
                "instancia": caminho.name, "variante_janelas": variante,
                "construtivo": nome_c, "FO_total": round(res.objetivo, 4),
                "hard_ok": res.hard_ok, "alocadas": aloc,
                "nao_alocadas": total - aloc, "total_aulas": total,
                "n_falhas": len(res_c.falhas), "tempo_s": round(tempo, 3),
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
            linhas.append(linha)
            print(f"  {variante} | {nome_c:<15} | FO={res.objetivo:8.4f} | hard={res.hard_ok} | "
                  f"aloc={aloc}/{total} | pen_jan={pens.get('janelas_professor',0):.1f} | t={tempo:.2f}s")
    return linhas

def rodar_todas():
    r = []
    for inst in INSTANCIAS:
        r.extend(rodar_instancia(inst))
    return r

# ── Estilos ──────────────────────────────────────────────────────────────────
COR_CAB="1F3864"; COR_V1="D6E4F0"; COR_V2="E8F5E9"; COR_V3="FFF8E1"
COR_MELHOR="C6EFCE"; COR_PIOR="FFCCCC"; COR_INV="FFD700"; COR_BRANCO="FFFFFF"
BFINA=Border(left=Side(style="thin"),right=Side(style="thin"),top=Side(style="thin"),bottom=Side(style="thin"))
COR_VAR={"v1":COR_V1,"v2":COR_V2,"v3":COR_V3}

def _f(c): return PatternFill("solid",fgColor=c)
def _cab(ws,r,c,t,w=None):
    cel=ws.cell(row=r,column=c,value=t)
    cel.font=Font(bold=True,color="FFFFFF",size=10)
    cel.fill=_f(COR_CAB); cel.border=BFINA
    cel.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
    if w: ws.column_dimensions[get_column_letter(c)].width=w
def _cel(ws,r,c,v,cor=COR_BRANCO,fmt=None):
    cel=ws.cell(row=r,column=c,value=v)
    cel.fill=_f(cor); cel.border=BFINA
    cel.alignment=Alignment(horizontal="center",vertical="center")
    if fmt: cel.number_format=fmt
    elif isinstance(v,float): cel.number_format="0.0000"

# ── Aba 1: Dados brutos ───────────────────────────────────────────────────────
COLS=[
    ("instancia","Instancia",18),("variante_janelas","Var.",7),
    ("construtivo","Construtivo",16),("FO_total","FO Total",10),
    ("hard_ok","Hard OK",9),("alocadas","Alocadas",10),
    ("nao_alocadas","Nao Aloc.",9),("total_aulas","Total Aulas",11),
    ("n_falhas","Falhas",8),("tempo_s","Tempo (s)",10),
    ("pen_janelas_professor","Pen.Janelas",12),("pen_estabilidade_sala","Pen.EstSala",12),
    ("pen_estabilidade_horario","Pen.EstHor",11),("pen_compactacao_curriculo","Pen.Compact",11),
    ("pen_optativas_turno","Pen.Optativ",11),
    ("custo_janelas_professor","Custo Jan.(xpeso)",18),
    ("custo_estabilidade_sala","Custo EstSala(xpeso)",20),
    ("custo_estabilidade_horario","Custo EstHor(xpeso)",19),
    ("custo_compactacao","Custo Compact(xpeso)",20),
    ("custo_optativas_turno","Custo Optativ(xpeso)",19),
]

def aba_comparativo(ws, linhas):
    for c,(campo,txt,larg) in enumerate(COLS,1): _cab(ws,1,c,txt,larg)
    ws.row_dimensions[1].height=30
    grupos=defaultdict(list)
    for l in linhas: grupos[(l["instancia"],l["variante_janelas"])].append(l["FO_total"])
    mf={k:min(vs) for k,vs in grupos.items()}; pf={k:max(vs) for k,vs in grupos.items()}
    for r,linha in enumerate(linhas,2):
        chave=(linha["instancia"],linha["variante_janelas"])
        fo=linha["FO_total"]; cor=COR_VAR.get(linha["variante_janelas"],COR_BRANCO)
        if fo==mf[chave]: cor=COR_MELHOR
        elif fo==pf[chave]: cor=COR_PIOR
        if not linha["hard_ok"]: cor=COR_INV
        for c,(campo,_,_) in enumerate(COLS,1): _cel(ws,r,c,linha.get(campo),cor)
    ws.freeze_panes="A2"; ws.sheet_view.showGridLines=False

# ── Aba 2: Resumo ranking ─────────────────────────────────────────────────────
def aba_resumo(ws, linhas):
    cab=[("Instancia",18),("Variante",9),("Desc. Variante",42),("Rank",6),
         ("Construtivo",16),("Desc. Construtivo",32),("FO Total",10),("Hard OK",9),
         ("Alocadas",10),("Nao Aloc.",9),("Falhas",8),("Pen. Janelas (bruta)",20)]
    for c,(t,w) in enumerate(cab,1): _cab(ws,1,c,t,w)
    ws.row_dimensions[1].height=30
    grupos=defaultdict(list)
    for l in linhas: grupos[(l["instancia"],l["variante_janelas"])].append(l)
    chaves=sorted(grupos.keys())
    row=2
    for chave in chaves:
        grupo=sorted(grupos[chave],key=lambda l:(not l["hard_ok"],l["FO_total"]))
        for rank,linha in enumerate(grupo,1):
            var=linha["variante_janelas"]; cor=COR_VAR.get(var,COR_BRANCO)
            if rank==1: cor=COR_MELHOR
            if not linha["hard_ok"]: cor=COR_INV
            vals=[linha["instancia"],var,DESC_VARIANTE[var],rank,linha["construtivo"],
                  DESC_CONSTRUTIVO[linha["construtivo"]],linha["FO_total"],linha["hard_ok"],
                  linha["alocadas"],linha["nao_alocadas"],linha["n_falhas"],linha["pen_janelas_professor"]]
            for c,v in enumerate(vals,1): _cel(ws,row,c,v,cor)
            row+=1
    ws.freeze_panes="A2"; ws.sheet_view.showGridLines=False

# ── Aba 3: Melhor variante por (instancia, construtivo) ───────────────────────
def aba_melhor_variante(ws, linhas):
    cab=[("Instancia",18),("Construtivo",16),("Desc. Construtivo",30),
         ("FO v1",10),("Pen.Jan v1",11),("FO v2",10),("Pen.Jan v2",11),
         ("FO v3",10),("Pen.Jan v3",11),("Melhor Variante (menor FO)",26)]
    for c,(t,w) in enumerate(cab,1): _cab(ws,1,c,t,w)
    ws.row_dimensions[1].height=30
    idx={}
    for l in linhas: idx[(l["instancia"],l["variante_janelas"],l["construtivo"])]=l
    insts=sorted({l["instancia"] for l in linhas})
    row=2
    for inst in insts:
        for nome_c in CONSTRUTIVOS:
            fos ={v:idx[(inst,v,nome_c)]["FO_total"]             for v in VARIANTES if (inst,v,nome_c) in idx}
            pens={v:idx[(inst,v,nome_c)]["pen_janelas_professor"] for v in VARIANTES if (inst,v,nome_c) in idx}
            mv=min(fos,key=lambda v:fos[v]) if fos else "--"
            vals=[inst,nome_c,DESC_CONSTRUTIVO[nome_c],
                  fos.get("v1",""),pens.get("v1",""),
                  fos.get("v2",""),pens.get("v2",""),
                  fos.get("v3",""),pens.get("v3",""),mv]
            for c,v in enumerate(vals,1):
                cor=COR_BRANCO
                if c==4 and mv=="v1": cor=COR_MELHOR
                if c==6 and mv=="v2": cor=COR_MELHOR
                if c==8 and mv=="v3": cor=COR_MELHOR
                if c==10: cor=COR_MELHOR
                _cel(ws,row,c,v,cor)
            row+=1
    ws.freeze_panes="A2"; ws.sheet_view.showGridLines=False

# ── Gerar Excel ───────────────────────────────────────────────────────────────
def gerar_excel(linhas, caminho_saida):
    dir_exp=RAIZ/"outputs"/"experimentos"
    existentes=sorted(dir_exp.glob("*.xlsx"))
    # Carrega o ultimo xlsx de experimento (se existir) para adicionar abas
    if existentes:
        wb=openpyxl.load_workbook(existentes[-1])
        print(f"Adicionando abas ao Excel existente: {existentes[-1].name}")
    else:
        wb=openpyxl.Workbook()
        if "Sheet" in wb.sheetnames: del wb["Sheet"]
    for nome in ["Comparativo Instancias","Resumo por Variante","Melhor Variante"]:
        if nome in wb.sheetnames: del wb[nome]
    ws1=wb.create_sheet("Comparativo Instancias"); aba_comparativo(ws1,linhas)
    ws2=wb.create_sheet("Resumo por Variante");    aba_resumo(ws2,linhas)
    ws3=wb.create_sheet("Melhor Variante");        aba_melhor_variante(ws3,linhas)
    wb.save(caminho_saida)
    print(f"Excel salvo em: {caminho_saida}")

if __name__=="__main__":
    linhas=rodar_todas()
    dir_exp=RAIZ/"outputs"/"experimentos"
    dir_exp.mkdir(parents=True,exist_ok=True)
    existentes=sorted(dir_exp.glob("*.xlsx"))
    saida=existentes[-1] if existentes else dir_exp/"comparativo_instancias.xlsx"
    gerar_excel(linhas,saida)
    print("\nConcluido.")
