"""Transporte MILP em SQLite; sem JSON por execução nem grades parciais."""

import copy
from pathlib import Path

from .colecao import conectar, gravar_item, ler_item, ler_item_transacao
from .formato_registro import compactar_solucao, expandir_solucao
from .persistencia import caminho_interno, serializar_json, sha256_bytes

CAMPOS = ('entrada', 'configuracao', 'parametros_solver', 'protocolo')
# Formato anterior à escolha de solver, somente leitura.
FORMATOS = {'milp_colecao_v1': CAMPOS,
            'cplex_colecao_v1': ('entrada', 'configuracao', 'parametros_cplex', 'protocolo')}


def salvar(path, payload, perfil):
    """Persiste o envelope MILP em transação, recusando duplicatas e grades finais parciais."""
    if (payload.get('versao') != 1 or payload.get('tipo') != 'execucao_milp'
            or perfil not in {'compacto', 'diagnostico'}):
        raise ValueError('Envelope/perfil MILP inválido')
    serializar_json(payload)
    path = Path(path).absolute()
    base, chave = path.parent.parent, path.parent.name + '/' + path.name
    caminho_interno(base, chave)
    if path.exists():
        raise FileExistsError(path)
    r = copy.deepcopy(payload)
    if r['depois'] and (not r['depois']['avaliacao']['hard_ok']
                        or r['depois']['solucao']['nao_alocadas']):
        raise ValueError('MILP só publica solução completamente factível')
    with conectar(base, escrita=True) as db:
        if db.execute('SELECT 1 FROM registros WHERE chave=?', (chave,)).fetchone():
            raise FileExistsError(path)

        def objeto(valor, tabela='objetos'):
            """Reutiliza um objeto por hash somente após conferir igualdade de conteúdo."""
            sha = sha256_bytes(serializar_json(valor))
            try:
                existente = ler_item_transacao(db, tabela, sha)
            except FileNotFoundError:
                gravar_item(db, tabela, sha, valor)
            else:
                if serializar_json(existente) != serializar_json(valor):
                    raise ValueError('Objeto MILP divergente')
            return sha

        refs = {k: objeto(r.pop(k)) for k in CAMPOS}
        meta = {'formato': 'milp_colecao_v1', 'compartilhados': refs, 'perfil': perfil}
        if r['depois']:
            meta['solucao'] = objeto(compactar_solucao(r['depois'].pop('solucao')), 'solucoes')
            if perfil == 'compacto':
                r['depois']['avaliacao'].pop('soft_detalhes', None)
        r.update(versao=2, _armazenamento=meta)
        gravar_item(db, 'registros', chave, r)
    return path


def ler(path, r, *, detalhar=False):
    """Expande o registro compacto, normaliza o formato legado e confere suas entradas."""
    base = path.parent.parent
    meta = r.pop('_armazenamento')
    campos = FORMATOS.get(meta['formato'])
    if campos is None or set(meta['compartilhados']) != set(campos):
        raise ValueError('Transporte MILP incompatível')
    r.update({k: ler_item(base, 'objetos', sha) for k, sha in meta['compartilhados'].items()})
    if r['depois']:
        r['depois']['solucao'] = expandir_solucao(ler_item(base, 'solucoes', meta['solucao']))
    r['versao'] = 1
    from .cplex import conferir_entradas, normalizar_legado
    from .cplex import detalhar as reavaliar
    r = normalizar_legado(r)
    conferir_entradas(r)
    if detalhar:
        reavaliar(r)
    return r
