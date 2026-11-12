"""Horário oficial da UFES para VIX_20232 e VIX_20241, no formato de referencia_ufes.csv.

As duas instâncias são as do ERI-ES (Lima et al., 2024): uma turma por disciplina, só os
períodos regulares do semestre e docentes genéricos nas disciplinas de outros departamentos.
Não há gerador nem referencia_ufes.csv para elas. Este script monta a referência a partir das
grades "Horários e Locais" publicadas pelo DI (fontes_originais/grades do pacote), com a
correspondência curso da instância -> código e turma da grade registrada em CORRESPONDENCIA.

Regras:
1. Curso com aulas fixas na instância: dia e horário vêm das fixações (são os da grade; o
   script confere cada uma contra a célula publicada).
2. Curso sem aula fixa: dia e horário vêm das células do código e da turma escolhidos; o número
   de blocos de 2 h precisa ser igual ao número de aulas da instância.
3. Professor, alunos, tipo e currículos vêm da instância (mesma régua do ALNS).

Executar da raiz do repositório:
    python outputs/ufes/referencia_ufes/referencia_vix_antigas.py
Escreve data/pacotes_instancias/ufes/<inst>/referencia_ufes.csv e manifesto_fontes.json.
Não altera as instâncias.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ROOT = PASTA.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PASTA))

import calcular_fo_ufes as fo  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402

# curso da instância -> (código, turma na grade, regra)
# Regra "unica": a grade do curso tem uma só turma do código.
# Regra "turno": há duas turmas na grade do curso; vale a do turno do currículo da instância.
# Regra "docente": vale a turma cujo docente (PDF de oferta do DI) é o da instância.
CORRESPONDENCIA = {
    "VIX_20232": {
        "CALC2_CC": ("MAT15931", "02", "unica"),
        "PROG2_CC": ("INF16153", "01", "unica"),
        "ELD": ("INF16152", "01", "unica"),
        "LOG1_CC": ("INF15973", "01", "unica"),
        "POO_CC": ("INF15933", "01", "turno"),
        "SO": ("INF15980", "01", "unica"),
        "LFA": ("INF16155", "01", "unica"),
        "GRAFOS": ("INF16028", "01", "unica"),
        "TBO": ("INF15975", "01", "unica"),
        "COMPSOC_CC": ("INF16159", "01", "turno"),
        "ES2_CC": ("INF16160", "01", "unica"),
        "TC": ("INF16162", "01", "unica"),
        "PAP": ("INF16161", "01", "unica"),
        "MP": ("INF16165", "01", "unica"),
        "ALGLIN": ("MAT15932", "05", "unica"),
        "FIS1": ("FIS13696", "05", "unica"),
        "CALC2_EC": ("MAT15931", "05", "unica"),
        "PROG2_EC": ("INF16153", "02", "unica"),
        "PIC1": ("INF16190", "01", "unica"),
        "DAC": ("ELE15929", "05.1", "unica"),
        "CELE2": ("ELE15940", "05.1-2", "unica"),
        "POO_EC": ("INF15933", "03", "turno"),
        "FISEX": ("FIS13737", "05.1-2", "unica"),
        "AOC": ("INF16154", "01", "unica"),
        "PROB": ("STA15932", "05", "unica"),
        "EMAG1": ("ELE15941", "05.1", "unica"),
        "AMSD": ("ELE15951", "05.1", "unica"),
        "ES1_EC": ("INF15978", "01", "unica"),
        "COMCOM": ("INF16192", "01", "unica"),
        "REDES_EC": ("INF16158", "01", "unica"),
        "SEMB1": ("ELE15942", "05.1-2", "unica"),
        "BD1": ("INF15979", "01", "unica"),
        "COMPSOC_EC": ("INF16159", "02", "turno"),
    },
    "VIX_20241": {
        "PROG1_CC": ("INF15927", "01", "docente"),
        "CALC1_CC": ("MAT15925", "02", "unica"),
        "ATC": ("INF16150", "01", "unica"),
        "ICC": ("INF16151", "01", "unica"),
        "ED_CC": ("INF15974", "01", "docente"),
        "PROB": ("STA15932", "01", "unica"),
        "ALGLIN": ("MAT15932", "02", "unica"),
        "AOC": ("INF16154", "01", "unica"),
        "CALC4_CC": ("MAT15937", "02", "unica"),
        "ALGNUM": ("INF16156", "01", "turno"),
        "REDES": ("INF16158", "01", "docente"),
        "PI1": ("INF16157", "01", "unica"),
        "LOG2": ("INF16013", "01 e 02", "unica"),
        "ES1": ("INF15978", "01", "unica"),
        "PAA": ("INF16164", "01", "unica"),
        "BD1": ("INF15979", "01", "unica"),
        "IA": ("INF16016", "01", "unica"),
        "CC": ("INF16163", "01", "unica"),
        "CALC1_EC": ("MAT15925", "05", "unica"),
        "IEC": ("INF16189", "05", "unica"),
        "PROG1_EC": ("INF15927", "02", "docente"),
        "LOG1": ("INF15973", "01", "unica"),
        "PLAB": ("ELE15924", "05.1+05.2+05.3+05.4", "unica"),
        "ED_EC": ("INF15974", "03", "docente"),
        "CALC3_EC": ("MAT15936", "05", "unica"),
        "CALC4_EC": ("MAT15937", "05", "unica"),
        "CELE1": ("ELE15934", "05.1-2", "unica"),
        "CLOG": ("ELE15935", "05.1-2", "unica"),
        "FIS2": ("FIS13735", "05", "unica"),
        "EB1": ("ELE15943", "05.1-2", "unica"),
        "SS": ("ELE16191", "05.1", "unica"),
        "SO": ("INF15980", "02", "docente"),
        "TBO": ("INF15975", "01", "unica"),
        "EMAG2": ("ELE15944", "05.1", "unica"),
        "SREAL": ("ELE15956", "05.1", "unica"),
        "MP": ("INF16165", "01", "unica"),
        "PAP": ("INF16161", "01", "unica"),
        "PIC2": ("INF16193", "05.1", "unica"),
    },
}

# Planilhas "Horários e Locais" da página Oferta de Disciplinas do DI, baixadas em 10/11/2026
# pelo conector do Google Drive (exportação xlsx). modifiedTime é o da planilha no Drive.
PAGINA = "https://informatica.ufes.br/pt-br/oferta-de-disciplinas"
FONTES = {
    "VIX_20232": [
        ("CC_Alocacao_Oferta_2023_2.xlsx", "Oferta - 2023/2 - Ciência da Computação",
         "1WHyeUC5aKPcvoBwGz3XR7tDlilMduQYKWXxkijytz74", "2023-08-11T13:47:07.510Z"),
        ("EC_Alocacao_Oferta_2023_2.xlsx", "Oferta - 2023/2 - Engenharia de Computação",
         "1j8oW8XKjJx5LVwD_NpiEu4PJNnHrAoRTEQCF_pJzoH4", "2024-08-18T17:44:24.503Z"),
    ],
    "VIX_20241": [
        ("CC_Alocacao_Oferta_2024_1.xlsx", "Oferta - 2024/1 - Ciência da Computação",
         "139KMeNRc-0J5uBj4RQX4JukHI3ncPsZ6Mf_yKmABpdw", "2025-04-14T11:05:25.339Z"),
        ("EC_Alocacao_Oferta_2024_1.xlsx", "Oferta - 2024/1 - Engenharia de Computação",
         "15paoqTGVXpR7SjSGqsBzpiVIsDWAblOA94uUkbl8hXU", "2024-03-22T12:46:45.159Z"),
    ],
}
OFERTA_DI = {
    "VIX_20232": "https://informatica.ufes.br/sites/informatica.ufes.br/files/field/anexo/oferta_2023-2_0.pdf",
    "VIX_20241": "https://informatica.ufes.br/sites/informatica.ufes.br/files/field/anexo/oferta_2024-1.pdf",
}
DECISOES = {
    "VIX_20232": [
        "POO (INF15933): as turmas 01 e 04 (ter/qui 13-15) e 02 e 03 (seg/qua 9-11) são duas aulas "
        "conjuntas de JOAO PAULO ANDRADE ALMEIDA. POO_CC (CC_4, vespertino) recebe a turma 01 e "
        "POO_EC (EC_4, matutino) a turma 03, pelo turno do currículo. A troca daria o mesmo "
        "horário ao professor e mudaria só a compactação dos dois currículos.",
        "Computador e Sociedade (INF16159): a instância tem COMPSOC_CC (CC_6, vespertino) e "
        "COMPSOC_EC (EC_10, matutino), ambas com o docente JOSE. Na grade, JOSE GONCALVES PEREIRA "
        "FILHO dá a aula conjunta de sexta 9-13 (turmas 03 CC e 02 EC) e PATRICIA DOCKHORN COSTA a "
        "de seg/qua 15-17 (01 CC e 04 EC). Pôr as duas na sexta criaria conflito de professor na "
        "instância; vale o turno: COMPSOC_CC recebe a turma 01 e COMPSOC_EC a turma 02. O docente "
        "avaliado é o da instância.",
        "PROG2_CC tem docente FLAVIO na instância; o PDF do DI informa THIAGO OLIVEIRA DOS SANTOS "
        "para a turma 01. Vale o docente da instância.",
        "Disciplinas de outros departamentos com aulas práticas por subturma (CELE2, SEMB1): "
        "valem as duas aulas fixadas na instância; as sessões de laboratório de 1 h não fazem "
        "parte da instância.",
        "FISEX: as duas aulas fixadas correspondem às turmas 05.2 (quarta 7-9) e 05.1 (sexta 9-11), "
        "ambas no CCE LabFisica; a instância fixa LabGrad3.",
    ],
    "VIX_20241": [
        "PROG1_CC (THIAGO) recebe a turma 01 (THIAGO OLIVEIRA DOS SANTOS); a turma 03 é de "
        "LUIS ANTONIO DE SOUZA JUNIOR. PROG1_EC (VINICIUS) recebe a 02.",
        "ED_CC (PATRICIA) recebe a turma 01 e ED_EC (FILIPE) a 03, pelos docentes do PDF do DI.",
        "REDES (MAGNOS) recebe a turma 01 (MAGNOS MARTINELLO); a 03 é de JOSE GONCALVES PEREIRA "
        "FILHO. SO (ROBERTA, EC_5) recebe a turma 02 (ROBERTA LIMA GOMES).",
        "ALGNUM tem docente genérico na instância; recebe a turma 01 (qua 15-17, sex 15-17), do "
        "turno vespertino do CC_5. A turma 03 é matutina.",
        "PLAB, CLOG, CELE1 e EB1 (ELE): valem as aulas fixadas na instância, que juntam subturmas.",
    ],
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gerar(inst: str) -> list[dict]:
    caminhos = fo.entradas(inst)
    ctx = montar_contexto(caminhos["instancia"])
    prob = ctx.problema
    termo = inst[-5:]
    plano: dict[str, list[dict]] = defaultdict(list)
    for grade in caminhos["grades"]:
        fo.ler_matriz(grade, termo, plano, prob.horarios_por_dia)

    curriculos = defaultdict(list)
    for aula in ctx.aulas:
        for c in aula.curriculos:
            if c not in curriculos[aula.codigo_curso]:
                curriculos[aula.codigo_curso].append(c)
    aulas = defaultdict(list)
    for aula in ctx.aulas:
        aulas[aula.codigo_curso].append(aula)
    fixas = defaultdict(list)
    for f in prob.aulas_fixas:
        fixas[f.codigo_curso].append((f.dia, f.horario))

    tabela = CORRESPONDENCIA[inst]
    if set(tabela) != set(aulas):
        raise ValueError(f"{inst}: correspondência difere dos cursos da instância: "
                         f"{sorted(set(tabela) ^ set(aulas))}")
    linhas = []
    for curso in sorted(tabela):
        codigo, turma, _ = tabela[curso]
        grupos = fo.turmas(turma)
        publicados = set()
        for v in plano[codigo]:
            if not v["sec"] or v["sec"] & grupos:
                publicados |= v["slots"]
        n = len(aulas[curso])
        if fixas[curso]:
            slots = sorted(fixas[curso])
            fora = [s for s in slots if s not in publicados]
            if fora:
                raise ValueError(f"{inst} {curso}: fixação fora da grade publicada: {fora}")
        else:
            slots = sorted(publicados)
        if len(slots) != n:
            raise ValueError(f"{inst} {curso}: {len(slots)} blocos na grade para {n} aulas: {slots}")
        a = aulas[curso][0]
        for dia, horario in slots:
            linhas.append({
                "curso": curso, "disciplina": codigo, "turma": turma,
                "professor": a.professores[0], "alunos": a.alunos,
                "curriculos": "+".join(curriculos[curso]), "tipo": a.tipo,
                "fixa": int((dia, horario) in fixas[curso]), "dia": dia, "horario": horario,
            })
    return linhas


def escrever(inst: str, linhas: list[dict]) -> Path:
    destino = fo.entradas(inst)["referencia"]
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8", newline="") as arq:
        w = csv.DictWriter(arq, fieldnames=list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)
    return destino


def manifesto(inst: str, referencia: Path) -> Path:
    caminhos = fo.entradas(inst)
    pacote = referencia.parent
    regras = {k: v[2] for k, v in CORRESPONDENCIA[inst].items()}
    dados = {
        "schema_version": 1,
        "instancia": inst,
        "semestre": fo.semestre(inst),
        "status": "referencia_institucional_para_instancia_de_treino",
        "atualizado_em": "2026-11-11",
        "arquivo_instancia": {
            "caminho": fo.rel(caminhos["instancia"]),
            "tamanho_bytes": caminhos["instancia"].stat().st_size,
            "sha256": sha256(caminhos["instancia"]),
            "origem": "ERI-ES (Lima et al., 2024); capacidades padronizadas e laboratórios renomeados "
                      "(Lab1..Lab3 para LabGrad1..LabGrad3) em 11/11/2026; versões anteriores em "
                      "data/instances_historicas/ufes/v20261111_lab2_20 e v20261111_pre_padronizacao",
        },
        "referencia_ufes": {
            "caminho": fo.rel(referencia),
            "tamanho_bytes": referencia.stat().st_size,
            "sha256": sha256(referencia),
        },
        "gerador": fo.rel(Path(__file__)),
        "fontes": [
            {"caminho": fo.rel(pacote / "fontes_originais/grades" / nome),
             "sha256": sha256(pacote / "fontes_originais/grades" / nome),
             "titulo": titulo, "google_drive_id": fid,
             "url": f"https://docs.google.com/spreadsheets/d/{fid}",
             "pagina": PAGINA, "modificado_no_drive": modificado,
             "obtido_em": "2026-11-10", "via": "conector Google Drive, exportação xlsx"}
            for nome, titulo, fid, modificado in FONTES[inst]
        ],
        "oferta_di_pdf": {
            "url": OFERTA_DI[inst],
            "uso": "docente por turma nos casos com mais de uma turma do mesmo código; "
                   "arquivo não copiado para o pacote",
        },
        "correspondencia": {k: {"codigo": v[0], "turma": v[1], "regra": v[2]}
                            for k, v in CORRESPONDENCIA[inst].items()},
        "regras_contagem": {r: sum(1 for x in regras.values() if x == r)
                            for r in ("unica", "turno", "docente")},
        "decisoes": DECISOES[inst],
        "observacoes": [
            "Instância de treino: a FO da grade UFES nela é descritiva e não entra em conclusão "
            "de generalização.",
            "As planilhas do Drive foram modificadas depois do semestre (ver modificado_no_drive); "
            "representam a última versão publicada, não necessariamente a vigente no início das aulas.",
            "Os bytes da exportação xlsx podem mudar a cada download; o hash registrado é o do "
            "arquivo copiado para o pacote.",
            "11/11/2026: Lab2 (LabGrad2 do CT9) passou de 20 para 40 lugares na instância, pela "
            "confirmação de professores da UFES de 09/11/2026; com 20 lugares a grade de 2024/1 tinha "
            "1 violação RFt6 inevitável (três aulas L de 40 alunos na segunda 11h-13h).",
            "11/11/2026, padronização: cadastro de Vitória informado pela professora aplicado a todas "
            "as instâncias VIX: Sala104, Sala108, Sala201, Sala204, Sala207 e Sala208 com 55; Sala202 e "
            "Sala206 com 40; LabGrad1 44, LabGrad2 30, LabGrad3 40; Lab1..Lab3 renomeados para "
            "LabGrad1..LabGrad3. Substitui a correção anterior do mesmo dia (Lab2 = 40).",
            "11/11/2026: LabGrad3 com 45 lugares em todas as VIX; LabGrad4 (45) incluído de 2024/1 em diante. "
            "Docentes com o identificador PRIMEIRO_ÚLTIMO usado nas VIX de 2025/1 a 2026/2 (ex.: JADIR e JADIr "
            "viraram JADIR_LUCAS), quando o primeiro nome e a disciplina identificam um único docente do DI; "
            "JOAOPAULO, JOSE e VERUSKA mantidos por falta de evidência; genéricos DPT*_prof_NN viraram "
            "PROF_<DEP>_NN.",
        ],
    }
    destino = pacote / "manifesto_fontes.json"
    destino.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return destino


def main() -> int:
    for inst in CORRESPONDENCIA:
        linhas = gerar(inst)
        ref = escrever(inst, linhas)
        man = manifesto(inst, ref)
        n_cursos = len({l["curso"] for l in linhas})
        print(f"{inst}: {len(linhas)} aulas de {n_cursos} cursos -> {fo.rel(ref)}, {fo.rel(man)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
