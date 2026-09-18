from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from timetable.utils.operator_metrics import (
    DEFAULT_OPERATOR_DEFINITIONS,
    METADATA_COLUNAS,
    MOVIMENTOS_DETALHE_COLUNAS,
    OPERADORES_RESUMO_COLUNAS,
    OperatorMetricsCollector,
)
from timetable.utils.soft_details_export import (
    SOFT_DETALHES_COLUNAS,
    serializar_soft_detalhes_comparacao,
)
from timetable.utils.solution_serializer import serializar_solucao_em_linhas

RESUMO_EXECUCAO_COLUNAS = [
    "run_id",
    "timestamp",
    "seed",
    "instancia",
    "total_aulas",
    "alocadas_guloso_restricao",
    "nao_alocadas_guloso_restricao",
    "alocadas_final",
    "nao_alocadas_final",
    "objetivo_guloso_restricao",
    "objetivo_final",
    "delta_objetivo",
    "tempo_total_s",
]

ETAPAS_COLUNAS = [
    "etapa",
    "inicio",
    "fim",
    "duracao_s",
    "objetivo_antes",
    "objetivo_depois",
    "delta_objetivo",
]

SOLUCAO_COLUNAS = [
    "id_aula",
    "curso",
    "professor",
    "dia",
    "horario",
    "recurso",
    "tipo_recurso",
    "alocada",
    "origem",
]

FALHAS_COLUNAS = [
    "id_aula",
    "curso",
    "tentativas",
    "motivo_exemplo",
]

COMPARACAO_METODOS_COLUNAS = [
    "variante_janelas",
    "metodo",
    "objetivo_inicial",
    "objetivo_final",
    "delta_objetivo",
    "tempo_total_s",
    "iteracoes",
    "melhorias",
    "alocadas_finais",
    "nao_alocadas_finais",
    "observacoes",
]

# Aba de comparação cruzada: 3 variantes × 4 construtivos = 12 linhas
VARIANTES_JANELAS_COLUNAS = [
    "variante_janelas",
    "construtivo",
    "FO_total",
    "pen_janelas_professor",
    "pen_estabilidade_sala",
    "pen_estabilidade_horario",
    "pen_compactacao_curriculo",
    "pen_optativas_turno",
    "pen_sobrecarga_professor",
    "hard_ok",
    "alocadas",
    "nao_alocadas",
    "tempo_s",
]

ALNS_OPERADORES_COLUNAS = [
    "tipo_operador",
    "nome_operador",
    "vezes_usado",
    "melhorias",
    "aceitos",
    # Metricas da SELECAO REATIVA (mecanismo padrao): ver decisao de
    # 2026-08-12 em docs/divergencias_codigo_vs_pseudocodigo.md, item 6.
    "prob_selecao",      # P_i final: probabilidade de sorteio (maior = melhor)
    "fo_media_selecao",  # M_i acumulado: FO media obtida (MENOR = melhor)
    # Peso Ropke & Pisinger: so e significativo com selecao_operador=
    # "roleta_pesos". Com a selecao reativa, fica no valor inicial.
    "peso_final",
]


def _agora_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _delta_objetivo(
    objetivo_antes: Optional[float],
    objetivo_depois: Optional[float],
) -> Optional[float]:
    if objetivo_antes is None or objetivo_depois is None:
        return None
    return float(objetivo_depois - objetivo_antes)


def _normalizar_numero(valor: Any) -> Any:
    if isinstance(valor, float):
        return round(valor, 6)
    return valor


def _serializar_metadata(valor: Any) -> Any:
    if valor is None or isinstance(valor, (str, int, float, bool)):
        return valor
    return json.dumps(valor, ensure_ascii=False, sort_keys=True, default=str)


@dataclass
class _EtapaAtiva:
    etapa: str
    inicio: str
    inicio_perf: float
    objetivo_antes: Optional[float] = None


@dataclass
class ExperimentLogger:
    """
    Acumula, em memoria, os artefatos experimentais de uma execucao.
    """

    run_id: str
    seed: int
    instancia: Path
    algoritmo_principal: str
    observacoes: str = ""
    timestamp: str = field(default_factory=_agora_iso)

    resumo_metricas: Dict[str, Any] = field(default_factory=dict)
    etapas: List[Dict[str, Any]] = field(default_factory=list)
    solucao_guloso_restricao: List[Dict[str, Any]] = field(default_factory=list)
    solucao_aleatorio: List[Dict[str, Any]] = field(default_factory=list)
    solucao_fo_gulosa_cpp: List[Dict[str, Any]] = field(default_factory=list)
    solucao_fo_elite: List[Dict[str, Any]] = field(default_factory=list)
    solucao_final: List[Dict[str, Any]] = field(default_factory=list)
    solucao_tabu: List[Dict[str, Any]] = field(default_factory=list)
    solucao_tabu_puro: List[Dict[str, Any]] = field(default_factory=list)
    solucao_tabu_hibrido: List[Dict[str, Any]] = field(default_factory=list)
    solucao_alns: List[Dict[str, Any]] = field(default_factory=list)
    falhas_guloso_restricao: List[Dict[str, Any]] = field(default_factory=list)
    comparacao_metodos: List[Dict[str, Any]] = field(default_factory=list)
    alns_operadores: List[Dict[str, Any]] = field(default_factory=list)
    soft_constraints_detalhe: List[Dict[str, Any]] = field(default_factory=list)
    variantes_resultados: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    operator_metrics: OperatorMetricsCollector = field(
        default_factory=lambda: OperatorMetricsCollector(DEFAULT_OPERATOR_DEFINITIONS)
    )

    _inicio_execucao_perf: float = field(default_factory=time.perf_counter, init=False, repr=False)
    _etapas_ativas: Dict[str, _EtapaAtiva] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        self.metadata.setdefault("pesos_soft", {})
        self.metadata.setdefault("parametros_construtivo", {})
        self.metadata.setdefault("parametros_tabu", {})
        self.metadata.setdefault("parametros_alns", {})
        self.metadata.setdefault("caminho_instancia", str(self.instancia))
        self.metadata.setdefault("nome_algoritmo_principal", self.algoritmo_principal)
        self.metadata.setdefault("observacoes", self.observacoes)

    def iniciar_etapa(self, etapa: str, *, objetivo_antes: Optional[float] = None) -> None:
        if etapa in self._etapas_ativas:
            raise ValueError(f"Etapa ja iniciada: {etapa}")

        self._etapas_ativas[etapa] = _EtapaAtiva(
            etapa=etapa,
            inicio=_agora_iso(),
            inicio_perf=time.perf_counter(),
            objetivo_antes=objetivo_antes,
        )

    def finalizar_etapa(
        self, etapa: str, *, objetivo_depois: Optional[float] = None
    ) -> Dict[str, Any]:
        ativa = self._etapas_ativas.pop(etapa, None)
        if ativa is None:
            raise ValueError(f"Etapa nao iniciada: {etapa}")

        duracao = time.perf_counter() - ativa.inicio_perf
        registro = {
            "etapa": etapa,
            "inicio": ativa.inicio,
            "fim": _agora_iso(),
            "duracao_s": round(duracao, 6),
            "objetivo_antes": _normalizar_numero(ativa.objetivo_antes),
            "objetivo_depois": _normalizar_numero(objetivo_depois),
            "delta_objetivo": _normalizar_numero(
                _delta_objetivo(ativa.objetivo_antes, objetivo_depois)
            ),
        }
        self.etapas.append(registro)
        return registro

    def registrar_etapa_pulada(self, etapa: str, *, objetivo_atual: Optional[float] = None) -> None:
        self.etapas.append(
            {
                "etapa": etapa,
                "inicio": None,
                "fim": None,
                "duracao_s": 0.0,
                "objetivo_antes": _normalizar_numero(objetivo_atual),
                "objetivo_depois": _normalizar_numero(objetivo_atual),
                "delta_objetivo": 0.0 if objetivo_atual is not None else None,
            }
        )

    def registrar_solucao(self, *, origem: str, sol: Any, aulas: List[Any]) -> None:
        linhas = serializar_solucao_em_linhas(sol, aulas=aulas, origem=origem)

        if origem in ("guloso_restricao_mrv_lcv", "guloso"):
            self.solucao_guloso_restricao = linhas
            return
        if origem in ("aleatorio", "mrv_aleatorio", "construtivo2"):
            self.solucao_aleatorio = linhas
            return
        if origem in ("fo_gulosa_cpp", "mrv_fo_gulosa_cpp", "construtivo3"):
            self.solucao_fo_gulosa_cpp = linhas
            return
        if origem in ("fo_elite", "mrv_fo_elite", "construtivo4"):
            self.solucao_fo_elite = linhas
            return
        if origem == "final":
            self.solucao_final = linhas
            return
        if origem == "tabu":
            self.solucao_tabu = linhas
            self.solucao_final = linhas
            return
        if origem == "tabu_puro":
            self.solucao_tabu_puro = linhas
            if not self.solucao_tabu:
                self.solucao_tabu = linhas
            if not self.solucao_final:
                self.solucao_final = linhas
            return
        if origem == "tabu_hibrido":
            self.solucao_tabu_hibrido = linhas
            self.solucao_tabu = linhas
            self.solucao_final = linhas
            return
        if origem == "alns":
            self.solucao_alns = linhas
            return

        raise ValueError(f"Origem de solucao nao suportada: {origem}")

    def registrar_falhas_guloso_restricao(self, falhas: List[Any], aulas: List[Any]) -> None:
        aula_por_id = {getattr(aula, "id_aula", None): aula for aula in aulas}
        linhas: List[Dict[str, Any]] = []

        for falha in falhas:
            aula = aula_por_id.get(getattr(falha, "id_aula", None))
            linhas.append(
                {
                    "id_aula": getattr(falha, "id_aula", None),
                    "curso": getattr(aula, "codigo_curso", None) if aula is not None else None,
                    "tentativas": getattr(falha, "tentativas", None),
                    "motivo_exemplo": getattr(falha, "motivo_exemplo", None),
                }
            )

        self.falhas_guloso_restricao = linhas

    def registrar_comparacao_metodo(
        self,
        *,
        metodo: str,
        objetivo_inicial: Optional[float],
        objetivo_final: Optional[float],
        tempo_total_s: Optional[float],
        iteracoes: Optional[int],
        melhorias: Optional[int],
        alocadas_finais: Optional[int],
        nao_alocadas_finais: Optional[int],
        observacoes: str = "",
        variante_janelas: str = "periodos_vagos",
    ) -> None:
        self.comparacao_metodos.append(
            {
                "variante_janelas": variante_janelas,
                "metodo": metodo,
                "objetivo_inicial": _normalizar_numero(objetivo_inicial),
                "objetivo_final": _normalizar_numero(objetivo_final),
                "delta_objetivo": _normalizar_numero(
                    _delta_objetivo(objetivo_inicial, objetivo_final)
                ),
                "tempo_total_s": _normalizar_numero(tempo_total_s),
                "iteracoes": iteracoes,
                "melhorias": melhorias,
                "alocadas_finais": alocadas_finais,
                "nao_alocadas_finais": nao_alocadas_finais,
                "observacoes": observacoes,
            }
        )

    def registrar_resultado_variante(
        self,
        *,
        variante: str,
        construtivo: str,
        res: Any,
        alocadas: int,
        nao_alocadas: int,
        tempo_s: Optional[float],
    ) -> None:
        """
        Registra o resultado de uma combinação (variante_janelas × construtivo)
        na aba ``comparacao_variantes_janelas`` do Excel.
        """
        penalidades = getattr(res, "soft_penalidades", {}) or {}
        self.variantes_resultados.append(
            {
                "variante_janelas": variante,
                "construtivo": construtivo,
                "FO_total": _normalizar_numero(getattr(res, "objetivo", None)),
                "pen_janelas_professor": _normalizar_numero(penalidades.get("janelas_professor")),
                "pen_estabilidade_sala": _normalizar_numero(penalidades.get("estabilidade_sala")),
                "pen_estabilidade_horario": _normalizar_numero(
                    penalidades.get("estabilidade_horario")
                ),
                "pen_compactacao_curriculo": _normalizar_numero(
                    penalidades.get("compactacao_curriculo")
                ),
                "pen_optativas_turno": _normalizar_numero(penalidades.get("optativas_turno")),
                "pen_sobrecarga_professor": _normalizar_numero(
                    penalidades.get("sobrecarga_professor")
                ),
                "hard_ok": getattr(res, "hard_ok", None),
                "alocadas": alocadas,
                "nao_alocadas": nao_alocadas,
                "tempo_s": _normalizar_numero(tempo_s),
            }
        )

    def registrar_alns_operadores(self, linhas: List[Dict[str, Any]]) -> None:
        self.alns_operadores = [
            {coluna: linha.get(coluna) for coluna in ALNS_OPERADORES_COLUNAS} for linha in linhas
        ]

    def registrar_soft_detalhes(self, *, metodo: str, res_antes: Any, res_depois: Any) -> None:
        self.soft_constraints_detalhe.extend(
            serializar_soft_detalhes_comparacao(
                metodo=metodo,
                res_antes=res_antes,
                res_depois=res_depois,
            )
        )

    def registrar_metadata(self, **metadata: Any) -> None:
        for chave, valor in metadata.items():
            self.metadata[chave] = valor

    def definir_resumo_execucao(self, **metricas: Any) -> None:
        self.resumo_metricas.update(metricas)

    def tempo_total_s(self) -> float:
        return round(time.perf_counter() - self._inicio_execucao_perf, 6)

    def resumo_execucao_linha(self) -> Dict[str, Any]:
        objetivo_guloso_restricao = self.resumo_metricas.get("objetivo_guloso_restricao")
        objetivo_final = self.resumo_metricas.get("objetivo_final")

        linha = {
            "run_id": self.run_id,
            "timestamp": self.timestamp,
            "seed": self.seed,
            "instancia": str(self.instancia),
            "total_aulas": self.resumo_metricas.get("total_aulas"),
            "alocadas_guloso_restricao": self.resumo_metricas.get("alocadas_guloso_restricao"),
            "nao_alocadas_guloso_restricao": self.resumo_metricas.get(
                "nao_alocadas_guloso_restricao"
            ),
            "alocadas_final": self.resumo_metricas.get("alocadas_final"),
            "nao_alocadas_final": self.resumo_metricas.get("nao_alocadas_final"),
            "objetivo_guloso_restricao": _normalizar_numero(objetivo_guloso_restricao),
            "objetivo_final": _normalizar_numero(objetivo_final),
            "delta_objetivo": _normalizar_numero(
                _delta_objetivo(objetivo_guloso_restricao, objetivo_final)
            ),
            "tempo_total_s": self.tempo_total_s(),
        }
        return {coluna: linha.get(coluna) for coluna in RESUMO_EXECUCAO_COLUNAS}

    def metadata_linhas(self) -> List[Dict[str, Any]]:
        linhas_config = [
            {
                "tipo": "config",
                "campo": chave,
                "valor": _serializar_metadata(valor),
                "nome_operador": None,
                "variante": None,
                "descricao_curta": None,
            }
            for chave, valor in self.metadata.items()
        ]
        return linhas_config + self.operator_metrics.linhas_metadata_operadores()

    def colunas_por_aba(self) -> Dict[str, List[str]]:
        return {
            "resumo_execucao": RESUMO_EXECUCAO_COLUNAS,
            "etapas": ETAPAS_COLUNAS,
            "comparacao_variantes_janelas": VARIANTES_JANELAS_COLUNAS,
            "comparacao_metodos": COMPARACAO_METODOS_COLUNAS,
            "solucao_guloso_restricao": SOLUCAO_COLUNAS,
            "solucao_aleatorio": SOLUCAO_COLUNAS,
            "solucao_fo_gulosa_cpp": SOLUCAO_COLUNAS,
            "solucao_fo_elite": SOLUCAO_COLUNAS,
            "solucao_final": SOLUCAO_COLUNAS,
            "solucao_tabu": SOLUCAO_COLUNAS,
            "solucao_tabu_puro": SOLUCAO_COLUNAS,
            "solucao_tabu_hibrido": SOLUCAO_COLUNAS,
            "solucao_alns": SOLUCAO_COLUNAS,
            "falhas_guloso_restricao": FALHAS_COLUNAS,
            "alns_operadores": ALNS_OPERADORES_COLUNAS,
            "soft_constraints_detalhe": SOFT_DETALHES_COLUNAS,
            "operadores_resumo": OPERADORES_RESUMO_COLUNAS,
            "movimentos_detalhe": MOVIMENTOS_DETALHE_COLUNAS,
            "metadata": METADATA_COLUNAS,
        }

    def dados_planilhas(self) -> Dict[str, List[Dict[str, Any]]]:
        solucoes_tabu = self.solucao_tabu or self.solucao_final

        return {
            "resumo_execucao": [self.resumo_execucao_linha()],
            "etapas": [
                {coluna: etapa.get(coluna) for coluna in ETAPAS_COLUNAS} for etapa in self.etapas
            ],
            "comparacao_variantes_janelas": [
                {coluna: linha.get(coluna) for coluna in VARIANTES_JANELAS_COLUNAS}
                for linha in self.variantes_resultados
            ],
            "comparacao_metodos": [
                {coluna: linha.get(coluna) for coluna in COMPARACAO_METODOS_COLUNAS}
                for linha in self.comparacao_metodos
            ],
            "solucao_guloso_restricao": [
                {coluna: linha.get(coluna) for coluna in SOLUCAO_COLUNAS}
                for linha in self.solucao_guloso_restricao
            ],
            "solucao_aleatorio": [
                {coluna: linha.get(coluna) for coluna in SOLUCAO_COLUNAS}
                for linha in self.solucao_aleatorio
            ],
            "solucao_fo_gulosa_cpp": [
                {coluna: linha.get(coluna) for coluna in SOLUCAO_COLUNAS}
                for linha in self.solucao_fo_gulosa_cpp
            ],
            "solucao_fo_elite": [
                {coluna: linha.get(coluna) for coluna in SOLUCAO_COLUNAS}
                for linha in self.solucao_fo_elite
            ],
            "solucao_final": [
                {coluna: linha.get(coluna) for coluna in SOLUCAO_COLUNAS}
                for linha in self.solucao_final
            ],
            "solucao_tabu": [
                {coluna: linha.get(coluna) for coluna in SOLUCAO_COLUNAS} for linha in solucoes_tabu
            ],
            "solucao_tabu_puro": [
                {coluna: linha.get(coluna) for coluna in SOLUCAO_COLUNAS}
                for linha in self.solucao_tabu_puro
            ],
            "solucao_tabu_hibrido": [
                {coluna: linha.get(coluna) for coluna in SOLUCAO_COLUNAS}
                for linha in self.solucao_tabu_hibrido
            ],
            "solucao_alns": [
                {coluna: linha.get(coluna) for coluna in SOLUCAO_COLUNAS}
                for linha in self.solucao_alns
            ],
            "falhas_guloso_restricao": [
                {coluna: linha.get(coluna) for coluna in FALHAS_COLUNAS}
                for linha in self.falhas_guloso_restricao
            ],
            "alns_operadores": [
                {coluna: linha.get(coluna) for coluna in ALNS_OPERADORES_COLUNAS}
                for linha in self.alns_operadores
            ],
            "soft_constraints_detalhe": [
                {coluna: linha.get(coluna) for coluna in SOFT_DETALHES_COLUNAS}
                for linha in self.soft_constraints_detalhe
            ],
            "operadores_resumo": self.operator_metrics.linhas_operadores_resumo(),
            "movimentos_detalhe": self.operator_metrics.linhas_movimentos_detalhe(),
            "metadata": self.metadata_linhas(),
        }
