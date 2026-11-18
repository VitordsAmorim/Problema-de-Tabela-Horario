"""
timetable.visualization.snapshots
==================================

Estruturas de dados para captura de snapshots passo a passo
durante a execução do construtivo (usado principalmente por fo_gulosa_cpp).

Padrão de zero-overhead: se snapshot_collector é None, nenhum código
de instrumentação é executado. O SnapshotCollector só existe quando
explicitamente solicitado via CLI.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List


@dataclass
class CandidatoEscolhido:
    """Candidato selecionado pelo LCV/FO nesta iteração."""

    dia: int
    horario: int
    recurso: str
    professor: str
    impacto_lcv: int  # estimativa de eliminações (LCV) ou 0 para FO-based


@dataclass
class AulaRestante:
    """Aula ainda não alocada, com seu tamanho de domínio calculado."""

    id_aula: str
    codigo_curso: str
    opcoes_validas: int  # candidatos válidos (após checar hard)
    dominio_total: int  # tamanho do domínio antes da filtragem hard


@dataclass
class AlocacaoSnapshot:
    """Registro de uma alocação já efetuada."""

    id_aula: str
    codigo_curso: str
    dia: int
    horario: int  # índice do horário no dia (struct de visualização, ver TODO de terminologia)
    recurso: str
    professor: str
    curriculos: List[str]  # currículos aos quais esta aula pertence


@dataclass
class FalhaSnapshot:
    """Aula que não pôde ser alocada (domínio vazio ou sem candidatos válidos)."""

    id_aula: str
    codigo_curso: str


@dataclass
class StepConstrucao:
    """
    Snapshot completo de uma iteração de um construtivo MRV.

    Captura o estado ANTES da alocação ser confirmada, mostrando:
    - qual aula foi escolhida (MRV)
    - qual candidato foi selecionado (LCV / FO)
    - quais aulas ainda restam (ordenadas por MRV)
    - o estado parcial da solução até aqui
    - quais aulas falharam (com nome do curso)
    """

    iteracao: int
    id_aula_atual: str
    codigo_curso_atual: str
    curriculos_aula_atual: List[str]  # currículos da aula sendo alocada agora
    candidato_escolhido: CandidatoEscolhido
    candidatos_validos_count: int  # total de candidatos (periodo+prof) válidos
    dominio_total_aula: int  # opções do domínio antes da checagem hard
    aulas_restantes: List[AulaRestante]  # ordenadas por MRV ascendente
    alocacoes_atuais: List[AlocacaoSnapshot]  # estado ANTES desta alocação
    total_alocadas: int
    total_restantes: int
    falhas_ate_agora: List[FalhaSnapshot]  # aulas que já falharam (com código do curso)


class SnapshotCollector:
    """
    Coletor de snapshots para instrumentação do construtivo.

    Uso::
        collector = SnapshotCollector()   # ativo
        collector = None                  # zero overhead, não passa nada ao solver

    Após a construção::
        collector.salvar_json(Path("steps.json"))
    """

    def __init__(self) -> None:
        """Inicia uma coleção vazia dos passos observados da construção."""
        self.steps: List[StepConstrucao] = []

    def registrar(self, step: StepConstrucao) -> None:
        """Acrescenta o passo na ordem em que foi observado."""
        self.steps.append(step)

    def salvar_json(self, caminho: Path) -> None:
        """Exporta os passos coletados, substituindo o JSON de destino."""
        caminho.parent.mkdir(parents=True, exist_ok=True)
        data = [_step_to_dict(s) for s in self.steps]
        caminho.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def __len__(self) -> int:
        """Informa quantos passos foram registrados."""
        return len(self.steps)


def _step_to_dict(step: StepConstrucao) -> Dict[str, Any]:
    """Converte o passo e seus objetos associados em uma estrutura serializável."""
    return {
        "iteracao": step.iteracao,
        "id_aula_atual": step.id_aula_atual,
        "codigo_curso_atual": step.codigo_curso_atual,
        "curriculos_aula_atual": list(step.curriculos_aula_atual),
        "candidato_escolhido": {
            "dia": step.candidato_escolhido.dia,
            "horario": step.candidato_escolhido.horario,
            "recurso": step.candidato_escolhido.recurso,
            "professor": step.candidato_escolhido.professor,
            "impacto_lcv": step.candidato_escolhido.impacto_lcv,
        },
        "candidatos_validos_count": step.candidatos_validos_count,
        "dominio_total_aula": step.dominio_total_aula,
        "aulas_restantes": [
            {
                "id_aula": ar.id_aula,
                "codigo_curso": ar.codigo_curso,
                "opcoes_validas": ar.opcoes_validas,
                "dominio_total": ar.dominio_total,
            }
            for ar in step.aulas_restantes
        ],
        "alocacoes_atuais": [
            {
                "id_aula": al.id_aula,
                "codigo_curso": al.codigo_curso,
                "dia": al.dia,
                "horario": al.horario,
                "recurso": al.recurso,
                "professor": al.professor,
                "curriculos": list(al.curriculos),
            }
            for al in step.alocacoes_atuais
        ],
        "total_alocadas": step.total_alocadas,
        "total_restantes": step.total_restantes,
        "falhas_ate_agora": [
            {"id_aula": f.id_aula, "codigo_curso": f.codigo_curso} for f in step.falhas_ate_agora
        ],
    }
