"""Transcreve a grade e as avaliações do exemplo registrado para o desenho em TikZ."""

import json
from pathlib import Path


REGISTRO = (
    Path(__file__).resolve().parents[1]
    / "Artigo_SBPO2026_LaTeX/figuras/metodo/exemplo_validado.json"
)


def numero_pt(valor: float) -> str:
    return f"{valor:,.0f}".replace(",", ".")


def preparar_dados_movimento(diretorio_temporario: Path) -> None:
    """Cria os comandos de cada estado, lidos por movimento_alns.tex na compilação."""
    registro = json.loads(REGISTRO.read_text(encoding="utf-8"))
    linhas = [r"\def\PenalidadeExemplo{" + numero_pt(registro["pi"]) + "}"]
    for indice, estado in enumerate(registro["estados"]):
        situacao = "Factível" if estado["hard_ok"] else "Parcial"
        argumentos = (
            str(indice), estado["estado"], situacao, numero_pt(estado["fo"]),
            str(estado["ausentes"]), numero_pt(estado["pontuacao_com_pi_1000"]),
        )
        linhas.append(r"\EstadoMovimento" + "".join("{" + item + "}" for item in argumentos))
        por_horario = {horario: aula for aula, horario in estado["grade"].items()}
        for horario in range(1, 7):
            aula = por_horario.get(horario)
            if aula == "A":
                # A#1 é a aula fixa no exemplo prescrito pelo gerador original.
                estilo, rotulo = "fixa", r"\shortstack{A\\[-2pt]{\scriptsize fixa}}"
            elif aula:
                estilo, rotulo = "alocada", aula
            else:
                estilo, rotulo = "vazia", r"\textendash"
            linhas.append(rf"\HorarioMovimento{{{indice}}}{{{horario}}}{{{estilo}}}{{{rotulo}}}")
    (diretorio_temporario / "movimento_alns_dados.tex").write_text(
        "\n".join(linhas) + "\n", encoding="utf-8"
    )
