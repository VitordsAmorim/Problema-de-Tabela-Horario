"""Gera a instância conjunta CC/EC da UFES para 2026/2."""

from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from collections import defaultdict
from itertools import product
from pathlib import Path

import openpyxl
import pdfplumber

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
INSTANCE_NAME = "VIX-2026-2"
SEMESTER = "2026/2"
SHEETS = {
    "CC": ROOT
    / "data/pacotes_instancias/ufes/VIX_20262/fontes_originais/grades/CC_Alocacao_Oferta_2026_2.xlsx",
    "EC": ROOT
    / "data/pacotes_instancias/ufes/VIX_20262/fontes_originais/grades/EC_Alocacao_Oferta_2026_2.xlsx",
}
PDF = (
    ROOT
    / "data/pacotes_instancias/ufes/VIX_20262/fontes_originais/ofertas_departamentos/INF_Oferta_2026_2.pdf"
)
CACHE = ROOT / "data/pacotes_instancias/ufes/VIX_20262/dados_derivados/oferta_di_20262.json"
EXTERNAL = ROOT / "data/pacotes_instancias/ufes/VIX_20262/dados_derivados/oferta_externa_20262.json"
OUTPUT = ROOT / "data/instances/ufes/VIX_20262.txt"
REFERENCE = ROOT / "data/pacotes_instancias/ufes/VIX_20262/referencia_ufes.csv"

DAYS, SLOTS, FIRST_HOUR = 5, 6, 7
SHIFTS = [("Mat", 0, 2), ("Vesp", 3, 5)]
TARGET_PROGRAMS = {"11 - Ciência da Computação", "05 - Engenharia de Computação"}
ROOMS = [
    ("Sala104", 55),
    ("Sala108", 55),
    ("Sala201", 55),
    ("Sala202", 40),
    ("Sala204", 55),
    ("Sala207", 55),
    ("Sala208", 55),
    ("Sala206", 40),
    ("CT13_Sala2", 30),
    ("CT13_Sala10", 40),
]
LABS = [("LabGrad1", 44), ("LabGrad3", 45), ("LabGrad2", 30), ("LabGrad4", 45)]

from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos  # noqa: E402

_profile = carregar_perfil_pesos()
_names = [
    "optativas_turno",
    "estabilidade_sala",
    "estabilidade_horario",
    "compactacao_curriculo",
    "janelas_professor",
    "sobrecarga_professor",
]
SOFT_WEIGHTS = [(n, _profile["pesos_soft"][n]) for n in _names]
WEIGHTS = [-1] * 9 + [int(v) if v.is_integer() else v for _, v in SOFT_WEIGHTS]
SHIFT_8_TO_12 = {("INF16159", "02"), ("INF16159", "03"), ("INF17421", "01")}
# Versão das VIX a partir de 11/11/2026: só a turma regular do semestre (selecionar_turma_regular)
# e Física Experimental pela grade do DI. False reproduz a versão anterior, preservada em
# data/instances_historicas/ufes/v20261109.
VERSAO_TURMA_REGULAR = True
# Decisão do autor (11/11/2026): Física Experimental segue o horário da grade do DI (aba 4P de
# EC: 05.1 sexta 7h-9h, 05.2 quarta 7h-9h). O relatório do Departamento de Física informa terça
# e quinta 9h-11h, o que punha a turma 01 de AOC em conflito com FisEx no 4º período de EC. É a
# única divergência entre relatório e grade nas aulas externas das VIX de 2025/1 a 2026/2.
HORARIOS_DA_GRADE = {("FIS13737", "05.1"): {(4, 0)}, ("FIS13737", "05.2"): {(2, 0)}}


def normalize(text):
    text = unicodedata.normalize("NFKD", str(text))
    return re.sub(r"[^A-Za-z0-9]", "", "".join(c for c in text if not unicodedata.combining(c)))


def class_id(value):
    return re.sub(r"(?:NOV|N)$", "", re.sub(r"\s+", "", str(value).upper()))


GENERIC_PROFESSOR_RE = re.compile(r"PROF_[A-Z0-9]+_\d{2}")
CLASS_RE = re.compile(
    r"\bT(?:URMAS?)?\.?\s*([0-9]{1,2}(?:\.[0-9])?(?:-[0-9])?N?)",
    re.I,
)


# Identificador de docente igual em todos os semestres: PRIMEIRO_ÚLTIMO nome. Homônimos nesse formato
# (já observados em algum semestre) usam PRIMEIRO_PENÚLTIMO_ÚLTIMO sempre, mesmo quando só um deles
# aparece no semestre. Padronização de 11/11/2026.
HOMONIMOS = {"VINICIUS_MOTA"}  # VINICIUS FERNANDES SOARES MOTA (DI) e VINICIUS CANDIDO MOTA


def professor_token(name):
    explicit = str(name).strip().upper()
    if GENERIC_PROFESSOR_RE.fullmatch(explicit):
        return explicit
    parts = [normalize(p).upper() for p in name.split() if len(normalize(p)) > 2]
    if len(parts) == 1:
        return parts[0]
    token = f"{parts[0]}_{parts[-1]}"
    if token in HOMONIMOS and len(parts) > 2:
        token = f"{parts[0]}_{parts[-2]}_{parts[-1]}"
    return token


def professor_nao_definido(name):
    token = normalize(name).upper()
    return token in {"PROFESSORNAODEFINIDO", "PROFESSORNODEFINIDO"}


def departamento_generico(record):
    source = normalize(record.get("departamento_fonte", "")).upper()
    if re.fullmatch(r"[A-Z]{2,5}", source):
        return source
    match = re.match(r"[A-Z]{3}", str(record.get("disciplina", "")).upper())
    return match.group() if match else "GEN"


def atribuir_professores_genericos(records):
    """Substituir professor não definido por identificadores estáveis por oferta."""
    identities = {
        (
            departamento_generico(record),
            record["disciplina"],
            class_id(record["turma"]),
            tuple(sorted(record.get("slots", set()))),
        )
        for record in records
        if professor_nao_definido(record.get("professor", ""))
    }
    counters = defaultdict(int)
    aliases = {}
    for identity in sorted(identities):
        department = identity[0]
        counters[department] += 1
        aliases[identity] = f"PROF_{department}_{counters[department]:02d}"

    notes = []
    for record in records:
        if not professor_nao_definido(record.get("professor", "")):
            continue
        identity = (
            departamento_generico(record),
            record["disciplina"],
            class_id(record["turma"]),
            tuple(sorted(record.get("slots", set()))),
        )
        record["professor"] = aliases[identity]
    for identity, alias in sorted(aliases.items()):
        _, discipline, class_name, _ = identity
        notes.append(
            f"{discipline} T{class_name}: PROFESSOR NÃO DEFINIDO representado por {alias}."
        )
    return records, notes


def interval_blocks(day, start, end):
    start, end = int(start[:2]), int(end[:2])
    return {
        (day, s)
        for s in range(SLOTS)
        if max(start, FIRST_HOUR + 2 * s) < min(end, FIRST_HOUR + 2 * (s + 1))
    }


def schedule_blocks(schedule, key):
    blocks, notes = set(), []
    for day, start, end in schedule:
        if key in SHIFT_8_TO_12 and start == "08:00" and end == "12:00":
            blocks |= {(int(day), 1), (int(day), 2)}
            notes.append(f"{key[0]} T{key[1]} 08h-12h deslocada para 09h-13h.")
        else:
            blocks |= interval_blocks(int(day), start, end)
    return blocks, notes


def read_di_pdf(path):
    records, subject, current = [], None, None
    days = {"Seg": 0, "Ter": 1, "Qua": 2, "Qui": 3, "Sex": 4}
    with pdfplumber.open(path) as document:
        for page in document.pages:
            lines = defaultdict(list)
            for word in page.extract_words():
                lines[round(word["top"])].append(word)
            for top in sorted(lines):
                words = sorted(lines[top], key=lambda w: w["x0"])
                xs, texts = [w["x0"] for w in words], [w["text"] for w in words]

                def field(lo, hi, current_texts=texts, current_xs=xs):
                    return [
                        text
                        for text, x in zip(current_texts, current_xs, strict=True)
                        if lo < x < hi
                    ]

                if xs[0] < 30 and re.fullmatch(r"[A-Z]{3}\d{5}", texts[0]):
                    subject = {"code": texts[0], "name": " ".join(field(30, 650))}
                    continue
                if 470 < xs[0] < 495 and texts[0] in days and len(texts) >= 3:
                    if current is not None:
                        current["horarios"].append((days[texts[0]], texts[1], texts[2]))
                    continue
                if subject and 65 < xs[0] < 85 and re.fullmatch(
                    r"(?=.*\d)[0-9A-Za-z.-]+", texts[0]
                ):
                    vacancies = field(280, 470)
                    current = {
                        "disciplina": subject["code"],
                        "nome_disciplina": subject["name"],
                        "turma": texts[0],
                        "curso": " ".join(field(140, 280)),
                        "ofertadas": int(vacancies[0]) if vacancies else 0,
                        "professor": " ".join(field(470, 740)),
                        "horarios": [],
                    }
                    records.append(current)
    return records


def load_di():
    # O derivado congelado corresponde ao relatório emitido em 23/07/2026.
    # O PDF recuperado depois, no mesmo link, foi emitido em 21/08/2026 e não
    # deve substituir silenciosamente a fonte efetivamente usada na instância.
    if CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))["turmas"]
    if PDF.exists() and PDF.stat().st_size:
        records = read_di_pdf(PDF)
        CACHE.write_text(
            json.dumps(
                {"fonte": PDF.name, "n_turmas": len(records), "turmas": records},
                ensure_ascii=False,
                indent=1,
            ),
            encoding="utf-8",
        )
        return records
    raise FileNotFoundError(f"Nenhuma fonte de oferta do DI encontrada: {CACHE} ou {PDF}")


def merged_height(ws, row, col):
    for area in ws.merged_cells.ranges:
        if area.min_row == row and area.min_col == col:
            return area.max_row - area.min_row + 1
    return 1


def read_matrices():
    links, abbreviations, mixed = defaultdict(set), {}, defaultdict(set)
    code_re = re.compile(r"[A-Z]{3}\d{5}")
    for program, path in SHEETS.items():
        if not path.exists():
            raise FileNotFoundError(path)
        wb = openpyxl.load_workbook(path, data_only=True)
        for ws in wb.worksheets:
            if ws.title not in {f"{i}P" for i in range(1, 11)} | {"OPT"}:
                continue
            base = f"{program}_{ws.title[:-1]}" if ws.title != "OPT" else f"{program}_OPT"
            for row in range(4, 16):
                for col in range(2, 12):
                    text = str(ws.cell(row, col).value or "")
                    matches = list(code_re.finditer(text))
                    if not matches:
                        continue
                    day, begin = (col - 2) // 2, FIRST_HOUR + row - 4
                    blocks = interval_blocks(
                        day, f"{begin:02d}:00", f"{begin + merged_height(ws, row, col):02d}:00"
                    )
                    for i, match in enumerate(matches):
                        stop = matches[i + 1].start() if i + 1 < len(matches) else len(text)
                        chunk, code = text[match.start() : stop], match.group()
                        found = CLASS_RE.search(chunk)
                        if not found:
                            continue
                        key = (code, class_id(found.group(1)))
                        links[key].add(base)
                        lines = [x.strip() for x in chunk.splitlines() if x.strip()]
                        if len(lines) > 1 and not lines[1].upper().startswith("TURMA"):
                            abbreviations.setdefault(code, normalize(lines[1]).upper())
                        if "SALA" in chunk.upper() and "LAB" in chunk.upper():
                            mixed[key] |= blocks
    return links, abbreviations, mixed


def build_raw(links):
    selected, notes = [], []
    for record in load_di():
        key = (record["disciplina"], class_id(record["turma"]))
        if record.get("curso") not in TARGET_PROGRAMS or key not in links or not record["horarios"]:
            continue
        item = dict(record)
        item.update(key=key, curricula=set(links[key]), external=False)
        item["slots"], extra = schedule_blocks(item["horarios"], key)
        notes += extra
        selected.append(item)
    for record in json.loads(EXTERNAL.read_text(encoding="utf-8"))["turmas"]:
        key = (record["disciplina"], class_id(record["turma"]))
        curricula = set(links.get(key, set()))
        if record["disciplina"] == "EPR07923":
            curricula.add("EC_9")
        if not curricula:
            continue
        item = dict(record)
        item.update(key=key, curricula=curricula, external=True)
        item["elective"] = record["disciplina"] == "EPR07923"
        if record["disciplina"] in {"ELE15940", "ELE15942", "FIS13737"}:
            item.update(type="L", group=f"{record['disciplina']}_LAB")
        item["slots"], extra = schedule_blocks(item["horarios"], key)
        notes += extra
        if VERSAO_TURMA_REGULAR and key in HORARIOS_DA_GRADE:
            item["slots"] = set(HORARIOS_DA_GRADE[key])
            notes.append(f"{key[0]} T{key[1]}: horário da grade do DI, não o do relatório.")
        selected.append(item)

    # ELE15942 tem encontros comuns e dois grupos. A estrutura é preservada
    # apenas para evitar conflito falso de professor; todos são laboratório.
    special = [r for r in selected if r["disciplina"] == "ELE15942"]
    selected = [r for r in selected if r["disciplina"] != "ELE15942"]
    if special:
        common = set.intersection(*(r["slots"] for r in special))
        curricula = set().union(*(r["curricula"] for r in special))
        selected.append(
            {
                **special[0],
                "turma": "05.1-2N",
                "key": ("ELE15942", "05.1-2"),
                "ofertadas": sum(r["ofertadas"] for r in special),
                "slots": common,
                "curricula": curricula,
                "suffix": "_COMUM",
                "type": "L",
                "group": "ELE15942_COMUM",
            }
        )
        for i, record in enumerate(special, 1):
            selected.append(
                {
                    **record,
                    "slots": record["slots"] - common,
                    "suffix": f"_G{i}",
                    "type": "L",
                    "group": "ELE15942_LAB",
                }
            )
        notes.append("ELE15942: encontro comum e dois grupos, todos do tipo laboratório.")
    return selected, notes


def build_courses(records, abbreviations):
    groups = defaultdict(list)
    for r in records:
        groups[
            (
                r["disciplina"],
                r["professor"],
                frozenset(r["slots"]),
                r.get("suffix", ""),
                r.get("group", r["disciplina"]),
            )
        ].append(r)
    courses, notes = [], []
    for records in groups.values():
        first, classes = records[0], [r["turma"] for r in records]
        abbr = abbreviations.get(first["disciplina"], first["disciplina"])
        class_token = "_".join(sorted({normalize(t) for t in classes}))
        courses.append(
            {
                "code": f"{abbr}_T{class_token}{first.get('suffix', '')}",
                "subject": first["disciplina"],
                "group": first.get("group", first["disciplina"]),
                "class": "+".join(classes),
                "name": first["nome_disciplina"],
                "professor": first["professor"],
                "students": sum(r["ofertadas"] for r in records),
                "slots": set(first["slots"]),
                "curricula": set().union(*(r["curricula"] for r in records)),
                "external": first["external"],
                "type": first.get("type", "S"),
                "elective": any(r.get("elective", False) for r in records),
                "source_keys": {r["key"] for r in records},
            }
        )
        if len(records) > 1:
            notes.append(
                f"{first['disciplina']} {'+'.join(classes)} agrupadas: "
                f"{sum(r['ofertadas'] for r in records)} ofertadas."
            )
    return courses, notes


def mark_mixed_as_lab(courses, mixed):
    """Marcar como L toda turma cuja matriz explicita Sala/Lab."""
    notes = []
    for course in courses:
        candidates = set().union(*(mixed.get(k, set()) for k in course["source_keys"]))
        if course["external"] or not candidates:
            continue
        course["type"] = "L"
        course["group"] = f"{course['group']}_LAB"
        notes.append(f"{course['code']}: indicação Sala/Lab; todas as aulas marcadas L.")
        if course["students"] > max(capacity for _, capacity in LABS):
            notes.append(
                f"PENDENTE: {course['code']} tem {course['students']} alunos, acima da "
                f"maior capacidade de laboratório ({max(capacity for _, capacity in LABS)})."
            )
    return courses, notes


def period_profiles(codes, by_code):
    alternatives = defaultdict(list)
    for code in codes:
        alternatives[by_code[code]["group"]].append(code)
    profiles = []
    for choice in product(*(sorted(alternatives[x]) for x in sorted(alternatives))):
        if not any(
            by_code[a]["slots"] & by_code[b]["slots"]
            for i, a in enumerate(choice)
            for b in choice[i + 1 :]
        ):
            profiles.append(sorted(choice))
    covered = {c for p in profiles for c in p}
    return profiles, sorted(set(codes) - covered)


def elective_profiles(codes, by_code):
    groups = []
    for code in sorted(codes, key=lambda c: (-len(by_code[c]["slots"]), c)):
        for group in groups:
            if all(not (by_code[code]["slots"] & by_code[x]["slots"]) for x in group):
                group.append(code)
                break
        else:
            groups.append([code])
    return [sorted(x) for x in groups]


def fallback_profiles(codes, by_code):
    """Colorir conflitos preservando juntos os componentes S/L da mesma turma."""
    bundles = defaultdict(list)
    for code in codes:
        course = by_code[code]
        bundles[(course["subject"], course["class"])].append(code)
    groups = []
    for bundle in sorted(bundles.values(), key=lambda b: (-len(b), b)):
        for group in groups:
            if all(not (by_code[a]["slots"] & by_code[b]["slots"]) for a in bundle for b in group):
                group.extend(bundle)
                break
        else:
            groups.append(list(bundle))
    return [sorted(group) for group in groups]


def periodos_do_semestre(semester):
    """Paridade dos períodos regulares: 1 no 1º semestre (ímpares), 0 no 2º (pares)."""
    return int(str(semester).split("/")[1]) % 2


def chave_alternativa(course):
    """Turmas paralelas e subgrupos de laboratório da mesma disciplina são alternativas.

    O encontro comum de uma disciplina com subgrupos (grupo terminado em _COMUM) é obrigatório
    e fica fora das alternativas.
    """
    comum = str(course["group"]).endswith("_COMUM")
    return course["subject"], "COMUM" if comum else ""


def selecionar_turma_regular(courses):
    """Somente a turma regular do semestre (decisão do autor, 11/11/2026).

    1. Períodos da paridade do semestre: ímpares no 1º, pares no 2º (entrada anual), como nas
       instâncias VIX_20232 e VIX_20241 do ERI-ES.
    2. Sem optativas: abas OPT e cursos marcados como optativos ficam de fora.
    3. Uma turma por disciplina em cada período: as alternativas são ordenadas pelo código do
       curso e vale a primeira combinação sem conflito de horário. Na prática é a primeira turma
       do curso (CC ou EC) no período e, nos laboratórios com subgrupos, o encontro comum mais o
       subgrupo 1.
    Cursos fora de todas as combinações escolhidas são descartados; os demais ficam só com os
    currículos em que foram escolhidos. Turmas conjuntas mantêm o total de alunos da sala.
    """
    paridade = periodos_do_semestre(SEMESTER)
    by_code = {c["code"]: c for c in courses}
    bases = defaultdict(list)
    for c in courses:
        if c["elective"]:
            continue
        for b in c["curricula"]:
            periodo = b.split("_")[1]
            if periodo != "OPT" and int(periodo) % 2 == paridade:
                bases[b].append(c["code"])
    escolhidos, notes = defaultdict(set), []
    for b in sorted(bases):
        alternativas = defaultdict(list)
        for code in bases[b]:
            alternativas[chave_alternativa(by_code[code])].append(code)
        chaves = sorted(alternativas)
        escolha = next(
            (
                combo
                for combo in product(*(sorted(alternativas[k]) for k in chaves))
                if not any(
                    by_code[x]["slots"] & by_code[y]["slots"]
                    for i, x in enumerate(combo)
                    for y in combo[i + 1 :]
                )
            ),
            None,
        )
        if escolha is None:
            raise ValueError(f"{b}: nenhuma combinação de turmas sem conflito na grade publicada")
        for code in escolha:
            escolhidos[code].add(b)
        fora = sorted(set(bases[b]) - set(escolha))
        if fora:
            notes.append(f"{b}: turma regular; fora: {' '.join(fora)}.")
    selecionados = []
    for c in courses:
        if c["code"] in escolhidos:
            c["curricula"] = escolhidos[c["code"]]
            selecionados.append(c)
    notes.append(
        f"Turma regular ({'períodos ímpares' if paridade else 'períodos pares'}, primeira turma, "
        f"sem optativas): {len(selecionados)} de {len(courses)} cursos."
    )
    return selecionados, notes


def assemble():
    links, abbreviations, mixed = read_matrices()
    raw, notes = build_raw(links)
    raw, extra = atribuir_professores_genericos(raw)
    notes += extra
    courses, extra = build_courses(raw, abbreviations)
    notes += extra
    courses, extra = mark_mixed_as_lab(courses, mixed)
    notes += extra
    names = sorted({c["professor"] for c in courses})
    tokens = {n: professor_token(n) for n in names}
    repetidos = defaultdict(list)
    for nome, token in tokens.items():
        repetidos[token].append(nome)
    repetidos = {k: v for k, v in repetidos.items() if len(v) > 1}
    if repetidos:
        raise ValueError(f"Docentes distintos com o mesmo identificador {repetidos}; incluir em HOMONIMOS.")
    for c in courses:
        c["professor_token"] = tokens[c["professor"]]
    if VERSAO_TURMA_REGULAR:
        courses, extra = selecionar_turma_regular(courses)
        notes += extra
    courses.sort(key=lambda c: c["code"])
    by_code = {c["code"]: c for c in courses}
    curricula = defaultdict(list)
    for c in courses:
        for base in c["curricula"]:
            curricula[base].append(c["code"])

    def curriculum_order(name):
        return name[:2], 99 if name.endswith("OPT") else int(name.split("_")[1])

    curriculum_lines = []
    for base in sorted(curricula, key=curriculum_order):
        if base.endswith("OPT"):
            profiles = elective_profiles(curricula[base], by_code)
        elif VERSAO_TURMA_REGULAR:
            # Um único currículo por período, já sem conflito (selecionar_turma_regular).
            profiles = [sorted(curricula[base])]
        else:
            profiles, orphans = period_profiles(curricula[base], by_code)
            if orphans:
                # Algumas matrizes colocam componentes distintos em paralelo na
                # mesma aba de período. Sem a definição dos perfis de alunos,
                # particionamos todo o período em grupos livres de conflito.
                profiles = fallback_profiles(curricula[base], by_code)
                notes.append(
                    f"{base}: conflitos internos entre componentes distintos; "
                    f"particionado em {len(profiles)} perfis livres de conflito."
                )
        for i, profile in enumerate(profiles):
            name = base if len(profiles) == 1 else f"{base}{chr(65 + i)}"
            used = {h for code in profile for _, h in by_code[code]["slots"]}
            shifts = [n for n, a, b in SHIFTS if any(a <= h <= b for h in used)] or ["Mat"]
            head = f"{name} {len(shifts)} {' '.join(shifts)}"
            optional = (
                profile if base.endswith("OPT") else [x for x in profile if by_code[x]["elective"]]
            )
            required = [] if base.endswith("OPT") else [x for x in profile if x not in optional]
            curriculum_lines.append(
                f"{head} {len(required)} {' '.join(required)} {len(optional)} {' '.join(optional)}".rstrip()
            )
    fixed = [
        f"{c['code']} {d} {h}" for c in courses if c["external"] for d, h in sorted(c["slots"])
    ]
    out = [
        f"Nome: {INSTANCE_NAME}",
        f"Disciplinas: {len(courses)}",
        f"Salas: {len(ROOMS)}",
        f"Labs: {len(LABS)}",
        f"Dias: {DAYS}",
        f"Horarios_por_dia: {SLOTS}",
        f"Turnos: {len(SHIFTS)}",
        f"Curriculos: {len(curriculum_lines)}",
        f"Aulas_Fixas: {len(fixed)}",
        "Indisponibilidades: 0",
        f"Pesos: {len(WEIGHTS)}",
        "",
        f"# CC + EC, UFES, {SEMESTER}; alunos = Ofertadas.",
        *(
            [
                "# Turma regular: periodos "
                + ("impares" if periodos_do_semestre(SEMESTER) else "pares")
                + ", primeira turma de cada curso, sem optativas."
            ]
            if VERSAO_TURMA_REGULAR
            else []
        ),
        "# Externas: horario/professor fixos. Intervalos impares ocupam blocos interceptados.",
        "# Sala/Lab na matriz: todas as aulas da turma sao do tipo L.",
        "",
        "CURSOS:",
        "# <curso> <n_prof> <prof...> <aulas> <min_dias> <alunos> <tipo>",
    ]
    for c in courses:
        out.append(
            f"{c['code']} 1 {c['professor_token']} {len(c['slots'])} "
            f"{len({d for d, _ in c['slots']})} {c['students']} {c['type']}  # {c['subject']} - {c['name']}"
        )
    out += (
        ["", "SALAS:"]
        + [f"{x} {n}" for x, n in ROOMS]
        + ["", "LABS:"]
        + [f"{x} {n}" for x, n in LABS]
    )
    out += (
        ["", "TURNOS:"]
        + [f"{n} {a} {b}" for n, a, b in SHIFTS]
        + ["", "CURRICULA:"]
        + curriculum_lines
    )
    out += (
        ["", "AULAS_FIXAS:"]
        + fixed
        + [
            "",
            "INDISPONIBILIDADES:",
            "# Não incluídas nesta versão.",
            "",
            "# Fonte operacional: config/ufes/pesos_soft.toml.",
            "PESOS:",
            " ".join(map(str, WEIGHTS)),
            "",
            "PESOS_SOFT:",
        ]
    )
    out += [f"{n} {v}" for n, v in SOFT_WEIGHTS] + ["", "FIM."]
    return (
        "\n".join(out) + "\n",
        courses,
        {"notes": notes, "fixed": len(fixed), "curricula": len(curriculum_lines)},
    )


def write_reference(courses, path):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "curso",
                "disciplina",
                "turma",
                "professor",
                "alunos",
                "curriculos",
                "tipo",
                "fixa",
                "dia",
                "horario",
            ]
        )
        for c in courses:
            for d, h in sorted(c["slots"]):
                w.writerow(
                    [
                        c["code"],
                        c["subject"],
                        c["class"],
                        c["professor_token"],
                        c["students"],
                        "+".join(sorted(c["curricula"])),
                        c["type"],
                        int(c["external"]),
                        d,
                        h,
                    ]
                )


def main():
    """Gera a instância 2026/2 e sua referência a partir dos dados institucionais."""
    text, courses, summary = assemble()
    OUTPUT.write_text(text, encoding="utf-8")
    REFERENCE.parent.mkdir(parents=True, exist_ok=True)
    write_reference(courses, REFERENCE)
    print(f"Cursos={len(courses)} Curriculos={summary['curricula']} Aulas_fixas={summary['fixed']}")
    for note in summary["notes"]:
        print("AVISO:", note)


if __name__ == "__main__":
    main()
