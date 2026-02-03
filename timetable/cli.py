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


def _imprimir_sanity_check(problema, max_itens: int = 10) -> None:
    """
    Imprime uma checagem mais detalhada (sanity check).

    Útil para inspecionar rapidamente se os objetos estão coerentes:
    - ids de cursos
    - capacidades de salas e labs
    - turnos
    - currículos
    - amostras de aulas fixas e indisponibilidades
    """
    # print("\n--- SANITY CHECK ---")
    # print("Cursos:", sorted(problema.cursos.keys()))
    # print("Salas:", {k: v.capacidade for k, v in problema.salas.items()})
    # print("Labs:", {k: v.capacidade for k, v in problema.laboratorios.items()})
    # print("Turnos:", {k: (v.periodo_inicio, v.periodo_fim) for k, v in problema.turnos.items()})
    # print("Currículos:", {k: (v.turno, v.codigos_cursos) for k, v in problema.curriculos.items()})
    # print(f"Aulas fixas (primeiras {max_itens}):", problema.aulas_fixas[:max_itens])
    # print(f"Indisp. (primeiras {max_itens}):", problema.indisponibilidades[:max_itens])
    # print("Pesos:", problema.pesos)


def main() -> None:
    """
    Função principal do CLI.

    Localiza o arquivo de instância, realiza a leitura utilizando o parser do formato CCTT e imprime informações
    resumidas da instância carregada. Esta etapa serve como validação inicial da infraestrutura de parsing,
    antes da implementação dos algoritmos de resolução.
    """

    # Controle simples do nível de saída no terminal:
    # - VERBOSO=False -> imprime só resumo (recomendado para uso normal)
    # - VERBOSO=True  -> imprime também sanity check e debug do parser
    VERBOSO = True

    # Diretório raiz do repositório.
    # Como este arquivo está em timetable/cli.py, o root está dois níveis acima.
    raiz = Path(__file__).resolve().parent.parent  # .../Problema-de-Tabela-Horario

    # Caminho para a instância de entrada (dados brutos)
    caminho_instancia = raiz / "data" / "brutos" / "toy_UFES.ctt"

    # Mensagens auxiliares para depuração e validação do caminho
    print("Lendo:", caminho_instancia)
    print("Existe:", caminho_instancia.exists(), "\n")

    # Leitura da instância no formato CCTT
    # Observação: se VERBOSO=True, o parser imprime seu próprio debug detalhado.
    problema = carregar_ctt(caminho_instancia, debug=VERBOSO)

    # Sempre imprime o resumo (curto)
    _imprimir_resumo(problema)

    # Só imprime detalhamento adicional quando VERBOSO=True
    if VERBOSO:
        _imprimir_sanity_check(problema)


if __name__ == "__main__":
    # Permite a execução direta do módulo quando chamado via:
    # python -m timetable.cli
    main()
