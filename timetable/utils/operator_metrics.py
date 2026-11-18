"""Coleta métricas dos operadores para exportação, sem decidir movimentos da busca."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

OPERADORES_RESUMO_COLUNAS = [
    "nome_operador",
    "variante",
    "descricao_curta",
    "tentados",
    "viaveis",
    "aceitos",
    "melhorias",
    "objetivo_antes",
    "objetivo_depois",
    "delta_objetivo",
    "tempo_total_s",
    "tempo_medio_ms",
    "observacoes",
]

MOVIMENTOS_DETALHE_COLUNAS = [
    "etapa",
    "iteracao",
    "nome_operador",
    "variante",
    "aula_1",
    "aula_2",
    "slot_antes",
    "slot_depois",
    "recurso_antes",
    "recurso_depois",
    "objetivo_antes",
    "objetivo_depois",
    "delta_objetivo",
    "aceito",
    "viavel",
    "motivo",
    "duracao_ms",
]

METADATA_COLUNAS = [
    "tipo",
    "campo",
    "valor",
    "nome_operador",
    "variante",
    "descricao_curta",
]


@dataclass(frozen=True)
class OperatorDefinition:
    """Identifica um operador e sua variante para os relatórios."""
    nome_operador: str
    variante: str
    descricao_curta: str


@dataclass
class _OperatorAggregate:
    """Acumula tentativas, aceitações, melhorias e tempos por operador."""
    nome_operador: str
    variante: str
    descricao_curta: str

    tentados: int = 0
    viaveis: int = 0
    aceitos: int = 0
    melhorias: int = 0
    tempo_total_s: float = 0.0
    soma_objetivo_antes: float = 0.0
    soma_objetivo_depois: float = 0.0
    soma_delta_objetivo: float = 0.0
    cont_objetivo: int = 0
    observacoes: List[str] = field(default_factory=list)

    def adicionar_observacao(self, observacao: Optional[str]) -> None:
        """Acrescenta uma observação não vazia sem repetir textos anteriores."""
        if not observacao:
            return
        if observacao not in self.observacoes:
            self.observacoes.append(observacao)

    def acumular_objetivos(
        self,
        objetivo_antes: Optional[float],
        objetivo_depois: Optional[float],
    ) -> None:
        """Soma pares de FO disponíveis para calcular médias comparáveis."""
        if objetivo_antes is None or objetivo_depois is None:
            return

        self.soma_objetivo_antes += float(objetivo_antes)
        self.soma_objetivo_depois += float(objetivo_depois)
        self.soma_delta_objetivo += float(objetivo_depois - objetivo_antes)
        self.cont_objetivo += 1


DEFAULT_OPERATOR_DEFINITIONS: Sequence[OperatorDefinition] = (
    OperatorDefinition(
        nome_operador="insercao",
        variante="mrv_lcv",
        descricao_curta="Insere uma aula escolhida por MRV dinamico com candidato selecionado por LCV aproximado.",
    ),
    OperatorDefinition(
        nome_operador="swap",
        variante="tradicional",
        descricao_curta="Troca completa entre duas aulas ja alocadas.",
    ),
    OperatorDefinition(
        nome_operador="relocate",
        variante="tradicional",
        descricao_curta="Move uma aula alocada para outra opcao viavel do dominio.",
    ),
    OperatorDefinition(
        nome_operador="swap",
        variante="tradicional_busca_local",
        descricao_curta="Troca completa entre duas aulas ja alocadas dentro da busca local.",
    ),
    OperatorDefinition(
        nome_operador="relocate",
        variante="guiado_periodo_modal",
        descricao_curta="Move uma aula para uma opcao viavel guiando a escolha pelo horario modal do curso.",
    ),
    OperatorDefinition(
        nome_operador="swap",
        variante="tradicional_tabu",
        descricao_curta="Troca completa entre duas aulas ja alocadas, amostrada dentro da Tabu Search.",
    ),
    OperatorDefinition(
        nome_operador="relocate",
        variante="tradicional_tabu",
        descricao_curta="Move uma aula alocada para outra opcao viavel do dominio, amostrado dentro da Tabu Search.",
    ),
    OperatorDefinition(
        nome_operador="ruin_recriate",
        variante="padrao_mrv",
        descricao_curta="Remove subconjunto de aulas e reconstrui tentando melhorar FO e inserir nao alocadas.",
    ),
)


def formatar_slot(periodo: Any) -> Optional[str]:
    """Representa dia e horário para exportação, preservando a ausência do período."""
    if periodo is None:
        return None
    dia = getattr(periodo, "dia", None)
    horario = getattr(periodo, "horario", None)
    if dia is None and horario is None:
        return str(periodo)
    return f"({dia},{horario})"


def formatar_recurso(recurso: Any) -> Optional[str]:
    """Obtém um rótulo textual do recurso, preferindo seu código cadastrado."""
    if recurso is None:
        return None
    codigo = getattr(recurso, "codigo", None)
    return str(codigo) if codigo is not None else str(recurso)


def formatar_alocacao(alocacao: Any) -> Tuple[Optional[str], Optional[str]]:
    """Extrai os rótulos de período e recurso, aceitando uma alocação ausente."""
    if alocacao is None:
        return None, None
    return formatar_slot(getattr(alocacao, "periodo", None)), formatar_recurso(
        getattr(alocacao, "recurso", None)
    )


class OperatorMetricsCollector:
    """
    Centraliza a instrumentacao de operadores sem acoplar o solver ao exportador.
    """

    def __init__(self, definitions: Optional[Sequence[OperatorDefinition]] = None) -> None:
        """Inicializa acumuladores vazios e cadastra as definições fornecidas."""
        self._definitions: Dict[Tuple[str, str], OperatorDefinition] = {}
        self._aggregates: Dict[Tuple[str, str], _OperatorAggregate] = {}
        self._movimentos_detalhe: List[Dict[str, Any]] = []

        for definition in definitions or ():
            self.registrar_operador(
                definition.nome_operador,
                definition.variante,
                definition.descricao_curta,
            )

    def registrar_operador(
        self,
        nome_operador: str,
        variante: str,
        descricao_curta: str,
    ) -> None:
        """Cadastra a descrição do operador sem reiniciar suas métricas acumuladas."""
        chave = (nome_operador, variante)
        self._definitions[chave] = OperatorDefinition(
            nome_operador=nome_operador,
            variante=variante,
            descricao_curta=descricao_curta,
        )
        self._aggregates.setdefault(
            chave,
            _OperatorAggregate(
                nome_operador=nome_operador,
                variante=variante,
                descricao_curta=descricao_curta,
            ),
        )

    def _obter_agregado(
        self,
        nome_operador: str,
        variante: str,
        descricao_curta: str,
    ) -> _OperatorAggregate:
        """Garante o cadastro e devolve o acumulador da combinação operador e variante."""
        self.registrar_operador(nome_operador, variante, descricao_curta)
        return self._aggregates[(nome_operador, variante)]

    def registrar_tentativa(
        self,
        *,
        nome_operador: str,
        variante: str,
        descricao_curta: str,
        viavel: bool,
        duracao_s: float,
        objetivo_antes: Optional[float] = None,
        objetivo_depois: Optional[float] = None,
        observacoes: Optional[str] = None,
    ) -> None:
        """Conta a tentativa e o tempo; acumula FO somente quando o movimento é viável."""
        agregado = self._obter_agregado(nome_operador, variante, descricao_curta)
        agregado.tentados += 1
        agregado.tempo_total_s += float(duracao_s)
        agregado.adicionar_observacao(observacoes)

        if viavel:
            agregado.viaveis += 1
            agregado.acumular_objetivos(objetivo_antes, objetivo_depois)

    def registrar_aceite(
        self,
        *,
        nome_operador: str,
        variante: str,
        descricao_curta: str,
        duracao_s: float = 0.0,
        objetivo_antes: Optional[float] = None,
        objetivo_depois: Optional[float] = None,
        acumular_objetivos: bool = False,
        observacoes: Optional[str] = None,
    ) -> None:
        """Conta aceitações e melhorias, com acumulação opcional dos objetivos."""
        agregado = self._obter_agregado(nome_operador, variante, descricao_curta)
        agregado.aceitos += 1
        agregado.tempo_total_s += float(duracao_s)
        agregado.adicionar_observacao(observacoes)

        if (
            objetivo_antes is not None
            and objetivo_depois is not None
            and objetivo_depois < objetivo_antes
        ):
            agregado.melhorias += 1

        if acumular_objetivos:
            agregado.acumular_objetivos(objetivo_antes, objetivo_depois)

    def registrar_movimento(
        self,
        *,
        etapa: str,
        iteracao: Optional[int],
        nome_operador: str,
        variante: str,
        descricao_curta: str,
        aula_1: Optional[str] = None,
        aula_2: Optional[str] = None,
        slot_antes: Optional[str] = None,
        slot_depois: Optional[str] = None,
        recurso_antes: Optional[str] = None,
        recurso_depois: Optional[str] = None,
        objetivo_antes: Optional[float] = None,
        objetivo_depois: Optional[float] = None,
        aceito: bool = False,
        viavel: bool = False,
        motivo: Optional[str] = None,
        duracao_ms: Optional[float] = None,
    ) -> None:
        """Guarda uma linha de diagnóstico com alocações, delta de FO e duração em ms."""
        self.registrar_operador(nome_operador, variante, descricao_curta)
        delta_objetivo = None
        if objetivo_antes is not None and objetivo_depois is not None:
            delta_objetivo = float(objetivo_depois - objetivo_antes)

        self._movimentos_detalhe.append(
            {
                "etapa": etapa,
                "iteracao": iteracao,
                "nome_operador": nome_operador,
                "variante": variante,
                "aula_1": aula_1,
                "aula_2": aula_2,
                "slot_antes": slot_antes,
                "slot_depois": slot_depois,
                "recurso_antes": recurso_antes,
                "recurso_depois": recurso_depois,
                "objetivo_antes": objetivo_antes,
                "objetivo_depois": objetivo_depois,
                "delta_objetivo": delta_objetivo,
                "aceito": aceito,
                "viavel": viavel,
                "motivo": motivo,
                "duracao_ms": round(float(duracao_ms), 6) if duracao_ms is not None else None,
            }
        )

    def linhas_operadores_resumo(self) -> List[Dict[str, Any]]:
        """Calcula médias de FO e tempo e devolve os totais organizados por operador."""
        linhas: List[Dict[str, Any]] = []

        for chave in sorted(self._aggregates):
            agregado = self._aggregates[chave]

            if agregado.cont_objetivo > 0:
                objetivo_antes = agregado.soma_objetivo_antes / agregado.cont_objetivo
                objetivo_depois = agregado.soma_objetivo_depois / agregado.cont_objetivo
                delta_objetivo = agregado.soma_delta_objetivo / agregado.cont_objetivo
            else:
                objetivo_antes = None
                objetivo_depois = None
                delta_objetivo = None

            tempo_medio_ms = 0.0
            if agregado.tentados > 0:
                tempo_medio_ms = (agregado.tempo_total_s * 1000.0) / agregado.tentados

            linhas.append(
                {
                    "nome_operador": agregado.nome_operador,
                    "variante": agregado.variante,
                    "descricao_curta": agregado.descricao_curta,
                    "tentados": agregado.tentados,
                    "viaveis": agregado.viaveis,
                    "aceitos": agregado.aceitos,
                    "melhorias": agregado.melhorias,
                    "objetivo_antes": (
                        round(objetivo_antes, 6) if objetivo_antes is not None else None
                    ),
                    "objetivo_depois": (
                        round(objetivo_depois, 6) if objetivo_depois is not None else None
                    ),
                    "delta_objetivo": (
                        round(delta_objetivo, 6) if delta_objetivo is not None else None
                    ),
                    "tempo_total_s": round(agregado.tempo_total_s, 6),
                    "tempo_medio_ms": round(tempo_medio_ms, 6),
                    "observacoes": " | ".join(agregado.observacoes),
                }
            )

        return linhas

    def linhas_movimentos_detalhe(self) -> List[Dict[str, Any]]:
        """Projeta os movimentos nas colunas previstas para a exportação."""
        return [
            {coluna: linha.get(coluna) for coluna in MOVIMENTOS_DETALHE_COLUNAS}
            for linha in self._movimentos_detalhe
        ]

    def linhas_metadata_operadores(self) -> List[Dict[str, Any]]:
        """Produz linhas com as descrições dos operadores cadastrados."""
        linhas: List[Dict[str, Any]] = []
        for chave in sorted(self._definitions):
            definition = self._definitions[chave]
            linhas.append(
                {
                    "tipo": "operador",
                    "campo": None,
                    "valor": None,
                    "nome_operador": definition.nome_operador,
                    "variante": definition.variante,
                    "descricao_curta": definition.descricao_curta,
                }
            )
        return linhas
