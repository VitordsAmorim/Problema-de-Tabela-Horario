"""
timetable.utils.solution_writer
================================

Salva uma solução construtiva em formato texto compatível com o projeto
C++ (construtor_ic), para facilitar comparação direta entre os dois projetos.

Formato do arquivo gerado:
    FO: <valor>

    <codigo_curso> <dia> <horario> <sala>
    <codigo_curso> <dia> <horario> <sala>
    ...

Exemplo (equivalente ao saida_melhor_ts.txt do C++):
    FO: 3020

    CALCA 0 2 S9
    CALCA 2 2 S9
    CALCC 1 3 S9
    ...
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Dict, List

if TYPE_CHECKING:
    from timetable.models.aula import Aula
    from timetable.solution.solucao import Solucao


def salvar_solucao_txt(
    sol: "Solucao",
    aula_por_id: Dict[str, "Aula"],
    fo: float,
    nome_construtivo: str,
    nome_instancia: str,
    dir_saida: Path,
) -> Path:
    """
    Salva a solução em arquivo texto no formato do construtor_ic (C++).

    Parâmetros
    ----------
    sol:
        Solução a ser exportada.
    aula_por_id:
        Dicionário {id_aula -> Aula}, usado para obter o código da disciplina.
    fo:
        Valor da função objetivo da solução.
    nome_construtivo:
        Nome do construtivo que gerou a solução (ex: "fo_gulosa_cpp").
        Usado para compor o nome do arquivo: saida_melhor_{nome_construtivo}.txt
    nome_instancia:
        Nome da instância sem extensão (ex: "ALG_20232").
        Usado para criar/encontrar o subdiretório de saída.
    dir_saida:
        Diretório raiz de saída (ex: data/saidas_construtivo).
        O arquivo será criado em dir_saida/{nome_instancia}/.

    Retorna
    -------
    Path
        Caminho absoluto do arquivo gerado.
    """
    pasta = dir_saida / nome_instancia
    pasta.mkdir(parents=True, exist_ok=True)

    nome_arquivo = f"saida_melhor_{nome_construtivo}.txt"
    caminho = pasta / nome_arquivo

    # FO: inteiro se sem casas decimais, float com 4 casas caso contrário
    fo_str = str(int(fo)) if fo == int(fo) else f"{fo:.4f}"

    linhas: List[str] = [f"FO: {fo_str}", ""]

    for id_aula, al in sorted(sol.alocacoes.items()):
        aula = aula_por_id.get(id_aula)
        if aula is None:
            continue
        linhas.append(
            f"{aula.codigo_curso} {al.periodo.dia} {al.periodo.horario} {al.recurso.codigo}"
        )

    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return caminho
