"""
timetable.utils.instance_readme
================================

Gera um arquivo ``00_README.md`` na pasta de uma instancia, com um resumo
visual dos resultados: vencedor, ranking dos construtivos na variante de
referencia e descricao dos arquivos da pasta.

O prefixo ``00_`` garante que o README apareca no topo da listagem de
arquivos, antes dos XLSX e PDFs (que usam prefixos ``01_`` a ``06_``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

DESC_VARIANTES: Dict[str, str] = {
    "periodos_vagos": (
        "Períodos vagos entre aulas do professor: soma dos períodos vazios internos "
        "por professor/dia, inclusive entre turnos. Zero/uma aula custa zero."
    ),
    "v1": (
        "Gaps Internos, penaliza o espaco ocioso entre a primeira e a "
        "ultima aula do professor em cada dia. "
        "Formula: (periodo_max - periodo_min) - (n_aulas - 1)."
    ),
    "v2": (
        "Aulas Isoladas (todos os dias), uma aula e isolada quando nao ha "
        "outra aula do mesmo professor em p-1 ou p+1. "
        "Inclui dias com apenas uma aula. Cada isolada vale 1 ponto."
    ),
    "v3": (
        "Aulas Isoladas com isencao para dia unico, mesmo criterio da V2, "
        "mas dias em que o professor tem exatamente uma aula sao isentos."
    ),
}

DESC_CONSTRUTIVOS: Dict[str, str] = {
    "guloso_restricao_mrv_lcv": "Guloso orientado por restrição (MRV + LCV determinístico)",
    "aleatorio": "MRV + seleção aleatória",
    "fo_gulosa_cpp": "MRV + menor ΔFO (equiv. C++)",
    "fo_elite": "MRV + top-N% pela FO (elite)",
    # Apelido legado
    "guloso": "Guloso orientado por restrição (MRV + LCV determinístico)",
}


def _fmt_fo(v: float) -> str:
    return f"{v:.4f}"


def _fmt_tempo(v: float | None) -> str:
    if v is None:
        return "-"
    return f"{v:.3f}"


def escrever_readme_instancia(
    *,
    caminho_saida: Path,
    nome_instancia: str,
    run_id: str,
    seed: int,
    total_aulas: int,
    variante_ref: str,
    melhor_nome: str,
    resultados_construtivos: Dict[str, Dict[str, Any]],
    tempos_por_construtivo: Dict[str, float | None],
) -> Path:
    """
    Escreve ``caminho_saida`` (tipicamente ``<dir_instancia>/00_README.md``).

    Parametros
    ----------
    resultados_construtivos:
        Dict no formato ``{nome_c: {"sol": ..., "res": ...,
        "alocadas": int, "nao_alocadas": int, "falhas": [...]}}``,
        referente a `variante_ref`.
    tempos_por_construtivo:
        Dict ``{nome_c: tempo_em_segundos | None}`` para a `variante_ref`.
    """
    melhor_info = resultados_construtivos[melhor_nome]
    melhor_res = melhor_info["res"]

    # Ranking: hard_ok primeiro, depois menor FO
    ranking = sorted(
        resultados_construtivos.items(),
        key=lambda kv: (not kv[1]["res"].hard_ok, kv[1]["res"].objetivo),
    )

    desc_variante = DESC_VARIANTES.get(variante_ref, "(variante sem descricao registrada)")

    linhas: list[str] = []
    linhas.append(f"# Instância: {nome_instancia}")
    linhas.append("")
    linhas.append(
        f"**Melhor construtivo:** `{melhor_nome}` · "
        f"**FO:** {_fmt_fo(melhor_res.objetivo)} · "
        f"**Hard OK:** {'✓' if melhor_res.hard_ok else '✗'}"
    )
    linhas.append(
        f"**Alocadas:** {melhor_info['alocadas']}/{total_aulas} · "
        f"**Variante:** {variante_ref.upper()}"
    )
    linhas.append(f"**Run:** {run_id} · **Seed:** {seed}")
    linhas.append("")
    linhas.append(f"> **Variante {variante_ref.upper()}**, {desc_variante}")
    linhas.append("")
    linhas.append(f"## Construtivos executados (variante {variante_ref})")
    linhas.append("")
    linhas.append(
        "| Rank | Construtivo     | Descrição                       |       FO | Hard OK | Alocadas | Não Aloc. | Tempo (s) |"
    )
    linhas.append(
        "|-----:|-----------------|---------------------------------|---------:|:-------:|---------:|----------:|----------:|"
    )

    for rank, (nome_c, info) in enumerate(ranking, start=1):
        res = info["res"]
        marca = " ◀" if nome_c == melhor_nome else ""
        nome_col = f"{nome_c}{marca}"
        linhas.append(
            f"| {rank:>4} "
            f"| {nome_col:<15} "
            f"| {DESC_CONSTRUTIVOS.get(nome_c, '-'):<31} "
            f"| {_fmt_fo(res.objetivo):>8} "
            f"| {('✓' if res.hard_ok else '✗'):^7} "
            f"| {info['alocadas']:>8} "
            f"| {info['nao_alocadas']:>9} "
            f"| {_fmt_tempo(tempos_por_construtivo.get(nome_c)):>9} |"
        )

    linhas.append("")
    linhas.append("## Arquivos desta pasta")
    linhas.append("")
    linhas.append(
        "- `01_horarios.xlsx`: grades visuais (Salas / Currículos / Professores) + aba **Análise FO**"
    )
    linhas.append("- `03_analise_fo.pdf`, análise da função objetivo em PDF")
    linhas.append("- `04_horarios_por_sala.pdf`, grade por sala/laboratório")
    linhas.append("- `05_grades_curriculos.pdf`, grade por currículo")
    linhas.append("- `06_grades_professores.pdf`, grade por professor")
    linhas.append("")

    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    caminho_saida.write_text("\n".join(linhas), encoding="utf-8")
    return caminho_saida
