"""Gerar a instancia conjunta CC/EC da UFES para 2025/2."""

from __future__ import annotations

from gerar_instancia_cc_2025 import ROOT, configure_and_generate, print_summary

PACKAGE = ROOT / "data/pacotes_instancias/ufes/VIX_20252"
PDF_DIR = PACKAGE / "fontes_originais/ofertas_departamentos"

CONFIG = {
    "instance_id": "VIX_20252",
    "instance_name": "VIX-2025-2",
    "semester": "2025/2",
    "package": PACKAGE,
    "sheets": {
        "CC": PACKAGE / "fontes_originais/grades/CC_Alocacao_Oferta_2025_2.xlsx",
        "EC": PACKAGE / "fontes_originais/grades/EC_Alocacao_Oferta_2025_2.xlsx",
    },
    "pdfs": {
        "INF": PDF_DIR / "INF_Oferta_2025_2.pdf",
        "HID": PDF_DIR / "HID_Oferta_2025_2.pdf",
        "ELE": PDF_DIR / "ELE_Oferta_2025_2.pdf",
        "EPR": PDF_DIR / "EPR_Oferta_2025_2.pdf",
        "STA": PDF_DIR / "STA_Oferta_2025_2.pdf",
        "FIS": PDF_DIR / "FIS_Oferta_2025_2.pdf",
        "MAT": PDF_DIR / "MAT_Oferta_2025_2.pdf",
    },
    "di_cache": PACKAGE / "dados_derivados/oferta_di_20252.json",
    "external_cache": PACKAGE / "dados_derivados/oferta_externa_20252.json",
    "diagnostic": PACKAGE / "dados_derivados/diagnostico_fontes_20252.json",
    "output": ROOT / "data/instances/ufes/VIX_20252.txt",
    "reference": PACKAGE / "referencia_ufes.csv",
    "issue_date": "2025-10-13",
    "renamed_keys": {("ELE16013", "02"): ("INF16013", "02")},
    "extra_abbreviations": {"INF16013": "LOGII"},
    "split_lab_subjects": {"ELE15935", "ELE15940", "ELE15942"},
    "shift_8_to_12": {("INF16159", "02"), ("INF16159", "03")},
    "notes": [
        "2025/2: ELE16013 T02 da grade foi conciliada como INF16013 T02.",
    ],
    "source_conflicts": [
        {
            "tipo": "codigo_divergente",
            "matriz": "ELE16013 turma 02 na aba OPT de Engenharia de Computacao",
            "relatorio": "INF16013 turma 02, Logica para Computacao II",
            "decisao": "usar INF16013 turma 02 como disciplina de Informatica",
        }
    ],
    "modeling_decisions": [
        {
            "tipo": "capacidade_salas",
            "decisao": "salas anteriormente com capacidade 50 usam capacidade 55",
            "origem": "orientacao de professores da UFES ao autor",
        }
    ],
}


def main() -> None:
    """Gera a instância 2025/2 e seus derivados a partir das fontes institucionais."""
    courses, summary = configure_and_generate(CONFIG)
    print_summary(courses, summary)


if __name__ == "__main__":
    main()
