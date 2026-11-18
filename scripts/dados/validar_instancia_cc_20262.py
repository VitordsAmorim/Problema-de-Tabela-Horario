"""
Validação da instância VIX_20262 contra a grade praticada pela UFES em 2026/2.

Objetivo
--------
Garantir que a alocação real
(``data/pacotes_instancias/ufes/VIX_20262/referencia_ufes.csv``) seja uma
solução VIÁVEL da instância gerada. Se não for, a instância está modelando
restrições que a coordenação não impõe, e a grade real não serve de baseline.

Verificações
------------
1. A instância é lida sem erro por ``load_ctt``.
2. Cada curso tem, na referência, exatamente ``aulas`` encontros.
3. Nenhum professor está em dois encontros no mesmo par (dia, horário).
4. Nenhum currículo tem duas disciplinas no mesmo par (dia, horário).
5. Toda aula fixa declarada está respeitada na referência.
6. Todo encontro respeita os turnos dos currículos em que a disciplina é
   obrigatória (restrição hard de turno do modelo).
7. Cada curso possui ao menos um recurso do tipo correto com capacidade
   suficiente.

A alocação de sala NÃO é verificada: as capacidades estão cadastradas, mas a
referência não associa cada encontro a um recurso.

Uso
---
    python scripts/dados/validar_instancia_cc_20262.py
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Tuple

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.problems.ufes.parsing.parser_ctt import load_ctt  # noqa: E402

INSTANCIA = RAIZ / "data" / "instances" / "ufes" / "VIX_20262.txt"
REFERENCIA = (
    RAIZ / "data" / "pacotes_instancias" / "ufes" / "VIX_20262" / "referencia_ufes.csv"
)


def carregar_referencia(caminho: Path) -> Dict[str, Set[Tuple[int, int]]]:
    slots: Dict[str, Set[Tuple[int, int]]] = defaultdict(set)
    with caminho.open(encoding="utf-8") as fh:
        for linha in csv.DictReader(fh):
            slots[linha["curso"]].add((int(linha["dia"]), int(linha["horario"])))
    return slots


def main() -> int:
    """Valida a grade institucional projetada contra as restrições da instância UFES."""
    problema = load_ctt(INSTANCIA)
    referencia = carregar_referencia(REFERENCIA)
    erros: List[str] = []

    print(f"Instância .. {problema.nome}")
    print(
        f"Cursos: {len(problema.cursos)} | Currículos: {len(problema.curriculos)} | "
        f"Salas: {len(problema.salas)} | Labs: {len(problema.laboratorios)} | "
        f"Aulas fixas: {len(problema.aulas_fixas)}"
    )

    # 1) cobertura -----------------------------------------------------------
    faltando = set(problema.cursos) - set(referencia)
    if faltando:
        erros.append(f"Cursos sem alocação na referência: {sorted(faltando)}")
    sobrando = set(referencia) - set(problema.cursos)
    if sobrando:
        erros.append(f"Cursos na referência que não existem na instância: {sorted(sobrando)}")

    # 2) nº de aulas; min_dias_trabalho é apenas metadado -------------------
    for codigo, curso in problema.cursos.items():
        slots = referencia.get(codigo, set())
        if len(slots) != curso.aulas:
            erros.append(
                f"{codigo}: referência tem {len(slots)} encontros, instância declara {curso.aulas}."
            )

    # 3) conflito de professor ----------------------------------------------
    ocupacao_prof: Dict[Tuple[str, int, int], List[str]] = defaultdict(list)
    for codigo, curso in problema.cursos.items():
        for professor in curso.professores:
            for dia, horario in referencia.get(codigo, set()):
                ocupacao_prof[(professor, dia, horario)].append(codigo)
    for (professor, dia, horario), cursos in sorted(ocupacao_prof.items()):
        if len(cursos) > 1:
            erros.append(
                f"Conflito de professor: {professor} em (dia={dia}, horario={horario}) "
                f"para {sorted(cursos)}."
            )

    # 4) conflito de currículo ----------------------------------------------
    for cod_curriculo, curriculo in problema.curriculos.items():
        ocupacao: Dict[Tuple[int, int], List[str]] = defaultdict(list)
        for codigo in curriculo.codigos_cursos:
            for slot in referencia.get(codigo, set()):
                ocupacao[slot].append(codigo)
        for slot, cursos in sorted(ocupacao.items()):
            if len(cursos) > 1:
                erros.append(f"Conflito de currículo {cod_curriculo} em {slot}: {sorted(cursos)}.")

    # 5) aulas fixas ---------------------------------------------------------
    for fixa in problema.aulas_fixas:
        if (fixa.dia, fixa.horario) not in referencia.get(fixa.codigo_curso, set()):
            erros.append(
                f"Aula fixa não cumprida na referência: {fixa.codigo_curso} "
                f"(dia={fixa.dia}, horario={fixa.horario})."
            )

    # 6) turnos --------------------------------------------------------------
    turnos_obrig: Dict[str, Set[str]] = defaultdict(set)
    for curriculo in problema.curriculos.values():
        for codigo in curriculo.cursos_obrigatorios:
            turnos_obrig[codigo].update(curriculo.turnos)
    for codigo, nomes in turnos_obrig.items():
        faixas = [
            (problema.turnos[t].periodo_inicio, problema.turnos[t].periodo_fim) for t in nomes
        ]
        for dia, horario in sorted(referencia.get(codigo, set())):
            if not any(ini <= horario <= fim for ini, fim in faixas):
                erros.append(
                    f"{codigo}: encontro (dia={dia}, horario={horario}) fora dos turnos "
                    f"{sorted(nomes)} exigidos pelos currículos onde é obrigatória."
                )

    # 7) existência de recurso admissível por tipo e capacidade -------------
    for codigo, curso in problema.cursos.items():
        recursos = problema.laboratorios if curso.tipo == "L" else problema.salas
        if not any(recurso.capacidade >= curso.alunos for recurso in recursos.values()):
            erros.append(
                f"{codigo}: nenhum recurso tipo {curso.tipo} comporta {curso.alunos} alunos."
            )

    print()
    if erros:
        print(f"FALHA, {len(erros)} problema(s):")
        for erro in erros:
            print(f"  - {erro}")
        return 1

    print("OK, a grade praticada pela UFES é uma solução viável da instância.")
    print("     (alocação de sala não verificada: a referência não informa o recurso)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
