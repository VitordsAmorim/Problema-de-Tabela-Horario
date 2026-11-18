"""Envelope BRKGA na coleção comum, sem fingir iterações ou iniciais do ALNS."""

import copy
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .colecao import conectar, gravar_item, ler_item, ler_item_transacao
from .formato_registro import compactar_solucao, expandir_solucao
from .persistencia import caminho_interno, serializar_json, sha256_bytes


def grupo(registro: dict) -> str:
    """Identifica execuções BRKGA com os mesmos dados, parâmetros e protocolo comparável."""
    valores = {k: registro[k] for k in (
        'tipo', 'problema', 'instancia_sha256', 'entrada', 'parametros_brkga',
        'configuracao', 'protocolo')}
    valores['protocolo'] = {k: v for k, v in registro['protocolo'].items() if k != 'seed_brkga'}
    return sha256_bytes(serializar_json(valores))


def salvar(path: Path, payload: Mapping[str, Any], perfil: str) -> Path:
    """Grava o registro BRKGA em transação, publicando apenas grades finais factíveis."""
    if perfil not in {'compacto', 'diagnostico'} or payload.get('versao') != 1:
        raise ValueError('Perfil ou versão BRKGA inválidos')
    serializar_json(payload)
    path = Path(path).absolute()
    base = path.parent.parent
    chave = path.relative_to(base).as_posix()
    caminho_interno(base, chave)
    if path.exists():
        raise FileExistsError(path)
    registro = copy.deepcopy(payload)
    if registro['depois'] is not None and (
            not registro['depois']['avaliacao']['hard_ok']
            or registro['depois']['solucao']['nao_alocadas']):
        raise ValueError('BRKGA só publica grade final factível')
    with conectar(base, escrita=True) as db:
        if db.execute('SELECT 1 FROM registros WHERE chave=?', (chave,)).fetchone():
            raise FileExistsError(path)

        def objeto(valor, tabela='objetos'):
            """Compartilha objetos pelo hash após conferir que o conteúdo existente coincide."""
            sha = sha256_bytes(serializar_json(valor))
            try:
                existente = ler_item_transacao(db, tabela, sha)
            except FileNotFoundError:
                gravar_item(db, tabela, sha, valor)
            else:
                if serializar_json(existente) != serializar_json(valor):
                    raise ValueError('Objeto BRKGA divergente')
            return sha

        refs = {k: objeto(registro.pop(k)) for k in (
            'entrada', 'configuracao', 'parametros_brkga', 'protocolo')}
        armazenamento = {'formato': 'brkga_colecao_v1', 'perfil': perfil,
                          'compartilhados': refs, 'grupo': grupo(payload)}
        if registro['depois'] is not None:
            armazenamento['solucao'] = objeto(
                compactar_solucao(registro['depois'].pop('solucao')), 'solucoes')
        if perfil == 'compacto':
            registro['brkga'].pop('trajetoria', None)
            if registro['depois'] is not None:
                registro['depois']['avaliacao'].pop('soft_detalhes', None)
        registro['versao'] = 2
        registro['_armazenamento'] = armazenamento
        gravar_item(db, 'registros', chave, registro)
    return path


def ler(path: Path, registro: dict, *, detalhar: bool) -> dict:
    """Expande o registro compacto e confere a referência de fixações antes de detalhar."""
    base = path.parent.parent
    armazenamento = registro.pop('_armazenamento')
    if armazenamento['formato'] != 'brkga_colecao_v1':
        raise ValueError('Transporte BRKGA desconhecido')
    if set(armazenamento['compartilhados']) != {
            'entrada', 'configuracao', 'parametros_brkga', 'protocolo'}:
        raise ValueError('Referências BRKGA incompatíveis')
    for nome, sha in armazenamento['compartilhados'].items():
        registro[nome] = ler_item(base, 'objetos', sha)
    if registro['depois'] is not None:
        registro['depois']['solucao'] = expandir_solucao(
            ler_item(base, 'solucoes', armazenamento['solucao']))
    registro['versao'] = 1
    from .brkga import conferir_referencia
    from .brkga import detalhar as reavaliar
    conferir_referencia(registro['entrada'].get('referencia_fixas'))
    if detalhar:
        reavaliar(registro)
    return registro


def linha_csv(r: dict) -> dict:
    """Extrai factibilidade, FO, componentes, tempo e orçamento para uma linha tabular."""
    av = r['depois']['avaliacao'] if r['depois'] is not None else {}
    linha = {'instancia': Path(r['instancia']).stem, 'run_id': r['run_id'],
              'algoritmo': 'brkga', 'problema': r['problema'], 'grupo_comparavel': grupo(r),
              'seed_brkga': r['seed_brkga'], 'fo': av.get('objetivo'),
              'hard_ok': av.get('hard_ok', False), 'execucao_status': r['execucao_status'],
              **r['orcamento'], **{f'tempo_{k}_s': v for k, v in r['tempos_s'].items()}}
    for campo in ('soft_custos', 'soft_penalidades'):
        linha.update({f'{campo}_{k}': v for k, v in av.get(campo, {}).items()})
    return linha
