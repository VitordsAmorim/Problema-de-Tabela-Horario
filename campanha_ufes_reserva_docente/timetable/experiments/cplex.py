"""Preparo a instância UFES e guardo a grade e o certificado do solver escolhido."""

import json
import os
import time
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.cplex.ufes.busca import ParametrosCPLEX, buscar

from .artefatos import (
    assinatura_modelo,
    assinatura_modelo_compativel,
    carregar_inicial,
    estado_solucao,
    restaurar_solucao,
)
from .brkga import assinatura_execucao, conferir_referencia
from .brkga import detalhar as reavaliar_grade
from .contratos import RegistroMILP
from .iniciais import identidade_inicial, resolver_inicial
from .milp_supervisao import RelogioResolucao
from .persistencia import serializar_json, sha256_bytes
from .registros import salvar_registro
from .revisoes import raiz_dados

RAIZ = Path(__file__).resolve().parents[2]
SOLVERS = ('cplex', 'highs', 'glpk')
# 'execucao_cplex' é o envelope anterior à escolha de solver; lido e normalizado.
TIPOS_MILP = frozenset({'execucao_milp', 'execucao_cplex'})


def carregar_grade(path, instancia, ctx, seed=None):
    """Leio a grade de referência e identifico o arquivo que fornece as fixações."""
    if path is None:
        return None, None
    sol, registro = carregar_inicial(path, instancia, ctx, seed_esperada=seed,
                                     manifesto_obrigatorio=True)
    fisico = resolver_inicial(path).resolve()
    if not fisico.is_relative_to(raiz_dados().resolve()):
        raise ValueError('Referência MILP deve pertencer ao repositório de dados')
    ref = {**identidade_inicial(path),
           'origem': fisico.relative_to(raiz_dados().resolve()).as_posix()}
    return sol, ref


def carregar_inicio(path, instancia, ctx):
    """Recupero a grade oferecida como ponto de partida quando a execução pede início MIP."""
    if path is None:
        return None, None
    from .catalogo import caminho_output
    from .registros import ler_registro
    path = caminho_output(path).resolve()
    manifesto = path.parent.parent / 'manifesto.json'
    if (manifesto.is_file()
            and json.loads(manifesto.read_bytes()).get('tipo') == 'iniciais_citaveis'):
        r = json.loads(resolver_inicial(path).read_bytes())
    else:
        r = ler_registro(path)
    if r.get('tipo') not in {'execucao_alns', 'execucao_brkga', *TIPOS_MILP}:
        sol, ref = carregar_grade(path, instancia, ctx)
        ref['tempos_origem'] = r.get('resultados_construtivos', {})
        return sol, ref
    if (r.get('problema', 'ufes') != 'ufes' or not r.get('depois')
            or r['instancia_sha256'] != sha256_bytes(instancia.read_bytes())
            or not path.is_relative_to(raiz_dados().resolve())):
        raise ValueError('Início MIP deve ser uma grade UFES compatível e salva')
    modelo = r.get('entrada', r.get('construcao', {})).get('modelo_sha256')
    if not assinatura_modelo_compativel(modelo):
        raise ValueError('Modelo incompatível no início MIP')
    sol = restaurar_solucao(r['depois']['solucao'], ctx)
    # Avalio a grade de origem com a instância e os pesos desta execução. Duas
    # grades podem ter a mesma FO total e distribuir os custos de maneiras diferentes.
    av = asdict(ctx.avaliador.avaliar(sol))
    if not av['hard_ok'] or any(av[k] != r['depois']['avaliacao'][k]
                              for k in ('objetivo', 'soft_custos', 'soft_penalidades')):
        raise ValueError('Avaliação ou pesos do início MIP divergem do modelo MILP')
    return sol, {'tipo': 'registro', 'origem': path.relative_to(raiz_dados()).as_posix(),
                 'sha256': sha256_bytes(serializar_json(r)), 'metodo': r.get('metodo', 'alns'),
                 'solver': r.get('solver'),
                 'tempos_origem': r.get('tempos_s', {}),
                 'construcao_origem': r.get('construcao', {}).get('resultados_construtivos'),
                 'orcamento_origem': r.get('orcamento', {})}


def conferir_inicio(ref):
    """Confiro se consigo identificar o mesmo registro que forneceu o início MIP."""
    if ref is None or ref.get('tipo') != 'registro':
        return conferir_referencia(ref)
    from .registros import ler_registro
    rel = Path(ref['origem'])
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('Referência de início MIP fora do repositório')
    r = ler_registro(raiz_dados() / rel)
    if sha256_bytes(serializar_json(r)) != ref['sha256']:
        raise ValueError('Hash do registro de início MIP divergente')


def executar(instancia: Path, *, parametros: ParametrosCPLEX, codigo: dict,
              destino: Path, run_id: str, referencia: Path | None = None,
              seed_referencia: int | None = None, inicio_mip: Path | None = None,
              montar_apenas: bool = False, diagnostico: Path | None = None,
              protocolo: dict | None = None, perfil: str = 'compacto',
              solver: str = 'cplex', relogio: RelogioResolucao | None = None) -> RegistroMILP:
    """Executo um solver e reúno a evidência necessária para conferir seu resultado."""
    from .armazenamento import nome_seguro
    nome_seguro(run_id)
    if solver not in SOLVERS:
        raise ValueError(f'Solver MILP desconhecido: {solver}')
    # Escolho a biblioteca que vai resolver o problema. As três partem da mesma
    # função construir(), onde defini as restrições e as seis parcelas da FO.
    if solver == 'highs':
        from timetable.solver.cplex.ufes.highs import buscar as buscar_solver
    elif solver == 'glpk':
        from timetable.solver.cplex.ufes.glpk import buscar as buscar_solver
    else:
        buscar_solver = buscar
    inicio = time.perf_counter()
    assinatura = assinatura_execucao()
    instancia = instancia.resolve()
    sha = sha256_bytes(instancia.read_bytes())
    ctx = montar_contexto(instancia)
    # Preparo separadamente a grade usada para respeitar as fixações e a que o
    # solver pode receber como sugestão inicial. Cada uma tem uma origem registrada.
    sol_ref, ref = carregar_grade(referencia, instancia, ctx, seed_referencia)
    warm, warm_ref = carregar_inicio(inicio_mip, instancia, ctx)
    preparo = time.perf_counter() - inicio
    medicao = {'medir_resolucao': relogio.medir} if relogio is not None else {}
    res = buscar_solver(ctx, referencia=sol_ref, inicio_mip=warm, parametros=parametros,
                        montar_apenas=montar_apenas, diagnostico=diagnostico, **medicao)
    if relogio is not None:
        res.update(relogio.medicoes)
    if assinatura_execucao() != assinatura or sha256_bytes(instancia.read_bytes()) != sha:
        raise ValueError('Fontes ou entrada mudaram durante a execução MILP')
    conferir_referencia(ref)
    conferir_inicio(warm_ref)
    sol = res.pop('solucao')
    res.pop('avaliacao')
    # Para o registro da campanha, recalculo os custos a partir da grade entregue.
    # Os limites e os tempos continuam vindo da execução do solver.
    final = estado_solucao(sol, ctx) if sol is not None else None
    tempos = res.pop('tempos_s')
    tempos.update(preparacao=preparo, total_sem_persistencia=time.perf_counter() - inicio)
    falhou = res['status'] in {'limite_licenca', 'modelo_montado'}
    lock_cplex = RAIZ / 'config/ufes/requirements-cplex-lock.txt'
    r: RegistroMILP = {
         'tipo': 'execucao_milp', 'versao': 1, 'problema': 'ufes', 'metodo': 'milp',
         'solver': solver,
         'instancia': str(instancia), 'instancia_sha256': sha,
         'instancia_relativa': (instancia.relative_to(RAIZ).as_posix()
                                if instancia.is_relative_to(RAIZ) else None),
         'run_id': run_id, 'seed_solver': parametros.seed,
         'pythonhashseed': os.environ.get('PYTHONHASHSEED'),
         'status': res['status'],
         'execucao_status': ('falhou' if falhou else 'interrompida'
                             if res['motivo_parada'] == 'interrupcao' else 'concluida'),
         'entrada': {'modelo_sha256': assinatura_modelo(), 'referencia_fixas': ref,
                     'inicio_mip': warm_ref, 'pesos_soft': ctx.pesos_soft,
                     'perfil_pesos': ctx.perfil_pesos, 'formulacao': 'ufes_milp_v1'},
         'parametros_solver': asdict(parametros),
         'protocolo': protocolo or {'variante': 'com_inicio_mip' if warm else 'sem_inicio_mip'},
         'configuracao': {'codigo': codigo, 'fontes_sha256': assinatura,
                          'pesos_soft': ctx.pesos_soft, 'ambiente': res['ambiente'],
                          'lock_cplex_sha256': sha256_bytes(lock_cplex.read_bytes())},
         'depois': final, 'milp': res, 'tempos_s': tempos,
         'orcamento': {'criterio': 'tempo_ou_certificado', 'tempo_max_s': parametros.tempo_max_s,
                       'orcamento_completo': res['motivo_parada'] in {
                           'tempo', 'otimalidade', 'tolerancia_gap', 'inviabilidade'},
                       'motivo_parada': res['motivo_parada']}}
    salvar_registro(destino / instancia.stem / f'{run_id}.json', r, perfil=perfil)
    return r


def conferir_entradas(r: dict):
    """Confiro a origem das fixações e do eventual ponto de partida antes de reler a grade."""
    conferir_referencia(r['entrada']['referencia_fixas'])
    conferir_inicio(r['entrada'].get('inicio_mip'))


def detalhar(r: dict):
    """Reconstruo os detalhes das penalidades a partir das alocações guardadas."""
    conferir_entradas(r)
    reavaliar_grade(r)


def normalizar_legado(r: dict) -> dict:
    """Leio os registros antigos de CPLEX usando os nomes atuais dos campos MILP."""
    if r.get('tipo') != 'execucao_cplex':
        return r
    r = dict(r)
    r.update(tipo='execucao_milp', metodo='milp', solver='cplex',
             seed_solver=r.pop('seed_cplex'), parametros_solver=r.pop('parametros_cplex'),
             milp=r.pop('cplex'))
    return r


def grupo(r):
    """Identifico execuções com o mesmo protocolo para poder reunir suas repetições."""
    identidade = deepcopy({k: r[k] for k in (
        'tipo', 'solver', 'instancia_sha256', 'entrada', 'parametros_solver', 'configuracao',
        'protocolo')})
    identidade['parametros_solver'].pop('seed', None)
    identidade['protocolo'].get('parametros', {}).pop('seed', None)
    identidade['pythonhashseed'] = r.get('pythonhashseed')
    return sha256_bytes(serializar_json(identidade))


def metricas_milp(r: dict) -> dict:
    """Extraio a FO da grade validada e o certificado que o solver conseguiu fornecer."""
    m = r['milp']
    av = r['depois']['avaliacao'] if r['depois'] else {}
    fo = av.get('objetivo')
    eventos = m.get('eventos_melhoria') or []
    # Procuro a primeira vez que a busca anunciou o valor que a grade final atingiu.
    # A busca pode continuar depois disso até reunir a prova de ótimo.
    melhor = next((e['tempo_s'] for e in eventos
                   if fo is not None and abs(e['fo_solver'] - fo) <= 1e-6), None)
    return {'solver': r['solver'], 'status': r['status'],
            'papel': r.get('protocolo', {}).get('papel', 'referencia'),
            'motivo_parada': r['orcamento']['motivo_parada'], 'fo': fo,
            'limite_inferior': m.get('limite_inferior'), 'gap_absoluto': m.get('gap_absoluto'),
            'gap_relativo': m.get('gap_relativo'),
            'otimo_comprovado': r['status'] == 'otimo_comprovado',
            'tempo_solver_s': m.get('tempo_solver_s'),
            'tempo_primeira_solucao_s': eventos[0]['tempo_s'] if eventos else None,
            'fo_primeira_solucao': eventos[0]['fo_solver'] if eventos else None,
            'tempo_melhor_solucao_s': melhor,
            'melhorias_incumbente': len(eventos)
            if m.get('capacidades', {}).get('eventos_incumbente', True) else None,
            'nos_processados': m.get('nos_processados'),
            'tempo_deterministico': m.get('tempo_deterministico'),
            'pico_rss_processo_mb': m.get('pico_rss_processo_mb'),
            'inicio_mip': m.get('inicio_mip'),
            'fonte_limite_inferior': m.get('fonte_limite_inferior', 'arvore_mip'),
            'seed_aplicada': m.get('capacidades', {}).get('seed_aplicada', True),
            'linear_sha256': m.get('diagnostico_formulacao', {}).get('linear_sha256'),
            **m['tamanho']}


def linha_csv(r):
    """Levo para a tabela a FO, o certificado e o custo já ponderado de cada parcela."""
    av = r['depois']['avaliacao'] if r['depois'] else {}
    return {'instancia': Path(r['instancia']).stem, 'run_id': r['run_id'], 'algoritmo': 'milp',
            'grupo_comparavel': grupo(r), 'seed_solver': r['seed_solver'],
            'hard_ok': av.get('hard_ok', False), **metricas_milp(r),
            **{k: v for k, v in r['orcamento'].items() if k != 'motivo_parada'},
            **{f'tempo_{k}_s': v for k, v in r['tempos_s'].items()},
            **{f'fo_{k}': v for k, v in av.get('soft_custos', {}).items()}}
