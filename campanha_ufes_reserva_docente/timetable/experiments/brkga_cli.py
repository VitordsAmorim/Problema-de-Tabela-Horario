"""Execução explícita BRKGA; população própria e referência UFES somente para fixações."""

import argparse
import os
import platform
import time
import tomllib
from dataclasses import asdict, replace
from pathlib import Path

from timetable.solver.brkga.motor import ParametrosBRKGA

from .armazenamento import area_preservada, area_teste, caminho_teste
from .brkga import executar, preparar
from .catalogo import registrar_tarefa, resolver_campanha
from .persistencia import escrever_atomico, serializar_json, sha256_bytes
from .revisoes import codigo_em_execucao, raiz_dados, relancar


def carregar_perfil(path: Path, problema: str) -> tuple[ParametrosBRKGA, int, int]:
    config = tomllib.loads(path.read_text(encoding='utf-8'))
    if (config.get('problema') != problema or config.get('metodo') != 'brkga'
            or set(config) != {'problema', 'metodo', 'parametros', 'decodificador'}):
        raise ValueError('Configuração BRKGA incompatível com o problema/método')
    params = ParametrosBRKGA(**config['parametros'])
    params.validar()
    decoder = config['decodificador']
    genes = 1
    if problema == 'itc2007_cbctt':
        from timetable.solver.brkga.itc2007 import decodificador_itc

        if (set(decoder) != {'versao', 'genes_por_aula', 'rcl_tamanho'}
                or decoder['versao'] != decodificador_itc(decoder['genes_por_aula']).versao):
            raise ValueError('Perfil BRKGA ITC deve identificar a versão e os genes por aula. '
                             'Perfis históricos exigem a revisão de origem.')
        genes = decoder['genes_por_aula']
    elif set(decoder) != {'rcl_tamanho'}:
        raise ValueError('Configuração de decodificador desconhecida')
    rcl = decoder['rcl_tamanho']
    if type(rcl) is not int or rcl < 1:
        raise ValueError('RCL deve ter tamanho inteiro positivo')
    return params, rcl, genes


def carregar(path: Path, problema: str) -> tuple[ParametrosBRKGA, int]:
    """Parâmetros de evolução e RCL para os lotes que fixam a representação no plano."""
    params, rcl, _ = carregar_perfil(path, problema)
    return params, rcl


def main(problema: str, argv: list[str]) -> None:
    problema = 'ufes' if problema == 'ufes' else 'itc2007_cbctt'
    pasta_problema = 'ufes' if problema == 'ufes' else 'itc'
    raiz = Path(__file__).resolve().parents[2]
    padrao = 'config/ufes/brkga.toml' if problema == 'ufes' else 'config/itc2007/cb_ctt/brkga.toml'
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('instancia', type=Path)
    ap.add_argument('--config', type=Path, default=raiz / padrao)
    ap.add_argument('--seed', type=int, default=42, help='Semente exclusiva da população BRKGA.')
    ap.add_argument('--motor-brkga', choices=['python', 'api_cpp'],
                    default='python' if problema == 'ufes' else 'api_cpp')
    ap.add_argument('--genes-por-aula', type=int, choices=[1, 2],
                    help='Uma chave compartilhada ou duas independentes. '
                         'Usa o perfil quando omitido (uma chave no perfil-base).')
    ap.add_argument('--referencia-fixas', type=Path)
    ap.add_argument('--seed-referencia', type=int)
    ap.add_argument('--populacao', type=int)
    ap.add_argument('--geracoes', type=int)
    ap.add_argument('--tempo-max-s', type=float)
    ap.add_argument('--criterio-parada', choices=['tempo', 'geracoes'])
    ap.add_argument('--preservar')
    ap.add_argument('--finalidade', choices=['piloto', 'avaliacao_final'], default='piloto',
                    help='Classificação da campanha preservada; padrão piloto.')
    ap.add_argument('--perfil-saida', choices=['compacto', 'diagnostico'], default='compacto')
    ap.add_argument('--excel', action='store_true',
                    help='Exporta a melhor solução factível na campanha ou teste.')
    ap.add_argument('--dir-excel', type=Path,
                    help='Exporta o Excel para esta pasta.')
    args = ap.parse_args(argv)
    if args.excel and args.dir_excel:
        ap.error('Use --excel ou --dir-excel, não ambos.')
    retorno = relancar(raiz, ['-m', 'timetable.cli', '--problema', pasta_problema,
                              '--metodo', 'brkga', *argv], preservar=bool(args.preservar))
    if retorno is not None:
        if retorno:
            raise SystemExit(retorno)
        return
    if platform.python_version() != '3.11.9' or os.environ.get('PYTHONHASHSEED') != '0':
        ap.error('Use Python 3.11.9 e PYTHONHASHSEED=0')
    instancia = args.instancia.resolve()
    if args.preservar and any(not p.resolve().is_relative_to(raiz)
                             for p in (instancia, args.config)):
        ap.error('Configuração e instância preservadas devem pertencer à revisão commitada')
    if args.seed_referencia is not None and args.referencia_fixas is None:
        ap.error('--seed-referencia exige --referencia-fixas')
    params, rcl, genes_perfil = carregar_perfil(args.config, problema)
    genes = genes_perfil if args.genes_por_aula is None else args.genes_por_aula
    if problema == 'itc2007_cbctt' and genes == 2 and args.motor_brkga != 'api_cpp':
        ap.error('O BRKGA ITC com duas chaves exige a API C++')
    params = replace(params, **{k: v for k, v in {
        'populacao': args.populacao, 'geracoes': args.geracoes,
        'tempo_max_s': args.tempo_max_s, 'criterio_parada': args.criterio_parada
    }.items() if v is not None})
    params.validar()
    if args.motor_brkga == 'api_cpp':
        from timetable.solver.brkga.compilar_api import conferir_binario
        compilacao = conferir_binario()[1]
    # Verificar a referência antes de abrir/substituir um slot de saída.
    inicio_validacao = time.perf_counter()
    _, entrada = preparar(problema, instancia, referencia=args.referencia_fixas,
                           seed_referencia=args.seed_referencia, rcl_tamanho=rcl,
                           chave_compartilhada=genes == 1)
    pre_validacao = time.perf_counter() - inicio_validacao
    codigo = (codigo_em_execucao(raiz) if args.preservar else
              {'tipo': 'checkout_descartavel', 'raiz': str(raiz)})
    protocolo = {'variante': 'brkga_classico', 'busca_local': False,
                 'problema': problema, 'metodo': 'brkga', 'codigo': codigo,
                 'seed_brkga': args.seed, 'parametros_brkga': asdict(params),
                 'entrada': entrada, 'instancia_sha256': sha256_bytes(instancia.read_bytes()),
                 'config_sha256': sha256_bytes(args.config.read_bytes()),
                 'ambiente': {'python': platform.python_version(),
                              'pythonhashseed': os.environ.get('PYTHONHASHSEED')}}
    if problema == 'itc2007_cbctt':
        protocolo.update(genes_por_aula=genes, motor_brkga=args.motor_brkga,
                         decodificador_brkga=entrada['decodificador']['versao'])
    if args.motor_brkga == 'api_cpp':
        protocolo['motor_brkga'] = 'api_cpp'
        if problema == 'itc2007_cbctt':
            protocolo['compilacao_api'] = compilacao
    tarefas = [{'id': instancia.stem, 'instancia': instancia.stem, 'seed_brkga': args.seed}]
    area = (area_preservada(raiz_dados(), args.preservar, problema=pasta_problema,
                           algoritmo='brkga', finalidade=args.finalidade, tarefas=tarefas)
            if args.preservar else area_teste(raiz_dados(), 'brkga', problema=pasta_problema,
                                             algoritmo='brkga', finalidade='sanidade'))
    arquivo_excel = None
    with area as pasta:
        escrever_atomico(pasta / 'manifesto.json', serializar_json(protocolo))
        r = executar(problema, instancia, seed=args.seed, parametros=params, codigo=codigo,
                     destino=pasta / 'resultados', run_id=f'seed{args.seed}',
                     referencia=args.referencia_fixas, seed_referencia=args.seed_referencia,
                     rcl_tamanho=rcl, perfil=args.perfil_saida, protocolo=protocolo,
                     tempo_pre_validacao_s=pre_validacao, motor=args.motor_brkga,
                     chave_compartilhada=genes == 1)
        av = r['depois']['avaliacao'] if r['depois'] else None
        if args.excel or args.dir_excel:
            if av is None:
                print('Excel não gerado: nenhuma solução factível.', flush=True)
            else:
                from timetable.visualization.resultado_excel import exportar_resultado_excel

                arquivo_excel = exportar_resultado_excel(r, args.dir_excel or pasta / 'excel')
        if args.preservar:
            registrar_tarefa(pasta, instancia.stem, estado=r['execucao_status'],
                              valido=r['orcamento']['orcamento_completo'], factivel=bool(av),
                              fo=None if av is None else av['objetivo'])
        print(f"{instancia.stem}: " + (f"FO {av['objetivo']}; factível" if av else
                                        'nenhuma solução factível') +
              f"; {r['orcamento']['geracoes_completas']} gerações; "
              f"{r['orcamento']['avaliacoes']} avaliações", flush=True)
        if r['execucao_status'] == 'interrompida':
            raise SystemExit(130)
        if not r['orcamento']['orcamento_completo']:
            raise RuntimeError('Orçamento BRKGA truncado; resultado preservado como parcial')
    final = (resolver_campanha(raiz_dados(), args.preservar, problema=pasta_problema,
                               algoritmo='brkga') if args.preservar else caminho_teste(
        raiz_dados(), 'brkga', problema=pasta_problema, algoritmo='brkga',
        finalidade='sanidade') / 'atual')
    print(f'Saída: {final}')
    if arquivo_excel is not None:
        destino_excel = (arquivo_excel if args.dir_excel else
                         final / 'excel' / arquivo_excel.name)
        print(f'Excel final: {destino_excel.resolve()}')
