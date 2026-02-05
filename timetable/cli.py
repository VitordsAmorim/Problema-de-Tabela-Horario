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

from timetable.expansion.expandir_aulas import expandir_aulas
from pathlib import Path
from timetable.domain.dominio import dominios

from timetable.solution.solucao import Solucao
from timetable.solution.operacoes import pode_alocar, alocar

# Você pode importar pelo alias (compatibilidade) OU pelo nome novo.
# Mantendo o alias, o CLI não quebra se você ainda tiver referências antigas.
from timetable.parsing.parser_ctt import carregar_ctt


def _imprimir_resumo(problema) -> None:
    """
    Imprime um resumo curto da instância carregada.

    A ideia é dar uma validação inicial do parsing sem poluir o terminal.
    """
    # print(f"Instância: {problema.nome}")
    # print(f"Dias={problema.dias}, períodos/dia={problema.periodos_por_dia}, total de períodos={problema.total_periodos}")
    # print(f"Cursos={len(problema.cursos)}, Salas={len(problema.salas)}, Labs={len(problema.laboratorios)}")
    # print(f"Turnos={len(problema.turnos)}, Currículos={len(problema.curriculos)}")
    # print(f"Aulas fixas={len(problema.aulas_fixas)}, Indisponibilidades={len(problema.indisponibilidades)}")
    # print(f"Pesos={len(problema.pesos)} -> {problema.pesos}")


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

    # Sempre imprime o resumo (curto)
    _imprimir_resumo(problema)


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

    # exemplo: tenta alocar a primeira aula na primeira opção do domínio
    a0 = aulas[0]
    op0 = doms[a0.id_aula][0]

    # escolhe o primeiro professor apto
    prof0 = a0.professores[0]

    if pode_alocar(sol, problema, a0, op0.slot, op0.recurso, prof0):
        alocar(sol, problema, a0, op0.slot, op0.recurso, prof0)

    print("Total alocadas:", sol.total_alocadas())
    print("Alocação da primeira:", sol.obter(a0.id_aula))

    



if __name__ == "__main__":
    # Permite a execução direta do módulo quando chamado via:
    # python -m timetable.cli
    main()
