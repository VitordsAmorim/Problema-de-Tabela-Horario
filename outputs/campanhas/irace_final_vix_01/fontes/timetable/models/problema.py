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
    codigo: str
    n_prof: int  # o 2º campo (ex.: 1, 2, ...)
    professores: List[str]  # pode ter espaços
    aulas: int  # nº de aulas
    min_dias_trabalho: int
    alunos: int
    tipo: str  # 'S' (sala) ou 'L' (lab)


@dataclass(frozen=True)
class Sala:
    codigo: str
    capacidade: int


@dataclass(frozen=True)
class Laboratorio:
    codigo: str
    capacidade: int


@dataclass(frozen=True)
class Turno:
    nome: str
    periodo_inicio: int
    periodo_fim: int


@dataclass(frozen=True)
class Curriculo:
    codigo: str
    turnos: List[str]  # ex.: ["Mat"] ou ["Mat","Vesp"]
    cursos_obrigatorios: List[str]
    cursos_optativos: List[str]

    @property
    def codigos_cursos(self) -> List[str]:
        # compatibilidade com o resto do código
        return self.cursos_obrigatorios + self.cursos_optativos


@dataclass(frozen=True)
class AulaFixa:
    codigo_curso: str
    dia: int
    horario: int  # índice do horário no dia; antes: periodo
    sala: str | None = None


@dataclass(frozen=True)
class Indisponibilidade:
    codigo_curso: str
    dia: int
    horario: int  # índice do horário no dia; antes: periodo


@dataclass
class Problema:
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
        return self.dias * self.horarios_por_dia
