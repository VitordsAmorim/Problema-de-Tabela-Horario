"""Função objetivo das grades manuais reconstruídas de Vitória e Alegre.

Executar da raiz do repositório:
    python outputs/ufes/referencia_ufes/calcular_fo_ufes.py             # gera os TXT e avalia
    python outputs/ufes/referencia_ufes/calcular_fo_ufes.py --avaliar   # só avalia os TXT
    python outputs/ufes/referencia_ufes/calcular_fo_ufes.py --avaliar --excel  # e gera as planilhas

Com --atualizar-alegre --excel, reconstrói os dois TXT recebidos de Alegre com os ajustes
adotados, gera suas planilhas e inclui a avaliação na publicação comum. Reutiliza a geração
verificada de Vitória. A extração das matrizes e o MILP abaixo se aplicam a Vitória.

Etapas, por instância VIX:
1. Horário oficial: referencia_ufes.csv do pacote (dia, bloco de 2 h, professor; sem sala).
   VIX_20232 e VIX_20241 (instâncias do ERI-ES, sem gerador no projeto) recebem esse arquivo
   de referencia_vix_antigas.py, a partir das mesmas grades do DI.
2. Locais publicados: matrizes "Oferta e Alocação" de CC e EC (fontes_originais/grades).
3. Sala de cada aula, sempre no cadastro da instância (mesmo universo do ALNS), por um
   MILP lexicográfico resolvido com HiGHS:
     (i)   mínimo de aulas em recurso de tipo ou capacidade incompatível;
     (ii)  máximo de aulas num local publicado (no par "Sala/Lab", qualquer lado conta);
     (iii) mínima estabilidade de sala (recursos distintos menos 1, por curso);
     (iv)  desempate: recurso de menor capacidade.
   Sala fixada na própria instância (AULAS_FIXAS com sala, só em VIX_20232) é obrigatória.
   Dia, horário e professor nunca mudam.
4. Solução em TXT (solucoes/) e FO pelo avaliador do projeto, sem alterá-lo (resultados/).
5. Com --excel, uma planilha por instância (excel/) no mesmo layout das soluções do ALNS:
   abas Salas, Curriculos, Professores e Análise FO, pelo exportador do projeto.

Escreve somente dentro desta pasta. A extração das matrizes reaproveita a leitura usada na
conferência manual de 04/11/2026 (tmp/manual_ufes/cruzar.py), com duas grafias a mais
("C9" e "Lab1"/"Lab3").
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import re
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ROOT = PASTA.parents[2]
sys.path.insert(0, str(ROOT))

from openpyxl import load_workbook  # noqa: E402

from timetable.experiments.artefatos import assinatura_modelo  # noqa: E402
from timetable.experiments.referencia_ufes.alegre import reconstruir_alegre  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.problems.ufes.domain.recursos import Recurso  # noqa: E402
from timetable.problems.ufes.domain.slots import Periodo  # noqa: E402
from timetable.problems.ufes.referencia_institucional import (  # noqa: E402
    COMPONENTES,
    detalhar_penalidades,
)
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos  # noqa: E402
from timetable.problems.ufes.solution.operacoes import alocar  # noqa: E402
from timetable.problems.ufes.solution.solucao import Solucao  # noqa: E402

VITORIA = ("VIX_20232", "VIX_20241", "VIX_20251", "VIX_20252", "VIX_20261", "VIX_20262")
ALEGRE = ("ALG_20232", "ALG_20241")
INSTANCIAS = (*VITORIA, *ALEGRE)
NOTAS_ALEGRE = {
    "ALG_20232": "Horários e salas do TXT de Edmar. Um docente por disciplina. "
                 "Com docência omitida, todos os encontros usam o primeiro nome da instância.",
    "ALG_20241": "Grade com ajustes de horário em EMPRENDCC e LOGCOMP1 e de sala em ALGNUM e "
                 "LINAUT. Com docência omitida, o primeiro nome vale para toda a disciplina.",
}
DIAS = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta")
TRACOS = str.maketrans({"\u2013": "-", "\u2014": "-", "\u2212": "-"})


# --------------------------------------------------------------------------- caminhos


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def entradas(inst: str) -> dict[str, object]:
    pacote = ROOT / "data/pacotes_instancias/ufes" / inst
    instancia = ROOT / "data/instances/ufes" / f"{inst}.txt"
    if inst in ALEGRE:
        return {
            "instancia": instancia,
            "referencia": pacote / "fontes_originais" / f"{inst}_SolManual.txt",
            "ajustes": PASTA / "conferencia/ajustes_alegre.csv",
        }
    return {
        "instancia": instancia,
        "referencia": pacote / "referencia_ufes.csv",
        "grades": sorted((pacote / "fontes_originais/grades").glob("*_Alocacao_Oferta_*.xlsx")),
    }


def semestre(inst: str) -> str:
    return f"{inst[4:8]}/{inst[8]}"


def bloco(horario: int) -> str:
    return f"{7 + 2 * horario:02d}h-{9 + 2 * horario:02d}h"


# --------------------------------------------------------- leitura das matrizes publicadas

COD = re.compile(r"[A-Z]{3}\d{4,5}")
TURMA = re.compile(
    r"\b(?:turmas?|urma|T)\.?\s*(\d+[A-B]?(?:\.\d+)?(?:N(?:OV)?)?"
    r"(?:\s*(?:-|e|\+)\s*\d+(?:\.\d+)?N?)?)",
    re.I,
)
# Conciliações de código e turma registradas nos geradores de cada semestre.
ALIAS = {
    ("20251", "ELE16011", "05"): ("ELE16011", {"06.1"}),
    ("20252", "ELE16013", "02"): ("INF16013", {"02"}),
    ("20261", "INF16170", "02"): ("INF17409", {"02"}),
    ("20261", "ELE15987", "01"): ("ELE15987", {"06.1"}),
    ("20261", "FIS13737", "10B"): ("FIS13737", {"10B.3"}),
    ("20261", "ELE15944", "05.2"): ("ELE15944", {"05.1"}),
}


def turmas(texto: str) -> set[str]:
    s = re.sub(r"N(?:OV)?", "", texto.upper()).replace(" ", "")
    partes = re.split(r"[-+E]", s)
    if len(partes) == 2 and "." in partes[0] and "." not in partes[1]:
        partes[1] = partes[0].split(".")[0] + "." + partes[1]
    return set(partes) - {""}


def projetar(dia: int, inicio: int, fim: int, termo: str, codigo: str, grupos: set[str],
             n_horarios: int = 6):
    """Blocos de 2 h interceptados pelo intervalo publicado (regra dos geradores)."""
    if inicio == 8 and fim == 12 and (
        (termo in ("20252", "20262") and codigo == "INF16159" and grupos & {"02", "03"})
        or (termo == "20262" and codigo == "INF17421" and "01" in grupos)
    ):
        inicio, fim = 9, 13
    return {(dia, h) for h in range(n_horarios) if max(inicio, 7 + 2 * h) < min(fim, 9 + 2 * h)}


def locais(texto: str) -> tuple[set[str], bool]:
    """Identificadores físicos citados na célula; conserva o prédio na identidade."""
    t = re.sub(r"\s+", " ", texto.upper())
    t = re.sub(r"\bC\s*9\b", "CT9", t)
    achados: set[str] = set()
    for m in re.finditer(r"\bCT\s*0*(\d+)\b\s*[-,. ]*(?:SALA|S)?\s*[. -]*(\d+)\b", t):
        achados.add(f"CT{int(m[1])} Sala {int(m[2])}")
    for n in re.findall(r"\bLAB\s*GRAD\s*(\d+)", t):
        achados.add(f"LabGrad{n}")
    for n in re.findall(r"\bLAB\.?\s*(\d)\b", t):
        achados.add(f"LabGrad{n}")
    for m in re.finditer(r"\b(CT\s*\d+|CCE)\s*[- ]*\b(LAB\.?\s*(?:CIRC\.?|MICRO|FISICA))\b", t):
        achados.add(re.sub(r"[\s.-]+", " ", m[0]).strip())
    duvida = bool(re.search(r"[/?+]|APENAS|LAB\s*\d", t))
    return achados, duvida


def registrar(plano, termo, codigo, sec, texto, slots, quando, origem):
    grupo = turmas(sec)
    chave = (termo, codigo, next(iter(grupo)) if len(grupo) == 1 else "")
    codigo, grupo = ALIAS.get(chave, (codigo, grupo))
    loc, duvida = locais(texto)
    limpo = " ".join(texto.split())
    extra = re.search(r"LabGrad\s*\d+\s+de\s*(\d+)-(\d+)h", texto, re.I)
    if extra:  # janela explícita de uso do laboratório dentro de uma célula longa
        fora = {s for s in slots if 9 + 2 * s[1] <= int(extra[1]) or 7 + 2 * s[1] >= int(extra[2])}
        if fora:
            plano[codigo].append(dict(sec=grupo, slots=fora, origem=origem, quando=quando,
                                      texto=f"T{sec} {limpo}",
                                      loc={x for x in loc if not x.startswith("LabGrad")},
                                      duvida=False))
            slots = slots - fora
    plano[codigo].append(dict(sec=grupo, slots=slots, origem=origem, quando=quando,
                              texto=(f"T{sec} " if sec else "") + limpo, loc=loc, duvida=duvida))


def ler_matriz(path: Path, termo: str, plano, n_horarios: int = 6) -> None:
    wb = load_workbook(path, data_only=True)
    for ws in wb:
        mescladas = {(a.min_row, a.min_col): a.max_row for a in ws.merged_cells.ranges}
        for row in ws:
            for cell in row:
                texto = str(cell.value or "")
                origem = f"{path.name}:{ws.title}!{cell.coordinate}"
                if cell.row == 16:  # notas de rodapé com dia e faixa explícitos
                    for linha in texto.splitlines():
                        cod = COD.search(linha)
                        if not cod:
                            continue
                        grupo = TURMA.search(linha)
                        sec = grupo[1] if grupo else ""
                        faixas = re.findall(r"(\d{1,2})h?\s*[-\u2013]\s*(\d{1,2})h", linha, re.I)
                        for d, dia in enumerate(DIAS):
                            if not re.search(r"\b" + dia[:3], linha, re.I):
                                continue
                            slots = set()
                            for ini, fim in faixas:
                                slots |= projetar(d, int(ini), int(fim), termo, cod[0], turmas(sec),
                                                  n_horarios)
                            quando = ", ".join(f"{dia} {i}-{f}h" for i, f in faixas)
                            registrar(plano, termo, cod[0], sec, linha, slots, quando, origem)
                    continue
                if not (4 <= cell.row <= 15 and 2 <= cell.column <= 11):
                    continue
                d = (cell.column - 2) // 2
                ini = 7 + cell.row - 4
                fim = 7 + mescladas.get((cell.row, cell.column), cell.row) - 3
                cods = list(COD.finditer(texto))
                for k, cod in enumerate(cods):
                    trecho = texto[cod.end(): cods[k + 1].start() if k + 1 < len(cods) else None]
                    achados = list(TURMA.finditer(trecho))
                    for j, m in enumerate(achados or [None]):
                        sec = m[1] if m else ""
                        fim_trecho = achados[j + 1].start() if j + 1 < len(achados) else None
                        descr = trecho[m.end() if m else 0: fim_trecho]
                        slots = projetar(d, ini, fim, termo, cod[0], turmas(sec), n_horarios)
                        registrar(plano, termo, cod[0], sec, descr, slots,
                                  f"{DIAS[d]} {ini}-{fim}h", origem)


def situacao_fonte(fontes, grupos) -> str:
    if not fontes:
        return "sem correspondencia"
    todos = set().union(*(v["loc"] for v in fontes))
    if not todos:
        return "local nao identificado"
    if len(todos) > 1 or any(v["duvida"] or not v["loc"] for v in fontes):
        return "indicacao ambigua"
    if not grupos <= set().union(*(v["sec"] for v in fontes)):
        return "turma a confirmar"
    return "local unico"


def no_cadastro(local: str, salas, labs) -> str | None:
    m = re.fullmatch(r"CT(\d+) Sala (\d+)", local)
    if m:
        ct, n = int(m[1]), int(m[2])
        codigo = f"Sala{n}" if ct == 9 else f"CT{ct}_Sala{n}"
        return codigo if codigo in salas else None
    if local in labs:
        return local
    # VIX_20232 e VIX_20241 (ERI-ES) chamam os laboratórios do CT9 de Lab1, Lab2 e Lab3.
    m = re.fullmatch(r"LabGrad(\d)", local)
    return f"Lab{m[1]}" if m and f"Lab{m[1]}" in labs else None


def ler_referencia(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as arq:
        linhas = list(csv.DictReader(arq))
    for linha in linhas:
        for campo in ("alunos", "fixa", "dia", "horario"):
            linha[campo] = int(linha[campo])
    return linhas


def cruzar(inst: str, ctx) -> list[dict]:
    """Uma linha por aula da referência, com os locais publicados que a cobrem."""
    caminhos = entradas(inst)
    termo = inst[-5:]
    plano: dict[str, list[dict]] = defaultdict(list)
    for grade in caminhos["grades"]:
        ler_matriz(grade, termo, plano, ctx.problema.horarios_por_dia)
    salas, labs = ctx.problema.salas, ctx.problema.laboratorios
    linhas = []
    for r in ler_referencia(caminhos["referencia"]):
        d, h = r["dia"], r["horario"]
        grupos = turmas(r["turma"])
        fontes = [v for v in plano[r["disciplina"]]
                  if (d, h) in v["slots"] and (not v["sec"] or v["sec"] & grupos)]
        citados = set().union(*(v["loc"] for v in fontes)) if fontes else set()
        publicadas = sorted({c for x in citados if (c := no_cadastro(x, salas, labs))})
        externos = sorted(x for x in citados if no_cadastro(x, salas, labs) is None)
        evidencia = " | ".join(dict.fromkeys(
            f'{v["origem"]} ({v["quando"]}) {v["texto"]}'.strip() for v in fontes))
        linhas.append({**r, "situacao_fonte": situacao_fonte(fontes, grupos),
                       "publicadas": publicadas, "externos": externos,
                       "evidencia": evidencia.translate(TRACOS)})
    return linhas


# --------------------------------------------------------------------- alocação de salas


def alocar_salas(linhas: list[dict], ctx) -> dict:
    import highspy

    prob = ctx.problema
    peso_sala = float(ctx.pesos_soft["estabilidade_sala"])
    recursos = sorted(
        [(c, "S", s.capacidade) for c, s in prob.salas.items()]
        + [(c, "L", s.capacidade) for c, s in prob.laboratorios.items()],
        key=lambda x: (x[2], x[0]),
    )
    n_e, n_r = len(linhas), len(recursos)
    # Pesos lexicográficos: o desempate soma menos que 1 < peso_sala; a estabilidade soma
    # no máximo peso_sala * n_e < peso_fidelidade; a fidelidade soma no máximo
    # peso_fidelidade * n_e < peso_violacao.
    desempate = 1.0 / (n_e * n_r)
    peso_fidelidade = peso_sala * n_e + 1.0
    peso_violacao = peso_fidelidade * (n_e + 1)

    h = highspy.Highs()
    for opcao, valor in (("output_flag", False), ("mip_rel_gap", 0.0), ("threads", 1),
                         ("random_seed", 0), ("time_limit", 600.0)):
        h.setOptionValue(opcao, valor)
    y, compat = {}, {}
    for i, l in enumerate(linhas):
        for k, (c, tipo, cap) in enumerate(recursos):
            compat[i, c] = tipo == l["tipo"] and cap >= l["alunos"]
            custo = desempate * k
            custo += 0.0 if compat[i, c] else peso_violacao
            custo += peso_fidelidade if l["publicadas"] and c not in l["publicadas"] else 0.0
            y[i, c] = h.addBinary(obj=custo)
    cursos = sorted({l["curso"] for l in linhas})
    u = {(cur, c): h.addBinary(obj=peso_sala) for cur in cursos for c, _, _ in recursos}
    for i, l in enumerate(linhas):
        h.addConstr(sum(y[i, c] for c, _, _ in recursos) == 1)
        for c, _, _ in recursos:
            h.addConstr(y[i, c] - u[l["curso"], c] <= 0)
    blocos = defaultdict(list)
    for i, l in enumerate(linhas):
        blocos[l["dia"], l["horario"]].append(i)
    for idx in blocos.values():
        if len(idx) > 1:
            for c, _, _ in recursos:
                h.addConstr(sum(y[i, c] for i in idx) <= 1)
    # Sala fixada na instância (RFt5): obrigatória, mesmo que a grade publique outro local.
    fixas = {(f.codigo_curso, f.dia, f.horario): f.sala for f in prob.aulas_fixas if f.sala}
    for i, l in enumerate(linhas):
        sala = fixas.get((l["curso"], l["dia"], l["horario"]))
        l["sala_fixa"] = sala
        if sala is not None:
            h.addConstr(y[i, sala] == 1)
    h.run()
    status = h.getModelStatus()
    if status != highspy.HighsModelStatus.kOptimal:
        raise RuntimeError(f"MILP de salas sem ótimo comprovado: {status}")

    capacidade = {c: cap for c, _, cap in recursos}
    usados = defaultdict(set)
    for i, l in enumerate(linhas):
        escolhido = [c for c, _, _ in recursos if h.val(y[i, c]) > 0.5]
        assert len(escolhido) == 1
        c = escolhido[0]
        usados[l["curso"]].add(c)
        l["recurso"], l["capacidade_recurso"] = c, capacidade[c]
        l["viola_tipo_ou_capacidade"] = int(not compat[i, c])
        if l["sala_fixa"] is not None and c not in l["publicadas"]:
            l["origem_sala"] = "fixada_na_instancia"
        elif l["publicadas"] and c in l["publicadas"]:
            if not compat[i, c]:
                l["origem_sala"] = "publicada_incompativel"
            elif len(l["publicadas"]) > 1:
                l["origem_sala"] = "publicada_lado_do_par"
            else:
                l["origem_sala"] = "publicada"
        elif l["publicadas"]:
            l["origem_sala"] = "reatribuida"
        else:
            l["origem_sala"] = "projetada"
    return {
        "status": str(status),
        "objetivo": h.getInfo().objective_function_value,
        "aulas": n_e,
        "violacoes_tipo_ou_capacidade": sum(l["viola_tipo_ou_capacidade"] for l in linhas),
        "aulas_fora_do_local_publicado": sum(l["origem_sala"] == "reatribuida" for l in linhas),
        "estabilidade_sala_penalidade": sum(len(v) - 1 for v in usados.values()),
        "pesos_lexicograficos": {"violacao": peso_violacao, "fidelidade": peso_fidelidade,
                                 "estabilidade": peso_sala, "desempate_por_posicao": desempate},
    }


# ------------------------------------------------------------------------ arquivos TXT

CABECALHO_TXT = """\
# Solução institucional UFES publicada no portal: {inst} ({sem})
# Instância: {instancia} (sha256 {sha_inst})
# Horário oficial: {referencia} (sha256 {sha_ref})
# Salas: escolha e evidência por aula em {salas}
# Formato: curso recurso dia horario professor (uma linha por aula)
# dia: 0 segunda, 1 terça, 2 quarta, 3 quinta, 4 sexta
# horario: {blocos}
"""


def escrever_txt(inst: str, linhas: list[dict], n_horarios: int = 6) -> Path:
    caminhos = entradas(inst)
    destino = PASTA / "solucoes" / f"{inst}.txt"
    if inst in ALEGRE:
        corpo = (
            f"# Referência Manual reconstruída de Alegre, {semestre(inst)}\n"
            f"# {NOTAS_ALEGRE[inst]}\n"
            f"# Fonte: {rel(caminhos['referencia'])} (sha256 {sha256(caminhos['referencia'])})\n"
            f"# Ajustes: {rel(caminhos['ajustes'])} (sha256 {sha256(caminhos['ajustes'])})\n"
            "# Formato: curso recurso dia horario professor. Dia e horário começam em zero.\n"
        )
    else:
        corpo = CABECALHO_TXT.format(
            inst=inst, sem=semestre(inst),
            instancia=rel(caminhos["instancia"]), sha_inst=sha256(caminhos["instancia"]),
            referencia=rel(caminhos["referencia"]), sha_ref=sha256(caminhos["referencia"]),
            salas=rel(PASTA / "salas" / f"{inst}.csv"),
            blocos=", ".join(f"{h} {bloco(h)}" for h in range(n_horarios)),
        )
    ordem = sorted(linhas, key=lambda x: (x["curso"], x["dia"], x["horario"]))
    corpo += "".join(f'{l["curso"]} {l["recurso"]} {l["dia"]} {l["horario"]} {l["professor"]}\n'
                     for l in ordem)
    destino.write_text(corpo, encoding="utf-8", newline="\n")
    return destino


CAMPOS_SALAS = ("curso", "disciplina", "turma", "professor", "alunos", "tipo", "fixa", "dia",
                "horario", "bloco", "recurso", "capacidade_recurso", "origem_sala",
                "viola_tipo_ou_capacidade", "salas_publicadas_no_cadastro",
                "locais_publicados_fora_do_cadastro", "situacao_fonte", "evidencia")


def escrever_salas(inst: str, linhas: list[dict]) -> Path:
    destino = PASTA / "salas" / f"{inst}.csv"
    with destino.open("w", encoding="utf-8", newline="") as arq:
        w = csv.DictWriter(arq, fieldnames=CAMPOS_SALAS, lineterminator="\n")
        w.writeheader()
        for l in sorted(linhas, key=lambda x: (x["curso"], x["dia"], x["horario"])):
            w.writerow({**{k: l.get(k, "") for k in CAMPOS_SALAS},
                        "bloco": l["bloco"] if inst in ALEGRE else bloco(l["horario"]),
                        "salas_publicadas_no_cadastro": ";".join(l["publicadas"]),
                        "locais_publicados_fora_do_cadastro": ";".join(l["externos"])})
    return destino


def ler_txt(path: Path) -> list[dict]:
    linhas = []
    for n, bruta in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        texto = bruta.split("#", 1)[0].strip()
        if not texto:
            continue
        partes = texto.split()
        if len(partes) != 5:
            raise ValueError(f"{path.name}:{n}: esperado 'curso recurso dia horario professor'")
        curso, recurso, dia, horario, professor = partes
        linhas.append({"curso": curso, "recurso": recurso, "dia": int(dia),
                       "horario": int(horario), "professor": professor})
    return linhas


# --------------------------------------------------------------------------- avaliação


def montar_solucao(linhas: list[dict], ctx) -> Solucao:
    """Mesma correspondência aula atômica <-> linha usada por construir_solucao_referencia."""
    prob = ctx.problema
    por_curso = defaultdict(list)
    for l in linhas:
        por_curso[l["curso"]].append(l)
    aulas_por_curso = defaultdict(list)
    for aula in ctx.aulas:
        aulas_por_curso[aula.codigo_curso].append(aula)
    if set(por_curso) != set(aulas_por_curso):
        raise ValueError("Cursos do TXT diferem dos cursos da instância")
    sol = Solucao()
    for curso in sorted(aulas_por_curso):
        aulas = sorted(aulas_por_curso[curso], key=lambda a: a.indice)
        disponiveis = sorted(por_curso[curso], key=lambda x: (x["dia"], x["horario"], x["professor"]))
        if len(disponiveis) != len(aulas):
            raise ValueError(f"{curso}: {len(disponiveis)} linhas no TXT, {len(aulas)} aulas na instância")
        usadas, mapa = set(), {}
        for aula in aulas:
            fixa = ctx.avaliador.cache.fixas_por_aula.get(aula.id_aula)
            if fixa is None:
                continue
            i = next((i for i, l in enumerate(disponiveis) if i not in usadas
                      and (l["dia"], l["horario"]) == (fixa.dia, fixa.horario)), None)
            if i is None:
                raise ValueError(f"{aula.id_aula}: fixação não encontrada no TXT")
            usadas.add(i)
            mapa[aula.id_aula] = disponiveis[i]
        restantes = [l for i, l in enumerate(disponiveis) if i not in usadas]
        livres = [a for a in aulas if a.id_aula not in mapa]
        for aula, l in zip(livres, restantes, strict=True):
            mapa[aula.id_aula] = l
        for aula in aulas:
            l = mapa[aula.id_aula]
            if l["recurso"] in prob.salas:
                cad, tipo = prob.salas[l["recurso"]], "SALA"
            elif l["recurso"] in prob.laboratorios:
                cad, tipo = prob.laboratorios[l["recurso"]], "LAB"
            else:
                raise ValueError(f"{curso}: recurso fora do cadastro: {l['recurso']}")
            alocar(sol, prob, aula, Periodo(l["dia"], l["horario"]),
                   Recurso(tipo, cad.codigo, cad.capacidade), l["professor"])
    vincular_professores_fixos(sol, ctx.aulas)
    return sol


def conferir_horario(inst: str, linhas: list[dict], ctx=None) -> None:
    """Verifica a identidade dos encontros com a fonte de cada campus."""
    if inst in ALEGRE:
        caminhos = entradas(inst)
        ctx = ctx or montar_contexto(caminhos["instancia"])
        adotadas = reconstruir_alegre(inst, caminhos["referencia"], caminhos["ajustes"], ctx)
        campos = ("curso", "recurso", "dia", "horario", "professor")
        esperado = Counter(tuple(r[c] for c in campos) for r in adotadas)
        exportado = Counter(tuple(r[c] for c in campos) for r in linhas)
        if esperado != exportado:
            raise ValueError(f"{inst}: TXT diverge da reconstrução adotada")
        return
    oficial = Counter((r["curso"], r["dia"], r["horario"], r["professor"])
                      for r in ler_referencia(entradas(inst)["referencia"]))
    txt = Counter((l["curso"], l["dia"], l["horario"], l["professor"]) for l in linhas)
    if oficial != txt:
        raise ValueError(f"{inst}: TXT diverge do horário oficial: {(oficial - txt) + (txt - oficial)}")


def exportar_planilha(inst: str, ctx, sol, aval) -> Path:
    """Mesmo layout das planilhas do ALNS: Salas, Curriculos, Professores e Análise FO."""
    from timetable.visualization.analise_fo_xlsx import _escrever_descricao
    from timetable.visualization.export_pipeline import exportar_excel_horarios

    def registrar_origem(wb):
        _escrever_descricao(wb["Análise FO"], 10, 5, NOTAS_ALEGRE[inst])

    rotulo = "Grade UFES reconstruída no modelo"
    return Path(exportar_excel_horarios(
        ctx.problema, ctx.aulas, sol, PASTA / "excel", f"UFES_{inst}.xlsx",
        res=aval, pesos_soft=ctx.pesos_soft, nome_construtivo=rotulo,
        variante_janelas=ctx.avaliador.variante_janelas,
        abas_extras=registrar_origem if inst in ALEGRE else None,
    ))


# -------------------------------------------------------------------------- execução


def conferir_geracao(geracao: dict, instancias: tuple[str, ...] | None = None) -> None:
    """Impede reavaliar uma combinação de fontes e soluções de versões diferentes."""
    for inst in (INSTANCIAS if instancias is None else instancias):
        if inst not in geracao:
            raise ValueError(f"{inst}: geração ausente; execute sem --avaliar")
        for grupo in ("entradas", "saidas"):
            for nome, esperado in geracao[inst][grupo].items():
                path = ROOT / nome
                if not path.is_file() or sha256(path) != esperado:
                    raise ValueError(f"{inst}: hash divergente em {nome}; refaça a geração")


def escrever_valores_tex(linhas: list[dict]) -> Path:
    """Publica uma fonte numérica única para artigo e dissertação, só se factível."""
    if (len(linhas) != len(INSTANCIAS)
            or {linha["instancia"] for linha in linhas} != set(INSTANCIAS)):
        raise ValueError("Cobertura de instâncias incompleta para publicação")
    if any(not linha["factivel"] or linha["violacoes_hard"] for linha in linhas):
        raise ValueError("A publicação Manual exige todas as grades factíveis")
    campos = {
        "ManualFO": "fo",
        "ManualAulas": "aulas",
        "ManualSala": "estabilidade_sala",
        "ManualJanelas": "janelas_professor",
        "ManualHorario": "estabilidade_horario",
        "ManualCompactacao": "compactacao_curriculo",
        "ManualOptativas": "optativas_turno",
        "ManualSobrecarga": "sobrecarga_professor",
    }
    texto = [
        "% Gerado por calcular_fo_ufes.py; não editar valores manualmente.",
        "% Fontes, versão do modelo e validação em manifesto.json.",
    ]
    for comando, campo in campos.items():
        texto.append(
            rf"\providecommand{{\{comando}}}[1]{{\csname {comando}@#1\endcsname}}"
        )
        for linha in linhas:
            valor = f"{float(linha[campo]):g}"
            texto.append(
                rf"\expandafter\def\csname {comando}@{linha['instancia']}\endcsname"
                + "{" + valor + "}"
            )
    destino = PASTA / "resultados" / "valores_manual.tex"
    destino.write_text("\n".join(texto) + "\n", encoding="utf-8", newline="\n")
    return destino


def git(*args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "indisponível"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--avaliar", action="store_true",
                      help="apenas avalia os TXT existentes em solucoes/")
    modo.add_argument("--atualizar-alegre", action="store_true",
                      help="reconstrói Alegre e preserva a geração registrada de Vitória")
    parser.add_argument("--excel", action="store_true",
                        help="exporta uma planilha por instância em excel/ (layout do ALNS)")
    args = parser.parse_args()

    manifesto_path = PASTA / "resultados" / "manifesto.json"
    anterior = json.loads(manifesto_path.read_text(encoding="utf-8")) if manifesto_path.exists() else {}
    geracao = anterior.get("geracao", {}) if args.avaliar or args.atualizar_alegre else {}
    planilhas = {}
    if args.avaliar:
        conferir_geracao(geracao)
    if args.atualizar_alegre:
        conferir_geracao(geracao, VITORIA)
        hash_pesos = sha256(ROOT / "config/ufes/pesos_soft.toml")
        mesmas_regras = (
            anterior.get("assinatura_modelo") == assinatura_modelo()
            and anterior.get("pesos", {}).get("sha256") == hash_pesos
        )
        for inst in VITORIA:
            nome = rel(PASTA / "excel" / f"UFES_{inst}.xlsx")
            esperado = anterior.get("planilhas_sha256", {}).get(nome)
            if esperado and mesmas_regras:
                if (ROOT / nome).exists() and sha256(ROOT / nome) != esperado:
                    raise ValueError(f"{inst}: a planilha local diverge do hash registrado")
                planilhas[nome] = esperado
    linhas_fo, linhas_pen, avaliacao = [], [], {}
    adotadas = {}
    if not args.avaliar:
        for inst in ALEGRE:
            caminhos = entradas(inst)
            ctx = montar_contexto(caminhos["instancia"])
            linhas = reconstruir_alegre(inst, caminhos["referencia"], caminhos["ajustes"], ctx)
            sol = montar_solucao(linhas, ctx)
            factivel, violacoes = ctx.avaliador.checar_hard(sol)
            if not factivel:
                raise ValueError(f"{inst}: reconstrução infactível: {violacoes}")
            adotadas[inst] = linhas

    for inst in INSTANCIAS:
        caminhos = entradas(inst)
        ctx = montar_contexto(caminhos["instancia"])
        if not args.avaliar and (not args.atualizar_alegre or inst in ALEGRE):
            fontes = [caminhos["instancia"], caminhos["referencia"]]
            if inst in ALEGRE:
                cruzadas = adotadas[inst]
                fontes.append(caminhos["ajustes"])
                origem = {"procedencia": NOTAS_ALEGRE[inst]}
            else:
                cruzadas = cruzar(inst, ctx)
                origem = {"milp": alocar_salas(cruzadas, ctx)}
                fontes.extend(caminhos["grades"])
            txt = escrever_txt(inst, cruzadas, ctx.problema.horarios_por_dia)
            salas = escrever_salas(inst, cruzadas)
            geracao[inst] = {
                "entradas": {rel(p): sha256(p) for p in fontes},
                **origem,
                "saidas": {rel(txt): sha256(txt), rel(salas): sha256(salas)},
            }
        txt = PASTA / "solucoes" / f"{inst}.txt"
        linhas = ler_txt(txt)
        conferir_horario(inst, linhas, ctx)
        sol = montar_solucao(linhas, ctx)
        aval = ctx.avaliador.avaliar(sol)
        if not aval.hard_ok or aval.stats["alocadas"] != len(ctx.aulas):
            raise ValueError(f"{inst}: referência incompleta ou infactível: {aval.violacoes_hard}")
        with (PASTA / "salas" / f"{inst}.csv").open(encoding="utf-8") as arq:
            origens = Counter(r["origem_sala"] for r in csv.DictReader(arq))
        linha = {"instancia": inst, "semestre": semestre(inst), "fo": aval.objetivo,
                 "factivel": aval.hard_ok, "violacoes_hard": len(aval.violacoes_hard)}
        linha.update({c: aval.soft_custos[c] for c in COMPONENTES})
        linha["aulas"] = aval.stats["alocadas"]
        for origem in ("publicada", "publicada_lado_do_par", "publicada_incompativel",
                       "reatribuida", "projetada", "fixada_na_instancia"):
            linha[f"aulas_{origem}"] = origens.get(origem, 0)
        linha["descricao_violacoes"] = " | ".join(aval.violacoes_hard)
        linhas_fo.append(linha)
        for ev in detalhar_penalidades(aval, ctx.pesos_soft):
            linhas_pen.append({"instancia": inst, **{k: (v.translate(TRACOS) if isinstance(v, str) else v)
                                                     for k, v in ev.items()}})
        avaliacao[inst] = {"txt": rel(txt), "txt_sha256": sha256(txt), "fo": aval.objetivo,
                           "hard_ok": aval.hard_ok, "violacoes_hard": aval.violacoes_hard,
                           "soft_custos": aval.soft_custos,
                           "soft_penalidades": aval.soft_penalidades,
                           "aulas": aval.stats}
        estado = "factível" if aval.hard_ok else f"{len(aval.violacoes_hard)} violação(ões) hard"
        print(f"{inst}: FO = {aval.objetivo:.0f} ({estado})")
        if args.excel and (not args.atualizar_alegre or inst in ALEGRE):
            planilha = exportar_planilha(inst, ctx, sol, aval)
            planilhas[rel(planilha)] = sha256(planilha)
            print(f"    planilha: {rel(planilha)}")

    with (PASTA / "resultados" / "fo_ufes.csv").open("w", encoding="utf-8", newline="") as arq:
        w = csv.DictWriter(arq, fieldnames=list(linhas_fo[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas_fo)
    with (PASTA / "resultados" / "penalidades.csv").open("w", encoding="utf-8", newline="") as arq:
        w = csv.DictWriter(arq, fieldnames=list(linhas_pen[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas_pen)

    valores_tex = escrever_valores_tex(linhas_fo)

    versao_highs = anterior.get("highspy")
    if not args.avaliar and not args.atualizar_alegre:
        import highspy
        versao_highs = highspy.Highs().version()
    perfil = ctx.perfil_pesos
    script_alegre = ROOT / "timetable/experiments/referencia_ufes/alegre.py"
    manifesto = {
        "finalidade": "FO das grades manuais reconstruídas de Vitória e Alegre",
        "executado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "comando": " ".join([Path(sys.argv[0]).as_posix(), *sys.argv[1:]]),
        "commit": git("rev-parse", "HEAD"),
        "codigo_alterado_desde_o_commit": git(
            "status", "--porcelain", "--", "timetable", "config", "data/instances",
            "data/pacotes_instancias", rel(Path(__file__)), rel(entradas(ALEGRE[0])["ajustes"]),
        ) or "nenhum",
        "assinatura_modelo": assinatura_modelo(),
        "python": sys.version.split()[0],
        "plataforma": platform.platform(),
        "highspy": versao_highs,
        "pesos": {"arquivo": rel(Path(perfil["arquivo"])), "sha256": perfil["sha256"],
                  "valores": perfil["pesos_soft"]},
        "script": {"arquivo": rel(Path(__file__)), "sha256": sha256(Path(__file__))},
        "script_alegre": {"arquivo": rel(script_alegre), "sha256": sha256(script_alegre)},
        "geracao": geracao,
        "avaliacao": avaliacao,
        "planilhas": list(planilhas),
        "planilhas_sha256": planilhas,
        "publicacao": {
            rel(path): sha256(path) for path in (
                valores_tex,
                PASTA / "resultados" / "fo_ufes.csv",
                PASTA / "resultados" / "penalidades.csv",
            )
        },
    }
    manifesto_path.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
