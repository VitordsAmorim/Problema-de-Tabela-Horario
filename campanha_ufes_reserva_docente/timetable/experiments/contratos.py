"""Contratos dos registros canônicos, antes da compactação para armazenamento.

TypedDict documenta e verifica os produtores sem acrescentar campos ao JSON.
Blocos extensíveis (parâmetros por solver, diagnóstico e metadados externos)
continuam dicionários; as validações canônicas de leitura permanecem obrigatórias.
As grafias históricas distintas dos orçamentos UFES/ITC são preservadas.
"""

from typing import Any, Literal, NotRequired, TypedDict

PerfilArmazenamento = Literal["compacto", "diagnostico"]


class OpcoesExecucao(TypedDict):
    instancias: list[str]
    variantes_janelas: list[str]
    etapa: Literal["construir", "alns"]
    seed_construcao: int | None
    manifesto_iniciais_obrigatorio: bool
    dir_construtivos: str | None


class OpcoesConstrutivos(TypedDict):
    guloso_restricao_mrv_lcv: bool
    aleatorio: bool
    fo_gulosa_cpp: bool
    fo_elite: bool


class OpcoesALNS(TypedDict):
    executar: bool
    variante: str
    modo: str


class ConfiguracaoExperimento(TypedDict):
    execucao: OpcoesExecucao
    construtivos: OpcoesConstrutivos
    alns: OpcoesALNS
    parametros: dict[str, dict[str, Any]]
    origem: str | None
    overrides_parametros: dict[str, dict[str, Any]]


class PerfilPesos(TypedDict):
    arquivo: str
    pesos_soft: dict[str, float]
    sha256: NotRequired[str]


class LockOpcional(TypedDict):
    sha256: str | None
    dependencias_instaladas_compativeis: dict[str, str]


class AmbienteRegistro(TypedDict, total=False):
    python_version: str
    python_implementation: str
    platform: str
    plataforma: str
    machine: str
    processor: str
    executavel: str
    prefixo: str
    prefixo_base: str
    em_virtualenv: bool
    lock_sha256: str | None
    lock_n_pacotes: int | None
    timetable_instalado: bool
    dependencias: dict[str, str]
    dependencias_fora_do_lock: list[str]
    locks_opcionais: dict[str, LockOpcional]
    dependencias_nao_declaradas: list[str]
    python: str
    docplex: str
    cplex: str
    licenca: str


class IdentidadeInstancia(TypedDict):
    caminho: str
    tamanho_bytes: int | None
    sha256: str | None


class ConfiguracaoRegistro(TypedDict, total=False):
    run_id: str
    timestamp: str
    seed: int
    cli_args: dict[str, Any]
    construtivos_a_executar: list[str]
    cli_constants: dict[str, Any]
    solver_params: dict[str, Any]
    pesos_soft: dict[str, float]
    instancias: dict[str, IdentidadeInstancia]
    git: dict[str, Any]
    fontes_sha256: dict[str, str | None] | str
    fontes_digest: str
    ambiente: AmbienteRegistro
    extra: dict[str, Any]
    problema: str
    codigo: dict[str, Any]
    lock_cplex_sha256: str
    motor_brkga: dict[str, Any]


class SolucaoRegistrada(TypedDict):
    alocacoes: list[dict[str, Any]]
    nao_alocadas: int
    total_aulas: NotRequired[int]
    alocadas: NotRequired[int]
    nao_alocadas_ids: NotRequired[list[str]]
    professores_fixos: NotRequired[dict[str, str]]


class AvaliacaoRegistrada(TypedDict):
    objetivo: float
    hard_ok: bool
    soft_custos: dict[str, float]
    soft_penalidades: dict[str, float]
    violacoes_hard: NotRequired[list[str] | dict[str, int]]
    soft_detalhes: NotRequired[dict[str, Any]]
    stats: NotRequired[dict[str, Any]]


class EstadoRegistrado(TypedDict):
    solucao: SolucaoRegistrada
    avaliacao: AvaliacaoRegistrada


class OrcamentoALNS(TypedDict):
    criterio: NotRequired[str]
    horizonte_resfriamento_iteracoes: NotRequired[int]
    orcamento_completo: bool
    motivo_parada: str
    iteracoes_solicitadas: NotRequired[int]
    iteracoes_executadas: NotRequired[int]
    teto_tempo_s: NotRequired[float | None]
    iters_solicitadas: NotRequired[int]
    iters_executadas: NotRequired[int]
    tempo_max_s: NotRequired[float | None]
    cronograma_efetivo: NotRequired[dict[str, Any]]


class OrcamentoBRKGA(TypedDict):
    criterio: str
    geracoes_solicitadas: int | None
    geracoes_completas: int
    avaliacoes: int
    avaliacoes_iniciadas: int
    populacao_inicial_avaliada: int
    tempo_max_s: float | None
    orcamento_completo: bool
    motivo_parada: str


class OrcamentoMILP(TypedDict):
    criterio: str
    tempo_max_s: float
    orcamento_completo: bool
    motivo_parada: str


class IdentidadeRegistro(TypedDict):
    versao: int
    run_id: str
    instancia: str
    instancia_sha256: str
    execucao_status: str
    pythonhashseed: str | None
    configuracao: ConfiguracaoRegistro
    tempos_s: dict[str, float]
    variante: NotRequired[str]
    problema: NotRequired[str]
    metodo: NotRequired[str]
    instancia_relativa: NotRequired[str | None]
    status: NotRequired[str]
    protocolo: NotRequired[dict[str, Any]]
    contabilidade: NotRequired[dict[str, Any]]


class RegistroALNS(IdentidadeRegistro):
    tipo: Literal["execucao_alns"]
    seed_alns: int
    construcao: dict[str, Any]
    antes: EstadoRegistrado
    depois: EstadoRegistrado
    comparacao: dict[str, Any]
    parametros_alns: dict[str, Any]
    orcamento: OrcamentoALNS
    alns: dict[str, Any]


class RegistroBRKGA(IdentidadeRegistro):
    tipo: Literal["execucao_brkga"]
    seed_brkga: int
    entrada: dict[str, Any]
    parametros_brkga: dict[str, Any]
    antes: dict[str, Any]
    depois: EstadoRegistrado | None
    orcamento: OrcamentoBRKGA
    brkga: dict[str, Any]
    desempenho: NotRequired[dict[str, Any] | None]


class RegistroMILP(IdentidadeRegistro):
    tipo: Literal["execucao_milp"]
    solver: str
    seed_solver: int
    entrada: dict[str, Any]
    parametros_solver: dict[str, Any]
    depois: EstadoRegistrado | None
    orcamento: OrcamentoMILP
    milp: dict[str, Any]


RegistroExecucao = RegistroALNS | RegistroBRKGA | RegistroMILP
