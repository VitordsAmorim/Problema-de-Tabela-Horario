"""Gerar a instancia conjunta CC/EC da UFES para 2025/1."""

from __future__ import annotations

from gerar_instancia_cc_2025 import ROOT, configure_and_generate, print_summary

PACKAGE = ROOT / "data/pacotes_instancias/ufes/VIX_20251"
PDF_DIR = PACKAGE / "fontes_originais/ofertas_departamentos"

IMPUTED_KEYS = {
    ("DEA07756", "05"),
    ("EPR07923", "03"),
    ("EPR07935", "01"),
    ("EPR07935", "02"),
    ("EPR07961", "01"),
    ("EPR07961", "08"),
    ("EPR12990", "05.1"),
    ("EPR15969", "05.1"),
    ("HID07777", "05"),
    ("HID15930", "05"),
}

CONFIG = {
    "instance_id": "VIX_20251",
    "instance_name": "VIX-2025-1",
    "semester": "2025/1",
    "package": PACKAGE,
    "sheets": {
        "CC": PACKAGE / "fontes_originais/grades/CC_Alocacao_Oferta_2025_1.xlsx",
        "EC": PACKAGE / "fontes_originais/grades/EC_Alocacao_Oferta_2025_1.xlsx",
    },
    "pdfs": {
        "INF": PDF_DIR / "INF_Oferta_2025_1.pdf",
        "ELE": PDF_DIR / "ELE_Oferta_2025_1.pdf",
        "STA": PDF_DIR / "STA_Oferta_2025_1.pdf",
        "FIS": PDF_DIR / "FIS_Oferta_2025_1.pdf",
        "MAT": PDF_DIR / "MAT_Oferta_2025_1.pdf",
    },
    "di_cache": PACKAGE / "dados_derivados/oferta_di_20251.json",
    "external_cache": PACKAGE / "dados_derivados/oferta_externa_20251.json",
    "diagnostic": PACKAGE / "dados_derivados/diagnostico_fontes_20251.json",
    "output": ROOT / "data/instances/ufes/VIX_20251.txt",
    "reference": PACKAGE / "referencia_ufes.csv",
    "issue_date": "2025-04-20",
    "removed_keys": {("ELE16011", "05")},
    "extra_links": {("ELE16011", "06.1"): {"EC_OPT"}},
    "extra_abbreviations": {
        "DEA07756": "FEA_DEA",
        "ELE16011": "SISTDIG",
        "HID15930": "FEA_HID",
    },
    "imputed_keys": IMPUTED_KEYS,
    "split_lab_subjects": {"ELE15934", "ELE15935", "ELE15943"},
    "notes": [
        "2025/1: ofertas HID/DEA e EPR ausentes foram imputadas conforme decisao do autor.",
        "ELE16011: usada a oferta oficial 06.1; a turma 05 da grade nao foi criada.",
    ],
    "source_conflicts": [
        {
            "tipo": "turma_divergente",
            "matriz": "ELE16011 turma 05",
            "relatorio": "ELE16011 turma 06.1, 20 vagas, mesmo horario curricular",
            "decisao": "usar a oferta oficial 06.1 vinculada a EC_OPT",
        },
        {
            "tipo": "fontes_ausentes",
            "fontes": ["HID/DEA", "EPR"],
            "decisao": "gerar ofertas imputadas e registra-las nos derivados",
        },
    ],
    "modeling_decisions": [
        {
            "tipo": "equivalencia_hst",
            "codigos": ["HID07777", "DEA07777", "HID15964", "HID16196"],
            "decisao": "preservar HID07777 e usar os demais apenas como evidencia da quantidade",
        },
        {
            "tipo": "capacidade_salas",
            "decisao": "salas anteriormente com capacidade 50 usam capacidade 55",
            "origem": "orientacao de professores da UFES ao autor",
        },
    ],
}


def main() -> None:
    """Gera a instância 2025/1 e seus derivados a partir das fontes institucionais."""
    courses, summary = configure_and_generate(CONFIG)
    print_summary(courses, summary)


if __name__ == "__main__":
    main()
