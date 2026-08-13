"""
Gerador da instância CC_20262 (Ciência da Computação / UFES, 2026/2).

Fontes de dados
---------------
1. ``data/CC_Alocação_Oferta - 2026_2 - Ciência da Computação.xlsx``
   Grade de oferta por período do curso de Ciência da Computação. É a ÚNICA
   fonte que informa a que período cada turma pertence — usada para montar os
   currículos.

2. ``data/informatica.pdf``
   Relatório oficial "Oferta de Disciplinas por Departamento (Modelo Ufes)" do
   Departamento de Informática, 2026/2. Fonte primária de professores, vagas e
   horários. Cobre 87 turmas de 10 cursos; aqui filtramos apenas as do curso
   "11 - Ciência da Computação".

Validação cruzada realizada
---------------------------
As 33 turmas do Departamento de Informática presentes na planilha têm horário
idêntico no PDF. As 3 turmas restantes da planilha (MAT15931, MAT15932,
STA15932) não constam do PDF, confirmando que são ofertadas por departamentos
externos ao Departamento de Informática.

Escopo da instância
-------------------
Apenas o curso de Ciência da Computação. Turmas espelhadas em Engenharia de
Computação são DESCARTADAS e o número de alunos considerado é o da turma de
Ciência da Computação isoladamente (não é somado com o da turma espelho).

Modelagem
---------
- Granularidade temporal: bloco de 2 horas. A grade vai de 7h a 19h, logo 6
  horários por dia (0=7-9, 1=9-11, 2=11-13, 3=13-15, 4=15-17, 5=17-19) e
  5 dias (0=Seg .. 4=Sex).
- Turnos: Mat = horários 0-2, Vesp = horários 3-5.
- Um "curso" da instância equivale a uma TURMA. Turmas paralelas da mesma
  disciplina (por exemplo, INF15933 turmas 01 e 04) são cursos distintos.
- ``aulas``               = nº de blocos de 2h semanais.
- ``min_dias_trabalho``   = nº de dias distintos ocupados.
- ``alunos``              = vagas disponíveis da turma de Ciência da Computação.
- Currículos: um por período (abas 1P..8P) mais os de optativas (aba OPT).
  Um período que oferta turmas paralelas da mesma disciplina não é um
  currículo único — nenhum aluno cursa as duas turmas. Ele é expandido em um
  sub-currículo por combinação viável de turmas (CC_4A..CC_4D, um por perfil
  de aluno). Optativas são agrupadas por coloração gulosa em conjuntos livres
  de conflito. Em ambos os casos a grade praticada pela UFES permanece uma
  solução viável da instância — requisito para usá-la como baseline.
- AULAS_FIXAS: apenas as disciplinas de departamentos externos (MAT/STA),
  cuja grade o Departamento de Informática não controla.

Dados AINDA AUSENTES (a confirmar com a coordenação da UFES)
------------------------------------------------------------
- Salas e laboratórios: nenhuma das duas fontes informa. As seções SALAS e
  LABS são emitidas VAZIAS. Enquanto isso, a instância NÃO é resolvível —
  basta preencher ``SALAS_UFES`` / ``LABS_UFES`` abaixo quando o dado chegar.
- Tipo S (sala) ou L (laboratório) por disciplina: idem. Todas marcadas 'S'.
- Nº de alunos das 3 disciplinas externas (MAT/STA): 0 (placeholder).
- Indisponibilidades de professores: nenhuma declarada.

Uso
---
    python scripts/gerar_instancia_cc_20262.py
"""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Dict, FrozenSet, List, Sequence, Set, Tuple

import openpyxl
import pdfplumber

# --------------------------------------------------------------------------- #
# Configuração
# --------------------------------------------------------------------------- #

RAIZ = Path(__file__).resolve().parents[1]
XLSX = RAIZ / "data" / "CC_Alocação_Oferta - 2026_2 - Ciência da Computação.xlsx"
PDF = RAIZ / "data" / "informatica.pdf"
# Cache versionado da extração do PDF. Permite regerar a instância sem o PDF
# original em mãos e serve de registro auditável do que foi lido dele.
CACHE_PDF = RAIZ / "data" / "oferta_di_20262.json"

# A instância é entrada do pipeline; a grade real é um artefato gerado e vai
# para outputs/solucoes/, seguindo a convenção do repositório.
SAIDA_INSTANCIA = RAIZ / "data" / "instances" / "CC_20262.txt"
SAIDA_REFERENCIA = RAIZ / "outputs" / "solucoes" / "CC_20262" / "referencia_ufes.csv"

NOME_INSTANCIA = "CC-2026-2"

DIAS = 5
HORARIOS_POR_DIA = 6
HORA_INICIAL = 7
DURACAO_BLOCO = 2

TURNOS: List[Tuple[str, int, int]] = [("Mat", 0, 2), ("Vesp", 3, 5)]

CURSO_ALVO = "11 - Ciência da Computação"

# Departamentos externos ao Departamento de Informática: grade imposta.
PREFIXOS_EXTERNOS = ("MAT", "STA", "FIS", "QUI")

# PENDENTE UFES — preencher quando a coordenação informar.
# Formato: (codigo, capacidade)
SALAS_UFES: List[Tuple[str, int]] = []
LABS_UFES: List[Tuple[str, int]] = []
# PENDENTE UFES — disciplinas que exigem laboratório (código MEC).
DISCIPLINAS_LABORATORIO: Set[str] = set()

ALUNOS_DESCONHECIDO = 0

PESOS = [-1] * 9 + [100, 5, 5, 100, 50, 1000]
PESOS_SOFT = [
    ("optativas_turno", 100),
    ("estabilidade_sala", 5),
    ("estabilidade_horario", 5),
    ("compactacao_curriculo", 100),
    ("janelas_professor", 50),
    ("sobrecarga_professor", 1000),
]

# Encontros de 4h que começam às 8h, fora da malha de 2h iniciada às 7h.
# Reposicionados para 9h-13h (horários 1 e 2), preservando duração e dia.
AJUSTE_FORA_DA_MALHA: Dict[Tuple[str, str], List[int]] = {
    ("INF16159", "03"): [1, 2],  # Computação e Sociedade — Sex 08h-12h
    ("INF17421", "01"): [1, 2],  # Tópicos em Eng. de Software — Qua 08h-12h
}

# Aba da planilha -> código do currículo (período).
ABA_PARA_CURRICULO = {f"{i}P": f"CC_{i}" for i in range(1, 11)}
ABA_PARA_CURRICULO["OPT"] = "CC_OPT"
ABA_OPTATIVAS = "OPT"

# Turmas presentes no PDF mas ausentes da planilha: currículo atribuído
# manualmente a partir do período em que a disciplina se enquadra.
CURRICULO_EXTRA: Dict[Tuple[str, str], str] = {
    ("INF16154", "03"): "CC_3",  # Arquitetura e Organização de Computadores
    ("INF17407", "01"): "CC_OPT",  # Meta-heurísticas
    ("INF17421", "01"): "CC_OPT",  # Tópicos em Engenharia de Software
}

# Abreviações das disciplinas que não constam da planilha (não há sigla oficial).
ABREVIACAO_MANUAL: Dict[str, str] = {
    "INF17407": "MHEUR",  # Meta-heurísticas
    "INF17421": "TOPESW",  # Tópicos em Engenharia de Software
}

DIAS_SEMANA = {"Seg": 0, "Ter": 1, "Qua": 2, "Qui": 3, "Sex": 4, "Sab": 5, "Dom": 6}


# --------------------------------------------------------------------------- #
# Utilitários
# --------------------------------------------------------------------------- #


def normalizar(texto: str) -> str:
    """Remover acentos e caracteres não alfanuméricos."""
    decomposto = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in decomposto if not unicodedata.combining(c))
    return re.sub(r"[^A-Za-z0-9]", "", sem_acento)


def token_professor(nome_completo: str) -> str:
    """
    Converter o nome do professor em um token sem espaços.

    O parser .ctt separa campos por espaço em branco, portanto o nome precisa
    ser um único token. Usa-se PRIMEIRO_ULTIMO; havendo colisão, o chamador
    recorre ao nome completo.
    """
    partes = [normalizar(p).upper() for p in nome_completo.split() if len(normalizar(p)) > 2]
    if not partes:
        return "PROF_DESCONHECIDO"
    if len(partes) == 1:
        return partes[0]
    return f"{partes[0]}_{partes[-1]}"


def token_professor_completo(nome_completo: str) -> str:
    return "_".join(normalizar(p).upper() for p in nome_completo.split() if normalizar(p))


# --------------------------------------------------------------------------- #
# Leitura do PDF de oferta do Departamento de Informática
# --------------------------------------------------------------------------- #

# Faixas de coordenada x das colunas do relatório (constantes no documento).
X_DISCIPLINA = (0, 30)
X_TURMA = (65, 85)
X_CURSO = (140, 280)
X_VAGAS = (280, 470)
X_PROFESSOR = (470, 740)


def ler_pdf_oferta(caminho: Path) -> List[Dict]:
    """
    Extrair as turmas do relatório "Oferta de Disciplinas por Departamento".

    A extração usa as coordenadas horizontais das colunas, mais robustas do
    que a leitura linear do texto (o layout intercala nomes com números).

    Returns:
        Lista de dicionários com disciplina, nome, turma, curso, vagas
        (ofertadas/disponíveis), professor e horários (dia, hora_ini, hora_fim).
    """
    registros: List[Dict] = []
    disciplina_atual: Dict[str, str] | None = None
    turma_atual: Dict | None = None

    with pdfplumber.open(caminho) as pdf:
        for pagina in pdf.pages:
            linhas: Dict[int, List[Dict]] = defaultdict(list)
            for palavra in pagina.extract_words():
                linhas[round(palavra["top"])].append(palavra)

            for topo in sorted(linhas):
                palavras = sorted(linhas[topo], key=lambda w: w["x0"])
                xs = [w["x0"] for w in palavras]
                textos = [w["text"] for w in palavras]

                def faixa(lo: float, hi: float) -> List[str]:
                    return [t for t, x in zip(textos, xs) if lo < x < hi]

                # cabeçalho de disciplina
                if xs[0] < X_DISCIPLINA[1] and re.fullmatch(r"[A-Z]{3}\d{5}", textos[0]):
                    disciplina_atual = {
                        "codigo": textos[0],
                        "nome": " ".join(faixa(X_DISCIPLINA[1], 650)),
                    }
                    continue

                # linha de horário (dia + hora inicial + hora final)
                if (
                    X_PROFESSOR[0] < xs[0] < X_PROFESSOR[0] + 25
                    and textos[0] in DIAS_SEMANA
                    and len(palavras) >= 3
                    and re.fullmatch(r"\d\d:\d\d", textos[1])
                ):
                    if turma_atual is not None:
                        turma_atual["horarios"].append(
                            (DIAS_SEMANA[textos[0]], textos[1], textos[2])
                        )
                    continue

                # linha de turma
                if (
                    disciplina_atual
                    and X_TURMA[0] < xs[0] < X_TURMA[1]
                    and re.fullmatch(r"[\d.]+[A-Z]?", textos[0])
                ):
                    vagas = faixa(*X_VAGAS)
                    turma_atual = {
                        "disciplina": disciplina_atual["codigo"],
                        "nome_disciplina": disciplina_atual["nome"],
                        "turma": textos[0],
                        "curso": " ".join(faixa(*X_CURSO)),
                        "ofertadas": int(vagas[0]) if vagas else 0,
                        "disponiveis": int(vagas[3]) if len(vagas) > 3 else 0,
                        "professor": " ".join(faixa(*X_PROFESSOR)),
                        "horarios": [],
                    }
                    registros.append(turma_atual)

    return registros


def carregar_oferta() -> List[Dict]:
    """
    Obter as turmas do Departamento de Informática.

    Lê o PDF quando disponível e atualiza o cache versionado; caso contrário,
    usa o cache. Assim a instância é sempre regenerável, mesmo sem o PDF.
    """
    if PDF.exists() and PDF.stat().st_size > 0:
        registros = ler_pdf_oferta(PDF)
        CACHE_PDF.write_text(
            json.dumps(
                {
                    "fonte": PDF.name,
                    "extraido_por": f"{Path(__file__).name}::ler_pdf_oferta",
                    "n_turmas": len(registros),
                    "turmas": registros,
                },
                ensure_ascii=False,
                indent=1,
            ),
            encoding="utf-8",
        )
        return registros

    if not CACHE_PDF.exists():
        raise FileNotFoundError(
            f"Nem o PDF ({PDF}) nem o cache ({CACHE_PDF}) foram encontrados."
        )

    dados = json.loads(CACHE_PDF.read_text(encoding="utf-8"))
    for turma in dados["turmas"]:
        turma["horarios"] = [tuple(h) for h in turma["horarios"]]
    return dados["turmas"]


def horarios_para_blocos(
    horarios: Sequence[Tuple[int, str, str]], chave: Tuple[str, str]
) -> Tuple[Set[Tuple[int, int]], List[str]]:
    """
    Converter intervalos (dia, hh:mm, hh:mm) em blocos (dia, horario).

    Encontros são varridos hora a hora e mapeados para o bloco de 2h
    correspondente, o que absorve os registros fracionados em 1h do relatório
    (por exemplo, "Qui 09:00 10:00" + "Qui 10:00 11:00" = um bloco).
    """
    avisos: List[str] = []
    blocos: Set[Tuple[int, int]] = set()

    for dia, inicio, fim in horarios:
        h_ini, h_fim = int(inicio[:2]), int(fim[:2])
        if (h_ini - HORA_INICIAL) % DURACAO_BLOCO != 0 and chave in AJUSTE_FORA_DA_MALHA:
            destinos = AJUSTE_FORA_DA_MALHA[chave]
            avisos.append(
                f"{chave[0]} T{chave[1]}: encontro dia={dia} {inicio}-{fim} fora da malha "
                f"de {DURACAO_BLOCO}h; reposicionado para os horários {destinos}."
            )
            blocos.update((dia, h) for h in destinos)
            continue
        for hora in range(h_ini, h_fim):
            blocos.add((dia, (hora - HORA_INICIAL) // DURACAO_BLOCO))

    return blocos, avisos


# --------------------------------------------------------------------------- #
# Leitura da planilha (períodos / currículos)
# --------------------------------------------------------------------------- #

COL_PARA_DIA = {2: 0, 4: 1, 6: 2, 8: 3, 10: 4}
LINHA_PRIMEIRA_HORA = 4


def ler_planilha_periodos(caminho: Path) -> Tuple[Dict[Tuple[str, str], str], Dict[str, str]]:
    """
    Ler a planilha e devolver:
      - o currículo (período) de cada (disciplina, turma);
      - a abreviação que a coordenação usa para cada DISCIPLINA (código MEC),
        aplicada a todas as suas turmas.
    """
    wb = openpyxl.load_workbook(caminho, data_only=True)
    curriculo_de: Dict[Tuple[str, str], str] = {}
    abreviacao_de: Dict[str, str] = dict(ABREVIACAO_MANUAL)

    for ws in wb.worksheets:
        if ws.title not in ABA_PARA_CURRICULO:
            continue
        for linha in range(LINHA_PRIMEIRA_HORA, LINHA_PRIMEIRA_HORA + 2 * HORARIOS_POR_DIA):
            for coluna in COL_PARA_DIA:
                valor = ws.cell(linha, coluna).value
                if not valor or not str(valor).strip():
                    continue
                partes = [p.strip() for p in str(valor).split("\n") if p.strip()]
                codigo = partes[0]
                abreviacao = normalizar(partes[1]).upper() if len(partes) > 1 else "SEMNOME"
                m = re.search(r"\bT(?:urma)?\.?\s*(\d{1,2})\b", " ".join(partes))
                turma = m.group(1).zfill(2) if m else "00"
                curriculo_de[(codigo, turma)] = ABA_PARA_CURRICULO[ws.title]
                abreviacao_de.setdefault(codigo, abreviacao)

    return curriculo_de, abreviacao_de


def ler_planilha_externas(caminho: Path) -> Dict[Tuple[str, str], Set[Tuple[int, int]]]:
    """Obter os blocos das disciplinas de departamentos externos (ausentes do PDF)."""
    wb = openpyxl.load_workbook(caminho, data_only=True)
    slots: Dict[Tuple[str, str], Set[Tuple[int, int]]] = defaultdict(set)

    for ws in wb.worksheets:
        if ws.title not in ABA_PARA_CURRICULO:
            continue
        alturas = {
            (m.min_row, m.min_col): m.max_row - m.min_row + 1 for m in ws.merged_cells.ranges
        }
        for linha in range(LINHA_PRIMEIRA_HORA, LINHA_PRIMEIRA_HORA + 2 * HORARIOS_POR_DIA):
            for coluna, dia in COL_PARA_DIA.items():
                valor = ws.cell(linha, coluna).value
                if not valor or not str(valor).strip():
                    continue
                partes = [p.strip() for p in str(valor).split("\n") if p.strip()]
                codigo = partes[0]
                if not codigo.startswith(PREFIXOS_EXTERNOS):
                    continue
                m = re.search(r"\bT(?:urma)?\.?\s*(\d{1,2})\b", " ".join(partes))
                turma = m.group(1).zfill(2) if m else "00"
                hora = HORA_INICIAL + (linha - LINHA_PRIMEIRA_HORA)
                primeiro = (hora - HORA_INICIAL) // DURACAO_BLOCO
                n_blocos = max(alturas.get((linha, coluna), 1) // DURACAO_BLOCO, 1)
                for k in range(n_blocos):
                    slots[(codigo, turma)].add((dia, primeiro + k))

    return slots


# --------------------------------------------------------------------------- #
# Currículos livres de conflito
# --------------------------------------------------------------------------- #


def dividir_periodo_por_turma(
    codigos: List[str],
    disciplina_de: Dict[str, str],
    slots: Dict[str, Set[Tuple[int, int]]],
) -> Tuple[List[List[str]], List[str]]:
    """
    Expandir um período em sub-currículos, um por combinação de turmas.

    Um período que oferta turmas paralelas da mesma disciplina (por exemplo,
    INF15933 turmas 01 e 04 no 4º período) não é um currículo único: nenhum
    aluno cursa as duas. Cada escolha de uma turma por disciplina corresponde
    a um perfil de aluno e, portanto, a um currículo distinto.

    Combinações que apresentam sobreposição de horário na grade real são
    descartadas — elas não correspondem a nenhum aluno possível, e mantê-las
    tornaria a grade praticada pela UFES inviável na instância.

    Args:
        codigos: cursos que compõem o período.
        disciplina_de: mapa curso -> código MEC da disciplina.
        slots: mapa curso -> blocos (dia, horario) ocupados na grade real.

    Returns:
        (grupos, orfaos), onde ``grupos`` são as combinações viáveis e
        ``orfaos`` são as turmas que não aparecem em nenhuma delas.
    """
    from itertools import product

    por_disciplina: Dict[str, List[str]] = defaultdict(list)
    for codigo in codigos:
        por_disciplina[disciplina_de[codigo]].append(codigo)

    disciplinas = sorted(por_disciplina)
    grupos: List[List[str]] = []

    for combinacao in product(*(sorted(por_disciplina[d]) for d in disciplinas)):
        conflito = any(
            slots[a] & slots[b]
            for i, a in enumerate(combinacao)
            for b in combinacao[i + 1 :]
        )
        if not conflito:
            grupos.append(sorted(combinacao))

    cobertos = {c for g in grupos for c in g}
    orfaos = sorted(set(codigos) - cobertos)
    return grupos, orfaos


def dividir_optativas_sem_conflito(
    codigos: List[str], slots: Dict[str, Set[Tuple[int, int]]]
) -> List[List[str]]:
    """
    Agrupar optativas em conjuntos livres de conflito.

    Optativas são disciplinas distintas entre si, das quais o aluno cursa um
    subconjunto. O modelo aplica conflito hard de currículo também às
    optativas, então optativas que se sobrepõem na grade real (por exemplo,
    INF16022 e INF17407, ambas Seg/Qua 17h-19h) precisam ficar em grupos
    diferentes. Usa-se coloração gulosa do grafo de conflitos.
    """
    ordenados = sorted(codigos, key=lambda c: (-len(slots[c]), c))
    grupos: List[List[str]] = []

    for codigo in ordenados:
        for grupo in grupos:
            if all(not (slots[codigo] & slots[outro]) for outro in grupo):
                grupo.append(codigo)
                break
        else:
            grupos.append([codigo])

    return [sorted(g) for g in grupos]


def turnos_ocupados(horarios: Set[int]) -> List[str]:
    usados = [nome for nome, ini, fim in TURNOS if any(ini <= h <= fim for h in horarios)]
    return usados or [TURNOS[0][0]]


# --------------------------------------------------------------------------- #
# Montagem da instância
# --------------------------------------------------------------------------- #


def montar() -> Tuple[str, List[Dict], Dict]:
    registros_pdf = carregar_oferta()
    curriculo_de, abreviacao_de = ler_planilha_periodos(XLSX)
    externas = ler_planilha_externas(XLSX)

    avisos: List[str] = []
    cursos: List[Dict] = []

    # ---- turmas de Ciência da Computação vindas do PDF --------------------
    sem_horario: List[str] = []
    for reg in registros_pdf:
        if reg["curso"] != CURSO_ALVO:
            continue
        chave = (reg["disciplina"], reg["turma"].zfill(2) if reg["turma"].isdigit() else reg["turma"])
        if not reg["horarios"]:
            sem_horario.append(f"{reg['disciplina']} T{reg['turma']} ({reg['nome_disciplina']})")
            continue

        blocos, avisos_blocos = horarios_para_blocos(reg["horarios"], chave)
        avisos.extend(avisos_blocos)

        curriculo = curriculo_de.get(chave) or CURRICULO_EXTRA.get(chave)
        if curriculo is None:
            avisos.append(
                f"{chave[0]} T{chave[1]} sem currículo definido (ausente da planilha); "
                f"incluída sem vínculo de currículo."
            )
        if chave not in curriculo_de:
            avisos.append(
                f"{chave[0]} T{chave[1]} ({reg['nome_disciplina']}) consta no PDF mas NÃO na "
                f"planilha; currículo atribuído manualmente: {curriculo}."
            )

        abreviacao = abreviacao_de.get(chave[0]) or normalizar(reg["nome_disciplina"].split()[0]).upper()
        cursos.append(
            {
                "codigo": f"{abreviacao}_T{chave[1]}",
                "disciplina": chave[0],
                "turma": chave[1],
                "nome_disciplina": reg["nome_disciplina"],
                "professor": reg["professor"],
                "alunos": reg["disponiveis"],
                "slots": blocos,
                "curriculo": curriculo,
                "origem": "PDF",
            }
        )

    # ---- disciplinas de departamentos externos (só na planilha) -----------
    for chave, blocos in sorted(externas.items()):
        abreviacao = abreviacao_de.get(chave[0], normalizar(chave[0]).upper())
        cursos.append(
            {
                "codigo": f"{abreviacao}_T{chave[1]}",
                "disciplina": chave[0],
                "turma": chave[1],
                "nome_disciplina": f"(departamento externo) {chave[0]}",
                "professor": "",
                "alunos": ALUNOS_DESCONHECIDO,
                "slots": blocos,
                "curriculo": curriculo_de.get(chave),
                "origem": "PLANILHA",
            }
        )
        avisos.append(
            f"{chave[0]} T{chave[1]}: departamento externo — professor e nº de alunos "
            f"não informados em nenhuma fonte."
        )

    cursos.sort(key=lambda c: c["codigo"])

    # ---- tokens de professor ---------------------------------------------
    nomes = sorted({c["professor"] for c in cursos if c["professor"]})
    tokens = {n: token_professor(n) for n in nomes}
    if len(set(tokens.values())) != len(tokens):
        tokens = {n: token_professor_completo(n) for n in nomes}
    contador_externo = 0
    for curso in cursos:
        if curso["professor"]:
            curso["professor_token"] = tokens[curso["professor"]]
        else:
            contador_externo += 1
            curso["professor_token"] = f"PROF_EXTERNO_{contador_externo:02d}"

    slots_por_codigo = {c["codigo"]: c["slots"] for c in cursos}

    # ---- currículos livres de conflito ------------------------------------
    por_curriculo: Dict[str, List[str]] = defaultdict(list)
    for curso in cursos:
        if curso["curriculo"]:
            por_curriculo[curso["curriculo"]].append(curso["codigo"])

    def ordem(cod: str) -> Tuple[int, int]:
        sufixo = cod.split("_", 1)[1]
        return (1, 0) if sufixo == "OPT" else (0, int(sufixo))

    disciplina_de = {c["codigo"]: c["disciplina"] for c in cursos}

    linhas_curriculos: List[str] = []
    mapa_curriculos: Dict[str, List[str]] = {}
    for base in sorted(por_curriculo, key=ordem):
        if base == ABA_PARA_CURRICULO[ABA_OPTATIVAS]:
            grupos = dividir_optativas_sem_conflito(por_curriculo[base], slots_por_codigo)
            if len(grupos) > 1:
                avisos.append(
                    f"{base}: optativas com sobreposição de horário na grade real; "
                    f"separadas em {len(grupos)} grupos livres de conflito."
                )
        else:
            grupos, orfaos = dividir_periodo_por_turma(
                por_curriculo[base], disciplina_de, slots_por_codigo
            )
            if len(grupos) > 1:
                avisos.append(
                    f"{base}: oferta turmas paralelas; expandido em {len(grupos)} "
                    f"sub-currículos (um por combinação viável de turmas)."
                )
            for orfao in orfaos:
                avisos.append(
                    f"{orfao} ({base}): conflita com as demais disciplinas do período em "
                    f"toda combinação possível; incluída na instância SEM currículo. "
                    f"Confirmar com a coordenação a que perfil de aluno se destina."
                )
        for indice, grupo in enumerate(grupos):
            nome = base if len(grupos) == 1 else f"{base}{chr(ord('A') + indice)}"
            horarios = {h for cod in grupo for _, h in slots_por_codigo[cod]}
            turnos = turnos_ocupados(horarios)
            cabecalho = f"{nome} {len(turnos)} {' '.join(turnos)}"
            if base == ABA_PARA_CURRICULO[ABA_OPTATIVAS]:
                linhas_curriculos.append(f"{cabecalho} 0 {len(grupo)} {' '.join(grupo)}")
            else:
                linhas_curriculos.append(f"{cabecalho} {len(grupo)} {' '.join(grupo)} 0")
            mapa_curriculos[nome] = grupo

    # ---- aulas fixas -------------------------------------------------------
    linhas_fixas = [
        f"{c['codigo']} {dia} {horario}"
        for c in cursos
        if c["disciplina"].startswith(PREFIXOS_EXTERNOS)
        for dia, horario in sorted(c["slots"])
    ]

    # ---- texto da instância ------------------------------------------------
    out: List[str] = []
    add = out.append

    add(f"Nome: {NOME_INSTANCIA}")
    add(f"Disciplinas: {len(cursos)}")
    add(f"Salas: {len(SALAS_UFES)}")
    add(f"Labs: {len(LABS_UFES)}")
    add(f"Dias: {DIAS}")
    add(f"Horarios_por_dia: {HORARIOS_POR_DIA}")
    add(f"Turnos: {len(TURNOS)}")
    add(f"Curriculos: {len(linhas_curriculos)}")
    add(f"Aulas_Fixas: {len(linhas_fixas)}")
    add("Indisponibilidades: 0")
    add(f"Pesos: {len(PESOS)}")
    add("")
    add("# Curso de Ciencia da Computacao - UFES - 2026/2")
    add("# Fontes: planilha de oferta (periodos) + relatorio oficial do Depto. de Informatica")
    add("#         (professores, vagas e horarios). Turmas espelhadas em Engenharia de")
    add("#         Computacao foram descartadas; vagas sao apenas as de Ciencia da Computacao.")
    add("# Dias:     0=Seg 1=Ter 2=Qua 3=Qui 4=Sex")
    add("# Horarios: 0=7h-9h 1=9h-11h 2=11h-13h 3=13h-15h 4=15h-17h 5=17h-19h")
    add("")
    add("CURSOS:")
    add("# <curso> <n_prof> <prof...> <aulas> <min_dias> <alunos> <tipo>")
    add("# PENDENTE UFES: tipo S/L (nenhuma fonte informa se a disciplina exige laboratorio).")
    for curso in cursos:
        tipo = "L" if curso["disciplina"] in DISCIPLINAS_LABORATORIO else "S"
        add(
            f"{curso['codigo']} 1 {curso['professor_token']} "
            f"{len(curso['slots'])} {len({d for d, _ in curso['slots']})} "
            f"{curso['alunos']} {tipo}"
            f"  # {curso['disciplina']} - {curso['nome_disciplina']}"
        )
    add("")
    add("SALAS:")
    add("# PENDENTE UFES: nenhuma fonte informa sala. A planilha traz apenas 'CT? - Sala ?'")
    add("# e o relatorio do departamento nao possui coluna de sala.")
    for codigo, capacidade in SALAS_UFES:
        add(f"{codigo} {capacidade}")
    add("")
    add("LABS:")
    add("# PENDENTE UFES: idem SALAS.")
    for codigo, capacidade in LABS_UFES:
        add(f"{codigo} {capacidade}")
    add("")
    add("TURNOS:")
    for nome, ini, fim in TURNOS:
        add(f"{nome} {ini} {fim}")
    add("")
    add("CURRICULA:")
    add("# <curriculo> <n_turnos> <turnos...> <n_obrig> <obrig...> <n_opt> <opt...>")
    add("# Periodos com turmas paralelas foram divididos em sub-curriculos livres de conflito.")
    out.extend(linhas_curriculos)
    add("")
    add("AULAS_FIXAS:")
    add("# Apenas disciplinas de departamentos externos ao Depto. de Informatica (MAT/STA).")
    out.extend(linhas_fixas)
    add("")
    add("INDISPONIBILIDADES:")
    add("# PENDENTE UFES: indisponibilidades de professores.")
    add("")
    add("PESOS:")
    add(" ".join(str(p) for p in PESOS))
    add("")
    add("PESOS_SOFT:")
    for nome, peso in PESOS_SOFT:
        add(f"{nome} {peso}")
    add("")
    add("FIM.")

    resumo = {
        "n_cursos": len(cursos),
        "n_curriculos": len(linhas_curriculos),
        "n_aulas_fixas": len(linhas_fixas),
        "n_professores": len({c["professor"] for c in cursos if c["professor"]}),
        "turmas_sem_horario_excluidas": sem_horario,
        "avisos": avisos,
    }

    return "\n".join(out) + "\n", cursos, resumo


def escrever_referencia(cursos: List[Dict], caminho: Path) -> None:
    """Gravar a grade praticada pela UFES em 2026/2, para uso como baseline."""
    with caminho.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["curso", "disciplina", "turma", "professor", "alunos", "curriculo", "dia", "horario"]
        )
        for curso in cursos:
            for dia, horario in sorted(curso["slots"]):
                writer.writerow(
                    [
                        curso["codigo"],
                        curso["disciplina"],
                        curso["turma"],
                        curso["professor_token"],
                        curso["alunos"],
                        curso["curriculo"] or "",
                        dia,
                        horario,
                    ]
                )


def main() -> None:
    conteudo, cursos, resumo = montar()

    SAIDA_INSTANCIA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA_REFERENCIA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA_INSTANCIA.write_text(conteudo, encoding="utf-8")
    escrever_referencia(cursos, SAIDA_REFERENCIA)

    print(f"Instancia .............. {SAIDA_INSTANCIA}")
    print(f"Grade real (baseline) .. {SAIDA_REFERENCIA}")
    print(
        f"\nCursos: {resumo['n_cursos']} | Curriculos: {resumo['n_curriculos']} | "
        f"Aulas fixas: {resumo['n_aulas_fixas']} | "
        f"Professores: {resumo['n_professores']}"
    )
    if resumo["turmas_sem_horario_excluidas"]:
        print("\nExcluidas (sem horario):")
        for item in resumo["turmas_sem_horario_excluidas"]:
            print(f"  - {item}")
    if resumo["avisos"]:
        print("\nAvisos (registrados em docs/CC_20262_pendencias_ufes.md):")
        for item in resumo["avisos"]:
            print(f"  - {item}")


if __name__ == "__main__":
    main()
