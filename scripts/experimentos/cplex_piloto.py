"""Dimensionamento e piloto MILP UFES; processos sequenciais, um núcleo por método.

Checkout descartável. A comparação só é executada com --resolver --comparar e
solver capaz de resolver a instância. Não escolhe parâmetros nem declara superioridade.
"""

import argparse
import json
import os
import platform
import subprocess
import sys
import tomllib
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from scripts.manutencao.controle_toy import entrada_controle  # noqa: E402
from timetable.experiments.armazenamento import area_teste  # noqa: E402
from timetable.experiments.brkga import assinatura_execucao  # noqa: E402
from timetable.experiments.cplex import SOLVERS as SOLVERS_MILP  # noqa: E402
from timetable.experiments.cplex import executar  # noqa: E402
from timetable.experiments.cplex_cli import carregar  # noqa: E402
from timetable.experiments.persistencia import (  # noqa: E402
    escrever_atomico,
    serializar_json,
    sha256_bytes,
)
from timetable.experiments.registros import ler_registro, listar_registros  # noqa: E402
from timetable.solver.brkga.motor import ParametrosBRKGA  # noqa: E402


def parametros(tempo):
    alns = tomllib.loads((RAIZ / 'config/ufes/experimento.toml').read_text())['parametros']['alns']
    brkga = tomllib.loads((RAIZ / 'config/ufes/brkga.toml').read_text())['parametros']
    return (dict(alns, tempo_max_s=tempo),
            ParametrosBRKGA(**dict(brkga, criterio_parada='tempo', tempo_max_s=tempo)))


def worker(valores):
    instancia, inicial, destino, metodo, tempo, seed, modo = valores
    instancia, inicial, destino = map(Path, (instancia, inicial, destino))
    tempo, seed = float(tempo), int(seed)
    protocolo = json.loads((destino.parent / 'manifesto.json').read_bytes())
    codigo = {'tipo': 'checkout_descartavel', 'raiz': str(RAIZ)}
    run_id = f'{metodo}_seed{seed}'
    if metodo in SOLVERS_MILP:
        executar(instancia, parametros=replace(carregar(RAIZ / 'config/ufes/milp.toml'),
                 tempo_max_s=tempo, seed=seed, threads=1), codigo=codigo, destino=destino,
                 run_id=run_id, referencia=inicial, montar_apenas=modo == 'montar',
                 protocolo=protocolo, solver=metodo)
        return
    alns, brkga = parametros(tempo)
    if metodo == 'brkga':
        from timetable.experiments.brkga import executar as rodar_brkga
        rodar_brkga('ufes', instancia, seed=seed, parametros=brkga, codigo=codigo,
                     destino=destino, run_id=run_id, referencia=inicial, protocolo=protocolo)
    else:
        from timetable.experiments.runner import ExperimentConfig, run_instance
        run_instance(caminho_instancia=instancia, run_id=run_id, args=SimpleNamespace(),
                     raiz=RAIZ, seed_utilizada=seed, construtivos_a_executar=[],
                     config=ExperimentConfig(parametros_alns=alns,
                     solucao_inicial=str(inicial), diretorio_resultados=str(destino),
                     manifesto_iniciais_obrigatorio=True))


def main():
    """Dimensiona o MILP e executa a comparação somente quando solicitada e disponível."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--solver', choices=SOLVERS_MILP, default='cplex')
    ap.add_argument('--resolver', action='store_true')
    ap.add_argument('--comparar', action='store_true')
    ap.add_argument('--tempo-max-s', type=float, default=60.)
    ap.add_argument('--seeds', type=int, nargs='+', default=[7, 11, 19])
    ap.add_argument('--instancias', nargs='+', default=[
        'toy_UFES', 'ALG_20232', 'ALG_20241', 'VIX_20232', 'VIX_20241'])
    ap.add_argument('--_worker', nargs=7, help=argparse.SUPPRESS)
    args = ap.parse_args()
    if platform.python_version() != '3.11.9' or os.environ.get('PYTHONHASHSEED') != '0':
        ap.error('Use Python 3.11.9 e PYTHONHASHSEED=0')
    if args._worker:
        worker(args._worker)
        return
    if args.comparar and not args.resolver:
        ap.error('--comparar exige --resolver')
    if not args.resolver and len(args.seeds) > 1:
        args.seeds = args.seeds[:1]  # Montagem determinística não depende de semente.
    if len(set(args.seeds)) != len(args.seeds) or len(set(args.instancias)) != len(args.instancias):
        ap.error('Sementes e instâncias não podem se repetir')
    base = RAIZ / 'data/instances/ufes'
    refs = RAIZ / 'outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos'
    entradas = []
    permitidas = {'toy_UFES', 'ALG_20232', 'ALG_20241', 'VIX_20232', 'VIX_20241'}
    for nome in args.instancias:
        if nome not in permitidas:
            ap.error(f'Instância fora do piloto declarado: {nome}')
        p = base / (nome + ('.ctt' if nome == 'toy_UFES' else '.txt'))
        inicial = refs / nome / 'melhor.json'
        if nome == 'toy_UFES':
            p = entrada_controle(RAIZ, json.loads(inicial.read_bytes()))
        # Confere bytes antes de lançar qualquer busca.
        if sha256_bytes(p.read_bytes()) != json.loads(inicial.read_bytes())['instancia_sha256']:
            raise ValueError(f'Inicial incompatível: {nome}')
        entradas.append((p, inicial))
    alns, brkga = parametros(args.tempo_max_s)
    cplex = replace(carregar(RAIZ / 'config/ufes/milp.toml'), tempo_max_s=args.tempo_max_s)
    cplex.validar()
    for seed in args.seeds:
        replace(cplex, seed=seed).validar()
    assinatura = assinatura_execucao()
    protocolo = {'tipo': 'piloto_checkout', 'fontes_sha256': assinatura,
        'resolver': args.resolver, 'comparar': args.comparar, 'seeds': args.seeds,
        'entradas': {p.stem: {'instancia': sha256_bytes(p.read_bytes()),
                             'referencia': sha256_bytes(ref.read_bytes())} for p, ref in entradas},
        'milp': asdict(cplex), 'solver': args.solver, 'papel': 'referencia',
        'alns': alns, 'brkga': asdict(brkga),
        'threads': 1, 'ordem': 'MILP; ALNS/BRKGA alternados por semente',
        'variante': 'sem_inicio_mip', 'orcamento':
        'Mesmo teto de busca; montagem/preparo separados. ALNS também limitado a iterações. '
        'População BRKGA inclui decodificações. Inicial ALNS salva, custo fora da busca. '
        'Não comparar somente tempos do solver como custo total.',
        'conclusao_competitiva': False}
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    with area_teste(RAIZ, 'cplex_piloto', problema='ufes', algoritmo='milp',
                     finalidade='desempenho') as pasta:
        escrever_atomico(pasta / 'manifesto.json', serializar_json(protocolo))
        destino = pasta / 'resultados'

        def rodar(p, ref, metodo, seed):
            subprocess.run([sys.executable, str(Path(__file__).resolve()), '--_worker',
                str(p), str(ref), str(destino), metodo, str(args.tempo_max_s), str(seed),
                'resolver' if args.resolver else 'montar'], cwd=RAIZ, env=env, check=True,
                timeout=300 + 3 * args.tempo_max_s)
            if assinatura_execucao() != assinatura:
                raise ValueError('Fontes alteradas durante o piloto')
            return ler_registro(destino / p.stem / f'{metodo}_seed{seed}.json', detalhar=True)

        for p, ref in entradas:
            for i, seed in enumerate(args.seeds):
                r = rodar(p, ref, args.solver, seed)
                print(f"{p.stem}/{seed}: {r['status']}; {r['milp']['tamanho']}", flush=True)
                if r['status'] == 'limite_licenca':
                    break  # Nenhuma comparação nem outras sementes com licença bloqueada.
                if args.comparar:
                    for metodo in (('alns', 'brkga') if i % 2 == 0 else ('brkga', 'alns')):
                        rodar(p, ref, metodo, seed)
        resumo = []
        for path in listar_registros(destino):
            r = ler_registro(path)
            resumo.append({k: r.get(k) for k in ('run_id', 'instancia', 'status', 'tempos_s',
                                                'orcamento', 'solver', 'milp')}
                          | {'avaliacao': r['depois']['avaliacao'] if r['depois'] else None})
        escrever_atomico(pasta / 'resumo.json', serializar_json(resumo))


if __name__ == '__main__':
    main()
