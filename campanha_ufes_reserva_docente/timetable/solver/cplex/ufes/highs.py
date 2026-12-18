"""Resolvo a tabela-horário UFES com o HiGHS.

Em ``modelo.construir`` defino as opções admissíveis de cada aula, as restrições da grade
e a soma ponderada das seis penalidades. Aqui traduzo essa formulação para a biblioteca
``highspy``. Ao receber os valores das variáveis, reconstruo a grade com ``ModeloUFES.extrair``
e confiro a factibilidade, cada penalidade e a FO com o avaliador UFES.
"""

import platform
import time
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

from .busca import ParametrosCPLEX, capacidades, finito, pico_memoria_mb
from .modelo import construir, dados_lineares, dependencia, diagnostico_formulacao

# Aceito pequenos desvios numéricos ao ler variáveis declaradas inteiras.
TOLERANCIA_INTEIRO = 1e-5
PARAMETROS_SEM_EQUIVALENTE = ('memoria_arvore_mb',)


def dependencia_highs():
    """Carrego a interface Python do HiGHS quando preciso deste solver."""
    try:
        import highspy
    except ImportError as exc:
        raise RuntimeError('HiGHS opcional ausente. Instale highspy do lock '
                           'config/ufes/requirements-cplex-lock.txt no .venv; '
                           'ALNS/BRKGA não precisam dessa extensão.') from exc
    return highspy


def ambiente() -> dict:
    """Registro a máquina e as versões usadas para que eu possa identificar esta execução."""
    dependencia()
    highspy = dependencia_highs()
    return {'python': platform.python_version(), 'docplex': version('docplex'),
            'highspy': version('highspy'), 'highs_runtime': highspy.Highs().version(),
            'plataforma': platform.platform(), 'maquina': platform.node(), 'licenca': 'MIT'}


def classificar(nome: str, factivel: bool, prova_exata: bool) -> tuple[str, str]:
    """Traduzo o estado final e uso o gap para distinguir prova de parada por tolerância."""
    if nome == 'kOptimal' and factivel:
        return (('otimo_comprovado', 'otimalidade') if prova_exata
                else ('otimo_por_tolerancia', 'tolerancia_gap'))
    if nome == 'kInfeasible' and not factivel:
        return 'inviavel_comprovado', 'inviabilidade'
    motivo = {'kTimeLimit': 'tempo', 'kMemoryLimit': 'memoria', 'kInterrupt': 'interrupcao',
              'kHighsInterrupt': 'interrupcao'}.get(nome, 'outro')
    return ('factivel_sem_prova' if factivel else 'sem_solucao_encontrada'), motivo


def gap_nulo(fo: float, limite: float | None) -> bool:
    """Verifico se a distância da FO ao limite inferior cabe na tolerância numérica."""
    return limite is not None and fo - limite <= max(1e-6, 1e-9 * abs(fo))


@dataclass
class ModeloHiGHS:
    """Guardo o modelo HiGHS e a correspondência entre suas colunas e as variáveis UFES."""

    highs: Any
    variaveis: list
    inteiras: list[bool]
    custos: list[float]
    offset: float
    nao_nulos: int
    # Conto exigências impossíveis, como alocar uma aula que ficou sem opção de horário.
    linhas_vazias_inviaveis: int
    linear: dict


def converter(modelo, highspy) -> ModeloHiGHS:
    """Copio as variáveis, a FO e as restrições do modelo linear comum para o HiGHS."""
    import numpy as np

    linear = dados_lineares(modelo)
    variaveis, tipos = linear['variaveis'], linear['tipos']
    inf = highspy.kHighsInf
    teto = modelo.infinity

    def limite(valor: float) -> float:
        """Expresso no HiGHS os limites que o DOcplex representa como infinitos."""
        return inf if valor >= teto else -inf if valor <= -teto else float(valor)

    n = len(variaveis)
    custos, offset, lineares = linear['custos'], linear['offset'], linear['linhas']
    inicios: list[int] = []
    indices: list[int] = []
    valores: list[float] = []
    baixo: list[float] = []
    alto: list[float] = []
    vazias_inviaveis = 0
    # Para cada restrição guardo só os coeficientes diferentes de zero. Por exemplo,
    # na escolha de sala de uma aula só aparecem as opções admitidas para aquela aula.
    # Uso dois limites iguais para uma igualdade e deixo um lado livre para ≤ ou ≥.
    for ct in lineares:
        rhs, sentido = ct['rhs'], ct['sentido']
        inicios.append(len(indices))
        for j, c in ct['termos']:
            indices.append(j)
            valores.append(c)
        baixo.append(-inf if sentido == 'L' else rhs)
        alto.append(inf if sentido == 'G' else rhs)
        if len(indices) == inicios[-1] and not baixo[-1] - 1e-9 <= 0 <= alto[-1] + 1e-9:
            vazias_inviaveis += 1
    h = highspy.Highs()
    h.setOptionValue('output_flag', False)
    h.addVars(n, np.array([limite(v.lb) for v in variaveis], dtype=np.float64),
              np.array([limite(v.ub) for v in variaveis], dtype=np.float64))
    todas = np.arange(n, dtype=np.int32)
    # Copio o custo de cada coluna e o termo constante da FO. Os pesos das seis softs
    # já entraram na montagem; aplicar os pesos aqui de novo mudaria o problema.
    h.changeColsCost(n, todas, np.array(custos, dtype=np.float64))
    h.changeObjectiveOffset(offset)
    if lineares:
        h.addRows(len(lineares), np.array(baixo, dtype=np.float64),
                  np.array(alto, dtype=np.float64), len(indices),
                  np.array(inicios, dtype=np.int32), np.array(indices, dtype=np.int32),
                  np.array(valores, dtype=np.float64))
    # Mantenho inteiras as escolhas discretas e as contagens auxiliares declaradas inteiras.
    # Uma escolha binária tem também os limites 0 e 1 que copiei acima.
    inteiras = [t in {'B', 'I'} for t in tipos]
    cols = np.array([j for j, i in enumerate(inteiras) if i], dtype=np.int32)
    if len(cols):
        tipo = int(highspy.HighsVarType.kInteger)
        h.changeColsIntegrality(len(cols), cols, np.full(len(cols), tipo, dtype=np.uint8))
    if h.getNumCol() != n or h.getNumRow() != len(lineares) or h.getNumNz() != len(indices):
        raise ValueError('Conversão HiGHS incompleta')
    return ModeloHiGHS(h, variaveis, inteiras, custos, offset, len(indices), vazias_inviaveis,
                       linear)


def _inicio_mip(modelo, conv: ModeloHiGHS) -> int:
    """Entrego ao HiGHS a grade inicial, se fornecida, e deixo que complete as auxiliares."""
    import numpy as np

    coluna = {v.index: j for j, v in enumerate(conv.variaveis)}
    total = 0
    for inicio, _ in modelo.iter_mip_starts():
        pares = sorted((coluna[v.index], float(x)) for v, x in inicio.iter_var_values())
        if pares:
            conv.highs.setSolution(len(pares), np.array([j for j, _ in pares], dtype=np.int32),
                                   np.array([x for _, x in pares], dtype=np.float64))
            total += 1
    return total


def solucao_docplex(modelo, conv: ModeloHiGHS, brutos):
    """Reconstruo a solução no formato que o verificador da formulação sabe ler."""
    valores = [float(x) for x in brutos]
    for j, inteira in enumerate(conv.inteiras):
        if inteira:
            arredondado = round(valores[j])
            if abs(valores[j] - arredondado) > TOLERANCIA_INTEIRO:
                raise ValueError('HiGHS devolveu coluna inteira fora da tolerância')
            valores[j] = float(arredondado)
    # Refaço a FO linear com os valores aceitos e o termo constante. Em buscar(), ainda
    # confiro essa soma a partir das aulas da grade, usando o avaliador independente.
    fo = conv.offset + sum(c * x for c, x in zip(conv.custos, valores, strict=True))
    return modelo.new_solution(var_value_dict=dict(zip(conv.variaveis, valores, strict=True)),
                               objective_value=fo)


def resolver(modelo, **opcoes) -> tuple[Any, str]:
    """Resolvo um modelo linear já montado e devolvo o estado e a solução disponível."""
    highspy = dependencia_highs()
    conv = converter(modelo, highspy)
    if conv.linhas_vazias_inviaveis:
        return None, 'kInfeasible'
    _inicio_mip(modelo, conv)
    for chave, valor in {'threads': 1, 'mip_rel_gap': 0.0, 'mip_abs_gap': 0.0,
                         **opcoes}.items():
        conv.highs.setOptionValue(chave, valor)
    conv.highs.run()
    # Consulto separadamente se o HiGHS conseguiu produzir uma solução para o modelo.
    estado = conv.highs.getModelStatus().name
    if (int(conv.highs.getInfo().primal_solution_status)
            != int(highspy.kSolutionStatusFeasible)):
        return None, estado
    return solucao_docplex(modelo, conv, conv.highs.getSolution().col_value), estado


def buscar(contexto, *, referencia=None, inicio_mip=None,
           parametros: ParametrosCPLEX | None = None, montar_apenas: bool = False,
           diagnostico: Path | None = None,
           medir_resolucao: Callable[[], AbstractContextManager] = nullcontext) -> dict:
    """Preparo o MILP UFES, acompanho a busca do HiGHS e valido a melhor grade obtida."""
    params = parametros or ParametrosCPLEX()
    params.validar()
    env = ambiente()
    highspy = dependencia_highs()
    inicio = time.perf_counter()
    # Uso a referência para respeitar as aulas fixas. Se recebi uma sugestão de grade
    # para iniciar a busca, entrego essa sugestão à parte, como início MIP.
    formulacao = construir(contexto, referencia=referencia)
    m = formulacao.modelo
    try:
        if inicio_mip is not None:
            formulacao.inicio_mip(inicio_mip)
        t_conversao = time.perf_counter()
        conv = converter(m, highspy)
        conversao = time.perf_counter() - t_conversao
        h = conv.highs
        # Registro as dimensões e a assinatura da matriz para comparar esta formulação
        # com a que chegou aos outros solvers na mesma instância.
        tamanho = {'variaveis': m.number_of_variables, 'restricoes': m.number_of_constraints,
                   'variaveis_alocacao': len(formulacao.variaveis)}
        dados: dict[str, Any] = {
            'ambiente': env, 'tamanho': tamanho, 'parametros': asdict(params),
            'capacidades': capacidades('highs'),
            'diagnostico_formulacao': diagnostico_formulacao(formulacao, conv.linear),
            'parametros_sem_equivalente': list(PARAMETROS_SEM_EQUIVALENTE),
            'inicio_mip': inicio_mip is not None, 'solucao': None, 'avaliacao': None,
            'limite_inferior': None, 'gap_relativo': None, 'gap_absoluto': None,
            'gap_relativo_solver': None, 'nao_nulos': conv.nao_nulos,
            'nos_processados': 0, 'codigo_status': None, 'status_solver': None,
            'eventos_melhoria': [], 'tempo_deterministico': None, 'tempo_solver_s': None}
        if inicio_mip is not None:
            dados['inicios_mip_repassados'] = _inicio_mip(m, conv)
        if diagnostico:
            # Salvo os dois formatos para inspeção. A conversão usada na busca já está em memória.
            diagnostico.mkdir(parents=True, exist_ok=False)
            m.export_as_lp(str(diagnostico / 'modelo.lp'))
            h.writeModel(str(diagnostico / 'modelo_highs.mps'))
        montagem = time.perf_counter() - inicio
        t_solve = time.perf_counter()
        if montar_apenas:
            dados.update(status='modelo_montado', motivo_parada='montagem')
        elif conv.linhas_vazias_inviaveis:
            # Mesmo que o HiGHS trate o modelo sem colunas como vazio, consigo provar a
            # inviabilidade ao encontrar uma linha impossível, como 0 = 1.
            dados.update(status='inviavel_comprovado', motivo_parada='inviabilidade',
                         status_solver='restrição sem variáveis inviável na conversão',
                         tempo_solver_s=0.0)
        else:
            opcoes: dict[str, bool | int | float | str] = {
                'time_limit': float(params.tempo_max_s), 'threads': params.threads,
                'random_seed': params.seed, 'mip_rel_gap': float(params.gap_relativo),
                'mip_abs_gap': float(params.gap_absoluto),
                'output_flag': diagnostico is not None, 'log_to_console': False,
            }
            if diagnostico:
                opcoes['log_file'] = str(diagnostico / 'highs.log')
            for chave, valor in opcoes.items():
                if h.setOptionValue(chave, valor) != highspy.HighsStatus.kOk:
                    raise ValueError(f'Opção HiGHS recusada: {chave}={valor}')

            def melhoria(evento):
                """Anoto o instante e a FO de cada melhoria anunciada durante a busca."""
                saida = evento.data_out
                fo_evento = float(saida.objective_function_value)
                limite_evento = finito(saida.mip_dual_bound)
                # Antes da primeira relaxação posso receber a FO da própria grade como
                # limite. Reservo a verificação de otimalidade para o estado final.
                if limite_evento is not None and limite_evento >= fo_evento - 1e-9:
                    limite_evento = None
                registro_evento = {
                    'tempo_s': float(saida.running_time), 'fo_solver': fo_evento,
                    'limite_inferior': limite_evento, 'nos': int(saida.mip_node_count)}
                if medir_resolucao is not nullcontext:
                    registro_evento['tempo_interno_highs_s'] = registro_evento['tempo_s']
                    registro_evento['tempo_s'] = time.perf_counter() - t_solver
                dados['eventos_melhoria'].append(registro_evento)

            h.cbMipImprovingSolution.subscribe(melhoria)
            h.HandleKeyboardInterrupt = True
            with medir_resolucao():
                # Cronometro a chamada que busca a grade e tenta provar o ótimo.
                t_solver = time.perf_counter()
                h.solve()
                dados['tempo_solver_s'] = time.perf_counter() - t_solver
            estado = h.getModelStatus()
            info = h.getInfo()
            factivel = (int(info.primal_solution_status)
                        == int(highspy.kSolutionStatusFeasible))
            limite = finito(info.mip_dual_bound)
            fo_solver = finito(info.objective_function_value) if factivel else None
            status, motivo = classificar(estado.name, factivel,
                                         fo_solver is not None and gap_nulo(fo_solver, limite))
            dados.update(status=status, motivo_parada=motivo, codigo_status=int(estado),
                         status_solver=h.modelStatusToString(estado),
                         nos_processados=int(info.mip_node_count),
                         gap_relativo_solver=finito(info.mip_gap) if factivel else None)
            if status != 'inviavel_comprovado':
                dados['limite_inferior'] = limite
            if factivel:
                # Confiro as escolhas de aula e as seis softs antes de publicar a FO e o gap.
                dados['solucao'], dados['avaliacao'] = formulacao.extrair(
                    solucao_docplex(m, conv, h.getSolution().col_value))
                fo = dados['avaliacao'].objetivo
                if limite is not None:
                    if limite > fo + 1e-4:
                        raise ValueError('Limite inferior HiGHS excede incumbente validada')
                    # Desconto a imprecisão numérica, como limite 19,99999999999999 para FO 20.
                    dados['gap_absoluto'] = 0. if gap_nulo(fo, limite) else max(0., fo - limite)
                    # Uso a mesma escala do CPLEX e protejo a divisão quando a FO vale zero.
                    dados['gap_relativo'] = dados['gap_absoluto'] / (1e-10 + abs(fo))
        dados['tempos_s'] = {'montagem': montagem, 'conversao_highs': conversao,
                             'resolucao_e_validacao': time.perf_counter() - t_solve,
                             'total': time.perf_counter() - inicio}
        dados['pico_rss_processo_mb'] = pico_memoria_mb()
        return dados
    finally:
        m.end()
