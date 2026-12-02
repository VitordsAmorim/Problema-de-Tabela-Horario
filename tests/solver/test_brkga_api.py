"""Contrato da ponte, equivalência ao upstream e decodificação UFES canônica."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.apoio.ufes import cenario
from timetable.experiments.brkga import preparar
from timetable.solver.brkga.compilar_api import NATIVO, conferir_binario, fontes
from timetable.solver.brkga.hibrido import buscar
from timetable.solver.brkga.motor import Decodificacao, DecodificacaoInterrompida, ParametrosBRKGA
from timetable.solver.brkga.ufes import DecodificadorUFES

pytestmark = pytest.mark.integracao
RAIZ = Path(__file__).resolve().parents[2]


class DecoderSoma:
    tamanho = 4

    def __init__(self, interromper_em=None, parcial=False):
        self.chamadas = []
        self.interromper_em = interromper_em
        self.parcial = parcial

    def decodificar(self, cromossomo, *, interromper):
        if len(self.chamadas) == self.interromper_em:
            raise DecodificacaoInterrompida
        self.chamadas.append(cromossomo)
        fo = sum(cromossomo)
        return Decodificacao(cromossomo, fo, fo, int(self.parcial), 0,
                            not self.parcial, repr(cromossomo))

    def validar(self, res):
        assert res.objetivo == sum(res.solucao)


def params(**alteracoes):
    return ParametrosBRKGA(**dict(dict(populacao=10, geracoes=3, tempo_max_s=None),
                                 **alteracoes))


def test_motor_contra_api_original_sem_adaptacao(tmp_path):
    """Com fitness escalar sem empates, toda a sequência deve coincidir com upstream."""
    fonte = tmp_path / "original.cpp"
    fonte.write_text('''
#include <iostream>
#include <iomanip>
#include "BRKGA.h"
#include "MTRand.h"
struct Decoder {
  double decode(const std::vector<double>& c) const {
    double s=0; for(double x:c) { std::cout << std::setprecision(17) << x << " "; s+=x; }
    std::cout << "\\n"; return s;
  }
};
int main() {
  Decoder d; MTRand rng(71);
  BRKGA<Decoder,MTRand> b(4,10,.2,.1,.7,d,rng,1,1); b.evolve(3);
}
''', encoding="utf-8")
    exe = tmp_path / "original.exe"
    subprocess.run([shutil.which("g++"), "-std=c++14", "-O2", "-I", str(NATIVO / "upstream"),
                    str(fonte), str(NATIVO / "upstream/Population.cpp"), "-o", str(exe)],
                   capture_output=True, check=True, timeout=60)
    esperado = [tuple(map(float, s.split())) for s in
                subprocess.check_output([str(exe)], text=True, timeout=10).splitlines()]
    d = DecoderSoma()
    resultado = buscar(d, seed=71, parametros=params())
    assert d.chamadas == esperado
    assert resultado.avaliacoes == 34 and resultado.geracoes == 3
    assert resultado.melhor.resultado.objetivo == min(map(sum, esperado))


def test_classificacao_nativa_preserva_tupla_e_desempate(tmp_path):
    fonte = tmp_path / "classificacao.cpp"
    fonte.write_text('''
#include "fitness.h"
#include <cassert>
#include <cmath>
int main() {
 Fitness a,b; a.valor={0,0,0,1e300,0}; b.valor={1,0,0,0,0}; assert(a<b);
 a.valor={1,0,100,1e300,0}; b.valor={1,1,0,0,0}; assert(a<b);
 a.valor={1,0,1,1e300,0}; b.valor={1,0,2,0,0}; assert(a<b);
 a.valor={0,0,0,1,0}; b.valor={0,0,0,std::nextafter(1.,2.),0}; assert(a<b);
 b.valor=a.valor; a.cromossomo={.1,.9}; b.cromossomo={.2,.0}; assert(a<b);
}
''', encoding="utf-8")
    exe = tmp_path / "classificacao.exe"
    subprocess.run([shutil.which("g++"), "-std=c++17", "-I", str(NATIVO),
                    str(fonte), "-o", str(exe)], capture_output=True, check=True, timeout=60)
    subprocess.run([str(exe)], check=True, timeout=10)


@pytest.mark.parametrize("limite", [0, 3, 12])
def test_cancelamento_na_inicial_e_na_geracao_preserva_incumbente(limite):
    d = DecoderSoma(interromper_em=limite)
    r = buscar(d, seed=7, parametros=params())
    assert r.avaliacoes == limite and r.avaliacoes_iniciadas == limite + 1
    assert r.geracoes == 0 and r.motivo_parada == 'tempo'
    assert r.populacao_inicial_avaliada == min(limite, 10)
    assert (r.melhor is None) == (limite == 0)
    if limite:
        assert r.melhor.resultado.objetivo == min(map(sum, d.chamadas))
    assert buscar(DecoderSoma(), seed=7, parametros=params()).geracoes == 3


def test_parciais_nunca_publicadas_e_elite_minima():
    r = buscar(DecoderSoma(parcial=True), seed=2,
               parametros=params(populacao=3, fracao_elite=.01))
    assert r.melhor is None and r.avaliacoes_factiveis == 0
    assert r.avaliacoes == 9 and r.inicial.faltantes == 1


def test_excecao_python_propagada_e_erro_nao_vira_tempo():
    class Ruim(DecoderSoma):
        def validar(self, res):
            raise ValueError('erro canônico')
    with pytest.raises(ValueError, match='erro canônico'):
        buscar(Ruim(), seed=3, parametros=params())
    assert buscar(DecoderSoma(), seed=3, parametros=params()).geracoes == 3


def test_prazo_inclui_validacao_e_descarta_candidato_tardio():
    class Relogio:
        t = 0.0
        def __call__(self):
            return self.t
    clock = Relogio()
    class Demorado(DecoderSoma):
        def validar(self, res):
            super().validar(res)
            clock.t += 2
    r = buscar(Demorado(), seed=3,
               parametros=params(criterio_parada='tempo', tempo_max_s=1), relogio=clock)
    assert r.melhor is None and r.avaliacoes == 0 and r.avaliacoes_iniciadas == 1
    assert r.motivo_parada == 'tempo'


@pytest.mark.parametrize('motor', ['python', 'api_cpp'])
@pytest.mark.parametrize('atraso,publicacao', [(4.0, 8.0), (8.0, None)])
def test_itc_conta_atraso_antes_do_motor_no_prazo_e_na_curva(
        tmp_path, monkeypatch, motor, atraso, publicacao):
    from types import SimpleNamespace

    from tests.apoio.itc import TOY
    from timetable.experiments import brkga
    from timetable.experiments.comparacao.adaptadores import custo_irace
    from timetable.experiments.comparacao.analise import eventos
    from timetable.solver.brkga import hibrido

    agora = 100.0
    monkeypatch.setattr(brkga, 'time', SimpleNamespace(perf_counter=lambda: agora))
    modulo = hibrido if motor == 'api_cpp' else brkga
    busca = modulo.buscar

    def adiar(dec, **kwargs):
        nonlocal agora
        agora += atraso
        decodificar = dec.decodificar

        def avaliar_com_custo(*args, **opcoes):
            nonlocal agora
            resultado = decodificar(*args, **opcoes)
            agora += 2
            return resultado

        dec.decodificar = avaliar_com_custo
        return busca(dec, **kwargs)

    monkeypatch.setattr(modulo, 'buscar', adiar)
    entrada = tmp_path / 'toy.ctt'
    entrada.write_text(TOY, encoding='utf-8')
    registro = brkga.executar(
        'itc2007_cbctt', entrada, seed=7,
        parametros=params(criterio_parada='tempo', tempo_max_s=10),
        codigo={'tipo': 'checkout_descartavel'}, destino=tmp_path / 'resultados', run_id='atraso',
        motor=motor, tempo_total_s=10, tempo_pre_validacao_s=2)
    melhorias = eventos(registro)
    if publicacao is None:
        assert not melhorias and registro['orcamento']['avaliacoes_iniciadas'] == 0
        assert custo_irace(registro) == 1e12
    else:
        assert len(melhorias) == 1 and melhorias[0][0] == publicacao
        assert custo_irace(registro) == melhorias[0][1]


@pytest.mark.parametrize('fixar_sala', [None, 'r'])
def test_ufes_duas_chaves_reproduz_grade_componentes_e_fixacoes(fixar_sala):
    ctx, ref = cenario(fixar_sala)
    d = DecodificadorUFES(ctx, referencia=ref, chave_compartilhada=False)
    r = buscar(d, seed=13, parametros=params(populacao=6, geracoes=2))
    repetido = buscar(d, seed=13, parametros=params(populacao=6, geracoes=2))
    assert d.tamanho == 2 * len(ctx.aulas)
    assert r.melhor is not None and r.melhor == repetido.melhor
    direto = d.decodificar(r.melhor.cromossomo)
    assert direto == r.melhor.resultado
    assert direto.factivel and not direto.faltantes and not direto.violacoes
    assert direto.solucao.professores_fixos == d.professores_fixos


def test_toy_congelada_cada_cromossomo_contra_decoder_canonico():
    instancia = RAIZ / 'tests/fixtures/regressao_toy_740/toy_UFES.ctt'
    referencia = (RAIZ / 'outputs/ufes/solucoes_construtivas/iniciais_producao_20260909'
                  / 'construtivos/toy_UFES/melhor.json')
    dec, _ = preparar('ufes', instancia, referencia=referencia, seed_referencia=42)
    class Conferido:
        tamanho = dec.tamanho
        def decodificar(self, cromossomo, *, interromper):
            r = dec.decodificar(cromossomo, interromper=interromper)
            assert r == dec.decodificar(cromossomo)
            return r
        def validar(self, res):
            dec.validar(res)
    r = buscar(Conferido(), seed=7, parametros=params(populacao=6, geracoes=2))
    assert r.melhor is not None and r.melhor.resultado.factivel
    assert r.avaliacoes == 16 and r.geracoes == 2


def test_procedencia_hash_e_python_isolado():
    _, manifesto = conferir_binario()
    assert manifesto['fontes'] == fontes()
    assert manifesto['api']['commit'] == 'c0c6460a37db396eaf9094869a002ece97c61583'
    assert manifesto['threads'] == manifesto['populacoes'] == 1


@pytest.mark.parametrize('compartilhada', [False, True, None])
def test_execucao_persistida_reavaliada_e_identifica_motor(tmp_path, compartilhada):
    from timetable.experiments.brkga import executar
    from timetable.experiments.registros import ler_registro, listar_registros

    instancia = RAIZ / 'tests/fixtures/regressao_toy_740/toy_UFES.ctt'
    referencia = (RAIZ / 'outputs/ufes/solucoes_construtivas/iniciais_producao_20260909'
                  / 'construtivos/toy_UFES/melhor.json')
    r = executar('ufes', instancia, seed=7, parametros=params(populacao=6, geracoes=2),
                 codigo={'tipo': 'checkout_descartavel', 'raiz': str(RAIZ)},
                 destino=tmp_path / 'resultados', run_id='api', referencia=referencia,
                 seed_referencia=42, motor='api_cpp', perfil='diagnostico',
                 chave_compartilhada=compartilhada)
    registros = listar_registros(tmp_path / 'resultados')
    salvo = ler_registro(next(iter(registros)))
    # JSON converte chaves inteiras dos detalhes por dia/período em strings.
    assert salvo['depois'] == json.loads(json.dumps(r['depois']))
    assert salvo['configuracao']['motor_brkga']['nome'] == 'api_cpp'
    assert salvo['orcamento']['avaliacoes'] == 16
    genes_por_aula = 2 if compartilhada is False else 1
    assert salvo['entrada']['decodificador']['genes_por_aula'] == genes_por_aula
    assert salvo['entrada']['decodificador']['tamanho_cromossomo'] == 16 * genes_por_aula
    assert salvo['depois']['avaliacao']['hard_ok']
    dec, _ = preparar('ufes', instancia, referencia=referencia, seed_referencia=42,
                     chave_compartilhada=compartilhada)
    refeito = dec.decodificar(tuple(salvo['brkga']['melhor_cromossomo']))
    dec.validar(refeito)
    assert refeito.factivel and refeito.faltantes == 0 and refeito.violacoes == 0
    assert refeito.objetivo == salvo['depois']['avaliacao']['objetivo']


@pytest.mark.parametrize('compartilhada', [False, True])
def test_toy_cfg3_temporal_persiste_factibilidade_e_respeita_teto(tmp_path, compartilhada):
    from timetable.experiments.brkga import executar
    from timetable.experiments.registros import ler_registro, listar_registros

    cfg = json.loads((RAIZ / 'config/ufes/brkga_pos_irace.json').read_bytes())
    valores = dict(cfg['configuracao']['parametros'])
    rcl = valores.pop('rcl_tamanho')
    limite = 1.5
    parametros = ParametrosBRKGA(**valores, criterio_parada='tempo', tempo_max_s=limite)
    instancia = RAIZ / 'tests/fixtures/regressao_toy_740/toy_UFES.ctt'
    referencia = (RAIZ / 'outputs/ufes/solucoes_construtivas/iniciais_producao_20260909'
                  / 'construtivos/toy_UFES/melhor.json')
    executar('ufes', instancia, seed=7, parametros=parametros,
             codigo={'tipo': 'checkout_descartavel', 'raiz': str(RAIZ)},
             destino=tmp_path / 'resultados', run_id='cfg3', referencia=referencia,
             seed_referencia=42, motor='api_cpp', chave_compartilhada=compartilhada,
             rcl_tamanho=rcl, tempo_total_s=limite, perfil='diagnostico')
    salvo = ler_registro(next(iter(listar_registros(tmp_path / 'resultados'))))
    assert salvo['orcamento']['orcamento_completo']
    assert salvo['orcamento']['motivo_parada'] == 'tempo'
    assert salvo['depois']['avaliacao']['hard_ok']
    assert salvo['contabilidade']['limite_s'] == limite
    deslocamento = salvo['contabilidade']['deslocamento_curva_s']
    assert all(e['tempo_s'] + deslocamento <= limite
               for e in salvo['brkga']['eventos_melhoria'])
    dec, _ = preparar('ufes', instancia, referencia=referencia, seed_referencia=42,
                     chave_compartilhada=compartilhada, rcl_tamanho=rcl)
    refeito = dec.decodificar(tuple(salvo['brkga']['melhor_cromossomo']))
    dec.validar(refeito)
    assert refeito.factivel and refeito.faltantes == 0 and refeito.violacoes == 0
    assert refeito.objetivo == salvo['depois']['avaliacao']['objetivo']


@pytest.mark.parametrize('seed', [-1, 2**32, 1.5])
def test_rejeita_semente_truncada_pela_abi(seed):
    with pytest.raises(ValueError, match='semente'):
        buscar(DecoderSoma(), seed=seed, parametros=params())


def test_recusa_binario_modificado(tmp_path, monkeypatch):
    from timetable.solver.brkga import compilar_api

    binario, manifesto = conferir_binario()
    (tmp_path / binario.name).write_bytes(b'binario alterado')
    (tmp_path / 'compilacao.json').write_text(json.dumps(manifesto), encoding='utf-8')
    monkeypatch.setattr(compilar_api, 'DESTINO', tmp_path)
    with pytest.raises(ValueError, match='Binário'):
        compilar_api.conferir_binario()


def test_ctrl_c_no_decoder_preserva_melhor_factivel():
    class Interrompido(DecoderSoma):
        def decodificar(self, cromossomo, *, interromper):
            if len(self.chamadas) == 3:
                raise KeyboardInterrupt
            return super().decodificar(cromossomo, interromper=interromper)
    r = buscar(Interrompido(), seed=7, parametros=params())
    assert r.motivo_parada == 'interrompida' and r.melhor is not None
    assert r.avaliacoes == 3
