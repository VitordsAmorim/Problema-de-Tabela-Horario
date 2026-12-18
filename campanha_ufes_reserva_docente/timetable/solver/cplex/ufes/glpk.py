"""Resolvo a tabela-horário UFES com o GLPK por meio da biblioteca Python ``swiglpk``.

Em ``modelo.construir`` defino as escolhas admissíveis, as restrições da grade e a FO.
Aqui copio suas linhas e colunas para o GLPK. Primeiro calculo a relaxação linear,
que fornece um limite inferior. Depois peço uma solução inteira e, na execução UFES,
reavalio a grade encontrada com ``ModeloUFES.extrair``.
"""

import math
import platform
import re
import time
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

from .busca import ParametrosCPLEX, capacidades, finito, pico_memoria_mb
from .modelo import construir, dados_lineares, dependencia, diagnostico_formulacao

TOLERANCIA_INTEIRO = 1e-5
PARAMETROS_SEM_EQUIVALENTE = ('seed', 'gap_absoluto', 'memoria_arvore_mb')
_AVISO_INCUMBENTE = re.compile(
    r'^\s*(?:\+\s*\d+:\s*>>>>>|Solution found by heuristic:)\s*'
    r'([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?)\b'
)


def dependencia_glpk() -> Any:
    """Carrego a interface Python do GLPK quando preciso deste solver."""
    try:
        import swiglpk
    except ImportError as exc:
        raise RuntimeError('GLPK opcional ausente. Instale swiglpk do lock '
                           'config/ufes/requirements-cplex-lock.txt no .venv.') from exc
    return swiglpk


def ambiente() -> dict:
    """Registro a máquina, o pacote Python e a versão da biblioteca GLPK em uso."""
    dependencia()
    g = dependencia_glpk()
    return {'python': platform.python_version(), 'docplex': version('docplex'),
            'swiglpk': version('swiglpk'), 'glpk_runtime': g.glp_version(),
            'plataforma': platform.platform(), 'maquina': platform.node(),
            'licenca': 'GPL-3.0-or-later'}


def validar_parametros(parametros: ParametrosCPLEX, inicio_mip=None) -> None:
    """Confiro os parâmetros comuns e se consigo aplicá-los nesta integração com o GLPK."""
    parametros.validar()
    if parametros.threads != 1:
        raise ValueError('GLPK admite somente uma thread neste backend')
    if parametros.gap_absoluto != 0:
        raise ValueError('GLPK não oferece gap absoluto configurável neste backend')
    if inicio_mip is not None:
        raise ValueError('GLPK/swiglpk não oferece início MIP neste backend; '
                         'a comparação entre os três solvers exige --inicio-mip ausente')


@dataclass
class ModeloGLPK:
    """Guardo o problema nativo e a ordem das variáveis para recuperar a grade depois."""

    problema: Any
    linear: dict


def converter(modelo: Any, g: Any) -> ModeloGLPK:
    """Copio a formulação comum em memória, preservando a FO e o sentido de cada restrição."""
    linear = dados_lineares(modelo)
    p = g.glp_create_prob()
    try:
        g.glp_set_prob_name(p, 'UFES_MILP_v1')
        # Peço a minimização da FO. O GLPK reserva a posição 0 para o termo constante.
        # Em cada coluna copio o custo que já inclui o peso da respectiva penalidade.
        g.glp_set_obj_dir(p, g.GLP_MIN)
        g.glp_set_obj_coef(p, 0, linear['offset'])
        n, m = len(linear['variaveis']), len(linear['linhas'])
        if n:
            g.glp_add_cols(p, n)
        # Numero a partir de 1 como exige o GLPK. Para cada escolha de aula e cada
        # variável auxiliar preservo o tipo (binária, inteira ou contínua) e os limites.
        for j, ((baixo, alto), tipo, custo) in enumerate(zip(
                linear['limites'], linear['tipos'], linear['custos'], strict=True), start=1):
            g.glp_set_col_kind(p, j, {'B': g.GLP_BV, 'I': g.GLP_IV, 'C': g.GLP_CV}[tipo])
            b_inf, a_inf = baixo <= -modelo.infinity, alto >= modelo.infinity
            sentido = (g.GLP_FR if b_inf and a_inf else g.GLP_UP if b_inf else
                       g.GLP_LO if a_inf else g.GLP_FX if baixo == alto else g.GLP_DB)
            g.glp_set_col_bnds(p, j, sentido, baixo if not b_inf else 0,
                              alto if not a_inf else 0)
            g.glp_set_obj_coef(p, j, custo)
        if m:
            g.glp_add_rows(p, m)
        # Copio tanto as regras obrigatórias (como uma alocação por aula) quanto as
        # equações que contam as seis softs. Para cada linha conservo ≤, ≥ ou =.
        # Nas três listas anoto a linha, a coluna e o valor de cada coeficiente não nulo.
        nao_nulos = sum(len(linha['termos']) for linha in linear['linhas'])
        ia, ja, ar = g.intArray(nao_nulos + 1), g.intArray(nao_nulos + 1), \
            g.doubleArray(nao_nulos + 1)
        k = 1
        for i, linha in enumerate(linear['linhas'], start=1):
            tipo = {'L': g.GLP_UP, 'G': g.GLP_LO, 'E': g.GLP_FX}[linha['sentido']]
            g.glp_set_row_bnds(p, i, tipo, linha['rhs'], linha['rhs'])
            for j, c in linha['termos']:
                ia[k], ja[k], ar[k] = i, j + 1, c
                k += 1
        if nao_nulos:
            g.glp_load_matrix(p, nao_nulos, ia, ja, ar)
        if g.glp_get_num_cols(p) != n or g.glp_get_num_rows(p) != m:
            raise ValueError('Conversão GLPK incompleta')
        return ModeloGLPK(p, linear)
    except BaseException:
        g.glp_delete_prob(p)
        raise


def solucao_docplex(modelo: Any, conv: ModeloGLPK, g: Any) -> Any:
    """Associo a solução inteira do GLPK às variáveis da formulação e recupero a FO."""
    valores = [float(g.glp_mip_col_val(conv.problema, j + 1))
               for j in range(len(conv.linear['variaveis']))]
    for j, tipo in enumerate(conv.linear['tipos']):
        # Só arredondo uma variável inteira quando a diferença cabe na tolerância numérica.
        if tipo in {'B', 'I'}:
            if abs(valores[j] - round(valores[j])) > TOLERANCIA_INTEIRO:
                raise ValueError('GLPK devolveu coluna inteira fora da tolerância')
            valores[j] = float(round(valores[j]))
    return modelo.new_solution(var_value_dict=dict(zip(conv.linear['variaveis'], valores,
                                                       strict=True)),
                               objective_value=float(g.glp_mip_obj_val(conv.problema)))


def _otimizar_inteiro(problema: Any, g: Any, gap_relativo: float, restante: float,
                      inicio: float, eventos: list[dict]) -> int:
    """Peço ao GLPK uma solução inteira no tempo que restou depois da relaxação linear."""
    mip = g.glp_iocp()
    g.glp_init_iocp(mip)
    mip.msg_lev, mip.presolve = g.GLP_MSG_ALL, g.GLP_OFF
    # Converto os segundos restantes para milissegundos inteiros, no intervalo aceito pelo GLPK.
    mip.tm_lim = min(2147483647, max(1, math.ceil(1000 * restante)))
    mip.mip_gap, mip.tol_int = float(gap_relativo), 1e-6

    def registrar_aviso(mensagem: str) -> None:
        """Marco o instante em que o GLPK anuncia a descoberta de uma grade melhor."""
        # Uso os anúncios de descoberta, inclusive pelas heurísticas. No progresso
        # periódico ("mip =") eu poderia encontrar a mesma FO muito depois desse instante.
        aviso = _AVISO_INCUMBENTE.match(mensagem)
        if aviso:
            eventos.append({'tempo_s': time.perf_counter() - inicio,
                            'fo_solver': float(aviso[1]), 'limite_inferior': None, 'nos': None})

    # Mantenho a função Python acessível enquanto o GLPK chama o registrador. Ao sair,
    # retiro o registrador, inclusive se a otimização terminar por exceção.
    g.glp_term_hook(registrar_aviso)
    try:
        return g.glp_intopt(problema, mip)
    finally:
        g.glp_term_hook(None)


def resolver_convertido(
    modelo: Any, conv: ModeloGLPK, g: Any, parametros: ParametrosCPLEX,
    eventos: list[dict] | None = None,
    medir_resolucao: Callable[[], AbstractContextManager] = nullcontext,
) -> dict:
    """Resolvo as duas etapas sob o mesmo limite de tempo e identifico o certificado obtido."""
    if eventos is None:
        eventos = []
    lp = g.glp_smcp()
    g.glp_init_smcp(lp)
    lp.msg_lev, lp.presolve = g.GLP_MSG_OFF, g.GLP_ON
    lp.tm_lim = min(2147483647, max(1, math.ceil(1000 * parametros.tempo_max_s)))
    codigo = None
    with medir_resolucao():
        inicio = time.perf_counter()
        # Permito valores fracionários no simplex. Se atinjo o ótimo desta relaxação,
        # seu valor é um limite inferior para a FO de qualquer grade inteira viável.
        codigo_lp = g.glp_simplex(conv.problema, lp)
        tempo_lp = time.perf_counter() - inicio
        lp_status = g.glp_get_status(conv.problema)
        limite_lp = finito(g.glp_get_obj_val(conv.problema)) if lp_status == g.GLP_OPT else None
        restante = parametros.tempo_max_s - (time.perf_counter() - inicio)
        if codigo_lp == 0 and lp_status == g.GLP_OPT and restante > 0:
            codigo = _otimizar_inteiro(conv.problema, g, parametros.gap_relativo,
                                       restante, inicio, eventos)
        tempo_solver = time.perf_counter() - inicio if codigo is not None else tempo_lp
    dados = {'solucao_docplex': None, 'eventos_melhoria': eventos,
             'codigo_lp': codigo_lp, 'status_lp': lp_status,
             'limite_inferior': limite_lp, 'fonte_limite_inferior': 'relaxacao_lp',
             'tempo_relaxacao_lp_s': tempo_lp, 'tempo_solver_s': tempo_solver,
             'codigo_status': None, 'status_solver': 'GLP_UNDEF',
             'status': 'sem_solucao_encontrada',
             'motivo_parada': 'tempo' if codigo_lp == g.GLP_ETMLIM else 'outro'}
    if codigo_lp == g.GLP_ENOPFS or lp_status == g.GLP_NOFEAS:
        # Se nem a relaxação admite solução, concluo que o modelo inteiro também é inviável.
        dados.update(status='inviavel_comprovado', motivo_parada='inviabilidade',
                     limite_inferior=None, status_solver='LP_INVIAVEL')
        return dados
    if codigo is None:
        # A busca inteira pode nem ter começado, por exemplo se o simplex consumiu o prazo.
        # Nesse caso registro o motivo de parada e o limite que o simplex conseguiu provar.
        if restante <= 0:
            dados['motivo_parada'] = 'tempo'
        return dados
    estado = g.glp_mip_status(conv.problema)
    nomes = {g.GLP_OPT: 'GLP_OPT', g.GLP_FEAS: 'GLP_FEAS',
             g.GLP_NOFEAS: 'GLP_NOFEAS', g.GLP_UNDEF: 'GLP_UNDEF'}
    dados.update(codigo_status=codigo, status_solver=nomes.get(estado, str(estado)))
    if estado in {g.GLP_OPT, g.GLP_FEAS}:
        # Com prova do ótimo inteiro posso usar a própria FO como limite inferior.
        # Nas demais paradas conservo o limite da relaxação, se ele estiver disponível.
        dados['solucao_docplex'] = solucao_docplex(modelo, conv, g)
        if estado == g.GLP_OPT and codigo == 0:
            dados.update(status='otimo_comprovado', motivo_parada='otimalidade',
                         limite_inferior=float(g.glp_mip_obj_val(conv.problema)),
                         fonte_limite_inferior='certificado_mip')
        elif codigo == g.GLP_EMIPGAP:
            dados.update(status='otimo_por_tolerancia', motivo_parada='tolerancia_gap')
        else:
            dados.update(status='factivel_sem_prova',
                         motivo_parada='tempo' if codigo == g.GLP_ETMLIM else 'outro')
    elif estado == g.GLP_NOFEAS and codigo == 0:
        dados.update(status='inviavel_comprovado', motivo_parada='inviabilidade',
                     limite_inferior=None)
    elif codigo == g.GLP_ETMLIM:
        dados['motivo_parada'] = 'tempo'
    return dados


def resolver(modelo: Any, *, tempo_max_s: float = 60.0) -> tuple[Any, str]:
    """Resolvo um modelo já preparado e devolvo a solução disponível e o estado do GLPK."""
    if modelo.number_of_mip_starts:
        raise ValueError('GLPK não oferece início MIP neste backend')
    g = dependencia_glpk()
    params = ParametrosCPLEX(tempo_max_s=tempo_max_s)
    validar_parametros(params)
    conv = converter(modelo, g)
    try:
        r = resolver_convertido(modelo, conv, g, params)
        estado = 'GLP_NOFEAS' if r['status'] == 'inviavel_comprovado' else r['status_solver']
        return r['solucao_docplex'], estado
    finally:
        g.glp_delete_prob(conv.problema)


def buscar(contexto, *, referencia=None, inicio_mip=None,
           parametros: ParametrosCPLEX | None = None, montar_apenas: bool = False,
           diagnostico: Path | None = None,
           medir_resolucao: Callable[[], AbstractContextManager] = nullcontext) -> dict:
    """Monto o MILP UFES, executo o GLPK e confiro a FO a partir da grade recuperada."""
    params = parametros or ParametrosCPLEX()
    validar_parametros(params, inicio_mip)
    env, g = ambiente(), dependencia_glpk()
    inicio = time.perf_counter()
    # Uso a referência para fixar o que já foi definido para certas aulas, inclusive o
    # professor. A partir das opções restantes o GLPK busca a grade completa.
    formulacao = construir(contexto, referencia=referencia)
    m, conv = formulacao.modelo, None
    try:
        t_conversao = time.perf_counter()
        conv = converter(m, g)
        conversao = time.perf_counter() - t_conversao
        # Registro a assinatura da matriz e seu tamanho para conferir a equivalência
        # com os outros solvers. Guardo também quais opções o GLPK consegue aplicar.
        eventos: list[dict] = []
        dados = {'ambiente': env, 'parametros': asdict(params),
                 'parametros_sem_equivalente': list(PARAMETROS_SEM_EQUIVALENTE),
                 'capacidades': capacidades('glpk'),
                 'diagnostico_formulacao': diagnostico_formulacao(formulacao, conv.linear),
                 'tamanho': {'variaveis': m.number_of_variables,
                             'restricoes': m.number_of_constraints,
                             'variaveis_alocacao': len(formulacao.variaveis)},
                 'inicio_mip': False, 'solucao': None, 'avaliacao': None,
                 'limite_inferior': None, 'gap_relativo': None, 'gap_absoluto': None,
                 'nos_processados': None, 'codigo_status': None, 'status_solver': None,
                 'eventos_melhoria': eventos, 'tempo_deterministico': None,
                 'tempo_solver_s': None}
        if diagnostico:
            # Para inspeção, salvo a formulação original e a cópia que entreguei ao GLPK.
            diagnostico.mkdir(parents=True, exist_ok=False)
            m.export_as_lp(str(diagnostico / 'modelo.lp'))
            g.glp_write_mps(conv.problema, g.GLP_MPS_FILE, None,
                            str(diagnostico / 'modelo_glpk.mps'))
        montagem = time.perf_counter() - inicio
        t_solve = time.perf_counter()
        if montar_apenas:
            dados.update(status='modelo_montado', motivo_parada='montagem')
        else:
            try:
                r = resolver_convertido(m, conv, g, params, eventos, medir_resolucao)
            except KeyboardInterrupt:
                # Em caso de interrupção, tento recuperar a grade que o GLPK já encontrou.
                tempo_interrupcao = time.perf_counter() - t_solve
                estado = g.glp_mip_status(conv.problema)
                resultado = solucao_docplex(m, conv, g) \
                    if estado in {g.GLP_FEAS, g.GLP_OPT} else None
                r = {'solucao_docplex': resultado, 'motivo_parada': 'interrupcao',
                     'status': 'factivel_sem_prova' if resultado else 'sem_solucao_encontrada',
                     'limite_inferior': None, 'status_solver': 'interrupcao_python',
                     'tempo_solver_s': tempo_interrupcao}
            resultado = r.pop('solucao_docplex')
            dados.update(r)
            if resultado is not None:
                # Reconstruo a grade. Em extrair(), verifico as regras hard e confiro
                # cada contagem soft e a FO com o avaliador independente do solver.
                solucao, avaliacao = formulacao.extrair(resultado)
                dados.update(solucao=solucao, avaliacao=avaliacao)
                fo, limite = avaliacao.objetivo, r.get('limite_inferior')
                if limite is not None:
                    if limite > fo + 1e-4:
                        raise ValueError('Limite inferior GLPK excede incumbente validada')
                    # Meço a distância entre a melhor grade e o limite inferior disponível,
                    # usando a mesma definição de gap relativo dos outros solvers.
                    gap = max(0., fo - limite)
                    dados.update(gap_absoluto=gap, gap_relativo=gap / (1e-10 + abs(fo)))
        dados['tempos_s'] = {'montagem': montagem, 'conversao_glpk': conversao,
                            'resolucao_e_validacao': time.perf_counter() - t_solve,
                            'total': time.perf_counter() - inicio}
        dados['pico_rss_processo_mb'] = pico_memoria_mb()
        return dados
    finally:
        if conv is not None:
            g.glp_delete_prob(conv.problema)
        m.end()
