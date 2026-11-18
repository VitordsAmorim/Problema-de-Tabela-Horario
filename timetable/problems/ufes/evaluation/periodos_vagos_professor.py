"""Períodos vazios entre aulas consecutivas de um professor no mesmo dia.

Cada período interno desocupado vale uma unidade, inclusive entre turnos.
Zero/uma aula custa zero; não há isenções implícitas de almoço ou outras pausas.
Os índices representam períodos da instância, não minutos.
"""

from collections import defaultdict

from timetable.problems.ufes.evaluation.components import SoftResult
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.solution.solucao import Solucao

VARIANTE_JANELAS = "periodos_vagos"
NOME_METRICA = "Períodos vagos entre aulas do professor"


def periodos_vagos_professor(sol: Solucao, aula_por_id: dict[str, Aula], dias: int) -> SoftResult:
    """Conta cada período vazio entre aulas do professor no dia, inclusive entre turnos."""
    ocupados = defaultdict(lambda: defaultdict(set))
    for al in sol.alocacoes.values():
        if al is not None and al.professor:
            ocupados[al.professor][al.periodo.dia].add(al.periodo.horario)

    detalhe = {"metrica": VARIANTE_JANELAS, "unidade": "periodo_vago", "por_professor": {}}
    total = 0
    for professor, por_dia in sorted(ocupados.items()):
        diarios = {}
        pen_prof = 0
        for dia in range(dias):
            periodos = sorted(por_dia.get(dia, set()))
            intervalos = []
            vagos = []
            for esquerda, direita in zip(periodos, periodos[1:]):
                if direita > esquerda + 1:
                    vagos.extend(range(esquerda + 1, direita))
                    intervalos.append({
                        "aula_anterior": esquerda, "aula_posterior": direita,
                        "quantidade": direita - esquerda - 1,
                    })
            diarios[dia] = {
                "periodos": periodos, "periodos_vagos": vagos, "intervalos": intervalos,
                "gaps": len(vagos), "penalidade": float(len(vagos)),
            }
            pen_prof += len(vagos)
        detalhe["por_professor"][professor] = {"dias": diarios, "penalidade": float(pen_prof)}
        total += pen_prof
    # Mantém a chave dos seis pesos; a variante e o hash identificam a semântica.
    return SoftResult(nome="janelas_professor", penalidade=float(total), breakdown=detalhe)
