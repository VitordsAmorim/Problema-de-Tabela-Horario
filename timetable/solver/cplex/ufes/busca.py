"""Resolução CPLEX local, diagnóstico de licença e estados sem falsa prova de ótimo."""

import math
import platform
import time
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path

from .modelo import construir, dados_lineares, dependencia, diagnostico_formulacao


def capacidades(solver: str) -> dict:
    """Declara quais recursos cada backend oferece, evitando equiparar opções sem equivalente."""
    if solver not in {'cplex', 'highs', 'glpk'}:
        raise ValueError(f'Solver MILP desconhecido: {solver}')
    return {'inicio_mip': solver != 'glpk', 'threads_configuraveis': solver != 'glpk',
            'seed_aplicada': solver != 'glpk', 'gap_absoluto_configuravel': solver != 'glpk',
            'limite_memoria_arvore': solver == 'cplex',
            'eventos_incumbente': solver != 'glpk', 'nos_processados': solver != 'glpk'}


@dataclass(frozen=True)
class ParametrosCPLEX:
    """Define limites, tolerâncias e recursos do MILP compartilhados pelos adaptadores."""
    tempo_max_s: float = 60.0
    threads: int = 1
    seed: int = 7
    gap_relativo: float = 0.0
    gap_absoluto: float = 0.0
    memoria_arvore_mb: float = 512.0

    def validar(self):
        """Rejeita parâmetros não finitos, limites inválidos e sementes fora da faixa aceita."""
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
    """Identifica Python, DOcplex e runtime CPLEX sem inferir a licença pela versão."""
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


def finito(valor):
    """Converte valores numéricos utilizáveis; ausências e sentinelas de infinito viram None."""
    if valor is not None and math.isfinite(valor) and abs(valor) < 1e19:
        return float(valor)
    return None


def classificar(codigo: int, texto: str, factivel: bool) -> tuple[str, str]:
    """Distingue certificados de ótimo ou inviabilidade de paradas sem prova."""
    if codigo in {1, 101} and factivel:
        return 'otimo_comprovado', 'otimalidade'
    if codigo == 102 and factivel:
        return 'otimo_por_tolerancia', 'tolerancia_gap'
    if codigo in {3, 103} and not factivel:
        return 'inviavel_comprovado', 'inviabilidade'
    texto = texto.lower()
    motivo = ('tempo' if 'time limit' in texto else
              'memoria' if 'memory' in texto else
              'nos' if 'node limit' in texto else
              'interrupcao' if 'abort' in texto else 'outro')
    return ('factivel_sem_prova' if factivel else 'sem_solucao_encontrada'), motivo


def pico_memoria_mb():
    """Pico RSS do processo, não atribuído exclusivamente ao solver; Windows nesta máquina."""
    if platform.system() != 'Windows':
        return None
    import ctypes
    from ctypes import wintypes
    class Contadores(ctypes.Structure):
        """Espelha a estrutura de memória de processo consultada na API do Windows."""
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
           diagnostico: Path | None = None) -> dict:
    """Monta ou resolve o MILP UFES e registra solução validada, certificados e motivo da parada."""
    params = parametros or ParametrosCPLEX()
    params.validar()
    env = ambiente()
    inicio = time.perf_counter()
    formulacao = construir(contexto, referencia=referencia)
    m = formulacao.modelo
    try:
        m.parameters.timelimit = params.tempo_max_s
        m.parameters.threads = params.threads
        m.parameters.randomseed = params.seed
        m.parameters.parallel = 1
        m.parameters.clocktype = 2
        m.parameters.mip.tolerances.mipgap = params.gap_relativo
        m.parameters.mip.tolerances.absmipgap = params.gap_absoluto
        m.parameters.mip.tolerances.integrality = 1e-6
        m.parameters.mip.limits.treememory = params.memoria_arvore_mb
        # Sem arquivos de árvore em disco gerados implicitamente.
        m.parameters.mip.strategy.file = 0
        if inicio_mip is not None:
            formulacao.inicio_mip(inicio_mip)
        tamanho = {'variaveis': m.number_of_variables, 'restricoes': m.number_of_constraints,
                   'variaveis_alocacao': len(formulacao.variaveis)}
        dados = {'ambiente': env, 'tamanho': tamanho, 'parametros': asdict(params),
                 'capacidades': capacidades('cplex'),
                 'diagnostico_formulacao': diagnostico_formulacao(formulacao, dados_lineares(m)),
                 'inicio_mip': inicio_mip is not None, 'solucao': None, 'avaliacao': None,
                 'limite_inferior': None, 'gap_relativo': None, 'gap_absoluto': None,
                 'nos_processados': 0, 'codigo_status': None, 'status_solver': None,
                 'eventos_melhoria': [], 'tempo_deterministico': None,
                 'tempo_solver_s': None}
        if diagnostico:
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
                """Captura as melhorias anunciadas pelo CPLEX durante a resolução."""
                def __init__(self):
                    """Escuta eventos de soluções e inicia o melhor objetivo observado em
                    infinito.
                    """
                    super().__init__(ProgressClock.Solutions)
                    self.melhor = math.inf

                def notify_progress(self, p):
                    """Registra apenas novas incumbentes, com tempo, limite inferior e nós
                    processados.
                    """
                    if p.has_incumbent and p.current_objective < self.melhor:
                        self.melhor = p.current_objective
                        dados['eventos_melhoria'].append({
                            'tempo_s': p.time, 'fo_solver': p.current_objective,
                            'limite_inferior': finito(p.best_bound),
                            'nos': p.current_nb_nodes})
            m.add_progress_listener(Melhorias())
            from docplex.mp.utils import DOcplexLimitsExceeded
            log = (diagnostico / 'cplex.log').open('x', encoding='utf-8') if diagnostico else None
            try:
                resultado = m.solve(log_output=log or False)
            except DOcplexLimitsExceeded as exc:
                dados.update(status='limite_licenca', motivo_parada='licenca', erro=str(exc))
                dados['ambiente']['licenca'] = 'limite_community_detectado'
            except KeyboardInterrupt:
                # Uma interrupção Python pode ocorrer antes de DOcplex montar SolveDetails.
                # Recupera apenas a incumbente nativa, sempre com validação canônica.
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
                # Não inferir certificado/bound/gap de uma chamada interrompida.
            else:
                detalhe = m.solve_details
                status, motivo = classificar(detalhe.status_code, detalhe.status,
                                             resultado is not None)
                dados.update(status=status, motivo_parada=motivo,
                             codigo_status=detalhe.status_code, status_solver=detalhe.status,
                             nos_processados=detalhe.nb_nodes_processed,
                             tempo_deterministico=finito(detalhe.deterministic_time),
                             tempo_solver_s=finito(detalhe.time))
                if status != 'inviavel_comprovado':
                    dados['limite_inferior'] = finito(detalhe.best_bound)
                if resultado is not None:
                    dados['solucao'], dados['avaliacao'] = formulacao.extrair(resultado)
                    dados['gap_relativo'] = finito(detalhe.mip_relative_gap)
                    bound = dados['limite_inferior']
                    if bound is not None:
                        fo = dados['avaliacao'].objetivo
                        if bound > fo + 1e-4:
                            raise ValueError('Limite inferior CPLEX excede incumbente validada')
                        dados['gap_absoluto'] = max(0., fo - bound)
            finally:
                if log:
                    log.close()
        dados['tempos_s'] = {'montagem': montagem, 'resolucao_e_validacao':
                            time.perf_counter() - t_solve, 'total': time.perf_counter() - inicio}
        dados['pico_rss_processo_mb'] = pico_memoria_mb()
        return dados
    finally:
        m.end()
