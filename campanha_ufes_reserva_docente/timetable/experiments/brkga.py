"""Execução BRKGA por problema, referência de fixações e grade final mínima."""

import os
import platform
import time
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from timetable.solver.brkga.motor import Decodificador, ParametrosBRKGA, buscar

from .contratos import EstadoRegistrado, RegistroBRKGA
from .persistencia import serializar_json, sha256_bytes
from .registros import salvar_registro
from .revisoes import raiz_dados

RAIZ = Path(__file__).resolve().parents[2]


def assinatura_execucao() -> str:
    arquivos = sorted(p for p in (RAIZ / 'timetable').rglob('*.py')
                       if '__pycache__' not in p.parts)
    return sha256_bytes(b''.join(p.relative_to(RAIZ).as_posix().encode() + p.read_bytes()
                            for p in arquivos))


def conferir_referencia(ref: dict | None) -> Path | None:
    if ref is None:
        return None
    from .catalogo import caminho_output
    relativo = Path(ref['origem'])
    if relativo.is_absolute() or '..' in relativo.parts:
        raise ValueError('Referência de fixações fora do repositório')
    path = caminho_output(raiz_dados() / relativo).resolve()
    if (not path.is_relative_to(raiz_dados().resolve())
            or sha256_bytes(path.read_bytes()) != ref['sha256']):
        raise ValueError('Hash da referência de fixações divergente')
    return path


def preparar(problema: str, instancia: Path, *, referencia: Path | None = None,
              seed_referencia: int | None = None, rcl_tamanho: int = 3, perfil_pesos=None,
              chave_compartilhada: bool | None = None):
    dec: Decodificador
    entrada: dict[str, Any]
    if chave_compartilhada is None:
        chave_compartilhada = True
    if problema == 'itc2007_cbctt':
        if type(chave_compartilhada) is not bool:
            raise ValueError('chave_compartilhada deve ser booleana')
        if referencia is not None or perfil_pesos is not None:
            raise ValueError('ITC não recebe referência de fixações ou pesos UFES')
        from timetable.problems.itc2007.cb_ctt import ler_instancia
        from timetable.problems.itc2007.cb_ctt.avaliacao import PESOS
        from timetable.solver.brkga.itc2007 import decodificador_itc

        from .itc_iniciais import identidade_modelo
        classe = decodificador_itc(1 if chave_compartilhada else 2)
        dec = classe(ler_instancia(instancia), rcl_tamanho=rcl_tamanho)
        entrada = {'modelo_sha256': identidade_modelo(), 'pesos_soft': dict(PESOS),
                   'referencia_fixas': None}
    elif problema == 'ufes':
        from timetable.problems.ufes.contexto import montar_contexto
        from timetable.solver.brkga.ufes import DecodificadorUFES

        from .artefatos import assinatura_modelo, carregar_inicial
        from .iniciais import identidade_inicial, resolver_inicial
        ctx = montar_contexto(instancia, perfil_pesos=perfil_pesos)
        sol, ref = None, None
        if referencia is not None:
            sol, _ = carregar_inicial(referencia, instancia, ctx, seed_esperada=seed_referencia,
                                      manifesto_obrigatorio=True)
            fisico = resolver_inicial(referencia).resolve()
            if not fisico.is_relative_to(raiz_dados().resolve()):
                raise ValueError('Referência UFES deve pertencer ao repositório de dados')
            ref = {**identidade_inicial(referencia),
                   'origem': fisico.relative_to(raiz_dados().resolve()).as_posix()}
        dec = DecodificadorUFES(ctx, referencia=sol, rcl_tamanho=rcl_tamanho,
                                chave_compartilhada=chave_compartilhada)
        entrada = {'modelo_sha256': assinatura_modelo(), 'pesos_soft': ctx.pesos_soft,
                   'perfil_pesos': ctx.perfil_pesos, 'referencia_fixas': ref}
    else:
        raise ValueError('Problema BRKGA desconhecido')
    entrada['decodificador'] = {'versao': dec.versao, 'rcl_tamanho': rcl_tamanho,
                                'tamanho_cromossomo': dec.tamanho,
                                'genes_por_aula': 1 if chave_compartilhada else 2,
                                'genes': ('mesma chave por aula para prioridade e escolha na RCL'
                                          if chave_compartilhada else
                                          'prioridade por aula; escolha na RCL por aula')}
    return dec, entrada


def estado_final(problema: str, dec, resultado) -> EstadoRegistrado:
    if not resultado.factivel:
        raise ValueError('A grade final BRKGA deve ser factível')
    if problema == 'itc2007_cbctt':
        from .itc import envelope_avaliacao, grade
        return {'solucao': grade(resultado.solucao),
                'avaliacao': envelope_avaliacao(resultado.avaliacao)}
    from .artefatos import estado_solucao
    return estado_solucao(resultado.solucao, dec.ctx)


def executar(problema: str, instancia: Path, *, seed: int, parametros: ParametrosBRKGA,
              codigo: dict, destino: Path, run_id: str, referencia: Path | None = None,
              seed_referencia: int | None = None, rcl_tamanho: int = 3,
              perfil_pesos=None, perfil: str = 'compacto', protocolo: dict | None = None,
              tempo_pre_validacao_s: float = 0.0,
              tempo_total_s: float | None = None,
              medir_desempenho: bool = False,
              chave_compartilhada: bool | None = None,
               motor: str | None = None) -> RegistroBRKGA:
    inicio = time.perf_counter()
    if motor is None:
        motor = 'api_cpp' if problema == 'itc2007_cbctt' else 'python'
    if problema == 'itc2007_cbctt' and chave_compartilhada is False and motor != 'api_cpp':
        raise ValueError('O BRKGA ITC com duas chaves exige a API C++')
    motor_nativo = None
    if motor == 'api_cpp':
        from timetable.solver.brkga.compilar_api import conferir_binario
        from timetable.solver.brkga.hibrido import buscar as buscar_api

        busca = buscar_api
        _, motor_nativo = conferir_binario()
        if (protocolo and "compilacao_api" in protocolo
                and protocolo["compilacao_api"] != motor_nativo):
            raise ValueError('Compilação da API difere da declarada no protocolo')
    elif motor == 'python':
        busca = buscar
    else:
        raise ValueError('Motor BRKGA desconhecido')
    from .armazenamento import nome_seguro
    nome_seguro(run_id)
    assinatura = assinatura_execucao()
    instancia = instancia.resolve()
    instancia_sha = sha256_bytes(instancia.read_bytes())
    dec, entrada = preparar(problema, instancia, referencia=referencia,
                             seed_referencia=seed_referencia, rcl_tamanho=rcl_tamanho,
                             perfil_pesos=perfil_pesos, chave_compartilhada=chave_compartilhada)
    if problema == 'itc2007_cbctt' and protocolo:
        identidade = {'decodificador_brkga': dec.versao,
                      'genes_por_aula': entrada['decodificador']['genes_por_aula'],
                      'motor_brkga': motor}
        if any(campo in protocolo and protocolo[campo] != valor
               for campo, valor in identidade.items()):
            raise ValueError('Motor ou representação ITC diverge do protocolo')
    inicio_busca = time.perf_counter()
    preparo = inicio_busca - inicio
    conta = None
    janela = None
    if tempo_total_s is not None:
        from .comparacao.orcamento import contabilidade
        if parametros.criterio_parada != 'tempo':
            raise ValueError('Orçamento total exige critério tempo')
        conta = contabilidade(tempo_total_s, preparo + tempo_pre_validacao_s, 0.0)
        parametros = replace(parametros, tempo_max_s=conta['limite_busca_s'])
        if problema == 'itc2007_cbctt':
            janela = inicio_busca, inicio + (tempo_total_s - tempo_pre_validacao_s)
    r = busca(dec, seed=seed, parametros=parametros, medir_desempenho=medir_desempenho,
              janela=janela, relogio=time.perf_counter)
    if motor_nativo is not None and conferir_binario()[1] != motor_nativo:
        raise ValueError('Binário ou fontes nativas mudaram durante a execução')
    if assinatura_execucao() != assinatura or sha256_bytes(instancia.read_bytes()) != instancia_sha:
        raise ValueError('Código ou entrada mudou durante a execução BRKGA')
    conferir_referencia(entrada['referencia_fixas'])
    final = None if r.melhor is None else estado_final(problema, dec, r.melhor.resultado)
    inicial = None if r.inicial is None else {
        'objetivo': r.inicial.objetivo, 'hard_ok': r.inicial.factivel,
        'faltantes': r.inicial.faltantes, 'violacoes': r.inicial.violacoes}
    completo = r.motivo_parada == parametros.criterio_parada
    registro: RegistroBRKGA = {
        'tipo': 'execucao_brkga', 'versao': 1, 'problema': problema, 'metodo': 'brkga',
        'instancia': str(instancia), 'instancia_sha256': instancia_sha,
        'instancia_relativa': (instancia.relative_to(RAIZ).as_posix()
                               if instancia.is_relative_to(RAIZ) else None),
        'run_id': run_id, 'seed_brkga': seed, 'pythonhashseed': os.environ.get('PYTHONHASHSEED'),
        'execucao_status': 'interrompida' if r.motivo_parada == 'interrompida' else 'concluida',
        'status': 'admissivel' if final is not None else 'sem_solucao_admissivel',
        'entrada': entrada, 'parametros_brkga': asdict(parametros),
        'protocolo': protocolo or {'variante': 'brkga_classico', 'busca_local': False},
        'configuracao': {'codigo': codigo, 'fontes_sha256': assinatura,
                         'pesos_soft': entrada['pesos_soft'],
                         'ambiente': {'python_version': platform.python_version(),
                                      'plataforma': platform.platform(),
                                      'lock_sha256': sha256_bytes((RAIZ / 'requirements-lock.txt')
                                                             .read_bytes())}},
        'antes': {'tipo': 'melhor_da_populacao_inicial', 'avaliacao': inicial}, 'depois': final,
        'orcamento': {'criterio': parametros.criterio_parada,
                      'geracoes_solicitadas': (parametros.geracoes
                                               if parametros.criterio_parada == 'geracoes'
                                               else None),
                      'geracoes_completas': r.geracoes, 'avaliacoes': r.avaliacoes,
                      'avaliacoes_iniciadas': r.avaliacoes_iniciadas,
                      'populacao_inicial_avaliada': r.populacao_inicial_avaliada,
                      'tempo_max_s': parametros.tempo_max_s, 'orcamento_completo': completo,
                      'motivo_parada': r.motivo_parada},
        'desempenho': r.desempenho,
        'tempos_s': {'pre_validacao_cli': tempo_pre_validacao_s,
                     'preparacao': preparo, 'brkga': r.tempo_s,
                     'total_sem_persistencia': time.perf_counter() - inicio
                                              + tempo_pre_validacao_s},
        'brkga': {'avaliacoes_factiveis': r.avaliacoes_factiveis,
                  'solucoes_distintas': r.solucoes_distintas,
                  'eventos_melhoria': list(r.historico), 'trajetoria': list(r.trajetoria),
                  'melhor_cromossomo_sha256': (None if r.melhor is None else
                                               sha256_bytes(serializar_json(r.melhor.cromossomo)))},
    }
    if perfil == 'diagnostico' and r.melhor is not None:
        registro['brkga']['melhor_cromossomo'] = list(r.melhor.cromossomo)
    if conta is not None:
        registro['contabilidade'] = conta
        registro['tempos_s']['total_contabilizado'] = registro['tempos_s']['total_sem_persistencia']
    if motor_nativo is not None:
        registro['configuracao']['motor_brkga'] = {
            'nome': motor, 'compilacao': motor_nativo, 'rng': 'MTRand upstream',
            'fitness': 'lexicografica: nao_factivel, violacoes, faltantes, FO, cromossomo'}
    elif problema == 'itc2007_cbctt':
        registro['configuracao']['motor_brkga'] = {'nome': motor}
    salvar_registro(destino / instancia.stem / f'{run_id}.json', registro, perfil=perfil)
    return registro


def instancia_salva(registro: dict) -> Path:
    candidatos = [Path(registro['instancia'])]
    relativo = registro.get('instancia_relativa')
    if relativo:
        rel = Path(relativo)
        if rel.is_absolute() or '..' in rel.parts:
            raise ValueError('Caminho da instância BRKGA inválido')
        candidatos.append(raiz_dados() / rel)
    for p in candidatos:
        if p.is_file() and sha256_bytes(p.read_bytes()) == registro['instancia_sha256']:
            return p
    if registro.get('problema', 'ufes') == 'ufes':
        from .entradas import resolver_instancia_ufes

        try:
            return resolver_instancia_ufes(
                registro['instancia'], registro['instancia_sha256'], raiz=raiz_dados(),
            )
        except ValueError:
            pass  # A revisão Git declarada ainda pode conter a entrada exata.
    codigo = registro['configuracao']['codigo']
    if codigo.get('tipo') == 'revisao_git' and relativo:
        from .revisoes import materializar
        p = materializar(raiz_dados(), codigo) / relativo
        if p.is_file() and sha256_bytes(p.read_bytes()) == registro['instancia_sha256']:
            return p
    raise ValueError('Instância BRKGA original ausente ou alterada')


def detalhar(registro: dict) -> None:
    entrada = registro['entrada']
    referencia = conferir_referencia(entrada['referencia_fixas'])
    instancia = instancia_salva(registro)
    if registro['depois'] is None:
        return
    if registro['problema'] == 'itc2007_cbctt':
        from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia

        from .itc import envelope_avaliacao, solucao_da_grade
        from .itc_iniciais import identidade_modelo
        if entrada['modelo_sha256'] != identidade_modelo():
            raise ValueError('Modelo ITC incompatível com o registro BRKGA')
        av = dict(envelope_avaliacao(avaliar(ler_instancia(instancia),
                                        solucao_da_grade(registro['depois']['solucao']))))
    else:
        from timetable.problems.ufes.contexto import montar_contexto

        from .artefatos import assinatura_modelo_compativel, restaurar_solucao
        if not assinatura_modelo_compativel(entrada['modelo_sha256']):
            raise ValueError('Modelo UFES incompatível com o registro BRKGA')
        ctx = montar_contexto(instancia, perfil_pesos=entrada['perfil_pesos'])
        sol = restaurar_solucao(registro['depois']['solucao'], ctx)
        if referencia:
            from .artefatos import carregar_inicial
            ref, _ = carregar_inicial(referencia, instancia, ctx,
                                       sha256_esperado=entrada['referencia_fixas']['sha256'])
            if sol.professores_fixos != ref.professores_fixos:
                raise ValueError('Referência docente divergente na grade final BRKGA')
        av = asdict(ctx.avaliador.avaliar(sol))
    if (not av['hard_ok'] or any(av[k] != v for k, v in
            registro['depois']['avaliacao'].items() if k != 'soft_detalhes')):
        raise ValueError('Grade BRKGA diverge da avaliação completa registrada')
    registro['depois']['avaliacao'] = av


def exportar_oficial(registro: dict, destino: Path) -> None:
    if registro['problema'] != 'itc2007_cbctt' or registro['depois'] is None:
        raise ValueError('Exportação ITC exige grade final factível CB-CTT')
    from timetable.problems.itc2007.cb_ctt import escrever_solucao, ler_instancia

    from .itc import solucao_da_grade
    detalhar(registro)
    escrever_solucao(destino, ler_instancia(instancia_salva(registro)),
                     solucao_da_grade(registro['depois']['solucao']))
