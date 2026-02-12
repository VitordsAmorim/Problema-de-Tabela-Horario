from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.domain.slots import Slot, gerar_slots, chave_slot
from timetable.domain.recursos import Recurso, recursos_eligiveis


@dataclass(frozen=True)
class OpcaoAlocacao:
    """
    Representar uma opção de alocação para uma aula.

    Estrutura conceitual (equivalente a uma `struct` em C):

        OpcaoAlocacao {
            slot   : Slot
            recurso: Recurso
        }

    Uma opção de alocação é uma combinação (slot, recurso) considerada
    admissível para uma aula, após a aplicação das regras de domínio.

    No modelo adotado, o conjunto de opções por aula define o espaço de
    busca inicial do problema. Restrições que dependem de interação entre múltiplas aulas (por exemplo, conflitos simultâneos) não são tratadas aqui, ficando sob responsabilidade do solver/checagens de solução.

    Attributes:
        slot:
            Slot de tempo candidato para alocação.
        recurso:
            Recurso físico candidato para alocação.
    """

    slot: Slot
    recurso: Recurso


def _mapa_aulas_fixas_por_aula(problema: Problema) -> Dict[str, Slot]:
    """
    Construir um mapeamento de aulas fixas no nível de aula (id_aula -> Slot).

    A instância pode especificar aulas fixas no nível de curso. Entretanto, como o modelo interno trabalha com aulas expandidas (Curso#1, Curso#2, ...), é necessário transformar as entradas fixas em um mapeamento diretamente endereçável por `id_aula`.

    Regra de associação adotada:
        - Agrupa-se as fixas por código de curso, preservando a ordem de leitura.
        - A primeira fixa do curso é associada a `Curso#1`, a segunda a `Curso#2`,e assim por diante.
        - Se um curso possuir mais entradas de fixas do que o número total de aulas declarado para o curso, a instância é considerada inconsistente.

    Args:
        problema:
            Instância do problema contendo cursos e a lista de aulas fixas.

    Returns:
        Dicionário no formato `{id_aula: Slot}`, contendo as fixações
        aplicáveis às aulas expandidas.

    Raises:
        ValueError:
            Se houver referência a curso inexistente em `problema.aulas_fixas`
            ou se a quantidade de fixas exceder o número de aulas do curso.
    """
    por_curso: Dict[str, List[Slot]] = {}
    for af in problema.aulas_fixas:
        por_curso.setdefault(af.codigo_curso, []).append(Slot(af.dia, af.periodo))

    fixas_por_aula: Dict[str, Slot] = {}
    for cod_curso, slots in por_curso.items():
        if cod_curso not in problema.cursos:
            raise ValueError(f"AULAS_FIXAS referencia curso inexistente: {cod_curso!r}")

        total_aulas = problema.cursos[cod_curso].aulas
        if len(slots) > total_aulas:
            raise ValueError(
                f"Curso {cod_curso!r} tem {total_aulas} aulas, mas {len(slots)} aulas fixas."
            )

        for idx, slot in enumerate(slots, start=1):
            id_aula = f"{cod_curso}#{idx}"
            fixas_por_aula[id_aula] = slot

    return fixas_por_aula


def _mapa_aulas_fixas(problema: Problema) -> Dict[str, Slot]:
    """
    Construir um mapeamento de aulas fixas no nível de curso (codigo_curso -> Slot).

    Esta função preserva uma visão agregada (por curso) e mantém apenas os casos
    em que existe exatamente uma fixa para o curso. Cursos com múltiplas fixas
    não são representados aqui, pois a decisão correta depende do nível de aula
    (Curso#1, Curso#2, ...), tratado em `_mapa_aulas_fixas_por_aula`.

    Args:
        problema:
            Instância do problema contendo a lista de aulas fixas.

    Returns:
        Dicionário `{codigo_curso: Slot}` apenas para cursos com uma única
        aula fixa registrada.
    """
    por_curso: Dict[str, List[Slot]] = {}
    for af in problema.aulas_fixas:
        por_curso.setdefault(af.codigo_curso, []).append(Slot(af.dia, af.periodo))

    fixas_unicas: Dict[str, Slot] = {}
    for cod, slots in por_curso.items():
        if len(slots) == 1:
            fixas_unicas[cod] = slots[0]
    return fixas_unicas


def _set_indisponibilidades(problema: Problema) -> Set[Tuple[str, Tuple[int, int]]]:
    """
    Construir o conjunto de indisponibilidades no nível de curso e slot.

    A estrutura retornada tem o formato:

        (codigo_curso, (dia, periodo))

    Isso permite consulta O(1) durante o filtro de slots do domínio.

    Args:
        problema:
            Instância do problema contendo as indisponibilidades.

    Returns:
        Conjunto de pares `(codigo_curso, (dia, periodo))` que indicam slots
        indisponíveis para aulas daquele curso.
    """
    s: Set[Tuple[str, Tuple[int, int]]] = set()
    for ind in problema.indisponibilidades:
        s.add((ind.codigo_curso, (ind.dia, ind.periodo)))
    return s

def _slot_respeita_turno(problema: Problema, aula: Aula, slot: Slot) -> bool:
    """
    Regra HARD de turno para o domínio:
      - se aula.turnos_curriculos == [], não restringe (qualquer turno)
      - caso contrário, slot.periodo deve pertencer a pelo menos um dos turnos listados
    """
    if not aula.turnos_curriculos:
        return True

    for nome_turno in aula.turnos_curriculos:
        t = problema.turnos.get(nome_turno)
        if t is None:
            # isso idealmente não acontece se parser/expansão validarem,
            # mas deixo seguro
            continue
        if t.periodo_inicio <= slot.periodo <= t.periodo_fim:
            return True

    return False

def dominio_por_aula(problema: Problema, aula: Aula) -> List[OpcaoAlocacao]:
    """
    Calcular o domínio de alocação para uma única aula.

    O domínio de uma aula é o conjunto de opções (slot, recurso) admissíveis
    após a aplicação de regras locais, ou seja, regras que não dependem de
    interação com outras aulas.

    Regras consideradas nesta função:
        0) Turno HARD da aula (quando turnos_curriculos não é vazio)
        1) Compatibilidade de recurso:
           - tipo da aula (sala vs laboratório);
           - capacidade do recurso (`capacidade >= aula.alunos`).
        2) Indisponibilidade do curso:
           - remove slots marcados como indisponíveis para o curso.
        3) Fixação de aula (quando aplicável):
           - se a aula possuir slot fixo (no nível `id_aula`), restringe o domínio
             exclusivamente a esse slot, desde que ele não tenha sido removido
             por indisponibilidade.

    Args:
        problema:
            Instância do problema com a descrição completa de dias, períodos,
            recursos e restrições locais (indisponibilidades, fixas).
        aula:
            Aula para a qual o domínio será calculado.

    Returns:
        Lista de `OpcaoAlocacao` admissíveis para a aula. Pode ser vazia quando:
            - não há recursos elegíveis por tipo/capacidade; ou
            - todos os slots possíveis são removidos por indisponibilidade/fixação.

    Notes:
        - Restrições dependentes de solução (por exemplo, dois eventos no mesmo
          recurso no mesmo slot, ou conflitos de professor/currículo entre aulas)
          não são verificadas aqui. Essas restrições devem ser tratadas no solver
          ou em checagens sobre a solução construída.
        - As estruturas de indisponibilidades e fixações são reconstruídas a cada
          chamada. Para uso intensivo (como em heurísticas), recomenda-se cache
          (por exemplo, via `hard_preprocess`).
    """
    indisp = _set_indisponibilidades(problema)
    fixas_por_aula = _mapa_aulas_fixas_por_aula(problema)

    recursos = recursos_eligiveis(problema, aula)
    if not recursos:
        return []

    slots_possiveis: List[Slot] = []
    for slot in gerar_slots(problema):
        # 0) Turno HARD
        if not _slot_respeita_turno(problema, aula, slot):
            continue

        # 1) Indisponibilidade do curso
        if (aula.codigo_curso, chave_slot(slot)) in indisp:
            continue

        slots_possiveis.append(slot)

    if aula.id_aula in fixas_por_aula:
        slot_fixo = fixas_por_aula[aula.id_aula]
        if slot_fixo not in slots_possiveis:
            return []
        slots_possiveis = [slot_fixo]

    opcoes: List[OpcaoAlocacao] = []
    for slot in slots_possiveis:
        for r in recursos:
            opcoes.append(OpcaoAlocacao(slot=slot, recurso=r))

    return opcoes


def dominios(problema: Problema, aulas: List[Aula]) -> Dict[str, List[OpcaoAlocacao]]:
    """
    Calcular o domínio de alocação para todas as aulas.

    Args:
        problema:
            Instância do problema com a descrição completa do horizonte e recursos.
        aulas:
            Lista de aulas para as quais o domínio será calculado.

    Returns:
        Dicionário no formato `{id_aula: List[OpcaoAlocacao]}`.
        Cada chave é o identificador da aula e o valor é a lista de opções
        admissíveis (slot, recurso) para aquela aula.

    Notes:
        - A construção é feita aula a aula chamando `dominio_por_aula`.
        - Em cenários de grande escala, esta etapa tende a ser custosa, sendo
          comum aplicar pré-processamentos e caches para evitar recomputações.
    """
    d: Dict[str, List[OpcaoAlocacao]] = {}
    for a in aulas:
        d[a.id_aula] = dominio_por_aula(problema, a)
    return d
