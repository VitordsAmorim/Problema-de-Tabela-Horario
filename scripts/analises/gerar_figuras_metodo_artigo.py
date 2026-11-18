"""Gera ilustrações próprias; o exemplo sintético é conferido pelo avaliador real.

Executar na raiz com .venv/Scripts/python.exe scripts/analises/gerar_figuras_metodo_artigo.py.
Não lê nem modifica campanhas. As inserções são prescritas para fins didáticos,
não representam uma trajetória observada nem uma execução do operador de reparo.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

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
AZUL, VERDE, CINZA = "#24577b", "#277561", "#edf1f4"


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


def salvar(fig: plt.Figure, nome: str) -> None:
    fig.savefig(DESTINO / nome, bbox_inches="tight", pad_inches=0.06,
                metadata={"Creator": "gerar_figuras_metodo_artigo.py",
                          "CreationDate": None, "ModDate": None})
    plt.close(fig)


def movimento(estados: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(10, 4.0))
    ax.set(xlim=(-0.55, 9.7), ylim=(-2.25, 6.85))
    ax.axis("off")
    for j, estado in enumerate(estados):
        x = 0.65 + j * 3.25
        ax.text(x + 0.65, 6.55, estado["estado"], ha="center", weight="bold", fontsize=12)
        for horario in range(1, 7):
            y = 6 - horario
            letra = next((a for a, h in estado["grade"].items() if h == horario), "")
            cor = AZUL if letra == "A" else (VERDE if letra else CINZA)
            ax.add_patch(Rectangle((x, y), 1.3, 0.88, fc=cor, ec="white"))
            ax.text(x + 0.65, y + 0.44, "A (fixa)" if letra == "A" else letra or "—",
                    ha="center", va="center", color="white" if letra else "#52606a", fontsize=11)
            if j == 0:
                ax.text(x - 0.18, y + 0.44, f"h{horario}", ha="right", va="center", fontsize=10)
        ax.text(x + 0.65, -0.46, f"FO = {estado['fo']:g}", ha="center", weight="bold")
        ax.text(x + 0.65, -1.05, f"Aulas ausentes: {estado['ausentes']}", ha="center", fontsize=10)
        ax.text(x + 0.65, -1.64, "Factível" if estado["hard_ok"] else "Parcial: F = 3.100",
                ha="center", fontsize=10, color=AZUL if estado["hard_ok"] else "#9d401d")
        if j < 2:
            ax.annotate("", xy=(x + 3.12, 3.3), xytext=(x + 1.5, 3.3),
                        arrowprops={"arrowstyle": "->", "color": AZUL, "lw": 1.6})
            ax.text(x + 2.3, 4.02, "Remover\nB, C, D" if j == 0 else "Reinserir\nB, C, D",
                    ha="center", fontsize=10)
    salvar(fig, "movimento_alns.pdf")


def fluxo() -> None:
    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.set(xlim=(-0.2, 10), ylim=(-0.25, 3.6))
    ax.axis("off")

    def caixa(x: float, y: float, texto: str, largura: float = 2.05) -> None:
        ax.add_patch(FancyBboxPatch((x, y), largura, 0.75,
                                   boxstyle="round,pad=0.09", fc=CINZA, ec=AZUL))
        ax.text(x + largura / 2, y + 0.375, texto, ha="center", va="center", fontsize=10)

    def seta(a: tuple, b: tuple) -> None:
        ax.annotate("", xy=b, xytext=a, arrowprops={"arrowstyle": "->", "lw": 1.4,
                                                   "color": AZUL})

    caixa(0, 2.3, "Estado corrente s\nMelhor preservada s*")
    caixa(2.6, 2.3, "Sortear destrutivo\ne reparo")
    caixa(5.2, 2.3, "Copiar s → s'\nDestruir e reparar")
    caixa(7.8, 2.3, "Avaliar candidata\nFO, ausências, rígidas", 2)
    for x in (2.1, 4.7, 7.3):
        seta((x, 2.68), (x + 0.39, 2.68))
    caixa(7.8, 0.25, "Aceitar ou rejeitar\nPreservar melhor s*", 2)
    caixa(4.8, 0.25, "Creditar F(s') aos dois\nAtualizar a cada B", 2.35)
    caixa(1.1, 0.25, "Duas distribuições\ndestruição / reparo", 2.5)
    seta((8.8, 2.18), (8.8, 1.12))
    seta((8.0, 2.18), (6.1, 1.12))
    seta((4.69, 0.62), (3.71, 0.62))
    seta((2.9, 1.12), (3.5, 2.18))
    ax.text(6.15, 1.58, "inclusive se rejeitada", ha="center", fontsize=9)
    ax.plot([8.8, 8.8, 0.5, 0.5], [0.13, -0.13, -0.13, 2.12], color=AZUL, lw=1.1)
    seta((0.5, 2.05), (0.5, 2.18))
    ax.text(0.48, 1.5, "próxima\niteração", ha="center", fontsize=9)
    salvar(fig, "fluxo_alns.pdf")


def main() -> None:
    """Gera ilustrações do método usando um exemplo sintético validado pelo modelo."""
    DESTINO.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "pdf.fonttype": 42})
    estados = exemplo_validado()
    registro = {
        "natureza": "Exemplo sintético prescrito, não é um resultado experimental",
        "professores": ["P"], "curriculos": ["K"], "recurso": "R",
        "alunos_por_aula": 20, "capacidade": 30, "pi": 1000,
        "pesos_sha256": hashlib.sha256((RAIZ / "config/ufes/pesos_soft.toml").read_bytes()).hexdigest(),
        "estados": estados,
    }
    (DESTINO / "exemplo_validado.json").write_text(
        json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    movimento(estados)
    fluxo()
    print("Exemplo validado: FO 200 -> 100 (parcial, F=3100) -> 0; duas figuras geradas.")


if __name__ == "__main__":
    main()
