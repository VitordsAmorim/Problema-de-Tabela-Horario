"""Observe the canonical Toy decoder without editing solver or input files."""
import sys
import json
import hashlib
import random
import platform
from pathlib import Path
from dataclasses import asdict

ROOT = Path(r'C:/Users/Vitor/Documents/Mestrado UFES/Problema-de-Tabela-Horario')
sys.path.insert(0, str(ROOT))
from timetable.experiments.brkga import preparar, assinatura_execucao
from timetable.solver.brkga.motor import buscar, ParametrosBRKGA

instance = ROOT / 'tests/fixtures/regressao_toy_740/toy_UFES.ctt'
reference = ROOT / 'outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json'
decoder, entrada = preparar('ufes', instance, referencia=reference, seed_referencia=42)
rng = random.Random(7)
x = tuple(rng.random() for _ in range(decoder.tamanho))
steps = []

def grade(sol):
    return [{'aula': aid, 'dia': a.periodo.dia, 'horario': a.periodo.horario,
             'recurso': a.recurso.codigo, 'professor': a.professor}
            for aid, a in sorted(sol.alocacoes.items())]

source = ROOT / 'timetable/solver/brkga/ufes.py'
lines = source.read_text(encoding='utf-8').splitlines()
line_allocate = next(i for i,l in enumerate(lines,1) if l.strip() == 'alocar(sol, ctx.problema, aula, *candidato)')
line_loop = next(i for i,l in enumerate(lines,1) if l.strip() == 'while pendentes:')

def trace(frame, event, arg):
    if frame.f_code is not decoder.decodificar.__func__.__code__:
        return None
    z = frame.f_locals
    if event == 'line' and frame.f_lineno == line_allocate:
        aid, aula, options, sol = z['aid'], z['aula'], z['opcoes'], z['sol']
        i = decoder.indice[aid]
        choices = z['rcl']
        ranking = sorted([(not a.eh_fixa, len(options[k]), x[decoder.indice[k]], k)
                          for k,a in {**z['pendentes'], aid:aula}.items()])
        steps.append({'passo':len(steps)+1, 'aula':aid, 'i':i, 'fixa':aula.eh_fixa,
                      'prioridade':x[i], 'escolha':x[16+i], 'opcoes':len(options[aid]),
                      'lista':[{'custo':c[0], 'candidato':c[1]} for c in choices],
                      'j':int(x[16+i]*len(choices)), 'candidato':decoder._chave(z['candidato']),
                      'antes':decoder.ctx.avaliador.avaliar(sol).objetivo,
                      'ranking':ranking, 'grade_antes':grade(sol)})
    if event == 'line' and frame.f_lineno == line_loop and steps:
        steps[-1]['depois'] = decoder.ctx.avaliador.avaliar(z['sol']).objetivo
        steps[-1]['grade_depois'] = grade(z['sol'])
    return trace

sys.settrace(trace)
observed = decoder.decodificar(x)
sys.settrace(None)
plain = decoder.decodificar(x)
decoder.validar(observed)
decoder.validar(plain)
assert observed == plain
assert len(steps) == 16 and observed.objetivo == 65 and observed.factivel
assert all(s['depois'] == s['lista'][s['j']]['custo'] for s in steps)
assert steps[5]['aula'] == 'ArcTec#4' and steps[5]['candidato'] == (1,1,'rB','Indaco')

class Recorder:
    tamanho = decoder.tamanho
    def __init__(self): self.evaluations = []
    def decodificar(self, c, *, interromper):
        res = decoder.decodificar(c, interromper=interromper)
        self.evaluations.append({'id':f'A{len(self.evaluations)+1:02}',
                                 'vetor':c, 'custo':res.objetivo, 'grade':grade(res.solucao),
                                 'factivel':res.factivel})
        return res
    def validar(self, res): decoder.validar(res)

rec = Recorder()
params = ParametrosBRKGA(populacao=10, geracoes=4, tempo_max_s=None)
run = buscar(rec, seed=7, parametros=params)
repeat = buscar(decoder, seed=7, parametros=params)
assert run.melhor == repeat.melhor
assert run.avaliacoes == repeat.avaliacoes == 42
assert run.melhor.resultado.objetivo == 40
assert [e['melhor_fo'] for e in run.trajetoria] == [65,50,50,50,40]
assert [a['custo'] for a in rec.evaluations[:10]] == [65,250,150,140,155,150,160,155,160,235]
assert rec.evaluations[11]['custo'] == 400
assert rec.evaluations[35]['vetor'] == run.melhor.cromossomo

paths = [instance,reference,ROOT/'config/ufes/pesos_soft.toml',source,
         ROOT/'timetable/solver/brkga/motor.py',ROOT/'timetable/experiments/brkga.py',
         ROOT/'timetable/problems/ufes/parsing/parser_ctt.py',
         ROOT/'timetable/problems/ufes/expansion/expandir_aulas.py',
         ROOT/'timetable/problems/ufes/contexto.py']
data = {'python':platform.python_version(), 'entrada':entrada, 'parametros':asdict(params),
        'vetor':x, 'aulas':[{'id':a.id_aula, 'fixa':a.eh_fixa,
                           'candidatos_estaticos':len(decoder.candidatos[a.id_aula])} for a in decoder.aulas],
        'passos':steps, 'avaliacoes':rec.evaluations, 'trajetoria':list(run.trajetoria),
        'grade_a01':grade(observed.solucao), 'grade_melhor':grade(run.melhor.resultado.solucao),
        'avaliacao_a01':asdict(observed.avaliacao),
        'avaliacao_melhor':asdict(run.melhor.resultado.avaliacao),
        'hashes':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        'fontes_execucao_sha256':assinatura_execucao()}
Path(__file__).with_name('exemplo_verificado.json').write_text(json.dumps(data, ensure_ascii=False, indent=2),encoding='utf-8')
print(json.dumps({'python':data['python'], 'passos':len(steps), 'a01':observed.objetivo,
                  'melhor':run.melhor.resultado.objetivo, 'avaliacoes':run.avaliacoes,
                  'grade_identica_sem_instrumentacao':True},ensure_ascii=False))
