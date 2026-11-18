"""Delta de inserção das seis penalidades, sem alterar a solução candidata.

O estado é refeito quando muda qualquer alocação (inclusive edições diretas).
O snapshot custa O(n); os deltas examinam somente disciplina, professor e
currículos atingidos. O avaliador completo permanece o oráculo independente.
"""

from collections import Counter, defaultdict

from timetable.problems.ufes.evaluation.sobrecarga_professor import _identificar_turnos


def isoladas(periodos, *, isentar_unica=False):
    """Conta aulas sem vizinhas imediatas; a isenção de aula única só vale quando solicitada."""
    if isentar_unica and sum(periodos.values()) <= 1:
        return 0
    return sum(n for h, n in periodos.items() if h - 1 not in periodos and h + 1 not in periodos)


def periodos_vagos(periodos):
    """Oráculo incremental por amplitude menos ocupação, sem enumerar lacunas."""
    if not periodos:
        return 0
    return max(periodos) - min(periodos) + 1 - len(periodos)


class InsercaoIncremental:
    """Calcula a FO de inserções hipotéticas reutilizando índices da grade corrente."""
    def __init__(self, avaliador):
        """Associa o avaliador e identifica os turnos usados no cálculo de sobrecarga."""
        self.avaliador = avaliador
        self.snapshot = None
        self.mat, self.noturno = _identificar_turnos(avaliador.problema)

    def _preparar(self, sol):
        """Reconstrói penalidades e índices somente quando as alocações diferem do snapshot."""
        snapshot = tuple(sol.alocacoes.items())
        if snapshot == self.snapshot:
            return
        self.snapshot = snapshot
        self.penalidades = self.avaliador.avaliar_soft(sol)[2]
        self.salas = defaultdict(Counter)
        self.horarios = defaultdict(Counter)
        self.prof = defaultdict(Counter)
        self.curr = defaultdict(Counter)
        for aid, al in snapshot:
            aula = self.avaliador.aula_por_id[aid]
            d, h = al.periodo.dia, al.periodo.horario
            self.salas[aula.codigo_curso][al.recurso.codigo] += 1
            self.horarios[aula.codigo_curso][h] += 1
            self.prof[al.professor, d][h] += 1
            for cur in set(aula.curriculos):
                self.curr[cur, d][h] += 1

    def _sobrecarga(self, professor, dia, periodos):
        """Conta eventos matutino/noturno afetados pelo dia, incluindo transições com dias
        vizinhos.
        """
        if self.mat is None:
            return 0
        atual = set(periodos)
        anterior = set(self.prof[professor, dia - 1])
        posterior = set(self.prof[professor, dia + 1])
        dias = self.avaliador.problema.dias
        return (
            int(bool(atual & self.mat) and bool(atual & self.noturno))
            + int(dia > 0 and bool(anterior & self.noturno) and bool(atual & self.mat))
            + int(dia < dias - 1 and bool(atual & self.noturno) and bool(posterior & self.mat))
        )

    def penalidades_insercao(self, sol, aula, periodo, recurso, professor):
        """Obtém as seis penalidades após uma inserção hipotética, sem alterar a grade."""
        if aula.id_aula in sol.alocacoes:
            raise ValueError("Remova a aula antes de calcular o delta de inserção.")
        self._preparar(sol)
        p = dict(self.penalidades)
        curso, d, h = aula.codigo_curso, periodo.dia, periodo.horario
        salas = self.salas[curso]
        p["estabilidade_sala"] += int(bool(salas) and recurso.codigo not in salas)
        horarios = self.horarios[curso]
        modal = max(horarios.values(), default=0)
        p["estabilidade_horario"] += 1 - (max(modal, horarios[h] + 1) - modal)
        antes = self.prof[professor, d]
        depois = antes.copy()
        depois[h] += 1
        p["janelas_professor"] += periodos_vagos(depois) - periodos_vagos(antes)
        p["sobrecarga_professor"] += self._sobrecarga(professor, d, depois) - self._sobrecarga(
            professor, d, antes
        )
        for cur in set(aula.curriculos):
            antes_cur = dict.fromkeys(self.curr[cur, d], 1)
            depois_cur = {**antes_cur, h: 1}
            p["compactacao_curriculo"] += isoladas(depois_cur) - isoladas(antes_cur)
        problema = self.avaliador.problema
        if not aula.curriculos_obrigatorios:
            for cod in aula.curriculos:
                cur = problema.curriculos.get(cod)
                if cur is None or curso not in cur.cursos_optativos or not cur.turnos:
                    continue
                permitido = any(
                    problema.turnos[t].periodo_inicio <= h <= problema.turnos[t].periodo_fim
                    for t in cur.turnos
                    if t in problema.turnos
                )
                p["optativas_turno"] += int(not permitido)
        return p

    def objetivo_insercao(self, sol, aula, periodo, recurso, professor):
        """Pondera as penalidades previstas na mesma ordem aritmética do avaliador completo."""
        penalidades = self.penalidades_insercao(sol, aula, periodo, recurso, professor)
        # Mesma ordem e operações de ponto flutuante de combinar_softs.
        total = 0.0
        for nome, valor in penalidades.items():
            total += float(valor) * float(self.avaliador.pesos_soft[nome])
        return total
