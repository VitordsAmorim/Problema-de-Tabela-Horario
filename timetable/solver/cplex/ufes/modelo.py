"""MILP UFES exato: auxiliares definem as seis penalidades inclusive com peso zero."""

import hashlib
import json
import math
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass

from timetable.problems.ufes.constraints.hard_checks import violacoes_hard
from timetable.problems.ufes.evaluation.optativas_turno import optativas_no_turno
from timetable.problems.ufes.evaluation.sobrecarga_professor import _identificar_turnos
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.operacoes import alocar
from timetable.problems.ufes.solution.solucao import Alocacao, Solucao


def dependencia():
    """Carrega DOcplex sob demanda para manter ALNS e BRKGA independentes do pacote MILP."""
    try:
        from docplex.mp.model import Model
    except ImportError as exc:
        raise RuntimeError('DOcplex opcional ausente. Instale '
                           'config/ufes/requirements-cplex-lock.txt '
                           'no .venv; ALNS/BRKGA não precisam dessa extensão.') from exc
    return Model


@dataclass
class ModeloUFES:
    """Reúne a formulação única, seu contexto e os mapeamentos entre variáveis e alocações."""
    modelo: object
    contexto: object
    candidatos: dict
    variaveis: dict
    penalidades: dict
    professores_fixos: dict

    def fixar_grade(self, solucao: Solucao) -> None:
        """Restringe todas as decisões à grade fornecida, útil para conferir a formulação."""
        self.conferir_entrada(solucao)
        for aid, candidatos in self.candidatos.items():
            a = solucao.alocacoes[aid]
            for i, c in enumerate(candidatos):
                self.modelo.add_constraint(self.variaveis[aid, i] == int(
                    c == (a.periodo, a.recurso, a.professor)))

    def conferir_entrada(self, solucao: Solucao) -> None:
        """Exige grade factível e fixações compatíveis antes de utilizá-la no MILP."""
        sol = deepcopy(solucao)
        vincular_professores_fixos(sol, self.contexto.aulas)
        if (sol.professores_fixos != self.professores_fixos
                or not self.contexto.avaliador.avaliar(sol).hard_ok):
            raise ValueError('Grade de entrada incompatível com o modelo e as fixações')

    def inicio_mip(self, solucao: Solucao) -> None:
        """Fornece uma incumbente inicial ao solver sem fixar as variáveis nessa solução."""
        self.conferir_entrada(solucao)
        inicio = self.modelo.new_solution()
        for aid, candidatos in self.candidatos.items():
            a = solucao.alocacoes[aid]
            for i, c in enumerate(candidatos):
                inicio.add_var_value(self.variaveis[aid, i], int(
                    c == (a.periodo, a.recurso, a.professor)))
        self.modelo.add_mip_start(inicio)

    def extrair(self, resultado) -> tuple[Solucao, object]:
        """Converte a solução do solver em grade e confere integralidade, restrições e seis
        parcelas.
        """
        sol = Solucao(professores_fixos=dict(self.professores_fixos))
        for aula in self.contexto.aulas:
            aid = aula.id_aula
            escolhidos = []
            for i, c in enumerate(self.candidatos[aid]):
                valor = resultado.get_value(self.variaveis[aid, i])
                if min(abs(valor), abs(valor - 1)) > 1e-5:
                    raise ValueError('MILP devolveu alocação não integral')
                if valor > .5:
                    escolhidos.append(c)
            if len(escolhidos) != 1:
                raise ValueError('MILP não alocou cada aula exatamente uma vez')
            alocar(sol, self.contexto.problema, aula, *escolhidos[0])
        av = self.contexto.avaliador.avaliar(sol)
        if not av.hard_ok:
            raise ValueError('Grade MILP reprovada pelo verificador completo UFES')
        for nome, expressao in self.penalidades.items():
            valor = resultado.get_value(expressao)
            if not math.isclose(valor, av.soft_penalidades[nome], abs_tol=1e-5, rel_tol=0):
                raise ValueError(f'Linearização MILP diverge do avaliador: {nome}')
        if not math.isclose(resultado.objective_value, av.objetivo, abs_tol=1e-4, rel_tol=1e-9):
            raise ValueError('FO MILP diverge da FO canônica UFES')
        return sol, av


def dados_lineares(modelo) -> dict:
    """Representação canônica da formulação, comum aos adaptadores dos solvers."""
    if not modelo.is_minimized() or modelo.objective_expr.is_quad_expr():
        raise ValueError('MILP UFES exige objetivo linear de minimização')
    variaveis = list(modelo.iter_variables())
    coluna = {v.index: j for j, v in enumerate(variaveis)}
    tipos = [v.vartype.cplex_typecode for v in variaveis]
    if set(tipos) - {'B', 'I', 'C'}:
        raise ValueError('Tipo de variável sem conversão MILP')
    custos = [0.0] * len(variaveis)
    for v, c in modelo.objective_expr.iter_terms():
        custos[coluna[v.index]] += float(c)
    restricoes = list(modelo.iter_linear_constraints())
    if len(restricoes) != modelo.number_of_constraints:
        raise ValueError('Modelo contém restrição não linear; conversão recusada')
    linhas = []
    for ct in restricoes:
        coefs = {}
        for v, c in ct.iter_net_linear_coefs():
            j = coluna[v.index]
            coefs[j] = coefs.get(j, 0.0) + float(c)
        if ct.cplex_code not in {'L', 'G', 'E'}:
            raise ValueError('Sentido de restrição sem conversão MILP')
        linhas.append({'sentido': ct.cplex_code, 'rhs': float(ct.cplex_num_rhs()),
                       'termos': [(j, c) for j, c in sorted(coefs.items()) if c != 0]})
    dados = {'tipos': tipos, 'limites': [(float(v.lb), float(v.ub)) for v in variaveis],
             'custos': custos, 'offset': float(modelo.objective_expr.get_constant()),
             'linhas': linhas}
    assinatura = hashlib.sha256(json.dumps(dados, sort_keys=True, separators=(',', ':'),
                                          allow_nan=False).encode()).hexdigest()
    return {**dados, 'variaveis': variaveis, 'sha256': assinatura}


def diagnostico_formulacao(formulacao: ModeloUFES, linear: dict) -> dict:
    """Indícios estruturais para investigar; nenhuma quebra de simetria é aplicada."""
    grupos = defaultdict(list)
    for aula in formulacao.contexto.aulas:
        if aula.eh_fixa:
            continue
        dominio = tuple((p.dia, p.horario, r.codigo, prof)
                        for p, r, prof in formulacao.candidatos[aula.id_aula])
        grupos[(aula.codigo_curso, dominio)].append(aula.id_aula)
    return {'linear_sha256': linear['sha256'],
            'nao_nulos': sum(len(linha['termos']) for linha in linear['linhas']),
            'aulas_dominio_vazio': [aid for aid, cs in formulacao.candidatos.items() if not cs],
            'grupos_mesmo_curso_dominio': [ids for ids in grupos.values() if len(ids) > 1],
            'simetria_quebrada': False}


def construir(contexto, *, referencia: Solucao | None = None) -> ModeloUFES:
    """Cria a formulação UFES comum aos solvers com penalidades exatas, inclusive sob peso zero."""
    Model = dependencia()
    aulas = sorted(contexto.aulas, key=lambda a: a.id_aula)
    if any(a.eh_fixa for a in aulas) and referencia is None:
        raise ValueError('UFES com fixações exige referência salva, separada do início MIP')
    fixos = {}
    if referencia is not None:
        referencia = deepcopy(referencia)
        vincular_professores_fixos(referencia, aulas)
        if not contexto.avaliador.avaliar(referencia).hard_ok:
            raise ValueError('Referência UFES deve ser completamente factível')
        fixos = dict(referencia.professores_fixos)
    vazia = Solucao(professores_fixos=fixos)
    candidatos = {}
    for a in aulas:
        candidatos[a.id_aula] = sorted({(op.periodo, op.recurso, prof)
            for op in contexto.doms[a.id_aula] for prof in a.professores
            if not violacoes_hard(vazia, contexto.problema, a, op.periodo, op.recurso,
                                  prof, contexto.cache)},
            key=lambda c: (c[0].dia, c[0].horario, c[1].codigo, c[2]))
    m = Model(name='UFES_MILP_v1')
    try:
        x = m.binary_var_dict(((a.id_aula, i) for a in aulas
                               for i in range(len(candidatos[a.id_aula]))), name='x')
        ocup = {k: defaultdict(list) for k in ('prof', 'sala', 'curso', 'curr')}
        salas, horarios, por_curso = defaultdict(list), defaultdict(list), defaultdict(list)
        optativas = []
        coef_opt = {}
        for a in aulas:
            aid, curso = a.id_aula, a.codigo_curso
            por_curso[curso].append(aid)
            m.add_constraint(m.sum(x[aid, i] for i in range(len(candidatos[aid]))) == 1,
                             ctname=f'aula_{aid}')
            for i, (p, r, prof) in enumerate(candidatos[aid]):
                v = x[aid, i]
                for grupo, chave in [('prof', prof), ('sala', r.codigo), ('curso', curso)]:
                    ocup[grupo][chave, p.dia, p.horario].append(v)
                for cur in dict.fromkeys(a.curriculos):
                    ocup['curr'][cur, p.dia, p.horario].append(v)
                salas[curso, r.codigo].append(v)
                horarios[curso, p.horario].append(v)
                if (aid, p.horario) not in coef_opt:
                    parcial = Solucao(alocacoes={aid: Alocacao(p, r, prof)})
                    coef_opt[aid, p.horario] = optativas_no_turno(
                        parcial, contexto.problema, {aid: a}).penalidade
                optativas.append(coef_opt[aid, p.horario] * v)
        for grupo, indices in ocup.items():
            for numero, vs in enumerate(indices.values()):
                m.add_constraint(m.sum(vs) <= 1, ctname=f'ocup_{grupo}_{numero}')

        def ou(valores):
            """Lineariza o OU de indicadores binários, simplificando constantes."""
            valores = [v for v in valores if not isinstance(v, (int, float)) or v != 0]
            if not valores:
                return 0
            if len(valores) == 1:
                return valores[0]
            z = m.binary_var()
            for v in valores:
                m.add_constraint(z >= v)
            m.add_constraint(z <= m.sum(valores))
            return z

        def e(valores):
            """Lineariza o E de indicadores binários, simplificando constantes."""
            if any(isinstance(v, (int, float)) and v == 0 for v in valores):
                return 0
            valores = [v for v in valores if not isinstance(v, (int, float)) or v != 1]
            if not valores:
                return 1
            if len(valores) == 1:
                return valores[0]
            z = m.binary_var()
            for v in valores:
                m.add_constraint(z <= v)
            m.add_constraint(z >= m.sum(valores) - len(valores) + 1)
            return z

        penalidades = {'estabilidade_sala': m.sum(ou(vs) for vs in salas.values())
                                           - len(por_curso),
                       'optativas_turno': m.sum(optativas)}
        instabilidade = []
        for curso, ids in por_curso.items():
            contagens = [m.sum(vs) for (c, _), vs in horarios.items() if c == curso]
            if not contagens:
                continue  # A alocação única já torna o modelo inviável.
            n = len(ids)
            modal = m.integer_var(lb=0, ub=n)
            seletores = m.binary_var_list(len(contagens))
            m.add_constraint(m.sum(seletores) == 1)
            for s, contagem in zip(seletores, contagens, strict=False):
                m.add_constraint(modal >= contagem)
                m.add_constraint(modal <= contagem + n * (1 - s))
            instabilidade.append(n - modal)
        penalidades['estabilidade_horario'] = m.sum(instabilidade)
        dias, nh = contexto.problema.dias, contexto.problema.horarios_por_dia
        cur_ocup = {k: m.sum(v) for k, v in ocup['curr'].items()}
        isoladas = [e([v, 1 - cur_ocup.get((c, d, h - 1), 0),
                         1 - cur_ocup.get((c, d, h + 1), 0)])
                    for (c, d, h), v in cur_ocup.items()]
        penalidades['compactacao_curriculo'] = m.sum(isoladas)
        prof_ocup = {k: m.sum(v) for k, v in ocup['prof'].items()}
        professores = sorted({p for p, _, _ in prof_ocup})
        vagos, sobrecargas = [], []
        mat, noite = _identificar_turnos(contexto.problema)
        for prof in professores:
            manhas, noites = [], []
            for d in range(dias):
                occ = [prof_ocup.get((prof, d, h), 0) for h in range(nh)]
                antes, depois = [0] * nh, [0] * nh
                for h in range(1, nh):
                    antes[h] = ou([antes[h - 1], occ[h - 1]])
                for h in range(nh - 2, -1, -1):
                    depois[h] = ou([depois[h + 1], occ[h + 1]])
                vagos.extend(e([antes[h], 1 - occ[h], depois[h]]) for h in range(nh))
                if mat and noite:
                    manhas.append(ou([occ[h] for h in sorted(mat) if 0 <= h < nh]))
                    noites.append(ou([occ[h] for h in sorted(noite) if 0 <= h < nh]))
            if mat and noite:
                sobrecargas.extend(e([manhas[d], noites[d]]) for d in range(dias))
                sobrecargas.extend(e([noites[d], manhas[d + 1]]) for d in range(dias - 1))
        penalidades['janelas_professor'] = m.sum(vagos)
        penalidades['sobrecarga_professor'] = m.sum(sobrecargas)
        m.minimize(m.sum(contexto.pesos_soft[k] * v for k, v in penalidades.items()))
        return ModeloUFES(m, contexto, candidatos, x, penalidades, fixos)
    except BaseException:
        m.end()
        raise
