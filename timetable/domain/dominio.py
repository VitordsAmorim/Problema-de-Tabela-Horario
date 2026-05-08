"""
timetable.domain.dominio
========================

Geracao e manutencao do dominio de alocacao de cada aula.

Para cada aula Curso#k, calcula o conjunto de OpcaoAlocacao (combinacao
valida de slot x recurso x professor) levando em conta as restricoes
estaticas: disponibilidade, tipo de recurso, capacidade, indisponibilidades
e aulas fixas. E a base sobre a qual o construtivo escolhe candidatos
e a busca local opera vizinhancas.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import TYPE_CHECKING, Dict, List, Set, Tuple

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.domain.slots import Slot, gerar_slots, chave_slot
from timetable.domain.recursos import Recurso, recursos_eligiveis

if TYPE_CHECKING:
    from timetable.solution.solucao import Solucao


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


def _mapa_salas_fixas_por_aula(problema: Problema) -> Dict[str, str]:
    """
    Construir um mapeamento de salas fixas no nível de aula expandida.

    Espelha `_mapa_aulas_fixas_por_aula` mas considera apenas as entradas de
    `AULAS_FIXAS` que especificam uma sala (4º campo opcional). Quando uma
    `AulaFixa` traz `sala`, a aula expandida correspondente (Curso#1, Curso#2,
    ...) fica restrita a executar naquela sala/laboratório especifico.

    Args:
        problema:
            Instância do problema contendo a lista de aulas fixas.

    Returns:
        Dicionário `{id_aula: codigo_sala}` apenas para as aulas que possuem
        sala fixa declarada.

    Raises:
        ValueError:
            Se houver referência a curso inexistente em `problema.aulas_fixas`
            ou se a quantidade de fixas exceder o número de aulas do curso.
    """
    por_curso: Dict[str, List[str | None]] = {}
    for af in problema.aulas_fixas:
        por_curso.setdefault(af.codigo_curso, []).append(af.sala)

    salas_por_aula: Dict[str, str] = {}
    for cod_curso, salas in por_curso.items():
        if cod_curso not in problema.cursos:
            raise ValueError(f"AULAS_FIXAS referencia curso inexistente: {cod_curso!r}")

        total_aulas = problema.cursos[cod_curso].aulas
        if len(salas) > total_aulas:
            raise ValueError(
                f"Curso {cod_curso!r} tem {total_aulas} aulas, mas {len(salas)} aulas fixas."
            )

        for idx, sala in enumerate(salas, start=1):
            if sala is not None:
                salas_por_aula[f"{cod_curso}#{idx}"] = sala

    return salas_por_aula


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
    salas_fixas_por_aula = _mapa_salas_fixas_por_aula(problema)

    recursos = recursos_eligiveis(problema, aula)
    if not recursos:
        return []

    # Sala fixa: restringe os recursos a um único codigo, se declarado.
    sala_fixa = salas_fixas_por_aula.get(aula.id_aula)
    if sala_fixa is not None:
        recursos = [r for r in recursos if r.codigo == sala_fixa]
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


def filtrar_dominio(
    sol: "Solucao",
    problema: Problema,
    aula: Aula,
    opcoes: List[OpcaoAlocacao],
    professor: str | None = None,
) -> List[OpcaoAlocacao]:
    """
    Filtrar rapidamente as opções do domínio estático, removendo aquelas que
    são trivialmente inviáveis dado o estado atual da solução.

    Utiliza os índices O(1) mantidos pela solução (`ocupado_recurso`,
    `ocupado_professor`, `ocupado_curriculo`, `ocupado_curso`) para eliminar
    opções sem percorrer toda a solução.

    Este filtro é um **subconjunto** das checagens HARD completas
    (``hard_checks.violacoes_hard``). Ele NÃO substitui a checagem HARD
    posterior — serve apenas para reduzir a quantidade de tentativas que
    seriam trivialmente rejeitadas, melhorando o desempenho dos laços
    internos de busca.

    Conflitos verificados:
        - Recurso ocupado no slot (RFt3)
        - Professor ocupado no slot, quando informado (RFt2)
        - Currículo da aula ocupado no slot (RFt2)
        - Curso da aula ocupado no slot (RFt1)

    Args:
        sol:
            Solução atual com índices de ocupação atualizados.
        problema:
            Instância do problema (necessária para ``periodos_por_dia``).
        aula:
            Aula cujas opções serão filtradas.
        opcoes:
            Lista de opções do domínio estático a ser filtrada.
        professor:
            Professor associado à aula na solução atual. Quando informado,
            permite eliminar opções cujo slot já é ocupado por esse professor
            via outra aula. Se ``None``, essa checagem é ignorada.

    Returns:
        Sublista de ``opcoes`` contendo apenas as opções que passam nos
        testes rápidos de viabilidade.

    Notes:
        - Complexidade: O(|opcoes| * |curriculos_da_aula|), tipicamente O(k)
          onde k = |opcoes| (curriculos costumam ser poucos).
        - A filtragem é conservadora: pode deixar passar opções que ainda
          serão rejeitadas pela checagem HARD completa (por exemplo, regras
          de domínio como capacidade ou tipo), mas **nunca** descarta uma
          opção que seria aceita.
    """
    if not opcoes:
        return opcoes

    ppd = problema.periodos_por_dia
    curriculos = aula.curriculos
    codigo_curso = aula.codigo_curso

    ocupado_recurso = sol.ocupado_recurso
    ocupado_professor = sol.ocupado_professor
    ocupado_curriculo = sol.ocupado_curriculo
    ocupado_curso = getattr(sol, "ocupado_curso", None)

    resultado: List[OpcaoAlocacao] = []
    for op in opcoes:
        t = op.slot.id_global(ppd)

        # RFt3: recurso ocupado neste slot?
        if (t, op.recurso.codigo) in ocupado_recurso:
            continue

        # RFt2: professor ocupado neste slot?
        if professor is not None and (t, professor) in ocupado_professor:
            continue

        # RFt2: currículo da aula ocupado neste slot?
        conflito = False
        for cur in curriculos:
            if (t, cur) in ocupado_curriculo:
                conflito = True
                break
        if conflito:
            continue

        # RFt1: curso ocupado neste slot?
        if ocupado_curso is not None and (t, codigo_curso) in ocupado_curso:
            continue

        resultado.append(op)

    return resultado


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
