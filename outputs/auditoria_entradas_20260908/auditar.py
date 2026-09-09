"""Auditoria somente leitura; não executa construtivos nem modifica instâncias."""
import json
import sys
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations
import hashlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from timetable.experiments.pipeline import montar_contexto
from timetable.constraints.alocacao import violacoes_alocacao
from timetable.parsing.validacao import PENALIDADES


def matching(adj):
    owners = {}
    def augment(a, seen):
        for slot in sorted(adj[a]):
            if slot in seen:
                continue
            seen.add(slot)
            if slot not in owners or augment(owners[slot], seen):
                owners[slot] = a
                return True
        return False
    return sum(augment(a, set()) for a in sorted(adj, key=lambda a: len(adj[a])))


rows = []
for path in sorted((ROOT / 'data/instances').glob('*')):
    if path.suffix not in ('.txt', '.ctt'):
        continue
    row = {'arquivo': str(path.relative_to(ROOT)),
           'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    rows.append(row)
    try:
        ctx = montar_contexto(path)
    except Exception as exc:
        row['erro_leitura'] = repr(exc)
        continue
    p = ctx.problema
    row.update(cursos=len(p.cursos), aulas=len(ctx.aulas), salas=len(p.salas),
               labs=len(p.laboratorios), curriculos=len(p.curriculos),
               fixas=len(p.aulas_fixas), salas_explicitas=sum(f.sala is not None for f in p.aulas_fixas),
               indisponibilidades=len(p.indisponibilidades), pesos_legados=p.pesos,
               pesos_declarados=p.pesos_soft, pesos_efetivos=ctx.pesos_soft,
               pesos_ausentes=sorted(PENALIDADES - p.pesos_soft.keys()))
    row['sem_vinculo_curricular'] = sorted(set(p.cursos) - {
        c for cur in p.curriculos.values() for c in cur.codigos_cursos})
    row['alunos_zero'] = [c.codigo for c in p.cursos.values() if c.alunos == 0]
    row['docentes_provisorios'] = {c.codigo: c.professores for c in p.cursos.values()
                                 if any('EXTERNO' in prof for prof in c.professores)}
    row['docentes_alternativos'] = {c.codigo: c.professores for c in p.cursos.values()
                                  if len(c.professores) > 1}
    row['min_dias_impossivel_se_exigido'] = [c.codigo for c in p.cursos.values()
        if c.min_dias_trabalho > min(p.dias, c.aulas)]
    row['indisponibilidades_duplicadas'] = [list(k) for k, n in Counter(
        (x.codigo_curso, x.dia, x.horario) for x in p.indisponibilidades).items() if n > 1]
    row['sem_recurso_compativel'] = [c.codigo for c in p.cursos.values() if not any(
        r.capacidade >= c.alunos for r in
        (p.salas if c.tipo == 'S' else p.laboratorios).values())]
    allowed = {}
    empty_reasons = {}
    for a in ctx.aulas:
        valid = []
        reasons = Counter()
        for op in ctx.doms[a.id_aula]:
            errs = violacoes_alocacao(p, a, op.periodo, op.recurso, a.professores[0], ctx.cache)
            if not errs:
                valid.append((op.periodo.dia, op.periodo.horario, op.recurso.codigo))
            reasons.update(errs)
        allowed[a.id_aula] = set(valid)
        if not valid:
            empty_reasons[a.id_aula] = list(reasons) or ['Domínio original vazio']
    row['aulas_sem_opcao_local'] = empty_reasons
    row['gargalos_matching'] = []
    groups = [('recurso_global', 'todos', list(allowed), True)]
    groups += [('curriculo', c.codigo, [a.id_aula for a in ctx.aulas
                if a.codigo_curso in c.codigos_cursos], False) for c in p.curriculos.values()]
    groups += [('disciplina', c.codigo, [a.id_aula for a in ctx.aulas
                if a.codigo_curso == c.codigo], False) for c in p.cursos.values()]
    profs = sorted({c.professores[0] for c in p.cursos.values() if len(c.professores) == 1})
    groups += [('professor_unico', prof, [a.id_aula for a in ctx.aulas
                if a.professores == [prof]], False) for prof in profs]
    for kind, name, ids, resource in groups:
        adj = {i: allowed[i] if resource else {s[:2] for s in allowed[i]} for i in ids}
        n = matching(adj)
        if n < len(ids):
            row['gargalos_matching'].append({'tipo': kind, 'grupo': name,
                                            'aulas': len(ids), 'maximo': n})
    collisions = []
    for f, g in combinations(p.aulas_fixas, 2):
        if (f.dia, f.horario) != (g.dia, g.horario):
            continue
        causes = []
        if f.sala and f.sala == g.sala:
            causes.append('sala_explicita')
        if p.cursos[f.codigo_curso].professores == p.cursos[g.codigo_curso].professores and len(p.cursos[f.codigo_curso].professores) == 1:
            causes.append('professor_unico')
        causes += ['curriculo:' + c.codigo for c in p.curriculos.values()
                   if f.codigo_curso in c.codigos_cursos and g.codigo_curso in c.codigos_cursos]
        if causes:
            collisions.append({'cursos': [f.codigo_curso, g.codigo_curso],
                               'periodo': [f.dia, f.horario], 'causas': causes})
    row['conflitos_fixos'] = collisions
    row['turnos'] = {t.nome: [t.periodo_inicio, t.periodo_fim] for t in p.turnos.values()}

baseline = []
folder = ROOT / 'outputs/baseline_BRISINGR-20260908_032024/outputs/execucoes'
for path in sorted(folder.glob('*/seed42_iters740_incremental.json')):
    r = json.loads(path.read_text(encoding='utf-8'))
    baseline.append({'instancia': path.parent.name, 'seed': 42,
        'antes': {k: r['antes']['avaliacao'][k] for k in ('objetivo', 'soft_custos', 'soft_penalidades')},
        'depois': {k: r['depois']['avaliacao'][k] for k in ('objetivo', 'soft_custos', 'soft_penalidades')}})
result = {'instancias': rows, 'baseline_seed42': baseline,
          'limite': 'Matching é condição necessária; sucesso não certifica factibilidade global nem fidelidade institucional.'}
dest = Path(__file__).with_name('resultado.json')
dest.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
