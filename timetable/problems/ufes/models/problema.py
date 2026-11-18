"""
Modelo de domínio da instância do problema de tabela-horário.

Define as entidades de dados que descrevem uma instância (Problema, Curso,
Sala, Laboratorio, Turno, Curriculo, AulaFixa, Indisponibilidade),
independentemente do formato de arquivo de origem.

Histórico: estas dataclasses viviam em `timetable/parsing/parser_ctt.py` e
foram extraídas para cá em 2026-07 para que o modelo de domínio não dependa
de nenhum parser específico. Qualquer parser de formato de instância
(`timetable/parsing/*`) deve produzir um objeto `Problema` deste módulo.

Observações de modelagem
------------------------
- O modelo representa cursos no nível da instância. A expansão em aulas
  atômicas (Curso#i) é feita por `timetable/expansion/expandir_aulas.py`,
  produzindo objetos `Aula` (ver `timetable/models/aula.py`), pois o solver
  opera no nível de aula.
- `AulaFixa` e `Indisponibilidade` são definidas no nível de curso
  (curso, dia, horário); a conversão para o nível de aula expandida é
  realizada por módulos de domínio/checagem.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class Curso:
    """Representa uma disciplina/oferta da entrada, com docentes elegíveis e demanda de aulas."""
    codigo: str
    n_prof: int  # o 2º campo (ex.: 1, 2, ...)
    professores: List[str]  # pode ter espaços
    aulas: int  # nº de aulas
    min_dias_trabalho: int
    alunos: int
    tipo: str  # 'S' (sala) ou 'L' (lab)


@dataclass(frozen=True)
class Sala:
    """Identifica uma sala comum e a quantidade de alunos que comporta."""
    codigo: str
    capacidade: int


@dataclass(frozen=True)
class Laboratorio:
    """Identifica um recurso de laboratório e sua capacidade admissível."""
    codigo: str
    capacidade: int


@dataclass(frozen=True)
class Turno:
    """Delimita um intervalo inclusivo de períodos por dia, identificado pelo nome institucional."""
    nome: str
    periodo_inicio: int
    periodo_fim: int


@dataclass(frozen=True)
class Curriculo:
    """Agrupa vínculos obrigatórios e optativos e os turnos associados à turma."""
    codigo: str
    turnos: List[str]  # ex.: ["Mat"] ou ["Mat","Vesp"]
    cursos_obrigatorios: List[str]
    cursos_optativos: List[str]

    @property
    def codigos_cursos(self) -> List[str]:
        # compatibilidade com o resto do código
        """Disciplinas obrigatórias e optativas, preservando a ordem declarada em cada grupo."""
        return self.cursos_obrigatorios + self.cursos_optativos


@dataclass(frozen=True)
class AulaFixa:
    """Fixa disciplina, dia e horário, com recurso obrigatório quando a sala é informada."""
    codigo_curso: str
    dia: int
    horario: int  # índice do horário no dia; antes: periodo
    sala: str | None = None


@dataclass(frozen=True)
class Indisponibilidade:
    """Declara um período em que a disciplina não pode receber aula."""
    codigo_curso: str
    dia: int
    horario: int  # índice do horário no dia; antes: periodo


@dataclass
class Problema:
    """Reúne entidades, horizonte e restrições declaradas de uma instância UFES."""
    nome: str
    dias: int
    horarios_por_dia: int
    cursos: Dict[str, Curso]
    salas: Dict[str, Sala]
    laboratorios: Dict[str, Laboratorio]
    turnos: Dict[str, Turno]
    curriculos: Dict[str, Curriculo]
    aulas_fixas: List[AulaFixa]
    indisponibilidades: List[Indisponibilidade]
    pesos: List[int]
    pesos_soft: Dict[str, float] = field(default_factory=dict)

    @property
    def total_periodos(self) -> int:
        """Número de posições temporais no horizonte: dias multiplicados por horários diários."""
        return self.dias * self.horarios_por_dia
