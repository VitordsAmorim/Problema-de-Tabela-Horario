"""Piloto UFES pareado por instância e semente, com orçamento total igual nos dois braços."""

# A execução direta precisa selecionar a raiz antes de importar o pacote.
# ruff: noqa: E402

import argparse
import math
import statistics
import sys
from dataclasses import asdict, replace
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.armazenamento import area_teste, caminho_teste
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.brkga import executar
from timetable.experiments.brkga_cli import carregar
from timetable.experiments.catalogo import encerrar_campanha, registrar_campanha, registrar_tarefa
from timetable.experiments.comparacao.exposicao import TREINO_UFES, protocolo_ufes
from timetable.experiments.comparacao.protocolo import nome_seguro
from timetable.experiments.lote_ufes import PRODUCAO, conferir_ambiente, csv_atomico
from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.registros import ler_registro, registro_existe
from timetable.experiments.revisoes import identificar
from timetable.experiments.selecao_resumo import estatisticas
from timetable.solver.brkga.motor import ParametrosBRKGA

VARIANTES = ('duas_chaves', 'compartilhada')


def tarefas(instancias: list[str], seeds: list[int]) -> list[dict]:
    matriz = []
    for i, seed in enumerate(seeds):
        for j, nome in enumerate(instancias):
            ordem = VARIANTES if (i + j) % 2 == 0 else reversed(VARIANTES)
            for variante in ordem:
                matriz.append({'id': f'{nome}_s{seed}_{variante}', 'instancia': nome,
                               'seed': seed, 'grupo': variante})
    return matriz


def linha(r: dict) -> dict:
    eventos = r['brkga']['eventos_melhoria']
    av = r['depois']['avaliacao'] if r['depois'] else None
    conta = r['contabilidade']
    if bool(eventos) != bool(av) or (av and not av['hard_ok']):
        raise ValueError('Eventos e grade final divergem na factibilidade')
    primeiro = conta['deslocamento_curva_s'] + eventos[0]['tempo_s'] if eventos else None
    return {'instancia': Path(r['instancia']).stem, 'seed': r['seed_brkga'],
            'variante': r['protocolo']['variante'], 'run_id': r['run_id'],
            'factivel': av is not None, 'tempo_primeira_s': primeiro,
            'fo': av['objetivo'] if av else None, 'limite_total_s': conta['limite_s'],
            'preparacao_s': conta['preparacao_s'], 'limite_busca_s': conta['limite_busca_s'],
            'avaliacoes': r['orcamento']['avaliacoes'],
            'geracoes': r['orcamento']['geracoes_completas']}


def resumir(pasta: Path, linhas: list[dict], instancias: list[str]) -> None:
    resumo = []
    for nome in instancias:
        pares_factiveis = set.intersection(*[
            {r['seed'] for r in linhas if r['instancia'] == nome
             and r['variante'] == v and r['factivel']} for v in VARIANTES])
        for variante in VARIANTES:
            grupo = [r for r in linhas if r['instancia'] == nome and r['variante'] == variante]
            ok = [r for r in grupo if r['factivel']]
            tempos = [r['tempo_primeira_s'] for r in ok]
            fo = estatisticas([r['fo'] for r in ok])
            fos_pareadas = [r['fo'] for r in ok if r['seed'] in pares_factiveis]
            taxa = 100 * len(ok) / len(grupo)
            resumo.append({'instancia': nome, 'variante': variante, 'execucoes': len(grupo),
                           'factiveis': len(ok), 'taxa_pct': taxa,
                           'pares_ambas_factiveis': len(fos_pareadas),
                           'fo_media_pareada': statistics.mean(fos_pareadas)
                           if fos_pareadas else None,
                           'mediana_primeira_factivel_s': statistics.median(tempos) if ok else None,
                           'media_tempo_limitado_s': statistics.mean(
                               r['tempo_primeira_s'] if r['factivel'] else r['limite_total_s']
                               for r in grupo),
                           **{f'fo_{k}': v for k, v in fo.items() if k != 'n'}})
    csv_atomico(pasta / 'resumo.csv', resumo)
    print('Instância   Variante       Factíveis     Taxa    Mediana 1ª(s)   FO média')
    for r in resumo:
        tempo, fo = r['mediana_primeira_factivel_s'], r['fo_media']
        t = f'{tempo:.2f}' if tempo is not None else '—'
        f = f'{fo:.2f}' if fo is not None else '—'
        print(f"{r['instancia']:<11} {r['variante']:<13} {r['factiveis']:>2}/{r['execucoes']:<3} "
              f"{r['taxa_pct']:>8.1f}% {t:>14} {f:>10}")


def rodar(pasta: Path, plano: dict, matriz: list[dict], parametros: ParametrosBRKGA) -> None:
    resultados = pasta / 'resultados'
    linhas = []
    for i, tarefa in enumerate(matriz, 1):
        nome, seed, variante = tarefa['instancia'], tarefa['seed'], tarefa['grupo']
        instancia = RAIZ / f'data/instances/ufes/{nome}.txt'
        ref = RAIZ / PRODUCAO / nome / 'melhor.json'
        numero = 1
        while True:
            run_id = f'{variante}_s{seed}_t{numero}'
            path = resultados / nome / f'{run_id}.json'
            if not registro_existe(path):
                if plano['preservado'] and identificar(RAIZ) != plano['codigo']:
                    raise ValueError('Revisão alterada desde o início do piloto')
                print(f'[{i}/{len(matriz)}] {nome} | semente {seed} | {variante}', flush=True)
                r = executar(
                    'ufes', instancia, seed=seed, parametros=parametros,
                    codigo=plano['codigo'], destino=resultados, run_id=run_id,
                    referencia=ref, seed_referencia=42, rcl_tamanho=plano['rcl'],
                    tempo_total_s=plano['limite_total_s'],
                    chave_compartilhada=variante == 'compartilhada',
                    protocolo={'tipo': 'piloto_chaves_ufes', 'variante': variante})
                if not r['orcamento']['orcamento_completo']:
                    registrar_tarefa(pasta, tarefa['id'], estado='interrompida', valido=False)
                    raise InterruptedError('Execução incompleta. Repita o comando para retomar.')
                break
            r = ler_registro(path)
            if r['orcamento']['orcamento_completo']:
                break
            numero += 1
        if (r['instancia_sha256'] != plano['entradas'][nome]['instancia']
                or r['entrada']['referencia_fixas']['sha256'] != plano['entradas'][nome]['fixas']
                or r['configuracao']['codigo'] != plano['codigo']
                or r['protocolo']['variante'] != variante or r['seed_brkga'] != seed
                or r['contabilidade']['limite_s'] != plano['limite_total_s']):
            raise ValueError('Registro divergente do plano')
        obs = linha(r)
        registrar_tarefa(pasta, tarefa['id'], valido=True, factivel=obs['factivel'], fo=obs['fo'])
        linhas.append(obs)
        csv_atomico(pasta / 'execucoes.csv', linhas)
    if plano['preservado'] and identificar(RAIZ) != plano['codigo']:
        raise ValueError('Revisão alterada durante o piloto')
    resumir(pasta, linhas, plano['instancias'])


def main() -> None:
    """Coordena o piloto pareado de uma e duas chaves com orçamento total igual."""
    ap = argparse.ArgumentParser(description=__doc__)
    modo = ap.add_mutually_exclusive_group(required=True)
    modo.add_argument('--executar', metavar='NOME', help='Executa ou retoma o piloto preservado.')
    modo.add_argument('--sanidade', action='store_true', help='Teste curto, uma semente, 5 s.')
    ap.add_argument('--tempo-s', type=float, default=120, help='Teto total por execução (120 s).')
    args = ap.parse_args()
    limite = 5.0 if args.sanidade else args.tempo_s
    if not math.isfinite(limite) or limite <= 0:
        ap.error('O tempo deve ser positivo e finito')
    config, rcl = carregar(RAIZ / 'config/ufes/brkga.toml', 'ufes')
    parametros = replace(config, criterio_parada='tempo', tempo_max_s=limite)
    seeds = [1] if args.sanidade else list(range(1, 31))
    protocolo = protocolo_ufes(RAIZ)
    nomes = protocolo['treino']
    if (sorted(nomes) != sorted(TREINO_UFES) or set(nomes) & set(protocolo['avaliacao_final'])):
        raise ValueError('O piloto exige exclusivamente as quatro instâncias de treino UFES')
    codigo = (identificar(RAIZ) if args.executar else
              {'tipo': 'checkout_descartavel', 'raiz': str(RAIZ)})
    plano = {'tipo': 'piloto_chaves_ufes', 'preservado': bool(args.executar), 'codigo': codigo,
             'ambiente': conferir_ambiente(), 'instancias': nomes, 'sementes': seeds,
             'parametros': asdict(parametros), 'rcl': rcl, 'limite_total_s': limite,
             'entradas': {n: {'instancia': sha256_arquivo(RAIZ / f'data/instances/ufes/{n}.txt'),
                              'fixas': sha256_arquivo(RAIZ / PRODUCAO / n / 'melhor.json')}
                          for n in nomes}}
    matriz = tarefas(nomes, seeds)
    catalogo = dict(problema='ufes', algoritmo='brkga', finalidade='piloto',
                    tarefas=matriz, metadados=plano)
    if args.executar:
        pasta = RAIZ / 'outputs/ufes/brkga/campanhas' / nome_seguro(args.executar)
        with travar_diretorio(pasta):
            if not (pasta / 'catalogo.json').exists() and any(
                    p.name != '.registros.lock' for p in pasta.iterdir()):
                raise ValueError('Pasta preexistente sem catálogo do piloto')
            registrar_campanha(pasta, **catalogo)
            try:
                rodar(pasta, plano, matriz, parametros)
            except BaseException as exc:
                encerrar_campanha(RAIZ, pasta, mover=False, motivo=str(exc))
                raise
            encerrar_campanha(RAIZ, pasta, mover=False)
    else:
        grupo = dict(problema='ufes', algoritmo='brkga', finalidade='sanidade', interno=True)
        with area_teste(RAIZ, 'piloto_chaves', **grupo) as pasta:
            registrar_campanha(pasta, **catalogo)
            rodar(pasta, plano, matriz, parametros)
        pasta = caminho_teste(RAIZ, 'piloto_chaves', **grupo) / 'atual'
    print(f'Resultados: {pasta}', flush=True)


if __name__ == '__main__':
    main()
