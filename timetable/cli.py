"""
CLI (Command Line Interface) do projeto de Tabela-Horário.

Este módulo é o ponto de entrada do sistema. Ele é responsável por:
- localizar o diretório raiz do projeto;
- carregar um arquivo de instância no formato CCTT (ITC-2007);
- invocar o parser e construir a instância do problema;
- exibir informações básicas para validação da leitura.

Execução recomendada (a partir da raiz do projeto):
    python -m timetable.cli
"""


from __future__ import annotations

from pathlib import Path

from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.domain.dominio import dominios

from timetable.solution.solucao import Solucao
from timetable.solution.operacoes import alocar

from timetable.parsing.parser_ctt import carregar_ctt

from timetable.constraints.hard_preprocess import construir_cache_hard

from timetable.constraints.hard_checks import violacoes_hard

from timetable.solver.construtivo import construir_solucao_gulosa



def main() -> None:
    """
    Função principal do CLI.

    Localiza o arquivo de instância, realiza a leitura utilizando o parser do formato CCTT e imprime informações
    resumidas da instância carregada. Esta etapa serve como validação inicial da infraestrutura de parsing,
    antes da implementação dos algoritmos de resolução.
    """
    # Diretório raiz do repositório.
    # Como este arquivo está em timetable/cli.py, o root está dois níveis acima.
    raiz = Path(__file__).resolve().parent.parent  # .../Problema-de-Tabela-Horario

    # Caminho para a instância de entrada (dados brutos)
    caminho_instancia = raiz / "data" / "brutos" / "toy_UFES.ctt"

    # Mensagens auxiliares para depuração e validação do caminho
    print("Lendo:", caminho_instancia)
    print("Existe:", caminho_instancia.exists(), "\n")

    # Leitura da instância no formato CCTT
    # Observação: se True, o parser imprime seu próprio debug detalhado.
    problema = carregar_ctt(caminho_instancia, debug=True)


    aulas = expandir_aulas(problema)
    print("\n--- EXPANSÃO DE AULAS ---")
    print("Total de aulas:", len(aulas))
    for a in aulas[:len(aulas)]:
        print(
            f"{a.id_aula} | curso={a.codigo_curso} | prof={a.professores} | "
            f"tipo={a.tipo} | alunos={a.alunos} | currículos={a.curriculos}"
        )


    doms = dominios(problema, aulas)
    print("\n--- DOMÍNIOS ---")
    for a in aulas[:16]:
        op = doms[a.id_aula]
        print(a.id_aula, "->", len(op), "opções")
        if op:
            exemplo = op[0]
            print("   exemplo:", (exemplo.slot.dia, exemplo.slot.periodo), exemplo.recurso.tipo, exemplo.recurso.codigo)




    sol = Solucao()
    # Pré-processa hard constraints
    cache = construir_cache_hard(problema)

    # exemplo: tenta alocar a primeira aula na primeira opção do domínio
    a0 = aulas[0]
    op0 = doms[a0.id_aula][0]
    prof0 = a0.professores[0] # escolhe o primeiro professor apto

    # if pode_alocar(sol, problema, a0, op0.slot, op0.recurso, prof0):
    #     alocar(sol, problema, a0, op0.slot, op0.recurso, prof0)

    # -------------------------------
    # CHECAGEM HARD 
    # -------------------------------
    erros = violacoes_hard(
        sol=sol,
        problema=problema,
        aula=a0,
        slot=op0.slot,
        recurso=op0.recurso,
        professor=prof0,
        cache=cache,
    )

    if erros:
        print("❌ Não pode alocar:")
        for e in erros:
            print(" -", e)

    else:
        print("✅ Pode alocar — realizando alocação...")
        alocar(sol, problema, a0, op0.slot, op0.recurso, prof0)

    print("\nTotal de aulas alocadas:", sol.total_alocadas())
    # print("Alocação da primeira:", sol.obter(a0.id_aula))

    al0 = sol.obter(a0.id_aula)

    if al0 is None:
        print(f"Aula {a0.id_aula} não foi alocada.")
    else:
        print(f"""
        Aula alocada: {a0.id_aula}
        Slot: dia={al0.slot.dia}, período={al0.slot.periodo}
        Recurso: {al0.recurso.tipo} {al0.recurso.codigo} (capacidade={al0.recurso.capacidade})
        Professor: {al0.professor}
        Alunos: {a0.alunos}
        Currículos: {", ".join(a0.curriculos)}
        """)





    
    print("\n--- CONSTRUTIVO GULOSO ---")
    resultado = construir_solucao_gulosa(problema, aulas, doms, debug=True)

    sol = resultado.solucao
    falhas = resultado.falhas

    print("\n--- RESULTADO ---")
    print(f"Total de aulas: {len(aulas)}")
    print(f"Alocadas: {sol.total_alocadas()}")
    print(f"Não alocadas: {len(falhas)}")

    if falhas:
        print("\nExemplos de falhas (até 10):")
        for f in falhas[:10]:
            print(f" - {f.id_aula} | tentativas={f.tentativas} | motivo={f.motivo_exemplo}")


    



if __name__ == "__main__":
    # Permite a execução direta do módulo quando chamado via:
    # python -m timetable.cli
    main()
