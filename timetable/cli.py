"""
CLI (Command Line Interface) do projeto de Tabela-Horário.

Este módulo é o ponto de entrada do sistema. Ele é responsável por:
- localizar o diretório raiz do projeto;
- carregar um arquivo de instância no formato CCTT (ITC-2007);
- expandir cursos em aulas individuais;
- construir o domínio (slot, recurso) por aula;
- executar um construtivo guloso respeitando restrições HARD;
- exibir um resumo do resultado (alocadas / não alocadas).

Execução recomendada (a partir da raiz do projeto):
    python -m timetable.cli
"""


from __future__ import annotations

from pathlib import Path

from timetable.parsing.parser_ctt import carregar_ctt
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.domain.dominio import dominios
from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.solver.construtivo import construir_solucao_gulosa


# from timetable.solution.solucao import Solucao
# from timetable.solution.operacoes import alocar
# from timetable.constraints.hard_checks import violacoes_hard

from timetable.visualization.grade import construir_grade_recurso
from timetable.visualization.export_pdf import salvar_grade_pdf



def main() -> None:
    """
    Executa o pipeline principal:
      parse -> expandir -> domínio -> cache hard -> construtivo -> resumo
    """
    # Raiz do repositório (arquivo está em timetable/cli.py)
    raiz = Path(__file__).resolve().parent.parent

    # Caminho para a instância de entrada
    caminho_instancia = raiz / "data" / "brutos" / "toy_UFES.ctt"

    print("Lendo:", caminho_instancia)
    print("Existe:", caminho_instancia.exists(), "\n")

    # 1) Parse
    problema = carregar_ctt(caminho_instancia, debug=True)

    # 2) Expansão de aulas
    aulas = expandir_aulas(problema)
    print("\n--- EXPANSÃO DE AULAS ---")
    print("Total de aulas:", len(aulas))
    for a in aulas[:len(aulas)]:
        print(
            f"{a.id_aula} | curso={a.codigo_curso} | prof={a.professores} | "
            f"tipo={a.tipo} | alunos={a.alunos} | currículos={a.curriculos}"
        )

    # 3) Domínios
    doms = dominios(problema, aulas)
    print("\n--- DOMÍNIOS ---")
    for a in aulas[:16]:
        opcoes = doms[a.id_aula]
        print(a.id_aula, "->", len(opcoes), "opções")
        if opcoes:
            exemplo = opcoes[0]
            print("   exemplo:", (exemplo.slot.dia, exemplo.slot.periodo), exemplo.recurso.tipo, exemplo.recurso.codigo)

    # 4) Cache HARD (construir uma vez e reutilizar)
    cache = construir_cache_hard(problema)

    # 5) Construtivo guloso
    print("\n--- CONSTRUTIVO GULOSO ---")
    resultado = construir_solucao_gulosa(
        problema,
        aulas,
        doms,
        cache=cache,
        debug=True,
        checar_regras_de_dominio=True,
    )

    sol = resultado.solucao
    falhas = resultado.falhas

    # 6) Resumo
    print("\n--- RESULTADO ---")
    print(f"Total de aulas: {len(aulas)}")
    print(f"Alocadas: {sol.total_alocadas()}")
    print(f"Não alocadas: {len(falhas)}")

    if falhas:
        print("\nExemplos de falhas (até 10):")
        for f in falhas[:10]:
            print(f" - {f.id_aula} | tentativas={f.tentativas} | motivo={f.motivo_exemplo}")



    print("\n--- EXPORTANDO GRADES ---")
    dir_pdf = raiz / "outputs" / "grades_pdf"
    dir_pdf.mkdir(parents=True, exist_ok=True)
    print("PDFs serão salvos em:", dir_pdf)
    prof_por_aula = {id_aula: al.professor for id_aula, al in sol.alocacoes.items()}


    for cod in problema.salas:
        df = construir_grade_recurso(
            sol,
            cod,
            problema.dias,
            problema.periodos_por_dia,
        )

        salvar_grade_pdf(
            df,
            titulo=f"Grade Sala {cod}",
            caminho_pdf=str(dir_pdf / f"grade_{cod}.pdf"),
            professor_por_aula=prof_por_aula,
        )

    for cod in problema.laboratorios:
        df = construir_grade_recurso(
            sol,
            cod,
            problema.dias,
            problema.periodos_por_dia,
        )

        salvar_grade_pdf(
            df,
            titulo=f"Grade Lab {cod}",
            caminho_pdf=str(dir_pdf / f"grade_{cod}.pdf"),
            professor_por_aula=prof_por_aula,
        )


if __name__ == "__main__":
    # Permite a execução direta do módulo quando chamado via:
    # python -m timetable.cli
    main()
