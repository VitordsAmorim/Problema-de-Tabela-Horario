"""CPLEX UFES: montagem auditável ou resolução, com referência fixa e início MIP distintos."""

import argparse
import os
import platform
import tomllib
from dataclasses import asdict, replace
from pathlib import Path

from timetable.solver.cplex.ufes.busca import ParametrosCPLEX, ambiente

from .armazenamento import area_preservada, area_teste, caminho_teste
from .catalogo import caminho_output, registrar_tarefa, resolver_campanha
from .cplex import executar
from .persistencia import escrever_atomico, serializar_json, sha256_bytes
from .revisoes import codigo_em_execucao, raiz_dados, relancar


def carregar(path):
    c = tomllib.loads(Path(path).read_text(encoding='utf-8'))
    if (c.get('problema') != 'ufes' or c.get('metodo') != 'cplex'
            or c.get('formulacao') != 'ufes_milp_v1'
            or set(c) != {'problema', 'metodo', 'formulacao', 'parametros'}):
        raise ValueError('Configuração CPLEX UFES incompatível')
    p = ParametrosCPLEX(**c['parametros'])
    p.validar()
    return p


def main(argv):
    raiz = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('instancia', type=Path)
    ap.add_argument('--config', type=Path, default=raiz / 'config/ufes/cplex.toml')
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
    ap.add_argument('--diagnostico', action='store_true', help='Exportar LP, MPS e log detalhado')
    ap.add_argument('--preservar')
    args = ap.parse_args(argv)
    if args.montar_apenas and args.preservar:
        ap.error('Montagem é diagnóstico descartável, não campanha de resolução')
    retorno = relancar(raiz, ['-m', 'timetable.cli', '--problema', 'ufes', '--metodo', 'cplex',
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
    parametros = replace(carregar(args.config), **{k: v for k, v in {
        'tempo_max_s': args.tempo_max_s, 'threads': args.threads, 'seed': args.seed,
        'gap_relativo': args.gap_relativo, 'gap_absoluto': args.gap_absoluto}.items()
        if v is not None})
    parametros.validar()
    env = ambiente()
    codigo = (codigo_em_execucao(raiz) if args.preservar else
              {'tipo': 'checkout_descartavel', 'raiz': str(raiz)})
    protocolo = {'metodo': 'cplex', 'problema': 'ufes', 'formulacao': 'ufes_milp_v1',
                 'variante': 'com_inicio_mip' if args.inicio_mip else 'sem_inicio_mip',
                 'parametros': asdict(parametros), 'codigo': codigo, 'ambiente': env,
                 'instancia_sha256': sha256_bytes(instancia.read_bytes()),
                 'config_sha256': sha256_bytes(args.config.read_bytes()),
                 'montar_apenas': args.montar_apenas}
    finalidade = 'diagnostico' if args.montar_apenas or args.diagnostico else 'sanidade'
    if not args.preservar:
        substituivel = caminho_teste(raiz_dados(), 'cplex', problema='ufes',
                                      algoritmo='cplex', finalidade=finalidade).resolve()
        for entrada in (args.referencia_fixas, args.inicio_mip):
            if entrada and caminho_output(entrada).resolve().is_relative_to(substituivel):
                ap.error('A referência/início MIP está no próprio slot que será substituído. '
                         'Use uma origem preservada ou outro slot de diagnóstico.')
    tarefas = [{'id': instancia.stem, 'instancia': instancia.stem, 'seed_cplex': parametros.seed}]
    area = (area_preservada(raiz_dados(), args.preservar, problema='ufes', algoritmo='cplex',
                           tarefas=tarefas, finalidade='avaliacao_final') if args.preservar
            else area_teste(raiz_dados(), 'cplex', problema='ufes', algoritmo='cplex',
                            finalidade=finalidade))
    with area as pasta:
        escrever_atomico(pasta / 'manifesto.json', serializar_json(protocolo))
        r = executar(instancia, parametros=parametros, codigo=codigo,
                     destino=pasta / 'resultados', run_id=f'seed{parametros.seed}',
                     referencia=args.referencia_fixas, seed_referencia=args.seed_referencia,
                     inicio_mip=args.inicio_mip, montar_apenas=args.montar_apenas,
                     diagnostico=pasta / 'diagnostico' if args.diagnostico else None,
                     protocolo=protocolo)
        if args.preservar:
            registrar_tarefa(pasta, instancia.stem, estado=r['execucao_status'],
                              valido=r['orcamento']['orcamento_completo'],
                              factivel=r['depois'] is not None,
                              fo=r['depois']['avaliacao']['objetivo'] if r['depois'] else None)
        print(f"{instancia.stem}: {r['status']}; "
              f"FO={r['depois']['avaliacao']['objetivo'] if r['depois'] else None}; "
              f"limite inferior={r['cplex']['limite_inferior']}; "
              f"gap={r['cplex']['gap_relativo']}; tamanho={r['cplex']['tamanho']}", flush=True)
        if r['status'] == 'limite_licenca':
            raise RuntimeError('Limite da licença CPLEX. Modelo preservado como diagnóstico '
                               'sem solução; instalar runtime acadêmico/comercial para resolver.')
    if args.preservar:
        final = resolver_campanha(raiz_dados(), args.preservar, problema='ufes', algoritmo='cplex')
    else:
        final = caminho_teste(raiz_dados(), 'cplex', problema='ufes',
                               algoritmo='cplex', finalidade=finalidade) / 'atual'
    print(f'Saída: {final}')
