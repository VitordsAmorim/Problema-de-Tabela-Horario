"""Resolução HiGHS do mesmo MILP DOcplex, convertido em memória e validado por ``extrair``.

A formulação é a de ``modelo.construir``; só o solver muda. Variáveis, restrições lineares e
objetivo são lidos do modelo DOcplex pelo índice interno, sem arquivo LP/MPS intermediário.
A solução volta como ``SolveSolution`` e passa pelo mesmo ``ModeloUFES.extrair`` do CPLEX,
que confere integralidade, grade, cada penalidade e a FO contra o avaliador canônico.
"""

import platform
import time
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

from .busca import ParametrosCPLEX, capacidades, finito, pico_memoria_mb
from .modelo import construir, dados_lineares, dependencia, diagnostico_formulacao

# Arredondamento das colunas inteiras: acima disso a solução é recusada, não corrigida.
TOLERANCIA_INTEIRO = 1e-5
PARAMETROS_SEM_EQUIVALENTE = ('memoria_arvore_mb',)


def dependencia_highs():
    """Importa o HiGHS opcional somente para quem solicita esse backend."""
    try:
        import highspy
    except ImportError as exc:
        raise RuntimeError('HiGHS opcional ausente. Instale highspy do lock '
                           'config/ufes/requirements-cplex-lock.txt no .venv; '
                           'ALNS/BRKGA não precisam dessa extensão.') from exc
    return highspy


def ambiente() -> dict:
    """Registra versões do backend e identificação do ambiente de execução."""
    dependencia()
    highspy = dependencia_highs()
    return {'python': platform.python_version(), 'docplex': version('docplex'),
            'highspy': version('highspy'), 'highs_runtime': highspy.Highs().version(),
            'plataforma': platform.platform(), 'maquina': platform.node(), 'licenca': 'MIT'}


def classificar(nome: str, factivel: bool, prova_exata: bool) -> tuple[str, str]:
    """Mesmos estados do CPLEX; ótimo só com gap final nulo, senão por tolerância."""
    if nome == 'kOptimal' and factivel:
        return (('otimo_comprovado', 'otimalidade') if prova_exata
                else ('otimo_por_tolerancia', 'tolerancia_gap'))
    if nome == 'kInfeasible' and not factivel:
        return 'inviavel_comprovado', 'inviabilidade'
    motivo = {'kTimeLimit': 'tempo', 'kMemoryLimit': 'memoria', 'kInterrupt': 'interrupcao',
              'kHighsInterrupt': 'interrupcao'}.get(nome, 'outro')
    return ('factivel_sem_prova' if factivel else 'sem_solucao_encontrada'), motivo


def gap_nulo(fo: float, limite: float | None) -> bool:
    """Confere se objetivo e limite inferior coincidem dentro da tolerância numérica."""
    return limite is not None and fo - limite <= max(1e-6, 1e-9 * abs(fo))


@dataclass
class ModeloHiGHS:
    """Mantém a instância HiGHS e o mapeamento da formulação linear compartilhada."""
    highs: Any
    variaveis: list
    inteiras: list[bool]
    custos: list[float]
    offset: float
    nao_nulos: int
    # Restrição sem variáveis e com lado direito impossível (ex.: aula de domínio vazio).
    linhas_vazias_inviaveis: int = 0
    linear: dict | None = None


def converter(modelo, highspy) -> ModeloHiGHS:
    """Cópia exata do modelo DOcplex; recusa qualquer construção que não seja MILP linear."""
    import numpy as np

    linear = dados_lineares(modelo)
    variaveis, tipos = linear['variaveis'], linear['tipos']
    inf = highspy.kHighsInf
    teto = modelo.infinity

    def limite(valor: float) -> float:
        """Traduz os sentinelas de infinito DOcplex para os limites aceitos pelo HiGHS."""
        return inf if valor >= teto else -inf if valor <= -teto else float(valor)

    n = len(variaveis)
    custos, offset, lineares = linear['custos'], linear['offset'], linear['linhas']
    inicios, indices, valores, baixo, alto = [], [], [], [], []
    vazias_inviaveis = 0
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
    h.changeColsCost(n, todas, np.array(custos, dtype=np.float64))
    h.changeObjectiveOffset(offset)
    if lineares:
        h.addRows(len(lineares), np.array(baixo, dtype=np.float64),
                  np.array(alto, dtype=np.float64), len(indices),
                  np.array(inicios, dtype=np.int32), np.array(indices, dtype=np.int32),
                  np.array(valores, dtype=np.float64))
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
    """Repassa o MIP start DOcplex (só alocações); o HiGHS completa as auxiliares."""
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
    """Valores HiGHS como ``SolveSolution``; colunas inteiras arredondadas sob tolerância."""
    valores = [float(x) for x in brutos]
    for j, inteira in enumerate(conv.inteiras):
        if inteira:
            arredondado = round(valores[j])
            if abs(valores[j] - arredondado) > TOLERANCIA_INTEIRO:
                raise ValueError('HiGHS devolveu coluna inteira fora da tolerância')
            valores[j] = float(arredondado)
    fo = conv.offset + sum(c * x for c, x in zip(conv.custos, valores, strict=True))
    return modelo.new_solution(var_value_dict=dict(zip(conv.variaveis, valores, strict=True)),
                               objective_value=fo)


def resolver(modelo, **opcoes) -> tuple[Any, str]:
    """Resolve um modelo DOcplex qualquer; devolve (``SolveSolution`` ou None, estado)."""
    highspy = dependencia_highs()
    conv = converter(modelo, highspy)
    if conv.linhas_vazias_inviaveis:
        return None, 'kInfeasible'
    _inicio_mip(modelo, conv)
    for chave, valor in {'threads': 1, 'mip_rel_gap': 0.0, 'mip_abs_gap': 0.0,
                         **opcoes}.items():
        conv.highs.setOptionValue(chave, valor)
    conv.highs.run()
    estado = conv.highs.getModelStatus().name
    if (int(conv.highs.getInfo().primal_solution_status)
            != int(highspy.kSolutionStatusFeasible)):
        return None, estado
    return solucao_docplex(modelo, conv, conv.highs.getSolution().col_value), estado


def buscar(contexto, *, referencia=None, inicio_mip=None,
           parametros: ParametrosCPLEX | None = None, montar_apenas: bool = False,
           diagnostico: Path | None = None) -> dict:
    """Resolve o MILP UFES com HiGHS e preserva solução validada, limites e diagnóstico."""
    params = parametros or ParametrosCPLEX()
    params.validar()
    env = ambiente()
    highspy = dependencia_highs()
    inicio = time.perf_counter()
    formulacao = construir(contexto, referencia=referencia)
    m = formulacao.modelo
    try:
        if inicio_mip is not None:
            formulacao.inicio_mip(inicio_mip)
        t_conversao = time.perf_counter()
        conv = converter(m, highspy)
        conversao = time.perf_counter() - t_conversao
        h = conv.highs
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
            diagnostico.mkdir(parents=True, exist_ok=False)
            m.export_as_lp(str(diagnostico / 'modelo.lp'))
            h.writeModel(str(diagnostico / 'modelo_highs.mps'))
        montagem = time.perf_counter() - inicio
        t_solve = time.perf_counter()
        if montar_apenas:
            dados.update(status='modelo_montado', motivo_parada='montagem')
        elif conv.linhas_vazias_inviaveis:
            # O HiGHS trata modelo sem colunas como vazio e não confere as linhas; a
            # inviabilidade aqui é estrutural (0 = 1), comprovada sem resolver.
            dados.update(status='inviavel_comprovado', motivo_parada='inviabilidade',
                         status_solver='restrição sem variáveis inviável na conversão',
                         tempo_solver_s=0.0)
        else:
            opcoes = {'time_limit': float(params.tempo_max_s), 'threads': params.threads,
                      'random_seed': params.seed, 'mip_rel_gap': float(params.gap_relativo),
                      'mip_abs_gap': float(params.gap_absoluto),
                      'output_flag': diagnostico is not None, 'log_to_console': False}
            if diagnostico:
                opcoes['log_file'] = str(diagnostico / 'highs.log')
            for chave, valor in opcoes.items():
                if h.setOptionValue(chave, valor) != highspy.HighsStatus.kOk:
                    raise ValueError(f'Opção HiGHS recusada: {chave}={valor}')

            def melhoria(evento):
                """Registra incumbentes do callback sem tratar um limite provisório igual à FO
                como prova.
                """
                saida = evento.data_out
                fo_evento = float(saida.objective_function_value)
                limite_evento = finito(saida.mip_dual_bound)
                # Antes da primeira relaxação o callback repete a própria incumbente como
                # limite; um limite igual à FO só vale como prova no estado final.
                if limite_evento is not None and limite_evento >= fo_evento - 1e-9:
                    limite_evento = None
                dados['eventos_melhoria'].append({
                    'tempo_s': float(saida.running_time), 'fo_solver': fo_evento,
                    'limite_inferior': limite_evento, 'nos': int(saida.mip_node_count)})

            h.cbMipImprovingSolution.subscribe(melhoria)
            h.HandleKeyboardInterrupt = True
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
                dados['solucao'], dados['avaliacao'] = formulacao.extrair(
                    solucao_docplex(m, conv, h.getSolution().col_value))
                fo = dados['avaliacao'].objetivo
                if limite is not None:
                    if limite > fo + 1e-4:
                        raise ValueError('Limite inferior HiGHS excede incumbente validada')
                    # Ruído de ponto flutuante no limite (19.99999999999999 para FO 20) não é gap.
                    dados['gap_absoluto'] = 0. if gap_nulo(fo, limite) else max(0., fo - limite)
                    # Mesma definição do CPLEX: |bound - incumbente| / (1e-10 + |incumbente|).
                    dados['gap_relativo'] = dados['gap_absoluto'] / (1e-10 + abs(fo))
        dados['tempos_s'] = {'montagem': montagem, 'conversao_highs': conversao,
                             'resolucao_e_validacao': time.perf_counter() - t_solve,
                             'total': time.perf_counter() - inicio}
        dados['pico_rss_processo_mb'] = pico_memoria_mb()
        return dados
    finally:
        m.end()
