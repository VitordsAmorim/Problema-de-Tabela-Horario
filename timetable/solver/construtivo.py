from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.solucao import Solucao
from timetable.solution.operacoes import alocar
from timetable.domain.dominio import OpcaoAlocacao
from timetable.constraints.hard_preprocess import construir_cache_hard, HardCache
from timetable.constraints.hard_checks import violacoes_hard


@dataclass
class FalhaAlocacao:
    """
    Representar o registro de falha de alocação de uma aula no construtivo.

    Estrutura conceitual (equivalente a uma `struct` em C):

        FalhaAlocacao {
            id_aula        : str
            tentativas     : int
            motivo_exemplo : Optional[str]
        }

    Esta estrutura registra a quantidade de tentativas realizadas para alocar uma
    determinada aula e um motivo exemplificativo (normalmente a primeira violação
    HARD encontrada) para auxiliar diagnóstico.

    Attributes:
        id_aula:
            Identificador da aula não alocada.
        tentativas:
            Quantidade de candidatos testados para a aula.
        motivo_exemplo:
            Exemplo de motivo que impediu a alocação (primeira violação registrada),
            ou None quando não foi possível determinar um motivo.
    """

    id_aula: str
    tentativas: int
    motivo_exemplo: Optional[str] = None


@dataclass
class ResultadoConstrutivo:
    """
    Representar o resultado consolidado da execução do construtivo.

    Estrutura conceitual (equivalente a uma `struct` em C):

        ResultadoConstrutivo {
            solucao : Solucao
            falhas  : List[FalhaAlocacao]
        }

    Attributes:
        solucao:
            Solução construída (possivelmente parcial).
        falhas:
            Lista de falhas de alocação para as aulas que não puderam ser inseridas.
    """

    solucao: Solucao
    falhas: List[FalhaAlocacao]


def _ordenar_aulas_mrv(
    aulas: List[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
) -> List[Aula]:
    """
    Ordenar aulas por MRV (Minimum Remaining Values).

    A heurística MRV prioriza a alocação das aulas com menor quantidade de opções
    de domínio, reduzindo a chance de “congelar” o construtivo mais adiante.

    Critério de ordenação (em ordem de prioridade):
        1) Menor tamanho do domínio (menos opções primeiro);
        2) Maior número de currículos (maior potencial de conflito);
        3) Maior número de alunos (potencialmente mais restrição por capacidade).

    Args:
        aulas:
            Lista de aulas a ordenar.
        doms:
            Dicionário `{id_aula: List[OpcaoAlocacao]}` contendo o domínio de cada aula.

    Returns:
        Nova lista de aulas ordenada segundo a heurística MRV.
    """
    return sorted(
        aulas,
        key=lambda a: (len(doms.get(a.id_aula, [])), -len(a.curriculos), -a.alunos),
    )


def _intervalo_turno_curriculo(
    problema: Problema,
    cod_curriculo: str,
) -> Optional[Tuple[int, int]]:
    """
    Obter o intervalo de períodos associado ao turno de um currículo.

    A função retorna o intervalo (periodo_inicio, periodo_fim) definido para o turno
    ao qual o currículo pertence. Caso a instância não forneça as informações
    necessárias, retorna None.

    Args:
        problema:
            Instância do problema, contendo mapeamentos de currículos e turnos.
        cod_curriculo:
            Código do currículo para o qual o intervalo será consultado.

    Returns:
        Tupla `(inicio, fim)` representando os limites do turno em termos de período,
        ou None quando as informações não estão disponíveis.
    """
    cur = problema.curriculos.get(cod_curriculo)
    if cur is None:
        return None

    turno_nome = cur.turno
    turno = problema.turnos.get(turno_nome)
    if turno is None:
        return None

    return (turno.periodo_inicio, turno.periodo_fim)


def _slot_respeita_turnos(problema: Problema, aula: Aula, periodo: int) -> bool:
    """
    Verificar compatibilidade de um período com os turnos dos currículos da aula.

    A verificação segue a lógica da regra RFt7 (turno por currículo), porém nesta
    implementação a regra é tratada como critério heurístico (preferência), e não
    como restrição HARD.

    Regras:
        - Se a aula não possui currículos associados, retorna True.
        - Para cada currículo, se não houver informações do currículo/turno, não impõe
          restrição (considera True para aquele currículo).
        - Se houver intervalo de turno, o período deve pertencer a [inicio, fim].
          Caso contrário, retorna False.

    Args:
        problema:
            Instância do problema contendo currículos e turnos.
        aula:
            Aula a ser considerada (fornece os currículos associados).
        periodo:
            Período do slot sendo avaliado.

    Returns:
        True se o período for compatível com todos os turnos aplicáveis; False caso contrário.
    """
    if not aula.curriculos:
        return True

    for cod_cur in aula.curriculos:
        intervalo = _intervalo_turno_curriculo(problema, cod_cur)
        if intervalo is None:
            continue
        ini, fim = intervalo
        if not (ini <= periodo <= fim):
            return False

    return True


def _candidatos_ordenados(
    problema: Problema,
    aula: Aula,
    opcoes: List[OpcaoAlocacao],
) -> List[Tuple[OpcaoAlocacao, str]]:
    """
    Expandir e ordenar candidatos no nível (opção de alocação, professor).

    O domínio calculado anteriormente fornece opções do tipo (slot, recurso).
    Entretanto, a tentativa de alocação precisa considerar também a escolha de professor
    (quando a aula possui múltiplos docentes possíveis).

    Esta função:
        1) Expande o conjunto de `opcoes` para candidatos (opcao, professor);
        2) Ordena os candidatos priorizando aqueles com maior chance de serem viáveis
           e com comportamento determinístico.

    Critério de ordenação (em ordem de prioridade):
        1) Candidatos que respeitam RFt7 (turno) vêm primeiro (preferência heurística);
        2) Menor período (para previsibilidade);
        3) Menor dia (para previsibilidade);
        4) Ordem estável por professor.

    Args:
        problema:
            Instância do problema, necessária para avaliar turnos por currículo.
        aula:
            Aula em processamento (fornece professores e currículos).
        opcoes:
            Lista de opções (slot, recurso) admissíveis para a aula.

    Returns:
        Lista de candidatos, cada um no formato `(OpcaoAlocacao, professor)`,
        ordenada de acordo com as prioridades descritas.
    """
    candidatos: List[Tuple[OpcaoAlocacao, str]] = []
    for op in opcoes:
        for prof in aula.professores:
            candidatos.append((op, prof))

    def chave(cand: Tuple[OpcaoAlocacao, str]) -> Tuple[int, int, int, str]:
        op, prof = cand
        ok_turno = _slot_respeita_turnos(problema, aula, op.slot.periodo)
        return (0 if ok_turno else 1, op.slot.periodo, op.slot.dia, prof)

    candidatos.sort(key=chave)
    return candidatos


def construir_solucao_gulosa(
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    *,
    cache: Optional[HardCache] = None,
    debug: bool = False,
    checar_regras_de_dominio: bool = True,
) -> ResultadoConstrutivo:
    """
    Construir uma solução inicial por meio de um construtivo guloso (greedy).

    O construtivo busca alocar as aulas incrementalmente, escolhendo para cada aula
    o primeiro candidato viável segundo uma ordenação heurística, validando as
    restrições HARD via `violacoes_hard`.

    Estratégias incorporadas:
        - MRV (Minimum Remaining Values): aloca primeiro aulas com menor domínio;
        - Expansão de candidatos para (opção, professor);
        - Ordenação de candidatos com preferência por slots compatíveis com turnos
          (RFt7 tratada como heurística);
        - Validação de admissibilidade por checagens HARD.

    Args:
        problema:
            Instância do problema.
        aulas:
            Lista de aulas (entidades elementares) a serem alocadas.
        doms:
            Domínios por aula no formato `{id_aula: List[OpcaoAlocacao]}`.
        cache:
            Cache de estruturas auxiliares para checagens HARD. Caso não seja
            fornecido, é construído internamente a partir de `problema`.
        debug:
            Se True, imprime logs de alocação e falhas para inspeção.
        checar_regras_de_dominio:
            Se True, revalida regras que usualmente já foram tratadas no domínio
            durante as checagens HARD. É útil para depuração e consistência.

    Returns:
        `ResultadoConstrutivo` contendo:
            - a solução construída (possivelmente parcial);
            - a lista de aulas que não puderam ser alocadas, com informações
              resumidas de falha.

    Notes:
        - O método não executa backtracking: uma decisão tomada não é revisitada.
          Portanto, o resultado pode ser parcial mesmo quando existe solução viável.
        - A qualidade da solução depende fortemente das heurísticas de ordenação
          e da ordem de varredura dos candidatos.
    """
    sol = Solucao()
    if cache is None:
        cache = construir_cache_hard(problema)

    aulas_ord = _ordenar_aulas_mrv(aulas, doms)
    falhas: List[FalhaAlocacao] = []

    # Larguras para logs alinhados quando debug=True
    W_AULA = 9
    W_SLOT = 7
    W_RECUR = 9
    W_CAP = 7
    W_PROF = 12

    for aula in aulas_ord:
        opcoes = doms.get(aula.id_aula, [])
        if not opcoes:
            falhas.append(
                FalhaAlocacao(
                    aula.id_aula,
                    tentativas=0,
                    motivo_exemplo="Domínio vazio",
                )
            )
            continue

        candidatos = _candidatos_ordenados(problema, aula, opcoes)

        alocou = False
        tentativas = 0
        primeiro_motivo: Optional[str] = None

        for op, prof in candidatos:
            tentativas += 1

            erros = violacoes_hard(
                sol=sol,
                problema=problema,
                aula=aula,
                slot=op.slot,
                recurso=op.recurso,
                professor=prof,
                cache=cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
            )

            if not erros:
                alocar(sol, problema, aula, op.slot, op.recurso, prof)
                alocou = True

                if debug:
                    print(
                        f"{aula.id_aula:<{W_AULA}} -> "
                        f"{f'({op.slot.dia},{op.slot.periodo})':<{W_SLOT}} "
                        f"{f'{op.recurso.tipo}={op.recurso.codigo}':<{W_RECUR}} "
                        f"{f'cap={op.recurso.capacidade}':<{W_CAP}} "
                        f"{f'prof={prof}':<{W_PROF}}"
                    )
                break
            else:
                if primeiro_motivo is None:
                    primeiro_motivo = erros[0]

        if not alocou:
            falhas.append(
                FalhaAlocacao(
                    id_aula=aula.id_aula,
                    tentativas=tentativas,
                    motivo_exemplo=primeiro_motivo,
                )
            )
            if debug:
                print(
                    f"Falhou {aula.id_aula} | tentativas={tentativas} | motivo={primeiro_motivo}"
                )

    return ResultadoConstrutivo(solucao=sol, falhas=falhas)
