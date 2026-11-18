"""Supervisiona uma coleta congelada e repete pares afetados, sem editar suas fontes."""

import argparse
import ctypes
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

PARES = ('VIX_20232_s2026111526', 'ALG_20241_s2026111523')


def filtrar(registros: list[dict], substituicoes: dict[str, int]) -> list[dict]:
    """Substitui o par inteiro, independentemente da qualidade das novas grades."""
    return [r for r in registros if r['protocolo']['par_id'] not in substituicoes
            or r['protocolo']['tentativa_par'] == substituicoes[r['protocolo']['par_id']]]


def main() -> None:
    """Supervisiona a coleta e repete pares afetados por suspensão sem editar suas fontes."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--checkout', required=True, type=Path)
    ap.add_argument('--campanha', required=True)
    ap.add_argument('--aguardar-pid', required=True, type=int)
    ap.add_argument('--conferir', action='store_true')
    args = ap.parse_args()
    raiz = args.checkout.resolve()
    sys.path.insert(0, str(raiz))
    os.chdir(raiz)
    os.environ['TIMETABLE_REPOSITORIO'] = str(raiz)
    os.environ['PYTHONPATH'] = str(raiz)
    for nome in ('TIMETABLE_CODIGO_JSON', 'TIMETABLE_CHECKOUT_REVISAO'):
        os.environ.pop(nome, None)
    for nome in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
                 'NUMEXPR_NUM_THREADS'):
        os.environ[nome] = '1'

    from timetable.experiments.chaves_brkga import (
        conferir_execucao,
        executar_processo,
        ler_plano,
        pasta_campanha,
    )
    from timetable.experiments.chaves_brkga_analise import resumir_registros, selecionar_pares
    from timetable.experiments.lote_ufes import csv_atomico
    from timetable.experiments.persistencia import (
        escrever_atomico,
        serializar_json,
        sha256_bytes,
        travar_diretorio,
    )
    from timetable.experiments.registros import ler_registro, listar_registros

    pasta = pasta_campanha(raiz, args.campanha)
    destino = pasta / 'repeticao_suspensao'
    plano = ler_plano(pasta)
    conferir_execucao(plano, raiz)

    def carregar() -> list[dict]:
        return [ler_registro(p) for p in listar_registros(pasta / 'resultados')]

    def gravar(nome: str, valor: dict) -> None:
        escrever_atomico(destino / nome, serializar_json(valor))

    def estado(fase: str, **dados: object) -> None:
        gravar('estado.json', {'fase': fase, 'pid': os.getpid(),
                              'atualizado_utc': datetime.now(timezone.utc).isoformat(), **dados})
        print(f'{datetime.now().isoformat()} {fase} {dados}', flush=True)

    registros = carregar()
    antigos = [r for r in registros if r['protocolo']['par_id'] in PARES
               and r['protocolo']['tentativa_par'] == 1]
    assert len(antigos) == 4, 'São necessários os quatro registros originais dos dois pares'
    substituicoes = dict.fromkeys(PARES, 2)
    pedido = {'motivo': 'Suspensão do Windows durante a tentativa 1; repetição autorizada.',
              'codigo': plano['codigo'], 'plano_sha256': sha256_bytes((pasta/'plano.json').read_bytes()),
              'script_sha256': sha256_bytes(Path(__file__).read_bytes()),
              'substituicoes': substituicoes,
              'originais_sha256': {
                  f"{Path(r['instancia']).stem}/{r['run_id']}": sha256_bytes(serializar_json(r))
                  for r in antigos},
              'analise_revisada': 'analise_repeticao_suspensao',
              'regra': 'Usar integralmente tentativa 2 dos dois pares, mesmo que piore a FO.'}
    if args.conferir:
        print(json.dumps(pedido, ensure_ascii=False, indent=2))
        return

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_bool, ctypes.c_uint32]
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel.WaitForSingleObject.restype = ctypes.c_uint32
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel.SetThreadExecutionState.argtypes = [ctypes.c_uint32]
    kernel.SetThreadExecutionState.restype = ctypes.c_uint32
    processo = kernel.OpenProcess(0x00100000, False, args.aguardar_pid)
    if not processo:
        raise ctypes.WinError(ctypes.get_last_error())
    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED.
    if not kernel.SetThreadExecutionState(0x80000003):
        kernel.CloseHandle(processo)
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        with travar_diretorio(destino):
            pedido_path = destino / 'pedido.json'
            if pedido_path.exists():
                if json.loads(pedido_path.read_bytes()) != pedido:
                    raise ValueError('Pedido de repetição já congelado com conteúdo diferente')
            else:
                gravar('pedido.json', pedido)
            estado('aguardando_coleta', protecao_suspensao=True)
            while True:
                retorno = kernel.WaitForSingleObject(processo, 30000)
                if retorno == 0:
                    break
                if retorno != 258:
                    raise ctypes.WinError(ctypes.get_last_error())
                estado('aguardando_coleta', protecao_suspensao=True)
            with travar_diretorio(pasta):
                conferir_execucao(plano, raiz)
                registros = carregar()
                _, diagnostico = selecionar_pares(registros, plano)
                if (not diagnostico['completo'] or
                        json.loads((pasta / 'estado.json').read_bytes())['estado'] != 'completa'):
                    raise ValueError('Coleta original não terminou completa; repetição não iniciada')
                for par in PARES:
                    tarefas = [t for t in plano['tarefas'] if t['par_id'] == par]
                    existentes = [r for r in registros if r['protocolo']['par_id'] == par
                                  and r['protocolo']['tentativa_par'] >= 2]
                    if existentes:
                        raise ValueError(f'Tentativa adicional já existe para {par}; revisar retomada')
                    for tarefa in tarefas:
                        estado('repetindo', tarefa=tarefa['id'], tentativa=2,
                               protecao_suspensao=True)
                        executar_processo([sys.executable, '-B', '-m',
                                           'timetable.experiments.chaves_brkga',
                                           '--trabalhador', pasta.name, '--tarefa', tarefa['id'],
                                           '--tentativa', '2'], raiz)
                conferir_execucao(plano, raiz)
                registros = carregar()
                for r in registros:
                    chave = f"{Path(r['instancia']).stem}/{r['run_id']}"
                    esperado = pedido['originais_sha256'].get(chave)
                    if esperado and sha256_bytes(serializar_json(r)) != esperado:
                        raise ValueError('Registro original alterado')
                revisados = filtrar(registros, substituicoes)
                analise = resumir_registros(revisados, plano)
                if (not analise['completo'] or any(
                        analise['tentativas_selecionadas'][p] != 2 for p in PARES)):
                    raise ValueError('A análise revisada não selecionou os dois novos pares')
                analise['repeticao_suspensao'] = pedido
                alvo = pasta / pedido['analise_revisada']
                for nome in ('execucoes', 'marcos', 'alvos', 'alvos_resumo', 'eventos',
                             'grupos', 'comparacoes'):
                    csv_atomico(alvo / f'{nome}.csv', analise[nome])
                escrever_atomico(alvo / 'resumo.json', serializar_json(analise))
                novos = [r for r in registros if r['protocolo']['par_id'] in PARES
                         and r['protocolo']['tentativa_par'] == 2]
                gravar('verificacao.json', {
                    'originais_preservados': True, 'novos_registros': [r['run_id'] for r in novos],
                    'selecionadas': {p: analise['tentativas_selecionadas'][p] for p in PARES},
                    'tempos_reais_s': {r['run_id']: r['tempos_s']['total_contabilizado']
                                      for r in novos}})
                estado('concluida', analise=str(alvo), protecao_suspensao=False)
    except BaseException as exc:
        estado('falhou', erro=f'{type(exc).__name__}: {exc}', protecao_suspensao=False)
        raise
    finally:
        kernel.SetThreadExecutionState(0x80000000)
        kernel.CloseHandle(processo)


if __name__ == '__main__':
    main()
