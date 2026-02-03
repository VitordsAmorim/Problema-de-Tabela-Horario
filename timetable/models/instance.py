from __future__ import annotations

from typing import List, Optional

# Imports que você ainda vai criar / ajustar
from timetable.models.problema import Problema
from timetable.models.alocacao import Alocacao
from timetable.models.disciplina import Disciplina
from timetable.models.professor import Professor
from timetable.models.sala import Sala
from timetable.models.timeslot import TimeSlot
from timetable.models.curriculo import Curriculo
from timetable.models.aula_fixa import AulaFixa
from timetable.models.constantes import DISPONIVEL, INDISPONIVEL

# Estes módulos ainda vão ser portados depois
from timetable.models.tsfo import TSFO          # equivalente da classe TSFO
from timetable.algorithms.variacao_fo import VariacaoFO  # equivalente de VariacaoFO


class Solucao:
    """
    Equivalente Python da classe C++ Solucao.

    Atributos principais:
        - qtd_aulas_alocadas
        - qtd_aulas_nao_alocadas
        - custo_solucao
        - aulas_nao_alocadas: lista de índices de disciplinas
        - aulas_alocadas: lista de objetos Alocacao
        - alocacoes_disponiveis: lista de Alocacao (usada em geraListaAlocacoesDisponiveis)
        - matriz_alocacoes_disponiveis: [dia][horario][sala] (opcional / pouco usada)
    """

    def __init__(self) -> None:
        self.qtd_aulas_alocadas: int = 0
        self.qtd_aulas_nao_alocadas: int = 0
        self.custo_solucao: int = 0

        self.aulas_nao_alocadas: List[int] = []
        self.aulas_alocadas: List[Alocacao] = []
        self.alocacoes_disponiveis: List[Alocacao] = []

        # Em C++ era [100][5][12]; aqui vamos criar dinamicamente quando necessário
        self.matriz_alocacoes_disponiveis: Optional[List[List[List[int]]]] = None

    # ------------------------------------------------------------------
    # Métodos equivalentes aos públicos em Solucao.h
    # ------------------------------------------------------------------

    def gera_lista_aulas_nao_alocadas(self, problema: Problema) -> None:
        """
        Equivalente a Solucao::geraListaAulasNaoAlocadas(Problema *p)

        Preenche self.aulas_nao_alocadas com índices de disciplinas, repetindo
        cada índice 'qtdAulasSemana' vezes.
        """
        disciplinas = problema.get_disciplinas()

        self.aulas_nao_alocadas.clear()
        for i, disciplina in enumerate(disciplinas):
            for _ in range(disciplina.get_qtd_aulas_semana()):
                self.aulas_nao_alocadas.append(i)

        self.qtd_aulas_nao_alocadas = len(self.aulas_nao_alocadas)

    def gera_lista_alocacoes_disponiveis(self, problema: Problema) -> None:
        """
        Equivalente a Solucao::geraListaAlocacoesDisponiveis(Problema *p)

        Cria uma lista de Alocacoes possivelmente disponíveis (usando a primeira
        disciplina como placeholder, mesma lógica do C++).
        """
        self.alocacoes_disponiveis.clear()

        disciplinas = problema.get_disciplinas()
        if not disciplinas:
            return

        primeira_disciplina = disciplinas[0]
        salas = problema.get_salas()

        for dia in range(problema.get_qtd_dias()):
            for horario in range(problema.get_periodos_dia()):
                for sala in salas:
                    ts = TimeSlot(dia, horario)
                    a = Alocacao(primeira_disciplina, sala, ts)
                    self.alocacoes_disponiveis.append(a)

    def gera_lista_aulas_alocadas(self, problema: Problema) -> None:
        """
        Equivalente a Solucao::geraListaAulasAlocadas(Problema *p)

        1) marca indisponibilidades nas disciplinas
        2) aloca aulas fixas
        3) aloca aulas restantes usando a heurística com variação da FO
        """
        _marca_indisponibilidades_das_disciplinas(problema)
        _aloca_aulas_fixas(problema, self.aulas_alocadas)
        _aloca_aulas_nao_alocadas(problema, self.aulas_alocadas)

        self.qtd_aulas_alocadas = len(self.aulas_alocadas)
        self.qtd_aulas_nao_alocadas = 0  # se tudo foi alocado

    def gerar_matriz_alocacoes_disponiveis(self, problema: Problema) -> None:
        """
        Equivalente a Solucao::gerarMatrizAlocacoesDisponiveis(Problema *p)

        Em C++: matrizAlocacoesDisponiveis[100][5][12] = DISPONIVEL.

        Aqui, criamos dinamicamente usando qtd_dias, periodos_dia e qtd_salas.
        """
        dias = problema.get_qtd_dias()
        horarios = problema.get_periodos_dia()
        num_salas = len(problema.get_salas())

        self.matriz_alocacoes_disponiveis = [
            [
                [DISPONIVEL for _ in range(num_salas)]
                for _ in range(horarios)
            ]
            for _ in range(dias)
        ]

    def imprime_lista_aulas_nao_alocadas(self) -> None:
        """
        Equivalente a Solucao::imprimeListaAulasNaoAlocadas()

        No C++ todos os prints estão comentados. Aqui, deixamos um stub vazio
        por enquanto, ou você pode descomentar o print se quiser debug.
        """
        # print(
        #     f"\nqtdAulasNaoAlocadas: {self.qtd_aulas_nao_alocadas}, "
        #     f"custoSolucao: {self.custo_solucao}"
        # )
        # print("ListaAulasNaoAlocadas:", self.aulas_nao_alocadas)
        pass

    def imprime_lista_alocacoes_disponiveis(self, problema: Problema) -> None:
        """
        Equivalente a Solucao::imprimeListaAlocacoesDisponiveis(Problema *p)

        No C++ também está comentado.
        """
        # print(
        #     f"\nAlocacoesDisponiveis: {len(self.alocacoes_disponiveis)}, "
        #     f"custoSolucao: {self.custo_solucao}"
        # )
        pass

    def imprime_lista_aulas_alocadas(self) -> None:
        """
        Equivalente a Solucao::imprimeListaAulasAlocadas()

        No C++: imprime cada Alocacao e depois uma linha em branco.
        """
        for alocacao in self.aulas_alocadas:
            alocacao.imprime_alocacao()
        print()

    @staticmethod
    def imprimir_matriz_dia_horario_disponiveis(
        matriz: List[List[int]], problema: Problema
    ) -> None:
        """
        Equivalente a Solucao::imprimirMatrizDiaHorarioDisponiveis(int **matriz, Problema *p)
        """
        for i in range(problema.get_qtd_dias()):
            linha = " ".join(str(matriz[i][j]) for j in range(problema.get_periodos_dia()))
            print(linha)


# ============================================================================
# Funções auxiliares "static" do C++ como helpers de módulo em Python
# ============================================================================

def _marca_indisponibilidades_das_disciplinas(problema: Problema) -> None:
    """
    Equivalente a static void marcaIndisponibilidadesDasDisciplinas(Problema *p)
    """
    indisponibilidades = problema.get_indisponibilidades()
    disciplinas = problema.get_disciplinas()

    for i, disciplina in enumerate(disciplinas):
        indices_indisp = disciplina.get_indisponibilidades()
        for idx in indices_indisp:
            ts = indisponibilidades[idx].get_time_slot()
            disciplina.setar_indisponibilidade_matriz(ts.get_dia(), ts.get_horario())


def _aloca_aula(
    problema: Problema,
    disciplina: Disciplina,
    ts: TimeSlot,
    sala: Sala,
    aulas_alocadas: List[Alocacao],
) -> None:
    """
    Equivalente a static void alocaAula(...)
    Atualiza matrizes de disponibilidade de professor, sala, disciplina, currículo
    e adiciona a Alocacao na lista.
    """
    disciplinas = problema.get_disciplinas()
    professores = problema.get_professores()

    profs_disciplina = disciplina.get_professores()

    # Indisponibiliza timeSlot para cada professor da disciplina
    for idx_prof in profs_disciplina:
        professores[idx_prof].alocar_aula_matriz_dia_horario_disponiveis(
            ts.get_dia(), ts.get_horario()
        )

    # Indisponibiliza timeSlot para sala, disciplina e currículo
    sala.alocar_aula_matriz_dia_horario_disponiveis(ts.get_dia(), ts.get_horario())
    disciplina.alocar_aula_matriz_dia_horario_disponiveis(ts.get_dia(), ts.get_horario())
    disciplina.get_curriculo().alocar_aula_matriz_dia_horario_disponiveis(
        ts.get_dia(), ts.get_horario()
    )

    # Atualiza matrizes de todas as disciplinas
    for disc in disciplinas:
        disc.atualiza_matriz_dia_horario_disponiveis(problema)

    # Cria alocação e adiciona na lista
    a = Alocacao(disciplina, sala, ts)
    aulas_alocadas.append(a)


def _verifica_se_todos_professores_estao_disponiveis_no_timeslot(
    problema: Problema,
    disciplina: Disciplina,
    ts: TimeSlot,
) -> bool:
    """
    Equivalente a static bool verificaSeTodosProfessoresEstaoDisponiveisNoTimeSlot(...)
    """
    professores = problema.get_professores()
    profs_disciplina = disciplina.get_professores()

    for idx_prof in profs_disciplina:
        if (
            professores[idx_prof]
            .get_matriz_dia_horario_disponiveis(ts.get_dia(), ts.get_horario())
            == INDISPONIVEL
        ):
            return False
    return True


def _aloca_aulas_fixas(problema: Problema, aulas_alocadas: List[Alocacao]) -> None:
    """
    Equivalente a static void alocaAulasFixas(Problema *p, vector<Alocacao*>& aulasAlocadas)
    """
    aulas_fixas: List[AulaFixa] = problema.get_aulas_fixas()
    disciplinas: List[Disciplina] = problema.get_disciplinas()
    salas: List[Sala] = problema.get_salas()

    for disciplina in disciplinas:
        aulas_fixas_disc = disciplina.get_aulas_fixas()  # lista de índices na lista de aulas_fixas
        for idx_af in aulas_fixas_disc:
            ts = aulas_fixas[idx_af].get_time_slot()

            # Escolhe o range de salas ou labs dependendo de eh_sala()
            if disciplina.eh_sala():
                inicio = 0
                parada = problema.get_qtd_salas()
            else:
                inicio = problema.get_qtd_salas()
                parada = problema.get_qtd_salas() + problema.get_qtd_labs()

            for k in range(inicio, parada):
                sala = salas[k]
                if disciplina.get_qtd_alunos() <= sala.get_capacidade():
                    # verifica sala disponível no TS da aula fixa
                    if sala.get_matriz_dia_horario_disponiveis(ts.get_dia(), ts.get_horario()) == DISPONIVEL:
                        # verifica professores disponíveis
                        if _verifica_se_todos_professores_estao_disponiveis_no_timeslot(
                            problema, disciplina, ts
                        ):
                            _aloca_aula(problema, disciplina, ts, sala, aulas_alocadas)


def _preenche_disciplinas_com_aulas_nao_alocadas(
    problema: Problema,
) -> List[Disciplina]:
    """
    Equivalente a static void preencheVectorDisciplinasComAulasNaoAlocadas(...)
    Só que, em vez de receber o vector por referência, retornamos a lista.
    """
    disciplinas = problema.get_disciplinas()
    resultado: List[Disciplina] = []

    for disciplina in disciplinas:
        if disciplina.get_qtd_aulas_nao_alocadas() > 0:
            disciplina.reseta_qtd_time_slots_disponiveis()
            resultado.append(disciplina)

    return resultado


def _conta_qtd_timeslots_disponiveis(
    problema: Problema,
    disciplinas_com_aulas_nao_alocadas: List[Disciplina],
) -> None:
    """
    Equivalente a static void contaQtdTimeSlotsDisponiveis(...)
    Atualiza, para cada disciplina, o contador interno de timeSlots disponíveis.
    """
    salas = problema.get_salas()

    for disciplina in disciplinas_com_aulas_nao_alocadas:
        for dia in range(problema.get_qtd_dias()):
            for horario in range(problema.get_periodos_dia()):
                if disciplina.eh_sala():
                    inicio = 0
                    parada = problema.get_qtd_salas()
                else:
                    inicio = problema.get_qtd_salas()
                    parada = problema.get_qtd_salas() + problema.get_qtd_labs()

                for k in range(inicio, parada):
                    sala = salas[k]
                    if sala.get_matriz_dia_horario_disponiveis(dia, horario) == DISPONIVEL:
                        if (
                            disciplina.get_matriz_dia_horario_disponiveis(dia, horario)
                            == DISPONIVEL
                        ):
                            curriculo = disciplina.get_curriculo()
                            if curriculo is None:
                                print("Curriculo nulo")
                            else:
                                if (
                                    curriculo.get_matriz_dia_horario_disponiveis(
                                        dia, horario
                                    )
                                    == DISPONIVEL
                                ):
                                    disciplina.incrementa_qtd_time_slots_disponiveis()


def _retorna_disciplina_com_menos_timeslots_disponiveis(
    disciplinas_com_aulas_nao_alocadas: List[Disciplina],
) -> Disciplina:
    """
    Equivalente a static Disciplina* retornaDisciplinaComMenosTimeSlotsDisponiveis(...)
    """
    # Em Python podemos usar min() direto
    return min(
        disciplinas_com_aulas_nao_alocadas,
        key=lambda d: d.get_qtd_time_slots_disponiveis(),
    )


def _aloca_aulas_nao_alocadas(
    problema: Problema,
    aulas_alocadas: List[Alocacao],
) -> None:
    """
    Equivalente a static void alocaAulasNaoAlocadas(Problema *p, vector<Alocacao*>& aulasAlocadas)

    Implementa o laço principal que:
      - seleciona disciplinas com aulas não alocadas,
      - conta timeSlots disponíveis,
      - escolhe disciplina com menor quantidade de TS disponíveis,
      - gera lista de TSFO e escolhe o que minimiza a variação da FO.
    """
    FO = 0

    while True:
        # 1) verifica disciplinas com aulas não alocadas
        disciplinas_com_aulas_nao_alocadas = _preenche_disciplinas_com_aulas_nao_alocadas(
            problema
        )

        if not disciplinas_com_aulas_nao_alocadas:
            break  # condição de parada

        # 2) conta timeSlots disponíveis
        _conta_qtd_timeslots_disponiveis(problema, disciplinas_com_aulas_nao_alocadas)

        # 3) pega a disciplina com menos timeSlots disponíveis
        disciplina_escolhida = _retorna_disciplina_com_menos_timeslots_disponiveis(
            disciplinas_com_aulas_nao_alocadas
        )

        quebra_while = False
        while not quebra_while:
            print(
                "\nDisciplina com menor quantidade de timeSlots disponíveis:",
                disciplina_escolhida.get_nome_disciplina(),
            )

            # lista de TSFO disponíveis para a disciplina
            time_slots_disponiveis = _retorna_time_slots_disponiveis_disciplina(
                problema, disciplina_escolhida
            )

            if not time_slots_disponiveis:
                print("Nenhum timeSlot disponível para a disciplina")

                print("Aulas alocadas:")
                for a in aulas_alocadas:
                    a.imprime_alocacao()

                raise RuntimeError("Nenhum timeSlot disponível para a disciplina")
            else:
                print(f"{len(time_slots_disponiveis)} timeSlots disponíveis para a disciplina")

            # calcula variação da FO para cada TSFO
            for tsfo in time_slots_disponiveis:
                valor = VariacaoFO.calcula_variacao_total(
                    disciplina_escolhida,
                    tsfo,
                    problema.get_restricoes(),
                    aulas_alocadas,
                    problema.get_professores(),
                    False,
                )
                tsfo.set_valor(valor)

            # escolhe TSFO que minimiza variação da FO
            tsfo_escolhido = time_slots_disponiveis[0]
            for tsfo in time_slots_disponiveis[1:]:
                if tsfo_escolhido.get_valor() == 0:
                    break
                if tsfo.get_valor() < tsfo_escolhido.get_valor():
                    tsfo_escolhido = tsfo

            if tsfo_escolhido is None:
                print("Nenhum timeSlot minimiza a variacao da FO")
                raise RuntimeError("Nenhum TSFO escolhido")

            print(
                "TimeSlot que minimiza a variacao da FO: "
                f"Dia: {tsfo_escolhido.get_time_slot().get_dia()}, "
                f"Horario: {tsfo_escolhido.get_time_slot().get_horario()}, "
                f"Sala: {tsfo_escolhido.get_sala().get_nome_sala()}, "
                f"Valor: {tsfo_escolhido.get_valor()}",
            )

            # recalcula variação da FO com 'aplicar=True'
            novo_valor = VariacaoFO.calcula_variacao_total(
                disciplina_escolhida,
                tsfo_escolhido,
                problema.get_restricoes(),
                aulas_alocadas,
                problema.get_professores(),
                True,
            )
            tsfo_escolhido.set_valor(novo_valor)

            # aloca efetivamente
            ts = tsfo_escolhido.get_time_slot()
            sala = tsfo_escolhido.get_sala()
            ts_alocado = TimeSlot(ts.get_dia(), ts.get_horario())
            _aloca_aula(problema, disciplina_escolhida, ts_alocado, sala, aulas_alocadas)

            FO += tsfo_escolhido.get_valor()
            quebra_while = True

    print(f"\n\nFO: {FO}")


# ---------------------------------------------------------------------------
# As funções de sorteio aleatório de timeSlot ainda existem no C++, mas estão
# apenas em código comentado. Vou portar aqui para manter a equivalência, caso
# você queira voltar a usar sorteio em vez da FO.
# ---------------------------------------------------------------------------

import random


def _gerar_numero_aleatorio(minimo: int, maximo: int) -> int:
    """
    Equivalente a static int gerarNumeroAleatorio(int min, int max)
    """
    return random.randint(minimo, maximo)


def _sorteia_time_slot_disponivel_disciplina(disciplina: Disciplina) -> TimeSlot:
    """
    Equivalente a static TimeSlot sorteiaTimeSlotDisponivelDisciplina(Disciplina *d)
    (não está sendo usado na versão com FO, mas mantido aqui para referência)
    """
    while True:
        dia_sorteado = _gerar_numero_aleatorio(0, disciplina.get_qtd_dias() - 1)

        if disciplina.get_turno() is not None:
            turno = disciplina.get_turno()
            horario_sorteado = _gerar_numero_aleatorio(
                turno.get_horario_inicio(), turno.get_horario_fim()
            )
        else:
            horario_sorteado = _gerar_numero_aleatorio(
                0, disciplina.get_qtd_horarios() - 1
            )

        if (
            disciplina.get_matriz_dia_horario_disponiveis(
                dia_sorteado, horario_sorteado
            )
            == DISPONIVEL
        ):
            return TimeSlot(dia_sorteado, horario_sorteado)

        print("TimeSlot indisponível, sorteando novamente...")


def _retorna_time_slots_disponiveis_disciplina(
    problema: Problema,
    disciplina: Disciplina,
) -> List[TSFO]:
    """
    Equivalente a static vector<TSFO> retornaTimeSlotsDisponiveisDisciplina(...)
    """
    time_slots_disponiveis: List[TSFO] = []
    salas = problema.get_salas()

    for dia in range(disciplina.get_qtd_dias()):
        # No C++: for(int j = d->getTurno()->getHorarioInicio(); j <= d->getTurno()->getHorarioFim(); j++)
        turno = disciplina.get_turno()
        if turno is None:
            # fallback: considera todos os horários
            inicio_h = 0
            fim_h = disciplina.get_qtd_horarios() - 1
        else:
            inicio_h = turno.get_horario_inicio()
            fim_h = turno.get_horario_fim()

        for horario in range(inicio_h, fim_h + 1):
            if disciplina.get_matriz_dia_horario_disponiveis(dia, horario) == DISPONIVEL:
                ts = TimeSlot(dia, horario)

                # verifica currículo
                curriculo = disciplina.get_curriculo()
                if curriculo.get_matriz_dia_horario_disponiveis(ts.get_dia(), ts.get_horario()) != DISPONIVEL:
                    continue

                # verifica professores
                if not _verifica_se_todos_professores_estao_disponiveis_no_timeslot(
                    problema, disciplina, ts
                ):
                    continue

                # escolhe salas / labs
                if disciplina.eh_sala():
                    inicio_s = 0
                    parada_s = problema.get_qtd_salas()
                else:
                    inicio_s = problema.get_qtd_salas()
                    parada_s = problema.get_qtd_salas() + problema.get_qtd_labs()

                for k in range(inicio_s, parada_s):
                    sala = salas[k]
                    if disciplina.get_qtd_alunos() <= sala.get_capacidade():
                        if sala.verifica_disponibilidade(ts):
                            time_slots_disponiveis.append(TSFO(ts, sala))

    return time_slots_disponiveis
