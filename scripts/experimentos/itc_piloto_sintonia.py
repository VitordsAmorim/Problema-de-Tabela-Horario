"""Piloto e irace ITC com separação treino/validação/final e iniciais já salvas."""

import argparse
import csv
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tomllib
from dataclasses import asdict, replace
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.armazenamento import area_preservada, area_teste  # noqa: E402
from timetable.experiments.catalogo import registrar_tarefa  # noqa: E402
from timetable.experiments.itc import executar, ler_inicial  # noqa: E402
from timetable.experiments.persistencia import (  # noqa: E402
    escrever_atomico,
    serializar_json,
    sha256_bytes,
)
from timetable.experiments.registros import ler_registro, listar_registros  # noqa: E402
from timetable.experiments.revisoes import codigo_em_execucao, raiz_dados, relancar  # noqa: E402
from timetable.solver.alns.itc2007.config import carregar  # noqa: E402


def validar_protocolo(protocolo: dict) -> None:
    if 'iters' in protocolo or protocolo.get('criterio_parada') != 'tempo':
        raise ValueError('Protocolo histórico ITC: use a revisão da coleta')
    grupos = [protocolo[k] for k in ('treino', 'validacao', 'avaliacao_final')]
    todos = [n for g in grupos for n in g]
    if (any(len(g) != 7 for g in grupos) or len(set(todos)) != 21
            or set(todos) != {f'comp{i:02}' for i in range(1, 22)}):
        raise ValueError('Treino, validação e avaliação final devem separar as 21 instâncias')


def assinatura_codigo() -> str:
    pastas = ('timetable', 'config/itc2007', 'tuning/irace/itc2007')
    arquivos = [p for nome in pastas for p in (RAIZ / nome).rglob('*')
                if p.is_file() and '__pycache__' not in p.parts
                and p.suffix in {'.py', '.R', '.toml', '.txt'}]
    arquivos += [Path(__file__), RAIZ / 'requirements-lock.txt']
    return sha256_bytes(b''.join(p.relative_to(RAIZ).as_posix().encode() + p.read_bytes()
                            for p in sorted(arquivos)))


def conferir_credito_local(manifesto: Path, nome: str, inicial: dict, seed: int) -> None:
    """Confere a origem do tempo que o piloto standalone descontará da busca."""
    if inicial['construcao'].get('maquina') == platform.node():
        return
    # O preparador temporal grava o comprovante ao lado da pasta iniciais_itc/.
    from timetable.experiments.comparacao.iniciais import conferir_medicao

    comprovante = manifesto.parent.parent / 'medicao_construcao.json'
    if not comprovante.is_file():
        raise ValueError(f'{nome}: crédito temporal exige construção medida nesta máquina')
    raiz = raiz_dados().resolve()
    relativo = manifesto.resolve().relative_to(raiz).as_posix()
    prova = json.loads(comprovante.read_bytes())
    if (prova['iniciais_sha256'].get(relativo) != sha256_bytes(manifesto.read_bytes())
            or prova['custos_s'].get(nome) != inicial['construcao']['tempo_s']):
        raise ValueError(f'{nome}: manifesto ou tempo difere do comprovante de construção')
    plano = {'problema': 'itc2007_cbctt', 'entradas': {nome: {
        'medicao_construcao': comprovante.resolve().relative_to(raiz).as_posix(),
        'seed_construcao': seed,
    }}}
    conferir_medicao(plano, nome, raiz)


def executar_estudo(pasta: Path, manifesto: Path, rscript: str, codigo: dict,
                    protocolo: dict, params, *, preservado: bool) -> dict:
    assinatura = assinatura_codigo()
    ref_iniciais = {}
    entradas = {}
    for nome in protocolo['treino'] + protocolo['validacao']:
        entrada = RAIZ / f'data/instances/itc2007/cb_ctt/{nome}.ctt'
        payload, ref = ler_inicial(manifesto, entrada, protocolo['seed_construcao'])
        conferir_credito_local(manifesto, nome, payload, protocolo['seed_construcao'])
        if preservado and payload['codigo'].get('tipo') != 'revisao_git':
            raise ValueError('Estudo preservado exige iniciais de revisão commitada')
        ref_iniciais[nome] = {**ref, 'deposito': Path(ref['origem']).parent.parent.as_posix(),
                              'base_deposito': 'repositorio',
                              'seed_construcao': protocolo['seed_construcao']}
        entradas[nome] = sha256_bytes(entrada.read_bytes())
    protocolo_sha = sha256_bytes(serializar_json(protocolo))
    metadados = {'problema': 'itc2007_cbctt', 'codigo': codigo, 'protocolo': protocolo,
                 'protocolo_sha256': protocolo_sha, 'fontes_sha256': assinatura,
                 'parametros_base': asdict(params), 'instancias_sha256': entradas,
                 'ambiente': {'python': platform.python_version(),
                              'pythonhashseed': os.environ.get('PYTHONHASHSEED')}}
    escrever_atomico(pasta / 'manifesto.json', serializar_json(metadados))
    escrever_atomico(pasta / 'iniciais.json', serializar_json({'problema': 'itc2007_cbctt',
                                          'iniciais': ref_iniciais}))
    (pasta / 'treino.txt').write_text('\n'.join(str(RAIZ / (
        f'data/instances/itc2007/cb_ctt/{n}.ctt')) for n in protocolo['treino']) + '\n',
                                     encoding='utf-8')

    def rodada(nome, seed, cfg, run_id, etapa):
        registro = executar(
            RAIZ / f'data/instances/itc2007/cb_ctt/{nome}.ctt', pasta / 'iniciais.json',
            seed=seed, seed_construcao=protocolo['seed_construcao'], parametros=cfg,
            codigo=codigo, destino=pasta / 'resultados', run_id=run_id,
            protocolo={'etapa': etapa, 'protocolo_sha256': protocolo_sha},
            tempo_total_s=cfg.tempo_max_s)
        if not registro['orcamento']['orcamento_completo']:
            raise RuntimeError(f'Orçamento truncado em {nome}/{run_id}')
        return registro

    pilotos = []
    for nome in protocolo['treino']:
        for limite_s in (params.tempo_max_s / 2, params.tempo_max_s):
            r = rodada(nome, 7, replace(params, tempo_max_s=limite_s),
                       f'piloto_{limite_s:g}s', 'piloto')
            pilotos.append({'instancia': nome, 'limite_total_s': limite_s,
                            'iters_executadas': r['orcamento']['iters_executadas'],
                            'fo_inicial': r['antes']['avaliacao']['objetivo'],
                            'fo': r['depois']['avaliacao']['objetivo'],
                            'tempo_s': r['tempos_s']['alns']})
            print(f"Piloto {nome}/{limite_s:g}s: FO={pilotos[-1]['fo']}, "
                  f"{pilotos[-1]['tempo_s']:.3f}s", flush=True)
    escrever_atomico(pasta / 'pilotos.json', serializar_json(pilotos))
    if preservado:
        registrar_tarefa(pasta, 'pilotos', valido=True, factivel=True)
    with (pasta / 'irace.log').open('w', encoding='utf-8') as log:
        proc = subprocess.run(
            [rscript, '--vanilla', str(RAIZ / 'tuning/irace/itc2007/executar.R'),
             str(pasta), sys.executable, str(RAIZ), str(protocolo['max_experiments']),
             str(protocolo['seed_irace'])], cwd=RAIZ, stdout=log, stderr=subprocess.STDOUT,
            env={**os.environ, 'LC_ALL': 'C', 'LANG': 'C'})
    if proc.returncode:
        raise RuntimeError(f'Irace ITC falhou; consulte {pasta / "irace.log"}')
    if assinatura_codigo() != assinatura:
        raise ValueError('Código mudou durante o estudo: resultados não comparáveis')
    return validar_elite(pasta, codigo, protocolo, params, assinatura,
                         preservado=preservado)


def validar_elite(pasta: Path, codigo: dict, protocolo: dict, params,
                  assinatura: str, *, preservado: bool) -> dict:
    """Validação pareada após o racing; também permite recuperar somente o fechamento."""
    protocolo_sha = sha256_bytes(serializar_json(protocolo))

    def rodada(nome, seed, cfg, run_id, etapa):
        registro = executar(
            RAIZ / f'data/instances/itc2007/cb_ctt/{nome}.ctt', pasta / 'iniciais.json',
            seed=seed, seed_construcao=protocolo['seed_construcao'], parametros=cfg,
            codigo=codigo, destino=pasta / 'resultados', run_id=run_id,
            protocolo={'etapa': etapa, 'protocolo_sha256': protocolo_sha},
            tempo_total_s=cfg.tempo_max_s)
        if not registro['orcamento']['orcamento_completo']:
            raise RuntimeError(f'Orçamento truncado em {nome}/{run_id}')
        return registro

    with (pasta / 'elite.csv').open(encoding='utf-8') as arquivo:
        valores = {k: float(v) for k, v in next(csv.DictReader(arquivo)).items()}
    valores['regret_k'] = int(valores['regret_k'])
    elite = replace(params, **valores)
    elite.validar()
    if preservado:
        registrar_tarefa(pasta, 'irace', valido=True, factivel=True)
    comparacoes = []
    for nome in protocolo['validacao']:
        for seed in protocolo['seeds_validacao']:
            base = rodada(nome, seed, params, f'validacao_base_{seed}', 'validacao')
            candidata = rodada(nome, seed, elite, f'validacao_elite_{seed}', 'validacao')
            b, e = (r['depois']['avaliacao']['objetivo'] for r in (base, candidata))
            comparacoes.append({'instancia': nome, 'seed': seed, 'base': b, 'elite': e,
                                'razao': e / max(1, b)})
            print(f'Validação {nome}/{seed}: base={b}; elite={e}', flush=True)
    media = statistics.mean(v['razao'] for v in comparacoes)
    escolhido = elite if media < 1 else params
    reg_sintonia = [ler_registro(p) for p in listar_registros(pasta / 'resultados')
                    if p.stem.startswith('irace_')]
    resumo = {'tipo': 'sintonia_piloto_itc', 'comparacoes_validacao': comparacoes,
               'media_razao_elite_base': media, 'elite_superou_base': media < 1,
               'parametros_recomendados': asdict(escolhido), 'avaliacoes_irace': len(reg_sintonia),
               'avaliacao_final_executada': False, 'fontes_sha256': assinatura,
               'rdata_sha256': sha256_bytes((pasta / 'irace.Rdata').read_bytes())}
    escrever_atomico(pasta / 'resumo.json', serializar_json(resumo))
    escrever_atomico(pasta / 'parametros_recomendados.json', serializar_json(asdict(escolhido)))
    if assinatura_codigo() != assinatura:
        raise ValueError('Código mudou durante a validação')
    if preservado:
        registrar_tarefa(pasta, 'validacao', valido=True, factivel=True)
    return resumo


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--manifesto-iniciais', required=True, type=Path)
    ap.add_argument('--preservar')
    ap.add_argument('--rscript', default=shutil.which('Rscript'))
    args = ap.parse_args()
    retorno = relancar(RAIZ, ['scripts/experimentos/itc_piloto_sintonia.py', *sys.argv[1:]],
                       preservar=bool(args.preservar))
    if retorno is not None:
        raise SystemExit(retorno)
    if (platform.python_version() != '3.11.9' or os.environ.get('PYTHONHASHSEED') != '0'
            or not args.rscript):
        ap.error('Exige Python 3.11.9, PYTHONHASHSEED=0 e Rscript')
    protocolo = tomllib.loads((RAIZ / 'config/itc2007/cb_ctt/protocolo.toml').read_text('utf-8'))
    validar_protocolo(protocolo)
    _, params = carregar(RAIZ / 'config/itc2007/cb_ctt/experimento.toml')
    params = replace(params, horizonte_resfriamento_iteracoes=protocolo[
        'horizonte_resfriamento_iteracoes'], tempo_max_s=protocolo['tempo_max_s'])
    params.validar()
    codigo = (codigo_em_execucao(RAIZ) if args.preservar else {
        'tipo': 'checkout_descartavel', 'raiz': str(RAIZ), 'fontes_sha256': assinatura_codigo()})
    area = (area_preservada(raiz_dados(), args.preservar, problema='itc', algoritmo='alns',
                           finalidade='sintonia', metadados={'alcance': 'piloto'},
                           tarefas=[{'id': k} for k in
                                                        ('pilotos', 'irace', 'validacao')])
            if args.preservar else area_teste(raiz_dados(), 'piloto_irace_itc', problema='itc',
                                             algoritmo='alns', finalidade='desempenho'))
    with area as pasta:
        resumo = executar_estudo(pasta, args.manifesto_iniciais.resolve(), args.rscript,
                                 codigo, protocolo, params, preservado=bool(args.preservar))
    print(f"Avaliações irace: {resumo['avaliacoes_irace']}; "
          f"razão elite/base na validação: {resumo['media_razao_elite_base']:.4f}")


if __name__ == '__main__':
    main()
