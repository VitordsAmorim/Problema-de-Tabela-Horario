"""Transporte CPLEX em SQLite; sem JSON por execução nem grades parciais."""

import copy
from pathlib import Path

from .colecao import conectar, _guardar, _ler, ler_item
from .registros import _compactar_solucao, _expandir_solucao, _json, _digest, _interno

CAMPOS = ('entrada', 'configuracao', 'parametros_cplex', 'protocolo')


def salvar(path, payload, perfil):
    if payload.get('versao') != 1 or perfil not in {'compacto', 'diagnostico'}:
        raise ValueError('Envelope/perfil CPLEX inválido')
    _json(payload)
    path = Path(path).absolute()
    base, chave = path.parent.parent, path.parent.name + '/' + path.name
    _interno(base, chave)
    if path.exists():
        raise FileExistsError(path)
    r = copy.deepcopy(payload)
    if r['depois'] and (not r['depois']['avaliacao']['hard_ok']
                        or r['depois']['solucao']['nao_alocadas']):
        raise ValueError('CPLEX só publica solução completamente factível')
    with conectar(base, escrita=True) as db:
        if db.execute('SELECT 1 FROM registros WHERE chave=?', (chave,)).fetchone():
            raise FileExistsError(path)

        def objeto(valor, tabela='objetos'):
            sha = _digest(_json(valor))
            try:
                existente = _ler(db, tabela, sha)
            except FileNotFoundError:
                _guardar(db, tabela, sha, valor)
            else:
                if _json(existente) != _json(valor):
                    raise ValueError('Objeto CPLEX divergente')
            return sha

        refs = {k: objeto(r.pop(k)) for k in CAMPOS}
        meta = {'formato': 'cplex_colecao_v1', 'compartilhados': refs, 'perfil': perfil}
        if r['depois']:
            meta['solucao'] = objeto(_compactar_solucao(r['depois'].pop('solucao')), 'solucoes')
            if perfil == 'compacto':
                r['depois']['avaliacao'].pop('soft_detalhes', None)
        r.update(versao=2, _armazenamento=meta)
        _guardar(db, 'registros', chave, r)
    return path


def ler(path, r, *, detalhar=False):
    base = path.parent.parent
    meta = r.pop('_armazenamento')
    if meta['formato'] != 'cplex_colecao_v1' or set(meta['compartilhados']) != set(CAMPOS):
        raise ValueError('Transporte CPLEX incompatível')
    r.update({k: ler_item(base, 'objetos', sha) for k, sha in meta['compartilhados'].items()})
    if r['depois']:
        r['depois']['solucao'] = _expandir_solucao(ler_item(base, 'solucoes', meta['solucao']))
    r['versao'] = 1
    from .cplex import conferir_entradas, detalhar as reavaliar
    conferir_entradas(r)
    if detalhar:
        reavaliar(r)
    return r
