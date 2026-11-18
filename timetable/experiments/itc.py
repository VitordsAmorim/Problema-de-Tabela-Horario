"""Adaptador de execução e envelope canônico ITC; sem regras ou reconstrução UFES."""

import json
import os
import platform
import time
from dataclasses import asdict, replace
from pathlib import Path

from timetable.problems.itc2007.cb_ctt import (
    Alocacao,
    Solucao,
    avaliar,
    escrever_solucao,
    ler_instancia,
)
from timetable.problems.itc2007.cb_ctt.avaliacao import PESOS
from timetable.solver.alns.itc2007.algoritmo import buscar
from timetable.solver.alns.itc2007.config import ParametrosALNS

from .catalogo import caminho_output
from .contratos import AvaliacaoRegistrada, EstadoRegistrado, RegistroALNS, SolucaoRegistrada
from .itc_iniciais import carregar_referencia, identidade_modelo, ler_objeto
from .persistencia import sha256_bytes
from .registros import salvar_registro
from .revisoes import raiz_dados


def grade(solucao: Solucao) -> SolucaoRegistrada:
    """Serializa as alocações da grade ITC completa para o envelope comum."""
    return {'alocacoes': [asdict(a) for a in solucao.alocacoes], 'nao_alocadas': 0}


def solucao_da_grade(valor: dict) -> Solucao:
    """Reconstrói os objetos de alocação ITC presentes no registro."""
    return Solucao(tuple(Alocacao(**a) for a in valor['alocacoes']))


def envelope_avaliacao(av) -> AvaliacaoRegistrada:
    """Adapta contagens e custos oficiais ITC sem introduzir pesos ou regras UFES."""
    return {'objetivo': av.objetivo, 'hard_ok': av.hard_ok,
            'soft_custos': av.custos, 'soft_penalidades': av.penalidades,
            'violacoes_hard': av.violacoes_hard,
            'stats': {'aulas_faltantes': av.aulas_faltantes,
                      'aulas_excedentes': av.aulas_excedentes},
            'soft_detalhes': {'contagens_oficiais': av.penalidades}}


def ler_inicial(manifesto: Path, instancia: Path, seed: int) -> tuple[dict, dict]:
    """Resolve a inicial do manifesto e confere modelo, instância e semente de construção."""
    manifesto = caminho_output(manifesto, raiz=raiz_dados())
    m = json.loads(manifesto.read_bytes())
    if m.get('problema') != 'itc2007_cbctt':
        raise ValueError('Manifesto de iniciais não é ITC')
    ref = m['iniciais'][instancia.stem]
    relativo = Path(ref['deposito'])
    if relativo.is_absolute() or '..' in relativo.parts:
        raise ValueError('Depósito da inicial fora da base declarada')
    if ref['base_deposito'] not in {'repositorio', 'manifesto'}:
        raise ValueError('Base do depósito ITC desconhecida')
    base = raiz_dados() if ref['base_deposito'] == 'repositorio' else manifesto.parent
    deposito = caminho_output(base / relativo, raiz=raiz_dados()).resolve()
    if not deposito.is_relative_to(raiz_dados().resolve()):
        raise ValueError('Inicial deve estar no repositório de dados')
    payload = carregar_referencia(deposito, ref, instancia)
    if payload['identidade']['seed_construcao'] != seed:
        raise ValueError('Semente da inicial ITC diverge da esperada')
    origem = deposito / 'objetos' / f"{ref['sha256']}.json"
    referencia = {'problema': 'itc2007_cbctt', 'id': ref['id'], 'sha256': ref['sha256'],
                  'origem': origem.relative_to(raiz_dados().resolve()).as_posix()}
    return payload, referencia


def ler_inicial_referenciada(ref: dict) -> dict:
    """Resolve um objeto ITC dentro do repositório e verifica sua identidade."""
    relativo = Path(ref['origem'])
    if relativo.is_absolute() or '..' in relativo.parts:
        raise ValueError('Referência ITC fora do repositório')
    objeto = caminho_output(raiz_dados() / relativo, raiz=raiz_dados()).resolve()
    if (not objeto.is_relative_to(raiz_dados().resolve())
            or objeto.name != f"{ref['sha256']}.json" or objeto.parent.name != 'objetos'):
        raise ValueError('Referência de objeto ITC incompatível')
    return ler_objeto(objeto.parent.parent, ref)


def executar(instancia: Path, manifesto: Path, *, seed: int, seed_construcao: int,
             parametros: ParametrosALNS, codigo: dict, destino: Path,
             run_id: str, perfil: str = 'compacto', protocolo: dict | None = None,
             tempo_total_s: float | None = None) -> RegistroALNS:
    """Executa ALNS ITC com inicial explícita e persiste trajetória, orçamento e procedência."""
    inicio = time.perf_counter()
    instancia = instancia.resolve()
    inst = ler_instancia(instancia)
    inicial, ref = ler_inicial(manifesto, instancia, seed_construcao)
    if codigo.get('tipo') == 'revisao_git' and inicial['codigo'].get('tipo') != 'revisao_git':
        raise ValueError('Campanha preservada exige inicial produzida por revisão commitada')
    sol = Solucao(tuple(Alocacao(*a) for a in inicial['grade']))
    antes: EstadoRegistrado = {
        'solucao': grade(sol), 'avaliacao': envelope_avaliacao(avaliar(inst, sol))}
    conta = None
    if tempo_total_s is not None:
        from .comparacao.orcamento import contabilidade
        if parametros.criterio_parada != 'tempo':
            raise ValueError('Orçamento total exige critério tempo')
        conta = contabilidade(tempo_total_s, time.perf_counter() - inicio,
                              inicial['construcao']['tempo_s'])
        parametros = replace(parametros, tempo_max_s=conta['limite_busca_s'])
    resultado = buscar(inst, sol, seed=seed, parametros=parametros)
    operadores = [
        {'tipo': tipo, 'nome': nome, **valores}
        for tipo, grupo in resultado.operadores.items() for nome, valores in grupo.items()
    ]
    lock = Path(__file__).resolve().parents[2] / 'requirements-lock.txt'
    registro: RegistroALNS = {
        'tipo': 'execucao_alns', 'versao': 1, 'problema': 'itc2007_cbctt', 'variante': 'UD2',
        'instancia': str(instancia), 'instancia_sha256': sha256_bytes(instancia.read_bytes()),
        'run_id': run_id, 'seed_alns': seed, 'pythonhashseed': os.environ.get('PYTHONHASHSEED'),
        'execucao_status': ('interrompida' if resultado.motivo_parada == 'interrompida'
                           else 'concluida'),
        'protocolo': protocolo or {'problema': 'itc2007_cbctt', 'variante': 'UD2'},
        'construcao': {'seed': seed_construcao, 'referencia': ref,
                      'arquivo': str(raiz_dados() / ref['origem']),
                      'arquivo_sha256': ref['sha256'], 'modelo_sha256': identidade_modelo()},
        'antes': antes,
        'depois': {'solucao': grade(resultado.solucao),
                   'avaliacao': envelope_avaliacao(resultado.avaliacao)},
        'parametros_alns': asdict(parametros),
        'configuracao': {
            'problema': 'itc2007_cbctt', 'pesos_soft': dict(PESOS), 'codigo': codigo,
            'seed': seed, 'run_id': run_id,
            'ambiente': {'python_version': platform.python_version(),
                         'plataforma': platform.platform(),
                         'lock_sha256': sha256_bytes(lock.read_bytes())},
        },
        'orcamento': {'iters_solicitadas': parametros.iters,
                      'iters_executadas': resultado.iteracoes,
                      'tempo_max_s': parametros.tempo_max_s,
                      'criterio': parametros.criterio_parada,
                      'orcamento_completo': resultado.motivo_parada == parametros.criterio_parada,
                      'motivo_parada': resultado.motivo_parada},
        'tempos_s': {'alns': resultado.tempo_s},
        'comparacao': {'ganho_fo': antes['avaliacao']['objetivo'] - resultado.avaliacao.objetivo},
        'alns': {'trajetoria': resultado.trajetoria, 'historico_fo': resultado.historico_fo,
                 'operadores': operadores, 'cronograma_efetivo': resultado.cronograma},
    }
    if conta is not None:
        registro['contabilidade'] = conta
        registro['tempos_s']['total_contabilizado'] = (
            time.perf_counter() - inicio + conta['construcao_creditada_s'])
    salvar_registro(destino / instancia.stem / f'{run_id}.json', registro, perfil=perfil)
    return registro


def instancia_do_registro(registro: dict) -> Path:
    """Localiza os bytes originais da entrada, inclusive no checkout histórico declarado."""
    original = Path(registro['instancia'])
    candidatos = [original, raiz_dados() / 'data/instances/itc2007/cb_ctt' / original.name]
    for p in candidatos:
        if p.is_file() and sha256_bytes(p.read_bytes()) == registro['instancia_sha256']:
            return p
    codigo = registro['configuracao']['codigo']
    if codigo.get('tipo') == 'revisao_git':
        from .revisoes import materializar
        p = (materializar(raiz_dados(), codigo)
             / 'data/instances/itc2007/cb_ctt' / original.name)
        if p.is_file() and sha256_bytes(p.read_bytes()) == registro['instancia_sha256']:
            return p
    raise ValueError('Instância original ITC ausente ou com hash divergente')


def detalhar(registro: dict) -> None:
    """Reavalia antes e depois com modelo compatível, recusando diferenças nas parcelas salvas."""
    if registro['construcao']['modelo_sha256'] != identidade_modelo():
        raise ValueError('Modelo ITC incompatível para reavaliação')
    inst = ler_instancia(instancia_do_registro(registro))
    for lado in ('antes', 'depois'):
        av = envelope_avaliacao(avaliar(inst, solucao_da_grade(registro[lado]['solucao'])))
        for k, v in registro[lado]['avaliacao'].items():
            if k != 'soft_detalhes' and dict(av)[k] != v:
                raise ValueError(f'Reavaliação ITC difere do registro: {lado}.{k}')
        registro[lado]['avaliacao'] = av


def exportar_oficial(registro: dict, destino: Path) -> None:
    """Valida a solução final factível e a escreve no formato oficial CB-CTT."""
    if registro.get('tipo') == 'execucao_brkga':
        from .brkga import exportar_oficial as exportar_brkga
        return exportar_brkga(registro, destino)
    if registro.get('problema') != 'itc2007_cbctt':
        raise ValueError('Formato oficial CB-CTT exige um resultado ITC')
    detalhar(registro)
    if not registro['depois']['avaliacao']['hard_ok']:
        raise ValueError('Somente grades finais factíveis podem ser exportadas')
    inst = ler_instancia(instancia_do_registro(registro))
    escrever_solucao(destino, inst, solucao_da_grade(registro['depois']['solucao']))
