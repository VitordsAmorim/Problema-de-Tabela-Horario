"""MILP UFES: montagem ou resolução com CPLEX, HiGHS ou GLPK sobre a mesma formulação.

``--metodo milp`` escolhe o solver com ``--solver``; ``--metodo cplex`` é o nome anterior e
equivale a ``--metodo milp --solver cplex``. Referência de fixas e início MIP são distintos.
"""

import argparse
import os
import platform
import tomllib
from dataclasses import asdict, replace
from pathlib import Path

from timetable.solver.cplex.ufes.busca import ParametrosCPLEX

from .armazenamento import area_preservada, area_teste, caminho_teste
from .catalogo import caminho_output, registrar_tarefa, resolver_campanha
from .cplex import SOLVERS, executar
from .persistencia import escrever_atomico, serializar_json, sha256_bytes
from .revisoes import codigo_em_execucao, raiz_dados, relancar

CHAVES = {'problema', 'metodo', 'formulacao', 'parametros'}


def carregar_config(path) -> tuple[ParametrosCPLEX, str]:
    """Leio as opções de busca e identifico o solver escolhido para a formulação UFES."""
    c = tomllib.loads(Path(path).read_text(encoding='utf-8'))
    solver = c.get('solver', 'cplex')
    if (c.get('problema') != 'ufes' or c.get('metodo') not in {'milp', 'cplex'}
            or c.get('formulacao') != 'ufes_milp_v1' or not CHAVES <= set(c)
            or set(c) - CHAVES - {'solver'} or solver not in SOLVERS
            or (c['metodo'] == 'cplex' and solver != 'cplex')):
        raise ValueError('Configuração MILP UFES incompatível')
    p = ParametrosCPLEX(**c['parametros'])
    p.validar()
    return p, solver


def carregar(path):
    """Recupero somente os parâmetros quando o chamador já conhece o solver."""
    return carregar_config(path)[0]


def ambiente_solver(solver: str) -> dict:
    """Consulto a biblioteca selecionada para registrar em qual ambiente fiz a busca."""
    if solver == 'highs':
        from timetable.solver.cplex.ufes.highs import ambiente
    elif solver == 'glpk':
        from timetable.solver.cplex.ufes.glpk import ambiente
    else:
        from timetable.solver.cplex.ufes.busca import ambiente
    return ambiente()


def main(argv, metodo='milp'):
    """Transformo a chamada da linha de comando em uma execução identificada da instância."""
    raiz = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('instancia', type=Path)
    ap.add_argument('--config', type=Path, default=raiz / 'config/ufes/milp.toml')
    ap.add_argument('--solver', choices=SOLVERS,
                    help='Solver do mesmo modelo; padrão do arquivo de configuração.')
    ap.add_argument('--papel', choices=('referencia', 'comparacao_solvers'),
                    default='referencia', help='Limites/certificados ou comparação de solvers.')
    ap.add_argument('--referencia-fixas', type=Path)
    ap.add_argument('--seed-referencia', type=int)
    ap.add_argument('--inicio-mip', type=Path,
                    help='Inicial ou registro de solução salvo; variante explícita com MIP start')
    ap.add_argument('--tempo-max-s', type=float)
    ap.add_argument('--threads', type=int)
    ap.add_argument('--seed', type=int)
    ap.add_argument('--gap-relativo', type=float)
    ap.add_argument('--gap-absoluto', type=float)
    ap.add_argument('--montar-apenas', action='store_true')
    ap.add_argument('--diagnostico', action='store_true',
                    help='Exportar modelo LP/MPS; CPLEX/HiGHS também exportam log detalhado')
    ap.add_argument('--excel', action='store_true',
                    help='Exporta o Excel da solução, com a aba Resumo MILP, na área da execução.')
    ap.add_argument('--dir-excel', type=Path, help='Exporta o Excel para esta pasta.')
    ap.add_argument('--preservar')
    args = ap.parse_args(argv)
    if metodo == 'cplex' and args.solver not in (None, 'cplex'):
        ap.error('--metodo cplex equivale a --metodo milp --solver cplex; use --metodo milp')
    if args.montar_apenas and args.preservar:
        ap.error('Montagem é diagnóstico descartável, não campanha de resolução')
    if args.excel and args.dir_excel:
        ap.error('Use --excel ou --dir-excel, não ambos.')
    if args.montar_apenas and (args.excel or args.dir_excel):
        ap.error('Montagem não produz solução para o Excel')
    retorno = relancar(raiz, ['-m', 'timetable.cli', '--problema', 'ufes', '--metodo', metodo,
                              *argv], preservar=bool(args.preservar))
    if retorno is not None:
        if retorno:
            raise SystemExit(retorno)
        return
    if platform.python_version() != '3.11.9' or os.environ.get('PYTHONHASHSEED') != '0':
        ap.error('Use Python 3.11.9 e PYTHONHASHSEED=0')
    if args.seed_referencia is not None and not args.referencia_fixas:
        ap.error('--seed-referencia exige --referencia-fixas')
    instancia = args.instancia.resolve()
    if args.preservar and any(not p.resolve().is_relative_to(raiz)
                             for p in (instancia, args.config)):
        ap.error('Instância/configuração preservadas devem pertencer à revisão commitada')
    parametros_config, solver_config = carregar_config(args.config)
    # Parto do protocolo em disco e substituo apenas as opções que recebi no comando.
    solver = 'cplex' if metodo == 'cplex' else (args.solver or solver_config)
    parametros = replace(parametros_config, **{k: v for k, v in {
        'tempo_max_s': args.tempo_max_s, 'threads': args.threads, 'seed': args.seed,
        'gap_relativo': args.gap_relativo, 'gap_absoluto': args.gap_absoluto}.items()
        if v is not None})
    parametros.validar()
    if solver == 'glpk':
        from timetable.solver.cplex.ufes.glpk import validar_parametros
        validar_parametros(parametros, args.inicio_mip)
    env = ambiente_solver(solver)
    # Guardo versão, parâmetros e hashes para poder comparar grades da mesma instância.
    codigo = (codigo_em_execucao(raiz) if args.preservar else
              {'tipo': 'checkout_descartavel', 'raiz': str(raiz)})
    protocolo = {'metodo': 'milp', 'solver': solver, 'problema': 'ufes', 'papel': args.papel,
                 'formulacao': 'ufes_milp_v1',
                 'variante': 'com_inicio_mip' if args.inicio_mip else 'sem_inicio_mip',
                 'parametros': asdict(parametros), 'codigo': codigo, 'ambiente': env,
                 'instancia_sha256': sha256_bytes(instancia.read_bytes()),
                 'config_sha256': sha256_bytes(args.config.read_bytes()),
                 'montar_apenas': args.montar_apenas}
    finalidade = 'diagnostico' if args.montar_apenas or args.diagnostico else 'sanidade'
    if not args.preservar:
        substituivel = caminho_teste(raiz_dados(), 'milp', problema='ufes',
                                      algoritmo='milp', finalidade=finalidade).resolve()
        for entrada in (args.referencia_fixas, args.inicio_mip):
            if entrada and caminho_output(entrada).resolve().is_relative_to(substituivel):
                ap.error('A referência/início MIP está no próprio slot que será substituído. '
                         'Use uma origem preservada ou outro slot de diagnóstico.')
    tarefas = [{'id': instancia.stem, 'instancia': instancia.stem, 'solver': solver,
                'seed_solver': parametros.seed}]
    area = (area_preservada(raiz_dados(), args.preservar, problema='ufes', algoritmo='milp',
                           tarefas=tarefas, finalidade='avaliacao_final') if args.preservar
            else area_teste(raiz_dados(), 'milp', problema='ufes', algoritmo='milp',
                            finalidade=finalidade))
    arquivo_excel = None
    with area as pasta:
        # Primeiro identifico a execução no manifesto. O registro de executar() contém
        # a grade, os custos reavaliados e o certificado que deu origem ao resultado.
        escrever_atomico(pasta / 'manifesto.json', serializar_json(protocolo))
        r = executar(instancia, parametros=parametros, codigo=codigo,
                     destino=pasta / 'resultados', run_id=f'{solver}_seed{parametros.seed}',
                     referencia=args.referencia_fixas, seed_referencia=args.seed_referencia,
                     inicio_mip=args.inicio_mip, montar_apenas=args.montar_apenas,
                     diagnostico=pasta / 'diagnostico' if args.diagnostico else None,
                     protocolo=protocolo, solver=solver)
        if args.excel or args.dir_excel:
            if r['depois'] is None:
                print('Excel não gerado: nenhuma solução factível.', flush=True)
            else:
                from timetable.visualization.resultado_excel import exportar_resultado_excel

                arquivo_excel = exportar_resultado_excel(r, args.dir_excel or pasta / 'excel')
        if args.preservar:
            registrar_tarefa(pasta, instancia.stem, estado=r['execucao_status'],
                              valido=r['orcamento']['orcamento_completo'],
                              factivel=r['depois'] is not None,
                              fo=r['depois']['avaliacao']['objetivo'] if r['depois'] else None)
        m = r['milp']
        print(f"{instancia.stem} [{solver}]: {r['status']}; "
              f"FO={r['depois']['avaliacao']['objetivo'] if r['depois'] else None}; "
              f"limite inferior={m['limite_inferior']}; gap={m['gap_relativo']}; "
              f"tempo do solver={m.get('tempo_solver_s')}; tamanho={m['tamanho']}", flush=True)
        if r['status'] == 'limite_licenca':
            raise RuntimeError('Limite da licença CPLEX. Modelo preservado como diagnóstico '
                               'sem solução; use o runtime acadêmico/comercial ou '
                               '--solver highs ou --solver glpk.')
    if args.preservar:
        final = resolver_campanha(raiz_dados(), args.preservar, problema='ufes', algoritmo='milp')
    else:
        final = caminho_teste(raiz_dados(), 'milp', problema='ufes',
                               algoritmo='milp', finalidade=finalidade) / 'atual'
    print(f'Saída: {final}')
    if arquivo_excel is not None:
        destino_excel = (arquivo_excel if args.dir_excel else
                         final / 'excel' / arquivo_excel.name)
        print(f'Excel final: {destino_excel.resolve()}')
