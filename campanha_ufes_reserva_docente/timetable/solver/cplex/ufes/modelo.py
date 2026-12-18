"""Formulo a tabela-horário UFES uma vez para CPLEX, HiGHS e GLPK.

Em construir, descrevo as escolhas possíveis para cada aula, imponho as regras
obrigatórias e conto as seis penalidades da função objetivo. Em extrair, volto
das escolhas do solver para a grade e confiro essas contas com o avaliador UFES.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING

from timetable.problems.ufes.constraints.hard_checks import violacoes_hard
from timetable.problems.ufes.evaluation.optativas_turno import optativas_no_turno
from timetable.problems.ufes.evaluation.sobrecarga_professor import _identificar_turnos
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.operacoes import alocar
from timetable.problems.ufes.solution.solucao import Alocacao, Solucao

if TYPE_CHECKING:
    # Descrevo os tipos usados pelo MILP sem exigir DOcplex ao importar o projeto.
    from docplex.mp.dvar import Var
    from docplex.mp.model import Model
    from docplex.mp.operand import LinearOperand
    from docplex.mp.solution import SolveSolution

    from timetable.problems.ufes.contexto import ContextoPipeline
    from timetable.problems.ufes.domain.recursos import Recurso
    from timetable.problems.ufes.domain.slots import Periodo
    from timetable.problems.ufes.evaluation.avaliador import ResultadoAvaliacao


def dependencia() -> type[Model]:
    """Carrego a biblioteca de modelagem quando preciso montar ou ler o MILP."""
    try:
        from docplex.mp.model import Model
    except ImportError as exc:
        raise RuntimeError('DOcplex opcional ausente. Instale '
                           'config/ufes/requirements-cplex-lock.txt '
                           'no .venv; ALNS/BRKGA não precisam dessa extensão.') from exc
    return Model


@dataclass
class ModeloUFES:
    """Guardo a ligação entre cada variável do solver e a aula que ela representa."""

    modelo: Model
    contexto: ContextoPipeline
    candidatos: dict[str, list[tuple[Periodo, Recurso, str]]]
    variaveis: dict[tuple[str, int], Var]
    penalidades: dict[str, LinearOperand]
    professores_fixos: dict[str, str]

    def fixar_grade(self, solucao: Solucao) -> None:
        """Para conferir uma grade específica, obrigo o solver a repetir suas alocações."""
        self.conferir_entrada(solucao)
        for aid, candidatos in self.candidatos.items():
            a = solucao.alocacoes[aid]
            for i, c in enumerate(candidatos):
                self.modelo.add_constraint(self.variaveis[aid, i] == int(
                    c == (a.periodo, a.recurso, a.professor)))

    def conferir_entrada(self, solucao: Solucao) -> None:
        """Confiro a factibilidade e os docentes das aulas fixas em uma cópia da grade."""
        sol = deepcopy(solucao)
        vincular_professores_fixos(sol, self.contexto.aulas)
        if (sol.professores_fixos != self.professores_fixos
                or not self.contexto.avaliador.avaliar(sol).hard_ok):
            raise ValueError('Grade de entrada incompatível com o modelo e as fixações')

    def inicio_mip(self, solucao: Solucao) -> None:
        """Ofereço uma grade factível como ponto de partida e deixo o solver melhorá-la."""
        self.conferir_entrada(solucao)
        inicio = self.modelo.new_solution()
        for aid, candidatos in self.candidatos.items():
            a = solucao.alocacoes[aid]
            for i, c in enumerate(candidatos):
                inicio.add_var_value(self.variaveis[aid, i], int(
                    c == (a.periodo, a.recurso, a.professor)))
        self.modelo.add_mip_start(inicio)

    def extrair(self, resultado: SolveSolution) -> tuple[Solucao, ResultadoAvaliacao]:
        """Reconstruo a grade e confiro a factibilidade, cada penalidade bruta e a FO."""
        sol = Solucao(professores_fixos=dict(self.professores_fixos))
        for aula in self.contexto.aulas:
            aid = aula.id_aula
            escolhidos = []
            # Aceito o pequeno erro numérico do solver em torno de 0 e 1.
            # Exijo uma única opção escolhida para cada encontro semanal.
            for i, c in enumerate(self.candidatos[aid]):
                valor = resultado.get_value(self.variaveis[aid, i])
                if min(abs(valor), abs(valor - 1)) > 1e-5:
                    raise ValueError('MILP devolveu alocação não integral')
                if valor > .5:
                    escolhidos.append(c)
            if len(escolhidos) != 1:
                raise ValueError('MILP não alocou cada aula exatamente uma vez')
            alocar(sol, self.contexto.problema, aula, *escolhidos[0])
        # Reconto tudo a partir das alocações. Comparo inclusive as parcelas de peso
        # zero, pois um erro nessas contagens ficaria invisível na soma ponderada.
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


def dados_lineares(modelo: Model) -> dict:
    """Traduzo o modelo em colunas, linhas e custos que posso entregar aos solvers."""
    if not modelo.is_minimized() or modelo.objective_expr.is_quad_expr():
        raise ValueError('MILP UFES exige objetivo linear de minimização')
    # Reservo uma coluna por variável. Uso a mesma numeração na FO e nas restrições.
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
    # Em cada linha guardo os coeficientes não nulos, o sentido (≤, ≥ ou =) e o
    # lado direito. Assim posso transmitir até linhas cuja soma de variáveis é vazia.
    linhas = []
    for ct in restricoes:
        coefs: dict[int, float] = {}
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
    # Incluo os limites das variáveis e a constante da FO no hash. Com ele confiro
    # se duas execuções receberam a mesma formulação antes de comparar resultados.
    assinatura = hashlib.sha256(json.dumps(dados, sort_keys=True, separators=(',', ':'),
                                          allow_nan=False).encode()).hexdigest()
    return {**dados, 'variaveis': variaveis, 'sha256': assinatura}


def diagnostico_formulacao(formulacao: ModeloUFES, linear: dict) -> dict:
    """Registro aulas sem opções e aulas da mesma disciplina com opções idênticas."""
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


def construir(contexto: ContextoPipeline, *, referencia: Solucao | None = None) -> ModeloUFES:
    """Monto o MILP com as aulas da instância e os pesos do perfil UFES carregado no contexto."""
    Model = dependencia()
    aulas = sorted(contexto.aulas, key=lambda a: a.id_aula)
    if any(a.eh_fixa for a in aulas) and referencia is None:
        raise ValueError('UFES com fixações exige referência salva, separada do início MIP')
    # RFt5. Recupero da grade de referência o professor que deve permanecer em
    # cada aula fixa. Continuo livre para otimizar as alocações das demais aulas.
    fixos = {}
    if referencia is not None:
        referencia = deepcopy(referencia)
        vincular_professores_fixos(referencia, aulas)
        if not contexto.avaliador.avaliar(referencia).hard_ok:
            raise ValueError('Referência UFES deve ser completamente factível')
        fixos = dict(referencia.professores_fixos)
    vazia = Solucao(professores_fixos=fixos)
    candidatos = {}
    # Aplico as regras que já posso decidir para uma aula isolada. Parto dos pares
    # (período, recurso) no horizonte e experimento os professores elegíveis (RFt2).
    # Exijo recurso cadastrado (RFt3), disponibilidade da disciplina (RFt4), respeito
    # ao período, professor e eventual sala fixados (RFt5), tipo de recurso compatível
    # (RFt6), horário na união dos turnos obrigatórios quando houver (RFt7) e lotação
    # suficiente (RFt8). Uma sala pequena demais, por exemplo, fica fora das opções.
    for a in aulas:
        candidatos[a.id_aula] = sorted({(op.periodo, op.recurso, prof)
            for op in contexto.doms[a.id_aula] for prof in a.professores
            if not violacoes_hard(vazia, contexto.problema, a, op.periodo, op.recurso,
                                  prof, contexto.cache)},
            key=lambda c: (c[0].dia, c[0].horario, c[1].codigo, c[2]))
    m = Model(name='UFES_MILP_v1')
    try:
        # Para cada aula, numero suas opções. Dou valor 1 a x[aula, i] quando
        # escolho a opção i (período, sala ou laboratório, professor), e 0 às demais.
        x = m.binary_var_dict(((a.id_aula, i) for a in aulas
                               for i in range(len(candidatos[a.id_aula]))), name='x')
        ocup: dict[str, defaultdict[tuple[str, int, int], list[Var]]] = {
            k: defaultdict(list) for k in ('prof', 'disponibilidade', 'sala', 'curso', 'curr')
        }
        salas, horarios, por_curso = defaultdict(list), defaultdict(list), defaultdict(list)
        optativas = []
        coef_opt = {}
        for a in aulas:
            aid, curso = a.id_aula, a.codigo_curso
            por_curso[curso].append(aid)
            # Exijo exatamente uma alocação por aula (o avaliador marca uma ausência como RF1).
            # Se a lista de opções estiver vazia, imponho 0 = 1 e o solver pode provar
            # a inviabilidade.
            m.add_constraint(m.sum(x[aid, i] for i in range(len(candidatos[aid]))) == 1,
                             ctname=f'aula_{aid}')
            for i, (p, r, prof) in enumerate(candidatos[aid]):
                v = x[aid, i]
                # Reúno as opções que competem no mesmo período. Uso a disciplina
                # (RFt1), o professor e cada currículo obrigatório ou optativo
                # (RFt2), e a sala ou laboratório (RFt3).
                for grupo, chave in [('prof', prof), ('sala', r.codigo), ('curso', curso)]:
                    ocup[grupo][chave, p.dia, p.horario].append(v)
                # A FO usa apenas ocup['prof'], que contém aulas efetivamente ministradas.
                for docente in a.docentes_ocupados:
                    ocup['disponibilidade'][docente, p.dia, p.horario].append(v)
                for cur in dict.fromkeys(a.curriculos):
                    ocup['curr'][cur, p.dia, p.horario].append(v)
                salas[curso, r.codigo].append(v)
                horarios[curso, p.horario].append(v)
                # Para o turno das optativas (RFc3), conto cada vínculo optativo cujo
                # turno a aula descumpriria. Se ela for obrigatória em algum currículo,
                # aplico RFt7 e o avaliador atribui zero aqui. Reaproveito a contagem
                # entre candidatos da mesma aula e horário, pois a sala e o dia não a alteram.
                if (aid, p.horario) not in coef_opt:
                    parcial = Solucao(alocacoes={aid: Alocacao(p, r, prof)})
                    coef_opt[aid, p.horario] = optativas_no_turno(
                        parcial, contexto.problema, {aid: a}).penalidade
                optativas.append(coef_opt[aid, p.horario] * v)
        # Imponho no máximo uma escolha por grupo. Duas variáveis de aulas distintas
        # usando, por exemplo, a mesma sala no mesmo período não podem valer 1 juntas.
        for grupo, indices in ocup.items():
            if grupo == "prof":
                continue
            for numero, vs in enumerate(indices.values()):
                m.add_constraint(m.sum(vs) <= 1, ctname=f'ocup_{grupo}_{numero}')

        def ou(valores):
            """Marco 1 quando existe ao menos uma condição verdadeira."""
            valores = [v for v in valores if not isinstance(v, (int, float)) or v != 0]
            if not valores:
                return 0
            if len(valores) == 1:
                return valores[0]
            z = m.binary_var()
            # Se uma entrada vale 1, forço z a 1. Se todas valem 0, a soma força z a 0.
            for v in valores:
                m.add_constraint(z >= v)
            m.add_constraint(z <= m.sum(valores))
            return z

        def e(valores):
            """Marco 1 quando todas as condições ocorrem juntas."""
            if any(isinstance(v, (int, float)) and v == 0 for v in valores):
                return 0
            valores = [v for v in valores if not isinstance(v, (int, float)) or v != 1]
            if not valores:
                return 1
            if len(valores) == 1:
                return valores[0]
            z = m.binary_var()
            # Limito z por cada entrada. Quando todas valem 1, a última linha força z a 1.
            for v in valores:
                m.add_constraint(z <= v)
            m.add_constraint(z >= m.sum(valores) - len(valores) + 1)
            return z

        # Para estabilidade de sala, conto os recursos distintos usados por disciplina
        # e desconto o primeiro de cada uma. Usar A, B e A custa uma sala adicional.
        # Para optativas, somo os vínculos fora de turno só nas opções escolhidas.
        penalidades = {'estabilidade_sala': m.sum(ou(vs) for vs in salas.values())
                                           - len(por_curso),
                       'optativas_turno': m.sum(optativas)}
        # Para estabilidade de horário, agrupo pelo índice do horário, mesmo em dias
        # diferentes. Se três encontros usam os índices 2, 2 e 4, conto 3 − 2 = 1.
        instabilidade = []
        for curso, ids in por_curso.items():
            contagens = [m.sum(vs) for (c, _), vs in horarios.items() if c == curso]
            if not contagens:
                continue  # Já imponho a alocação única, impossível sem opções.
            n = len(ids)
            modal = m.integer_var(lb=0, ub=n)
            seletores = m.binary_var_list(len(contagens))
            # Escolho uma frequência para igualar a modal. Como também exijo que a
            # modal seja ao menos cada frequência, só posso escolher uma das máximas.
            m.add_constraint(m.sum(seletores) == 1)
            for s, contagem in zip(seletores, contagens, strict=False):
                m.add_constraint(modal >= contagem)
                m.add_constraint(modal <= contagem + n * (1 - s))
            instabilidade.append(n - modal)
        penalidades['estabilidade_horario'] = m.sum(instabilidade)
        dias, nh = contexto.problema.dias, contexto.problema.horarios_por_dia
        # Para compactação curricular, conto uma aula isolada se o mesmo currículo
        # estiver livre nos dois horários vizinhos. Consulto ambos dentro do mesmo dia.
        cur_ocup = {k: m.sum(v) for k, v in ocup['curr'].items()}
        isoladas = [e([v, 1 - cur_ocup.get((c, d, h - 1), 0),
                         1 - cur_ocup.get((c, d, h + 1), 0)])
                    for (c, d, h), v in cur_ocup.items()]
        penalidades['compactacao_curriculo'] = m.sum(isoladas)
        prof_ocup = {k: m.sum(v) for k, v in ocup['prof'].items()}
        professores = sorted({p for p, _, _ in prof_ocup})
        vagos: list[int | LinearOperand] = []
        sobrecargas: list[int | LinearOperand] = []
        mat, noite = _identificar_turnos(contexto.problema)
        for prof in professores:
            manhas, noites = [], []
            for d in range(dias):
                occ = [prof_ocup.get((prof, d, h), 0) for h in range(nh)]
                # Para janelas, percorro o dia nos dois sentidos. Conto cada período
                # vazio com aula antes e depois, inclusive entre turnos. Se o professor
                # só tem aulas nos horários 2 e 5, conto os dois vazios, 3 e 4.
                antes, depois = [0] * nh, [0] * nh
                for h in range(1, nh):
                    antes[h] = ou([antes[h - 1], occ[h - 1]])
                for h in range(nh - 2, -1, -1):
                    depois[h] = ou([depois[h + 1], occ[h + 1]])
                vagos.extend(e([antes[h], 1 - occ[h], depois[h]]) for h in range(nh))
                if mat and noite:
                    # Para sobrecarga, registro se o professor deu ao menos uma aula
                    # de manhã ou de noite, usando os turnos identificados pelo nome.
                    manhas.append(ou([occ[h] for h in sorted(mat) if 0 <= h < nh]))
                    noites.append(ou([occ[h] for h in sorted(noite) if 0 <= h < nh]))
            if mat and noite:
                # Conto manhã e noite no mesmo dia e noite seguida de manhã no dia
                # seguinte. Encerro a comparação no último dia da semana.
                sobrecargas.extend(e([manhas[d], noites[d]]) for d in range(dias))
                sobrecargas.extend(e([noites[d], manhas[d + 1]]) for d in range(dias - 1))
        penalidades['janelas_professor'] = m.sum(vagos)
        penalidades['sobrecarga_professor'] = m.sum(sobrecargas)
        # Minimizo a soma das seis contagens, cada qual com seu peso do perfil UFES.
        # As igualdades e os indicadores acima determinam as contagens até com peso zero.
        m.minimize(m.sum(contexto.pesos_soft[k] * v for k, v in penalidades.items()))
        return ModeloUFES(m, contexto, candidatos, x, penalidades, fixos)
    except BaseException:
        # Libero o modelo que ficou parcialmente montado antes de propagar a falha.
        m.end()
        raise
