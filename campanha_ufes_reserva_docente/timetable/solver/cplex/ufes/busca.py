"""Resolvo com o CPLEX a grade UFES que descrevi em modelo.py.

Em construir() já defini as alocações permitidas e a soma das seis penalidades.
Aqui escolho quanto tempo dou à busca e guardo o que o solver conseguiu provar.
"""

import math
import platform
import time
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path

from .modelo import construir, dados_lineares, dependencia, diagnostico_formulacao


def capacidades(solver: str) -> dict:
    """Indico quais controles e medições posso usar ao comparar os três solvers."""
    if solver not in {'cplex', 'highs', 'glpk'}:
        raise ValueError(f'Solver MILP desconhecido: {solver}')
    return {'inicio_mip': solver != 'glpk', 'threads_configuraveis': solver != 'glpk',
            'seed_aplicada': solver != 'glpk', 'gap_absoluto_configuravel': solver != 'glpk',
            'limite_memoria_arvore': solver == 'cplex',
            'eventos_incumbente': True, 'nos_processados': solver != 'glpk'}


@dataclass(frozen=True)
class ParametrosCPLEX:
    """Reúno o orçamento da busca e os critérios pelos quais aceito encerrá-la."""
    tempo_max_s: float = 60.0
    threads: int = 1
    seed: int = 7
    gap_relativo: float = 0.0
    gap_absoluto: float = 0.0
    memoria_arvore_mb: float = 512.0

    def validar(self):
        """Confiro os limites antes de montar a grade ou ocupar uma thread de busca."""
        for nome in ('tempo_max_s', 'gap_relativo', 'gap_absoluto', 'memoria_arvore_mb'):
            v = getattr(self, nome)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise ValueError(f'Parâmetro CPLEX inválido: {nome}')
        if (self.tempo_max_s <= 0 or self.memoria_arvore_mb <= 0
                or self.gap_relativo < 0 or self.gap_absoluto < 0):
            raise ValueError('Limites CPLEX inválidos')
        if (type(self.threads) is not int or self.threads < 1
                or type(self.seed) is not int or not 0 <= self.seed <= 2100000000):
            raise ValueError('Threads ou semente CPLEX inválidos')


def ambiente() -> dict:
    """Identifico a máquina e a versão da biblioteca que vai resolver a instância."""
    dependencia()
    try:
        import cplex
    except ImportError as exc:
        raise RuntimeError('Runtime CPLEX ausente; instale '
                           'config/ufes/requirements-cplex-lock.txt') from exc
    with cplex.Cplex() as cpx:
        runtime = cpx.get_version()
    return {'python': platform.python_version(), 'docplex': version('docplex'),
            'cplex_pacote': version('cplex'), 'cplex_runtime': runtime,
            'plataforma': platform.platform(), 'maquina': platform.node(),
            'licenca': 'nao_inferida_da_versao'}


def finito(valor: float | None) -> float | None:
    """Guardo só medidas utilizáveis, pois o solver também devolve sentinelas de infinito."""
    if valor is not None and math.isfinite(valor) and abs(valor) < 1e19:
        return float(valor)
    return None


def classificar(codigo: int, texto: str, factivel: bool) -> tuple[str, str]:
    """Leio o certificado do CPLEX e registro separadamente por que a busca terminou."""
    if codigo in {1, 101} and factivel:
        return 'otimo_comprovado', 'otimalidade'
    if codigo == 102 and factivel:
        return 'otimo_por_tolerancia', 'tolerancia_gap'
    if codigo in {3, 103} and not factivel:
        return 'inviavel_comprovado', 'inviabilidade'
    # Se o prazo acabou, ainda posso ter uma grade válida. Para chamá-la de ótima,
    # preciso também da prova de que nenhuma outra grade tem custo menor.
    texto = texto.lower()
    motivo = ('tempo' if 'time limit' in texto else
              'memoria' if 'memory' in texto else
              'nos' if 'node limit' in texto else
              'interrupcao' if 'abort' in texto else 'outro')
    return ('factivel_sem_prova' if factivel else 'sem_solucao_encontrada'), motivo


def pico_memoria_mb():
    """Meço no Windows o pico de memória de todo o processo que executou a busca."""
    if platform.system() != 'Windows':
        return None
    import ctypes
    from ctypes import wintypes
    class Contadores(ctypes.Structure):
        # Mantenho a ordem dos campos esperada pela API do Windows para ler o pico (peak).
        _fields_ = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD)] + [
            (k, ctypes.c_size_t) for k in ('peak', 'rss', 'pp', 'p', 'pnp', 'np', 'pf', 'ppf')]
    c = Contadores()
    c.cb = ctypes.sizeof(c)
    get_process = ctypes.windll.kernel32.GetCurrentProcess
    get_process.restype = wintypes.HANDLE
    info = ctypes.windll.psapi.GetProcessMemoryInfo
    info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Contadores), wintypes.DWORD]
    return c.peak / 1024 ** 2 if info(get_process(), ctypes.byref(c), c.cb) else None


def buscar(contexto, *, referencia=None, inicio_mip=None,
           parametros: ParametrosCPLEX | None = None, montar_apenas: bool = False,
           diagnostico: Path | None = None,
           medir_resolucao: Callable[[], AbstractContextManager] = nullcontext) -> dict:
    """Monto o MILP, peço sua resolução e reconstruo a grade para conferir o resultado."""
    params = parametros or ParametrosCPLEX()
    params.validar()
    env = ambiente()
    inicio = time.perf_counter()
    # A referência fornece o professor das aulas fixas. Já o início MIP, quando
    # fornecido abaixo, oferece ao CPLEX uma primeira grade para tentar melhorar.
    formulacao = construir(contexto, referencia=referencia)
    m = formulacao.modelo
    try:
        # Uso tempo de parede e guardo as tolerâncias de parada. O gap mede a
        # distância entre a melhor FO encontrada e o limite inferior para o ótimo.
        m.parameters.timelimit = params.tempo_max_s
        m.parameters.threads = params.threads
        m.parameters.randomseed = params.seed
        m.parameters.parallel = 1
        m.parameters.clocktype = 2
        m.parameters.mip.tolerances.mipgap = params.gap_relativo
        m.parameters.mip.tolerances.absmipgap = params.gap_absoluto
        m.parameters.mip.tolerances.integrality = 1e-6
        m.parameters.mip.limits.treememory = params.memoria_arvore_mb
        # Mantenho a árvore de busca em memória.
        m.parameters.mip.strategy.file = 0
        if inicio_mip is not None:
            formulacao.inicio_mip(inicio_mip)
        tamanho = {'variaveis': m.number_of_variables, 'restricoes': m.number_of_constraints,
                   'variaveis_alocacao': len(formulacao.variaveis)}
        eventos: list[dict[str, float | None]] = []
        dados = {'ambiente': env, 'tamanho': tamanho, 'parametros': asdict(params),
                 'capacidades': capacidades('cplex'),
                 'diagnostico_formulacao': diagnostico_formulacao(formulacao, dados_lineares(m)),
                 'inicio_mip': inicio_mip is not None, 'solucao': None, 'avaliacao': None,
                 'limite_inferior': None, 'gap_relativo': None, 'gap_absoluto': None,
                 'nos_processados': 0, 'codigo_status': None, 'status_solver': None,
                 'eventos_melhoria': eventos, 'tempo_deterministico': None,
                 'tempo_solver_s': None}
        if diagnostico:
            # Exporto a formulação que entregarei ao CPLEX para poder inspecionar suas equações.
            diagnostico.mkdir(parents=True, exist_ok=False)
            m.export_as_lp(str(diagnostico / 'modelo.lp'))
            m.export_as_mps(str(diagnostico / 'modelo.mps'))
        montagem = time.perf_counter() - inicio
        t_solve = time.perf_counter()
        if montar_apenas:
            dados.update(status='modelo_montado', motivo_parada='montagem')
        else:
            from docplex.mp.progress import ProgressClock, ProgressListener
            class Melhorias(ProgressListener):
                """Acompanho quando o CPLEX encontra uma grade de custo menor."""

                def __init__(self):
                    # Começo em infinito para incluir a primeira grade encontrada.
                    super().__init__(ProgressClock.Solutions)
                    self.melhor = math.inf

                def notify_progress(self, p):
                    # Guardo a FO anunciada e o limite conhecido naquele instante.
                    if p.has_incumbent and p.current_objective < self.melhor:
                        self.melhor = p.current_objective
                        eventos.append({
                            'tempo_s': p.time, 'fo_solver': p.current_objective,
                            'limite_inferior': finito(p.best_bound),
                            'nos': p.current_nb_nodes})
            m.add_progress_listener(Melhorias())
            from docplex.mp.utils import DOcplexLimitsExceeded
            log = (diagnostico / 'cplex.log').open('x', encoding='utf-8') if diagnostico else None
            try:
                # Entrego a formulação ao CPLEX. Ao retornar, ele pode ter uma grade,
                # um certificado ou apenas a informação de que atingiu algum limite.
                with medir_resolucao():
                    resultado = m.solve(log_output=log or False)
            except DOcplexLimitsExceeded as exc:
                # Registro que a licença recusou o tamanho desta formulação.
                dados.update(status='limite_licenca', motivo_parada='licenca', erro=str(exc))
                env['licenca'] = 'limite_community_detectado'
            except KeyboardInterrupt:
                # Se interromper a busca, consulto diretamente a última grade que o
                # CPLEX tem em memória. O resumo do DOcplex pode ainda estar incompleto.
                cpx = m.get_cplex()
                tem_solucao = cpx.solution.is_primal_feasible()
                dados.update(status='factivel_sem_prova' if tem_solucao else
                             'sem_solucao_encontrada', motivo_parada='interrupcao',
                             codigo_status=cpx.solution.get_status(),
                             status_solver=cpx.solution.get_status_string())
                if tem_solucao:
                    valores = cpx.solution.get_values()
                    recuperada = m.new_solution(
                        var_value_dict={v: valores[v.index] for v in m.iter_variables()},
                        objective_value=cpx.solution.get_objective_value())
                    dados['solucao'], dados['avaliacao'] = formulacao.extrair(recuperada)
            else:
                detalhe = m.solve_details
                status, motivo = classificar(detalhe.status_code, detalhe.status,
                                             resultado is not None)
                dados.update(status=status, motivo_parada=motivo,
                             codigo_status=detalhe.status_code, status_solver=detalhe.status,
                             nos_processados=detalhe.nb_nodes_processed,
                             tempo_deterministico=finito(detalhe.deterministic_time),
                             tempo_solver_s=finito(detalhe.time))
                bound = finito(detalhe.best_bound) if status != 'inviavel_comprovado' else None
                dados['limite_inferior'] = bound
                if resultado is not None:
                    # Refaço a grade a partir das variáveis escolhidas. Em extrair()
                    # confiro as regras hard, as seis contagens e a FO pelo avaliador UFES.
                    solucao, avaliacao = formulacao.extrair(resultado)
                    dados['solucao'], dados['avaliacao'] = solucao, avaliacao
                    dados['gap_relativo'] = finito(detalhe.mip_relative_gap)
                    if bound is not None:
                        # Como minimizo a FO, o limite inferior deve ficar abaixo da
                        # melhor grade ou coincidir com ela, dentro da tolerância numérica.
                        fo = avaliacao.objetivo
                        if bound > fo + 1e-4:
                            raise ValueError('Limite inferior CPLEX excede incumbente validada')
                        dados['gap_absoluto'] = max(0., fo - bound)
            finally:
                if log:
                    log.close()
        # Distingo o tempo informado pelo solver do tempo que gasto montando e validando a grade.
        dados['tempos_s'] = {'montagem': montagem, 'resolucao_e_validacao':
                            time.perf_counter() - t_solve, 'total': time.perf_counter() - inicio}
        dados['pico_rss_processo_mb'] = pico_memoria_mb()
        return dados
    finally:
        m.end()
