"""Valida o exemplo sintético e exporta as figuras para os caminhos históricos do artigo.

Executar na raiz com .venv/Scripts/python.exe scripts/analises/gerar_figuras_metodo_artigo.py.
Não lê nem modifica campanhas. As inserções são prescritas para fins didáticos,
não representam uma trajetória observada nem uma execução do operador de reparo.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.expansion.expandir_aulas import expandir_aulas
from timetable.problems.ufes.models.problema import (
    AulaFixa,
    Curriculo,
    Curso,
    Problema,
    Sala,
    Turno,
)
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Solucao

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/figuras/metodo"
DIAGRAMAS = RAIZ / "Artigo_Dissertacao/diagramas"


def exemplo_validado() -> list[dict]:
    problema = Problema(
        nome="Exemplo didatico: remocao e reinsercao", dias=1, horarios_por_dia=6,
        cursos={c: Curso(c, 1, ["P"], 1, 0, 20, "S") for c in "ABCD"},
        salas={"R": Sala("R", 30)}, laboratorios={},
        turnos={"Mat": Turno("Mat", 0, 5)},
        curriculos={"K": Curriculo("K", ["Mat"], list("ABCD"), [])},
        aulas_fixas=[AulaFixa("A", 0, 0, "R")], indisponibilidades=[], pesos=[],
    )
    aulas = expandir_aulas(problema)
    por_curso = {a.codigo_curso: a for a in aulas}
    avaliador = Avaliador(problema, aulas)
    solucao = Solucao()
    recurso = Recurso("SALA", "R", 30)

    def registrar(nome: str) -> dict:
        resultado = avaliador.avaliar(solucao)
        ausentes = len(aulas) - solucao.total_alocadas()
        return {
            "estado": nome, "hard_ok": resultado.hard_ok,
            "violacoes_hard": resultado.violacoes_hard,
            "fo": resultado.objetivo, "ausentes": ausentes,
            "pontuacao_com_pi_1000": resultado.objetivo + 1000 * ausentes,
            "penalidades": resultado.soft_penalidades, "custos": resultado.soft_custos,
            "grade": {
                a.codigo_curso: solucao.alocacoes[a.id_aula].periodo.horario + 1
                for a in aulas if solucao.esta_alocada(a.id_aula)
            },
        }

    for codigo, horario in zip("ABCD", (0, 3, 4, 5), strict=False):
        alocar(solucao, problema, por_curso[codigo], Periodo(0, horario), recurso, "P")
    vincular_professores_fixos(solucao, aulas)
    estados = [registrar("Antes")]
    for codigo in "BCD":
        desalocar(solucao, problema, por_curso[codigo])
    estados.append(registrar("Após remoção"))
    for codigo, horario in zip("BCD", (1, 2, 3), strict=False):
        alocar(solucao, problema, por_curso[codigo], Periodo(0, horario), recurso, "P")
    estados.append(registrar("Após reinserção"))
    assert [s["fo"] for s in estados] == [200, 100, 0], estados
    assert [s["hard_ok"] for s in estados] == [True, False, True]
    assert [s["ausentes"] for s in estados] == [0, 3, 0]
    assert estados[1]["pontuacao_com_pi_1000"] == 3100
    assert all(v.startswith("RF1: Aula não alocada:") for v in estados[1]["violacoes_hard"])
    assert all(s["grade"]["A"] == 1 for s in estados)
    return estados


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    estados = exemplo_validado()
    arquivo_pesos = RAIZ / "config/ufes/pesos_soft.toml"
    registro = {
        "natureza": "Exemplo sintético prescrito, não é um resultado experimental",
        "professores": ["P"], "curriculos": ["K"], "recurso": "R",
        "alunos_por_aula": 20, "capacidade": 30, "pi": 1000,
        "pesos_sha256": hashlib.sha256(arquivo_pesos.read_bytes()).hexdigest(),
        "estados": estados,
    }
    (DESTINO / "exemplo_validado.json").write_text(
        json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    subprocess.run(
        [sys.executable, str(DIAGRAMAS / "gerar.py"), "movimento_alns", "alns_ufes"],
        check=True,
    )
    shutil.copyfile(DIAGRAMAS / "movimento_alns.pdf", DESTINO / "movimento_alns.pdf")
    shutil.copyfile(DIAGRAMAS / "alns_ufes.pdf", DESTINO / "fluxo_alns.pdf")
    print("Exemplo validado e duas figuras exportadas para a pasta de método do artigo.")


if __name__ == "__main__":
    main()
