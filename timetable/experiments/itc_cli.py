"""CLI ITC explícita; inicial obrigatória, TXT oficial e metadados da execução."""

import argparse
import os
import platform
from dataclasses import asdict, replace
from pathlib import Path

from timetable.experiments.armazenamento import area_preservada, area_teste, caminho_teste
from timetable.experiments.catalogo import registrar_tarefa, resolver_campanha
from timetable.experiments.itc import executar, ler_inicial
from timetable.experiments.persistencia import escrever_atomico, serializar_json, sha256_bytes
from timetable.experiments.revisoes import codigo_em_execucao, raiz_dados, relancar
from timetable.problems.itc2007.cb_ctt.avaliacao import PESOS
from timetable.solver.alns.itc2007.config import carregar


def main(argv: list[str]) -> None:
    raiz = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('instancia', nargs='?')
    ap.add_argument('--instancia', dest='instancias_cli', action='append')
    ap.add_argument('--config', type=Path, default=raiz / 'config/itc2007/cb_ctt/experimento.toml')
    ap.add_argument('--etapa', choices=['construir', 'alns'])
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--seed-construcao', type=int)
    ap.add_argument('--manifesto-iniciais', type=Path)
    ap.add_argument('--criterio-parada', choices=['tempo'])
    ap.add_argument('--horizonte-resfriamento-iteracoes', type=int,
                    help='Número de iterações para atingir a temperatura mínima.')
    ap.add_argument('--temperatura-inicial', type=float, help='Temperatura inicial absoluta.')
    ap.add_argument('--temperatura-minima', type=float, help='Temperatura mínima absoluta.')
    ap.add_argument('--tempo-max-s', type=float)
    ap.add_argument('--preservar')
    ap.add_argument('--perfil-saida', choices=['compacto', 'diagnostico'], default='compacto')
    ap.add_argument('--excel', action='store_true',
                    help='Exporta a solução final ALNS para a pasta do teste ou campanha.')
    ap.add_argument('--dir-excel', type=Path, help='Exporta o Excel ALNS para esta pasta.')
    args = ap.parse_args(argv)
    if args.excel and args.dir_excel:
        ap.error('Use --excel ou --dir-excel, não ambos.')
    retorno = relancar(raiz, ['-m', 'timetable.cli', '--problema', 'itc', *argv],
                       preservar=bool(args.preservar))
    if retorno is not None:
        if retorno:
            raise SystemExit(retorno)
        return
    if platform.python_version() != '3.11.9' or os.environ.get('PYTHONHASHSEED') != '0':
        ap.error('Use Python 3.11.9 e PYTHONHASHSEED=0')
    if args.preservar and not args.config.resolve().is_relative_to(raiz):
        ap.error('Configuração preservada deve pertencer à revisão commitada')
    try:
        config, params = carregar(args.config)
    except ValueError as exc:
        ap.error(str(exc))
    etapa = args.etapa or config['execucao']['etapa']
    paths = args.instancias_cli or ([args.instancia] if args.instancia
                                   else config['execucao']['instancias'])
    entradas = [(Path(p) if Path(p).is_absolute() else raiz / p).resolve() for p in paths]
    if not entradas or len({p.stem for p in entradas}) != len(entradas):
        ap.error('Instâncias vazias ou repetidas')
    if args.preservar and any(not p.is_relative_to(raiz) for p in entradas):
        ap.error('Entradas preservadas devem pertencer à revisão commitada')
    if etapa == 'construir':
        if args.excel or args.dir_excel:
            ap.error('A exportação Excel ITC nesta CLI exige --etapa alns.')
        if any(v is not None for v in (args.criterio_parada, args.horizonte_resfriamento_iteracoes,
                                      args.temperatura_inicial, args.temperatura_minima)):
            ap.error('Os parâmetros da busca ALNS exigem --etapa alns.')
        from timetable.problems.itc2007.cb_ctt.__main__ import main as construir
        comando = ['construir', *map(str, entradas), '--seed', str(args.seed)]
        for k, v in config.get('parametros', {}).get('construcao', {}).items():
            comando += ['--' + k.replace('_', '-'), str(v)]
        if args.tempo_max_s is not None:
            comando += ['--tempo-max-s', str(args.tempo_max_s)]
        if args.preservar:
            comando += ['--preservar', args.preservar]
        retorno = construir(comando)
        if retorno:
            raise SystemExit(retorno)
        return
    if not args.manifesto_iniciais:
        ap.error('ALNS-ITC exige --manifesto-iniciais; a construção não é implícita')
    manifesto = args.manifesto_iniciais.resolve()
    seed_inicial = (args.seed_construcao if args.seed_construcao is not None
                    else config['execucao']['seed_construcao'])
    params = replace(params, **{k: v for k, v in {
        'horizonte_resfriamento_iteracoes': args.horizonte_resfriamento_iteracoes,
        'temperatura_inicial': args.temperatura_inicial,
        'temperatura_minima': args.temperatura_minima,
        'tempo_max_s': args.tempo_max_s}.items() if v is not None})
    try:
        params.validar()
    except ValueError as exc:
        ap.error(str(exc))
    iniciais = {p.stem: ler_inicial(manifesto, p, seed_inicial)[1] for p in entradas}
    codigo = (codigo_em_execucao(raiz) if args.preservar
              else {'tipo': 'checkout_descartavel', 'raiz': str(raiz)})
    tarefas = [{'id': p.stem, 'instancia': p.stem, 'seed_alns': args.seed,
                'seed_construcao': seed_inicial} for p in entradas]
    area = (area_preservada(raiz_dados(), args.preservar, problema='itc', algoritmo='alns',
                           finalidade='avaliacao_final', tarefas=tarefas)
            if args.preservar else area_teste(raiz_dados(), 'alns', problema='itc',
                                             algoritmo='alns', finalidade='sanidade'))
    arquivos_excel = []
    with area as pasta:
        protocolo = {'problema': 'itc2007_cbctt', 'variante': 'UD2', 'codigo': codigo,
                     'parametros_alns': asdict(params), 'pesos': dict(PESOS), 'iniciais': iniciais,
                     'seed_alns': args.seed, 'seed_construcao': seed_inicial,
                     'ambiente': {'python': platform.python_version(),
                                  'pythonhashseed': os.environ.get('PYTHONHASHSEED')},
                     'instancias': {p.stem: sha256_bytes(p.read_bytes()) for p in entradas}}
        escrever_atomico(pasta / 'manifesto.json', serializar_json(protocolo))
        for entrada in entradas:
            r = executar(entrada, manifesto, seed=args.seed, seed_construcao=seed_inicial,
                         parametros=params, codigo=codigo, destino=pasta / 'resultados',
                         run_id=f'seed{args.seed}', perfil=args.perfil_saida)
            if args.excel or args.dir_excel:
                from timetable.visualization.resultado_excel import exportar_resultado_excel

                arquivos_excel.append(exportar_resultado_excel(
                    r, args.dir_excel or pasta / 'excel'))
            if args.preservar:
                registrar_tarefa(pasta, entrada.stem, estado=r['execucao_status'],
                                  valido=r['orcamento']['orcamento_completo'], factivel=True,
                                  fo=r['depois']['avaliacao']['objetivo'])
            print(f"{entrada.stem}: FO {r['antes']['avaliacao']['objetivo']} -> "
                  f"{r['depois']['avaliacao']['objetivo']}; "
                  f"{r['orcamento']['iters_executadas']} iterações; factível", flush=True)
            if r['execucao_status'] == 'interrompida':
                raise SystemExit(130)
            if not r['orcamento']['orcamento_completo']:
                raise RuntimeError('Orçamento ITC truncado; resultado preservado como parcial')
    final = (resolver_campanha(raiz_dados(), args.preservar, problema='itc', algoritmo='alns')
             if args.preservar else caminho_teste(
                 raiz_dados(), 'alns', problema='itc', algoritmo='alns',
                 finalidade='sanidade') / 'atual')
    print(f'Saída: {final}')
    for entrada in entradas:
        txt = final / 'resultados' / entrada.stem / f'seed{args.seed}.txt'
        print(f'TXT oficial: {txt.resolve()}')
    for arquivo_excel in arquivos_excel:
        destino_excel = (arquivo_excel if args.dir_excel else
                         final / 'excel' / arquivo_excel.name)
        print(f'Excel final: {destino_excel.resolve()}')
