"""Gera a instância conjunta CC/EC da UFES para 2026/1.

As fontes originais ficam imutáveis. As extrações JSON são criadas somente
quando ausentes e passam a ter precedência nas regenerações seguintes.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import gerar_instancia_cc_20262 as base

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "data/pacotes_instancias/ufes/VIX_20261"
PDF_DIR = PACKAGE / "fontes_originais/ofertas_departamentos"
DI_CACHE = PACKAGE / "dados_derivados/oferta_di_20261.json"
EXTERNAL_CACHE = PACKAGE / "dados_derivados/oferta_externa_20261.json"
DIAGNOSTIC = PACKAGE / "dados_derivados/diagnostico_fontes_20261.json"

PDFS = {
    "INF": PDF_DIR / "INF_Oferta_2026_1.pdf",
    "HID": PDF_DIR / "HID_Oferta_2026_1.pdf",
    "ELE": PDF_DIR / "ELE_Oferta_2026_1.pdf",
    "EPR": PDF_DIR / "EPR_Oferta_2026_1.pdf",
    "STA": PDF_DIR / "STA_Oferta_2026_1.pdf",
    "FIS": PDF_DIR / "FIS_Oferta_2026_1.pdf",
    "MAT": PDF_DIR / "MAT_Oferta_2026_1.pdf",
}

base.INSTANCE_NAME = "VIX-2026-1"
base.SEMESTER = "2026/1"
base.SHEETS = {
    "CC": PACKAGE / "fontes_originais/grades/CC_Alocacao_Oferta_2026_1.xlsx",
    "EC": PACKAGE / "fontes_originais/grades/EC_Alocacao_Oferta_2026_1.xlsx",
}
base.PDF = PDFS["INF"]
base.CACHE = DI_CACHE
base.EXTERNAL = EXTERNAL_CACHE
base.OUTPUT = ROOT / "data/instances/ufes/VIX_20261.txt"
base.REFERENCE = PACKAGE / "referencia_ufes.csv"
base.SHIFT_8_TO_12 = set()

_read_matrices_base = base.read_matrices

# Ligações que aparecem fora da grade tabular, contêm erro material de código
# ou usam a turma de outro curso no relatório departamental.
EXTRA_LINKS = {
    ("ELE15956", "05.1"): {"EC_7"},
    ("INF16013", "02"): {"EC_OPT"},
    ("INF16156", "02"): {"EC_OPT"},
    ("INF16175", "01"): {"CC_OPT", "EC_OPT"},
    ("ELE16010", "06.1"): {"EC_OPT"},
    ("ELE15987", "06.1"): {"EC_OPT"},
    ("INF17409", "01"): {"CC_OPT"},
    ("INF17409", "02"): {"EC_OPT"},
    ("FIS13737", "10B.3"): {"EC_4"},
    ("DEA07777", "01.4"): {"EC_8"},
    ("HID15964", "06.1"): {"EC_8"},
}

EXTRA_ABBREVIATIONS = {
    "ELE16010": "SEMB2",
    "ELE15987": "IRNP",
    "INF17409": "IAS",
    "INF16175": "EMP",
    "DEA07777": "HST",
    "HID15964": "HST",
}

LAB_KEYS = {
    ("ELE15924", "05.1"),
    ("ELE15924", "05.2"),
    ("ELE15924", "05.3"),
    ("ELE15924", "05.4"),
    ("ELE15934", "05.1"),
    ("ELE15934", "05.2"),
    ("ELE15935", "05.1"),
    ("ELE15935", "05.2"),
    ("ELE15940", "06.1"),
    ("ELE15940", "06.2"),
    ("ELE15943", "05.1"),
    ("ELE15957", "06.1"),
    ("ELE15957", "06.2"),
    ("ELE16194", "05.1"),
    ("FIS13737", "10B.3"),
    ("INF15933", "02"),
    ("INF15974", "04"),
    ("INF16157", "01"),
    ("INF16158", "02"),
    ("INF17405", "02"),
}

SOURCE_CONFLICTS = [
    {
        "tipo": "codigo_divergente",
        "matriz": "INF16170 turma 02 (IAS)",
        "fontes_concordantes": "INF17409 turmas 01/02 no relatório e na planilha de optativas",
        "decisao": "usar o código oficial INF17409 e manter os vínculos CC_OPT/EC_OPT",
    },
    {
        "tipo": "codigo_divergente",
        "matriz": "HID07777 (HST)",
        "fontes_concordantes": (
            "DEA07777 turma 01.4 e HID15964 turma 06.1 no relatório de 2026/1; "
            "HID16196 aparece com o mesmo nome no relatório de 2025/2"
        ),
        "decisao": (
            "tratar HID07777, DEA07777, HID15964 e HID16196 como códigos "
            "equivalentes de HST; modelar as ofertas de 2026/1 como alternativas"
        ),
    },
    {
        "tipo": "turma_divergente",
        "matriz": "ELE15987 turma 01",
        "relatorio": "ELE15987 turma 06.1, com o mesmo horário da matriz",
        "decisao": "usar a turma 06.1 do relatório",
    },
    {
        "tipo": "turma_divergente",
        "matriz": "ELE15944 aparece como 05.1 e 05.2 na mesma oferta",
        "relatorio": "somente turma 05.1 para Engenharia de Computação",
        "decisao": "usar uma única turma 05.1",
    },
    {
        "tipo": "turma_abreviada",
        "matriz": "FIS13737 T10B, quinta-feira 15h-17h",
        "relatorio": "FIS13737 turma 10B.3, quinta-feira 15h-17h",
        "decisao": "usar a turma 10B.3 do relatório",
    },
    {
        "tipo": "formatacao_planilha",
        "fonte": "Optativas_2026_1.xlsx",
        "detalhe": "alguns valores 05,11 da coluna Curso(s) foram armazenados como data",
        "decisao": "usar os vínculos explícitos das matrizes CC/EC",
    },
]


def _read_json(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["turmas"]


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def extract_sources() -> tuple[list[dict], list[dict]]:
    """Extrair os relatórios somente quando os derivados ainda não existem."""
    if DI_CACHE.exists() and EXTERNAL_CACHE.exists():
        return _read_json(DI_CACHE), _read_json(EXTERNAL_CACHE)

    missing = [str(path) for path in PDFS.values() if not path.exists() or not path.stat().st_size]
    if missing:
        raise FileNotFoundError(f"Relatórios ausentes ou vazios: {missing}")

    di = base.read_di_pdf(PDFS["INF"])
    external = []
    for department, path in PDFS.items():
        if department == "INF":
            continue
        for record in base.read_di_pdf(path):
            item = dict(record)
            item["departamento_fonte"] = department
            item["arquivo_fonte"] = path.name
            external.append(item)

    _write_json(
        DI_CACHE,
        {
            "semestre": "2026/1",
            "fonte": PDFS["INF"].name,
            "data_emissao": "2026-03-29",
            "n_turmas": len(di),
            "turmas": di,
        },
    )
    _write_json(
        EXTERNAL_CACHE,
        {
            "semestre": "2026/1",
            "fontes": [path.name for key, path in PDFS.items() if key != "INF"],
            "data_emissao": "2026-03-29",
            "n_turmas": len(external),
            "turmas": external,
        },
    )
    return di, external


def read_matrices():
    links, abbreviations, mixed = _read_matrices_base()
    for key, curricula in EXTRA_LINKS.items():
        links[key].update(curricula)
    abbreviations.update(EXTRA_ABBREVIATIONS)
    for key in LAB_KEYS:
        mixed[key].add((-1, -1))
    return links, abbreviations, mixed


def _prepare_record(
    record: dict,
    key: tuple[str, str],
    curricula: set[str],
    *,
    external: bool,
) -> dict:
    item = dict(record)
    item.update(key=key, curricula=curricula, external=external)
    item["slots"], _ = base.schedule_blocks(item["horarios"], key)
    if key in LAB_KEYS:
        item.update(type="L", group=f"{record['disciplina']}_LAB")
    return item


def build_raw(links):
    di, external = extract_sources()
    selected = []
    for record in di:
        key = (record["disciplina"], base.class_id(record["turma"]))
        curricula = set(links.get(key, set()))
        if (
            record.get("curso") in base.TARGET_PROGRAMS
            and curricula
            and record["horarios"]
        ):
            selected.append(_prepare_record(record, key, curricula, external=False))

    for record in external:
        key = (record["disciplina"], base.class_id(record["turma"]))
        curricula = set(links.get(key, set()))
        if not curricula or not record["horarios"]:
            continue
        item = _prepare_record(record, key, curricula, external=True)
        if record["disciplina"] in {"DEA07777", "HID15964"}:
            item["disciplina_fonte"] = record["disciplina"]
            item["disciplina"] = "HID07777"
            item["key"] = ("HID07777", key[1])
            item["group"] = "HST"
        selected.append(item)

    # Quotas de CC/EC com professor e horários idênticos representam um único
    # evento compartilhado. Se uma das matrizes explicita laboratório, o evento
    # conjunto inteiro conserva esse tipo.
    shared = defaultdict(list)
    for item in selected:
        shared[
            (
                item["disciplina"],
                item["professor"],
                frozenset(item["slots"]),
            )
        ].append(item)
    for records in shared.values():
        if len(records) > 1 and any(record.get("type") == "L" for record in records):
            for record in records:
                record.update(type="L", group=f"{record['disciplina']}_LAB")

    # CELE1 e CLog possuem uma aula comum e dois grupos práticos. Separar o
    # encontro comum evita duplicar o professor; manter os grupos preserva as
    # alternativas de laboratório registradas na matriz.
    for subject in ("ELE15934", "ELE15935"):
        records = [item for item in selected if item["disciplina"] == subject]
        selected = [item for item in selected if item["disciplina"] != subject]
        if len(records) != 2:
            raise ValueError(f"{subject}: esperadas duas turmas, encontradas {len(records)}")
        common = set.intersection(*(record["slots"] for record in records))
        if not common:
            raise ValueError(f"{subject}: turmas sem encontro comum")
        selected.append(
            {
                **records[0],
                "turma": "+".join(record["turma"] for record in records),
                "key": (subject, "05.1-2"),
                "ofertadas": sum(record["ofertadas"] for record in records),
                "slots": common,
                "curricula": set().union(*(record["curricula"] for record in records)),
                "suffix": "_COMUM",
                "type": "L",
                "group": f"{subject}_COMUM",
            }
        )
        for index, record in enumerate(records, 1):
            selected.append(
                {
                    **record,
                    "slots": record["slots"] - common,
                    "suffix": f"_G{index}",
                    "type": "L",
                    "group": f"{subject}_LAB",
                }
            )

    notes = [
        "2026/1: intervalos são projetados nos blocos de 2h que interceptam o horário real.",
        "2026/1: seis divergências documentadas em diagnostico_fontes_20261.json.",
        "ELE15934 e ELE15935: encontro comum e dois grupos práticos preservados.",
    ]
    return selected, notes


def write_diagnostic(summary: dict, courses: list[dict]) -> None:
    payload = {
        "instancia": "VIX_20261",
        "semestre": "2026/1",
        "conflitos_fontes": SOURCE_CONFLICTS,
        "decisoes_modelagem": [
            {
                "tipo": "capacidade_salas",
                "curso": "AOC_T01_02",
                "disciplina": "INF16154",
                "alunos": 55,
                "capacidade_anterior": 50,
                "capacidade_corrigida": 55,
                "origem_contagem": (
                    "45 vagas da turma 01 de Ciência da Computação mais 10 vagas "
                    "da turma 02 de Engenharia de Computação; mesmo professor e "
                    "mesmos horários"
                ),
                "decisao": (
                    "corrigir de 50 para 55 a capacidade das salas da instância "
                    "que possuíam capacidade 50"
                ),
                "origem_decisao": "orientação de professores da UFES ao autor",
                "efeito": "AOC_T01_02 passa a caber exatamente nas maiores salas",
            }
        ],
        "pendencias_modelagem": [
            {
                "tipo": "perfis_curriculares_sinteticos",
                "curriculos_origem": ["EC_4", "EC_6"],
                "perfis_gerados": ["EC_4A", "EC_4B", "EC_6A", "EC_6B"],
                "situacao": "aguardando resposta de professores da UFES",
                "detalhe": (
                    "a grade contém componentes distintos simultâneos, mas não "
                    "informa a composição dos grupos de alunos"
                ),
            }
        ],
        "contagens": {
            "cursos_modelados": len(courses),
            "curriculos": summary["curricula"],
            "aulas_fixas": summary["fixed"],
            "registros_di_extraidos": len(_read_json(DI_CACHE)),
            "registros_externos_extraidos": len(_read_json(EXTERNAL_CACHE)),
        },
        "avisos_gerador": summary["notes"],
    }
    _write_json(DIAGNOSTIC, payload)


def main() -> None:
    """Gera a instância 2026/1 preservando as fontes e usando extrações existentes."""
    extract_sources()
    base.read_matrices = read_matrices
    base.build_raw = build_raw
    text, courses, summary = base.assemble()
    base.OUTPUT.write_text(text, encoding="utf-8")
    base.write_reference(courses, base.REFERENCE)
    write_diagnostic(summary, courses)
    print(
        f"Cursos={len(courses)} Curriculos={summary['curricula']} "
        f"Aulas_fixas={summary['fixed']}"
    )
    for note in summary["notes"]:
        print("AVISO:", note)


if __name__ == "__main__":
    main()
