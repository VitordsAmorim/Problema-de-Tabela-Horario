"""Piloto de integração ALNS/BRKGA: esforço próprio fixo, sem conclusão competitiva."""

import json
import os
import platform
import sys
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from scripts.manutencao.controle_toy import entrada_controle  # noqa: E402
from timetable.experiments.armazenamento import area_teste  # noqa: E402
from timetable.experiments.brkga import assinatura_execucao, executar  # noqa: E402
from timetable.experiments.itc import executar as executar_itc  # noqa: E402
from timetable.experiments.persistencia import (  # noqa: E402
    escrever_atomico,
    serializar_json,
    sha256_bytes,
)
from timetable.experiments.registros import ler_registro, listar_registros  # noqa: E402
from timetable.experiments.runner import ExperimentConfig, run_instance  # noqa: E402
from timetable.solver.alns.itc2007.config import ParametrosALNS  # noqa: E402
from timetable.solver.brkga.motor import ParametrosBRKGA  # noqa: E402


def main():
    """Executa o piloto de integração dos métodos com limites próprios de esforço."""
    if platform.python_version() != '3.11.9' or os.environ.get('PYTHONHASHSEED') != '0':
        raise ValueError('Use Python 3.11.9 e PYTHONHASHSEED=0')
    ref = json.loads((RAIZ / 'tests/fixtures/regressao_toy_740/referencia.json').read_bytes())
    toy = entrada_controle(RAIZ, ref)
    inicial = RAIZ / ('outputs/ufes/solucoes_construtivas/iniciais_producao_20260909'
                     '/construtivos/toy_UFES/melhor.json')
    manifesto = RAIZ / 'outputs/itc/solucoes_construtivas/testes/atual/manifesto.json'
    seeds = (7, 11, 19)
    brkga = ParametrosBRKGA(populacao=12, geracoes=5, tempo_max_s=120)
    alns_itc = ParametrosALNS(iters=60, tempo_max_s=120)
    assinatura = assinatura_execucao()
    codigo = {'tipo': 'checkout_descartavel', 'raiz': str(RAIZ)}
    for problema, entradas in [('ufes', [toy]), ('itc2007_cbctt', [
        RAIZ / f'data/instances/itc2007/cb_ctt/comp{n:02}.ctt' for n in (1, 2)])]:
        pasta_problema = 'ufes' if problema == 'ufes' else 'itc'
        protocolo = {'tipo': 'piloto_integracao', 'seeds': seeds,
                     'comparacao_tempos_iguais': False, 'busca_local': False,
                     'fontes_sha256': assinatura, 'brkga': asdict(brkga),
                     'alns': ref['parametros_alns'] if problema == 'ufes' else asdict(alns_itc),
                     'entradas': {p.name: sha256_bytes(p.read_bytes()) for p in entradas},
                     'nota': 'Orçamentos próprios; não sustenta superioridade entre métodos. '
                     'Construção ALNS previamente salva; população BRKGA contada no tempo.'}
        with area_teste(RAIZ, 'comparacao_brkga', problema=pasta_problema,
                         algoritmo='brkga', finalidade='desempenho') as pasta:
            escrever_atomico(pasta / 'manifesto.json', serializar_json(protocolo))
            for path in entradas:
                for seed in seeds:
                    for metodo in ('alns', 'brkga') if seed != 11 else ('brkga', 'alns'):
                        if metodo == 'brkga':
                            r = executar(problema, path, seed=seed, parametros=brkga,
                                         codigo=codigo, destino=pasta / 'resultados',
                                         run_id=f'brkga_seed{seed}', protocolo=protocolo,
                                         referencia=inicial if problema == 'ufes' else None,
                                         seed_referencia=42 if problema == 'ufes' else None)
                        elif problema != 'ufes':
                            r = executar_itc(path, manifesto, seed=seed, seed_construcao=42,
                                              parametros=alns_itc, codigo=codigo,
                                              destino=pasta / 'resultados',
                                              run_id=f'alns_seed{seed}', protocolo=protocolo)
                        else:
                            r = run_instance(
                                caminho_instancia=path, run_id=f'alns_seed{seed}',
                                args=SimpleNamespace(), raiz=RAIZ, seed_utilizada=seed,
                                construtivos_a_executar=[], config=ExperimentConfig(
                                    parametros_alns=ref['parametros_alns'],
                                    solucao_inicial=str(inicial),
                                    diretorio_resultados=str(pasta / 'resultados'),
                                    seed_construcao_esperada=42,
                                    manifesto_iniciais_obrigatorio=True))
                        if assinatura_execucao() != assinatura:
                            raise ValueError('Fontes alterados durante o piloto')
                        av = r['depois']['avaliacao'] if r['depois'] else None
                        print(f'{problema}/{path.stem}/{metodo}/{seed}: '
                              f'{av["objetivo"] if av else "sem factível"}', flush=True)
            resumo = []
            for path in listar_registros(pasta / 'resultados'):
                r = ler_registro(path, detalhar=True)
                resumo.append({k: r[k] for k in ('run_id', 'instancia', 'orcamento', 'tempos_s')}
                              | {'avaliacao': r['depois']['avaliacao'] if r['depois'] else None})
            escrever_atomico(pasta / 'resumo.json', serializar_json(resumo))


if __name__ == '__main__':
    main()
