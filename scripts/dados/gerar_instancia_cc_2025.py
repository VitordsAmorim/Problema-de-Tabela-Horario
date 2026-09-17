"""Infraestrutura comum para gerar as instancias UFES VIX de 2025."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import openpyxl

import gerar_instancia_cc_20262 as base

ROOT = Path(__file__).resolve().parents[2]
CODE_RE = re.compile(r"[A-Z]{3}\d{5}")
TARGET_COURSE_RE = re.compile(r"^\s*(?:05|11)\b")
SYNTHETIC_CLASS_RE = re.compile(r"\d+-\d+")

EXTERNAL_LAB_SUBJECTS = {
    "ELE15924",
    "ELE15934",
    "ELE15935",
    "ELE15940",
    "ELE15942",
    "ELE15943",
    "ELE15957",
    "ELE16194",
    "FIS13737",
}

HST_EQUIVALENTS = {"HID07777", "DEA07777", "HID15964", "HID16196"}
_IMPUTATION_EVIDENCE: list[dict[str, Any]] | None = None


def read_json(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))["turmas"]


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def matrix_slots(sheets: dict[str, Path]) -> dict[tuple[str, str], set[tuple[int, int]]]:
    """Extrair os horarios projetados diretamente das grades CC/EC."""
    result: dict[tuple[str, str], set[tuple[int, int]]] = defaultdict(set)
    valid_sheets = {f"{index}P" for index in range(1, 11)} | {"OPT"}
    for path in sheets.values():
        workbook = openpyxl.load_workbook(path, data_only=True)
        for worksheet in workbook.worksheets:
            if worksheet.title not in valid_sheets:
                continue
            for row in range(4, 16):
                for column in range(2, 12):
                    text = str(worksheet.cell(row, column).value or "")
                    matches = list(CODE_RE.finditer(text))
                    if not matches:
                        continue
                    day = (column - 2) // 2
                    begin = base.FIRST_HOUR + row - 4
                    blocks = base.interval_blocks(
                        day,
                        f"{begin:02d}:00",
                        f"{begin + base.merged_height(worksheet, row, column):02d}:00",
                    )
                    for index, match in enumerate(matches):
                        stop = matches[index + 1].start() if index + 1 < len(matches) else len(text)
                        chunk = text[match.start() : stop]
                        class_match = base.CLASS_RE.search(chunk)
                        if class_match:
                            key = (match.group(), base.class_id(class_match.group(1)))
                            result[key].update(blocks)
    return result


def extract_pdfs(pdfs: dict[str, Path]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    missing = [str(path) for path in pdfs.values() if not path.exists() or not path.stat().st_size]
    if missing:
        raise FileNotFoundError(f"Relatorios ausentes ou vazios: {missing}")

    internal: list[dict[str, Any]] = []
    external: list[dict[str, Any]] = []
    for department, path in pdfs.items():
        for record in base.read_di_pdf(path):
            item = dict(record)
            item["departamento_fonte"] = department
            item["arquivo_fonte"] = path.name
            if department == "INF":
                internal.append(item)
            else:
                external.append(item)
    return internal, external


def imputation_evidence(subjects: set[str]) -> list[dict[str, Any]]:
    global _IMPUTATION_EVIDENCE
    if _IMPUTATION_EVIDENCE is None:
        _IMPUTATION_EVIDENCE = []
        for package in ("VIX_20252", "VIX_20261", "VIX_20262"):
            pdf_dir = (
                ROOT
                / "data/pacotes_instancias/ufes"
                / package
                / "fontes_originais/ofertas_departamentos"
            )
            for path in sorted(pdf_dir.glob("*.pdf")):
                for record in base.read_di_pdf(path):
                    _IMPUTATION_EVIDENCE.append(
                        {
                            "instancia_fonte": package,
                            "arquivo_fonte": path.name,
                            "disciplina": record["disciplina"],
                            "turma": record["turma"],
                            "ofertadas": record["ofertadas"],
                        }
                    )
    evidence = [
        item for item in _IMPUTATION_EVIDENCE if item["disciplina"] in subjects
    ]
    if not evidence:
        raise ValueError(f"Sem evidencia para imputar {sorted(subjects)}")
    return evidence


def make_imputed_records(
    keys: set[tuple[str, str]],
    slots: dict[tuple[str, str], set[tuple[int, int]]],
    abbreviations: dict[str, str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    records: list[dict[str, Any]] = []
    audit: list[dict[str, Any]] = []
    for key in sorted(keys):
        subject, class_name = key
        equivalents = HST_EQUIVALENTS if subject == "HID07777" else {subject}
        evidence = imputation_evidence(equivalents)
        students = max(item["ofertadas"] for item in evidence)
        department = "HID" if subject.startswith(("HID", "DEA")) else subject[:3]
        record = {
            "disciplina": subject,
            "nome_disciplina": abbreviations.get(subject, subject),
            "turma": class_name,
            "curso": "05 - Engenharia de Computacao",
            "ofertadas": students,
            "professor": "PROFESSOR NAO DEFINIDO",
            "horarios": [],
            "departamento_fonte": department,
            "arquivo_fonte": None,
            "alunos_imputados": students,
            "regra_imputacao": "maior numero de vagas ofertadas observado",
            "evidencias_imputacao": evidence,
        }
        if not slots.get(key):
            raise ValueError(f"Oferta imputada sem horario na grade: {key}")
        record["slots_grade"] = [list(slot) for slot in sorted(slots[key])]
        records.append(record)
        audit.append(
            {
                "disciplina": subject,
                "turma": class_name,
                "alunos_imputados": students,
                "tipo": "S",
                "professor": "generico distinto por oferta",
                "horario": "preservado da grade de 2025/1",
                "sala": "decisao do solver",
                "regra": record["regra_imputacao"],
                "evidencias": evidence,
            }
        )
    return records, audit


def is_target_course(record: dict[str, Any]) -> bool:
    return bool(TARGET_COURSE_RE.match(str(record.get("curso", ""))))


def source_slots(record: dict[str, Any], key: tuple[str, str]) -> set[tuple[int, int]]:
    if record.get("slots_grade"):
        return {tuple(slot) for slot in record["slots_grade"]}
    return base.schedule_blocks(record["horarios"], key)[0]


def select_external_record(
    candidates: list[dict[str, Any]],
    expected_slots: set[tuple[int, int]],
) -> dict[str, Any]:
    """Escolher turma homonima usando curso alvo e compatibilidade de horario."""

    def score(record: dict[str, Any]) -> tuple[int, int, int]:
        actual = source_slots(
            record,
            (record["disciplina"], base.class_id(record["turma"])),
        )
        target = int(is_target_course(record))
        exact = int(actual == expected_slots)
        overlap = len(actual & expected_slots)
        return target, exact, overlap

    ranked = sorted(candidates, key=lambda item: (score(item), item["curso"]), reverse=True)
    if len(ranked) > 1 and score(ranked[0]) == score(ranked[1]):
        first = ranked[0]
        second = ranked[1]
        same_offer = (
            first["professor"] == second["professor"]
            and source_slots(first, (first["disciplina"], base.class_id(first["turma"])))
            == source_slots(second, (second["disciplina"], base.class_id(second["turma"])))
        )
        if not same_offer:
            raise ValueError(
                "Pareamento externo ambiguo: "
                f"{first['disciplina']} T{first['turma']} em {first['curso']} e {second['curso']}"
            )
    return ranked[0]


def prepare_record(
    record: dict[str, Any],
    key: tuple[str, str],
    curricula: set[str],
    *,
    external: bool,
    lab_keys: set[tuple[str, str]],
) -> dict[str, Any]:
    item = dict(record)
    item.update(key=key, curricula=set(curricula), external=external)
    item["slots"] = source_slots(item, key)
    if external and (key in lab_keys or item["disciplina"] in EXTERNAL_LAB_SUBJECTS):
        item.update(type="L", group=f"{item['disciplina']}_LAB")
    return item


def split_lab_sections(
    selected: list[dict[str, Any]],
    subjects: set[str],
) -> tuple[list[dict[str, Any]], list[str]]:
    notes: list[str] = []
    for subject in sorted(subjects):
        subject_records = [item for item in selected if item["disciplina"] == subject]
        selected = [item for item in selected if item["disciplina"] != subject]
        by_professor: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in subject_records:
            by_professor[item["professor"]].append(item)
        for records in by_professor.values():
            if len(records) < 2:
                selected.extend(records)
                continue
            common = set.intersection(*(record["slots"] for record in records))
            if not common:
                selected.extend(records)
                continue
            classes = "+".join(record["turma"] for record in records)
            selected.append(
                {
                    **records[0],
                    "turma": classes,
                    "key": (subject, classes),
                    "ofertadas": sum(record["ofertadas"] for record in records),
                    "slots": common,
                    "curricula": set().union(*(record["curricula"] for record in records)),
                    "suffix": "_COMUM",
                    "type": "L",
                    "group": f"{subject}_COMUM",
                }
            )
            for index, record in enumerate(records, 1):
                residual = record["slots"] - common
                if not residual:
                    continue
                selected.append(
                    {
                        **record,
                        "slots": residual,
                        "suffix": f"_G{index}",
                        "type": "L",
                        "group": f"{subject}_LAB",
                    }
                )
            notes.append(f"{subject}: encontro comum e grupos praticos preservados.")
    return selected, notes


def propagate_shared_lab_type(selected: list[dict[str, Any]]) -> None:
    shared: dict[tuple[str, str, frozenset], list[dict[str, Any]]] = defaultdict(list)
    for item in selected:
        identity = (item["disciplina"], item["professor"], frozenset(item["slots"]))
        shared[identity].append(item)
    for records in shared.values():
        if len(records) > 1 and any(record.get("type") == "L" for record in records):
            for record in records:
                record.update(type="L", group=f"{record['disciplina']}_LAB")


def configure_and_generate(config: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    package: Path = config["package"]
    base.INSTANCE_NAME = config["instance_name"]
    base.SEMESTER = config["semester"]
    base.SHEETS = config["sheets"]
    base.PDF = config["pdfs"]["INF"]
    base.CACHE = config["di_cache"]
    base.EXTERNAL = config["external_cache"]
    base.OUTPUT = config["output"]
    base.REFERENCE = config["reference"]
    base.SHIFT_8_TO_12 = set(config.get("shift_8_to_12", set()))

    original_read_matrices = base.read_matrices
    grade_slots = matrix_slots(base.SHEETS)
    links, abbreviations, mixed = original_read_matrices()
    for old_key, new_key in config.get("renamed_keys", {}).items():
        curricula = links.pop(old_key, set())
        links[new_key].update(curricula)
        grade_slots[new_key].update(grade_slots.pop(old_key, set()))
        if old_key[0] in abbreviations:
            abbreviations[new_key[0]] = abbreviations[old_key[0]]
    for key in config.get("removed_keys", set()):
        links.pop(key, None)
        grade_slots.pop(key, None)
    for key, curricula in config.get("extra_links", {}).items():
        links[key].update(curricula)
    abbreviations.update(config.get("extra_abbreviations", {}))
    lab_keys = set(mixed) | set(config.get("lab_keys", set()))

    if config["di_cache"].exists() and config["external_cache"].exists():
        internal = read_json(config["di_cache"])
        external = read_json(config["external_cache"])
        imputation_audit = [
            item
            for item in json.loads(config["external_cache"].read_text(encoding="utf-8")).get(
                "imputacoes", []
            )
        ]
    else:
        internal, external = extract_pdfs(config["pdfs"])
        imputed, imputation_audit = make_imputed_records(
            set(config.get("imputed_keys", set())), grade_slots, abbreviations
        )
        external.extend(imputed)
        write_json(
            config["di_cache"],
            {
                "semestre": config["semester"],
                "fonte": config["pdfs"]["INF"].name,
                "data_emissao": config["issue_date"],
                "n_turmas": len(internal),
                "turmas": internal,
            },
        )
        write_json(
            config["external_cache"],
            {
                "semestre": config["semester"],
                "fontes": [path.name for key, path in config["pdfs"].items() if key != "INF"],
                "data_emissao": config["issue_date"],
                "n_turmas_extraidas": len(external) - len(imputed),
                "n_turmas_imputadas": len(imputed),
                "imputacoes": imputation_audit,
                "turmas": external,
            },
        )

    def configured_read_matrices():
        return links, abbreviations, mixed

    def configured_build_raw(current_links):
        selected: list[dict[str, Any]] = []
        notes: list[str] = []
        internal_by_key: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        external_by_key: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for record in internal:
            key = (record["disciplina"], base.class_id(record["turma"]))
            if key in current_links and is_target_course(record) and record["horarios"]:
                internal_by_key[key].append(record)
        for record in external:
            key = (record["disciplina"], base.class_id(record["turma"]))
            if key in current_links and (record.get("horarios") or record.get("slots_grade")):
                external_by_key[key].append(record)

        for key, records in internal_by_key.items():
            for record in records:
                selected.append(
                    prepare_record(
                        record,
                        key,
                        current_links[key],
                        external=False,
                        lab_keys=lab_keys,
                    )
                )
        for key, records in external_by_key.items():
            record = select_external_record(records, grade_slots.get(key, set()))
            selected.append(
                prepare_record(
                    record,
                    key,
                    current_links[key],
                    external=True,
                    lab_keys=lab_keys,
                )
            )

        represented = {item["key"] for item in selected}
        ignored = {
            key for key in current_links if SYNTHETIC_CLASS_RE.search(key[1])
        } | set(config.get("ignored_keys", set()))
        missing = set(current_links) - represented - ignored
        if missing:
            raise ValueError(f"Ofertas da grade sem fonte operacional: {sorted(missing)}")

        propagate_shared_lab_type(selected)
        selected, split_notes = split_lab_sections(
            selected, set(config.get("split_lab_subjects", set()))
        )
        notes.extend(split_notes)
        notes.extend(config.get("notes", []))
        return selected, notes

    base.read_matrices = configured_read_matrices
    base.build_raw = configured_build_raw
    text, courses, summary = base.assemble()
    base.OUTPUT.write_text(text, encoding="utf-8")
    base.REFERENCE.parent.mkdir(parents=True, exist_ok=True)
    base.write_reference(courses, base.REFERENCE)

    pending_profiles = [note for note in summary["notes"] if "particionado" in note]
    diagnostic = {
        "instancia": config["instance_id"],
        "semestre": config["semester"],
        "conflitos_fontes": config.get("source_conflicts", []),
        "decisoes_modelagem": config.get("modeling_decisions", []),
        "imputacoes": imputation_audit,
        "pendencias_modelagem": [
            {
                "tipo": "perfis_curriculares_sinteticos",
                "situacao": "requer avaliacao",
                "avisos": pending_profiles,
            }
        ]
        if pending_profiles
        else [],
        "contagens": {
            "cursos_modelados": len(courses),
            "curriculos": summary["curricula"],
            "aulas_fixas": summary["fixed"],
            "registros_di_extraidos": len(internal),
            "registros_externos_operacionais": len(external),
            "ofertas_imputadas": len(imputation_audit),
        },
        "avisos_gerador": summary["notes"],
    }
    write_json(config["diagnostic"], diagnostic)
    return courses, summary


def print_summary(courses: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    print(
        f"Cursos={len(courses)} Curriculos={summary['curricula']} "
        f"Aulas_fixas={summary['fixed']}"
    )
    for note in summary["notes"]:
        print("AVISO:", note)
