"""Comparação auditável entre uma grade de referência e uma solução ALNS."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable

from timetable.experiments.artefatos import (
    assinatura_modelo_compativel,
    restaurar_solucao,
    sha256_arquivo,
)
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.operacoes import alocar
from timetable.problems.ufes.solution.solucao import Solucao

COMPONENTES = (
    "estabilidade_sala",
    "janelas_professor",
    "estabilidade_horario",
    "compactacao_curriculo",
    "optativas_turno",
    "sobrecarga_professor",
)

NOMES_COMPONENTES = {
    "estabilidade_sala": "Estabilidade de sala",
    "janelas_professor": "Períodos vagos entre aulas do professor",
    "estabilidade_horario": "Estabilidade de horário",
    "compactacao_curriculo": "Compactação do currículo",
    "optativas_turno": "Optativas no turno",
    "sobrecarga_professor": "Sobrecarga do professor",
}

DIAS = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")


def rotulo_dia(dia: int) -> str:
    """Converte o índice em nome do dia, mantendo um rótulo para índices fora da lista."""
    return DIAS[dia] if 0 <= dia < len(DIAS) else f"Dia {dia}"


def rotulo_horario(horario: int, *, primeira_hora: int = 7) -> str:
    """Representa um período como intervalo de duas horas a partir da primeira hora."""
    inicio = primeira_hora + 2 * horario
    return f"{inicio:02d}h–{inicio + 2:02d}h"


def carregar_referencia(path: Path, ctx) -> list[dict[str, Any]]:
    """Lê e valida o CSV de referência, uma linha por aula atômica."""
    campos = {
        "curso",
        "disciplina",
        "turma",
        "professor",
        "alunos",
        "curriculos",
        "tipo",
        "fixa",
        "dia",
        "horario",
    }
    with path.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        ausentes = campos - set(leitor.fieldnames or [])
        if ausentes:
            raise ValueError(f"CSV de referência sem campos: {sorted(ausentes)}")
        linhas = [dict(linha) for linha in leitor]

    cursos_ctx = ctx.problema.cursos
    por_curso: dict[str, list[dict[str, Any]]] = defaultdict(list)
    vistos = set()
    for numero, linha in enumerate(linhas, start=2):
        curso = linha["curso"].strip()
        if curso not in cursos_ctx:
            raise ValueError(f"Linha {numero}: curso desconhecido {curso!r}")
        for campo in ("alunos", "fixa", "dia", "horario"):
            try:
                linha[campo] = int(linha[campo])
            except ValueError as exc:
                raise ValueError(f"Linha {numero}: {campo} não é inteiro") from exc
        chave = (curso, linha["dia"], linha["horario"])
        if chave in vistos:
            raise ValueError(f"Linha {numero}: encontro duplicado {chave}")
        vistos.add(chave)
        if not 0 <= linha["dia"] < ctx.problema.dias:
            raise ValueError(f"Linha {numero}: dia fora do horizonte")
        if not 0 <= linha["horario"] < ctx.problema.horarios_por_dia:
            raise ValueError(f"Linha {numero}: horário fora do horizonte")
        esperado = cursos_ctx[curso]
        if linha["professor"] not in esperado.professores:
            raise ValueError(f"Linha {numero}: professor inelegível para {curso}")
        if linha["alunos"] != esperado.alunos or linha["tipo"] != esperado.tipo:
            raise ValueError(f"Linha {numero}: alunos ou tipo divergente para {curso}")
        por_curso[curso].append(linha)

    if set(por_curso) != set(cursos_ctx):
        faltam = sorted(set(cursos_ctx) - set(por_curso))
        sobram = sorted(set(por_curso) - set(cursos_ctx))
        raise ValueError(f"Cobertura de cursos divergente; faltam={faltam}, sobram={sobram}")
    for curso, dados in por_curso.items():
        esperado = cursos_ctx[curso].aulas
        if len(dados) != esperado:
            raise ValueError(f"{curso}: {len(dados)} encontros no CSV, esperado {esperado}")
    if len(linhas) != len(ctx.aulas):
        raise ValueError(f"Referência tem {len(linhas)} aulas, instância tem {len(ctx.aulas)}")
    return linhas


def _recursos_admissiveis(ctx, curso: str) -> list[Recurso]:
    """Filtra recursos pelo tipo e capacidade e prioriza os menores admissíveis."""
    item = ctx.problema.cursos[curso]
    cadastro = ctx.problema.salas if item.tipo == "S" else ctx.problema.laboratorios
    tipo = "SALA" if item.tipo == "S" else "LAB"
    recursos = [
        Recurso(tipo, recurso.codigo, recurso.capacidade)
        for recurso in cadastro.values()
        if recurso.capacidade >= item.alunos
    ]
    return sorted(recursos, key=lambda r: (r.capacidade, r.codigo))


def _colorir_cursos(
    ctx, linhas: list[dict[str, Any]]
) -> dict[str, Recurso]:
    """Atribui uma sala estável por curso sem conflitos simultâneos."""
    slots: dict[str, set[tuple[int, int]]] = defaultdict(set)
    for linha in linhas:
        slots[linha["curso"]].add((linha["dia"], linha["horario"]))

    vizinhos: dict[str, set[str]] = {curso: set() for curso in slots}
    por_slot: dict[tuple[int, int], list[str]] = defaultdict(list)
    for curso, encontros in slots.items():
        for slot in encontros:
            por_slot[slot].append(curso)
    for cursos in por_slot.values():
        for i, a in enumerate(cursos):
            for b in cursos[i + 1 :]:
                vizinhos[a].add(b)
                vizinhos[b].add(a)

    dominios: dict[str, list[Recurso]] = {}
    for curso in slots:
        recursos = _recursos_admissiveis(ctx, curso)
        fixas = {
            aula.sala_fixa
            for aula in ctx.aulas
            if aula.codigo_curso == curso and aula.sala_fixa is not None
        }
        if len(fixas) > 1:
            raise ValueError(
                f"{curso}: salas fixas distintas impedem a referência estável: {sorted(fixas)}"
            )
        if fixas:
            recursos = [recurso for recurso in recursos if recurso.codigo in fixas]
        if not recursos:
            raise ValueError(f"{curso}: nenhum recurso admissível")
        dominios[curso] = recursos

    atribuicao: dict[str, Recurso] = {}

    def candidatos(curso: str) -> list[Recurso]:
        """Retira recursos ocupados por disciplinas vizinhas já atribuídas."""
        ocupados = {
            atribuicao[vizinho].codigo
            for vizinho in vizinhos[curso]
            if vizinho in atribuicao
        }
        return [recurso for recurso in dominios[curso] if recurso.codigo not in ocupados]

    def buscar() -> bool:
        """Atribui recursos por retrocesso, priorizando a disciplina com menos opções."""
        if len(atribuicao) == len(slots):
            return True
        restantes = [curso for curso in slots if curso not in atribuicao]
        curso = min(
            restantes,
            key=lambda c: (len(candidatos(c)), -len(vizinhos[c]), c),
        )
        for recurso in candidatos(curso):
            atribuicao[curso] = recurso
            if buscar():
                return True
            atribuicao.pop(curso)
        return False

    if not buscar():
        raise ValueError(
            "Não foi possível criar uma atribuição de salas factível para a referência"
        )
    return atribuicao


def construir_solucao_referencia(path: Path, ctx) -> tuple[Solucao, list[dict[str, Any]]]:
    """Projeta a grade oficial no modelo e completa apenas as salas ausentes."""
    linhas = carregar_referencia(path, ctx)
    recursos = _colorir_cursos(ctx, linhas)
    por_curso: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for linha in linhas:
        por_curso[linha["curso"]].append(linha)

    solucao = Solucao()
    aulas_por_curso: dict[str, list[Any]] = defaultdict(list)
    for aula in ctx.aulas:
        aulas_por_curso[aula.codigo_curso].append(aula)

    linhas_atomicas = []
    for curso in sorted(aulas_por_curso):
        disponiveis = sorted(
            por_curso[curso], key=lambda x: (x["dia"], x["horario"], x["professor"])
        )
        usadas: set[int] = set()
        mapeamento: dict[str, dict[str, Any]] = {}
        for aula in sorted(aulas_por_curso[curso], key=lambda a: a.indice):
            fixa = ctx.avaliador.cache.fixas_por_aula.get(aula.id_aula)
            if fixa is None:
                continue
            indices = [
                i
                for i, linha in enumerate(disponiveis)
                if i not in usadas
                and (linha["dia"], linha["horario"]) == (fixa.dia, fixa.horario)
            ]
            if not indices:
                raise ValueError(f"{aula.id_aula}: fixação não encontrada na referência")
            indice = indices[0]
            usadas.add(indice)
            mapeamento[aula.id_aula] = disponiveis[indice]

        restantes = [linha for i, linha in enumerate(disponiveis) if i not in usadas]
        aulas_livres = [
            aula
            for aula in sorted(aulas_por_curso[curso], key=lambda a: a.indice)
            if aula.id_aula not in mapeamento
        ]
        for aula, linha in zip(aulas_livres, restantes, strict=True):
            mapeamento[aula.id_aula] = linha

        for aula in sorted(aulas_por_curso[curso], key=lambda a: a.indice):
            linha = mapeamento[aula.id_aula]
            recurso = recursos[curso]
            alocar(
                solucao,
                ctx.problema,
                aula,
                Periodo(linha["dia"], linha["horario"]),
                recurso,
                linha["professor"],
            )
            linhas_atomicas.append({**linha, "id_aula": aula.id_aula, "recurso": recurso.codigo})

    vincular_professores_fixos(solucao, ctx.aulas)
    avaliacao = ctx.avaliador.avaliar(solucao)
    if not avaliacao.hard_ok:
        raise ValueError(
            "A referência projetada não é factível: " + "; ".join(avaliacao.violacoes_hard)
        )
    return solucao, linhas_atomicas


def localizar_resultado_alns(instancia: Path, diretorio: Path | None = None) -> Path:
    """Localiza o resultado ALNS concluído e compatível mais recente nas bases consultadas."""
    from timetable.experiments.armazenamento import caminho_teste
    from timetable.experiments.registros import ler_registro, listar_registros

    raiz = Path(__file__).resolve().parents[3]
    bases = [diretorio] if diretorio is not None else [
        caminho_teste(raiz, "alns") / "atual/resultados" / instancia.stem,
        raiz / "outputs/acervo/ufes/derivados/execucoes" / instancia.stem,
    ]
    candidatos = []
    paths = set()
    for base in bases:
        paths.update(base.glob("*.json"))
        paths.update(p for p in listar_registros(base.parent) if p.parent == base)
    for path in paths:
        try:
            payload = ler_registro(path)
        except (OSError, json.JSONDecodeError):
            continue
        if (
            payload.get("tipo") == "execucao_alns"
            and payload.get("execucao_status") == "concluida"
            and payload.get("status") == "admissivel"
            and payload.get("instancia_sha256") == sha256_arquivo(instancia)
            and assinatura_modelo_compativel(payload.get("construcao", {}).get("modelo_sha256"))
        ):
            fisico = path if path.exists() else path.parent.parent / "colecao.sqlite3"
            candidatos.append((fisico.stat().st_mtime_ns, path))
    if not candidatos:
        raise FileNotFoundError(
            f"Nenhuma execução ALNS concluída e compatível encontrada em {bases}. "
            "Execute uma avaliação com o modelo atual ou informe o diretório do resultado."
        )
    return max(candidatos)[1]


def carregar_solucao_alns(path: Path, instancia: Path, ctx) -> tuple[Solucao, dict[str, Any]]:
    """Restaura uma grade compatível e confere sua avaliação contra o registro salvo."""
    from timetable.experiments.registros import ler_registro

    payload = ler_registro(path)
    if not assinatura_modelo_compativel(payload.get("construcao", {}).get("modelo_sha256")):
        raise ValueError("Modelo do resultado ALNS diferente do avaliador atual")
    if payload.get("instancia_sha256") != sha256_arquivo(instancia):
        raise ValueError("O resultado ALNS foi gerado para outra versão da instância")
    configuracao = payload.get("configuracao", {})
    if configuracao.get("pesos_soft") != ctx.pesos_soft:
        raise ValueError("Os pesos do resultado ALNS diferem do perfil operacional atual")
    solucao = restaurar_solucao(payload["depois"]["solucao"], ctx)
    vincular_professores_fixos(solucao, ctx.aulas)
    atual = ctx.avaliador.avaliar(solucao)
    gravada = payload["depois"]["avaliacao"]
    if atual.hard_ok != gravada["hard_ok"] or atual.soft_custos != gravada["soft_custos"]:
        raise ValueError("A avaliação ALNS recalculada difere daquela salva na execução")
    return solucao, payload


def _fmt_periodos(periodos: Iterable[int]) -> str:
    """Reúne os rótulos horários dos períodos para consulta textual."""
    return ", ".join(rotulo_horario(int(p)) for p in periodos)


def detalhar_penalidades(avaliacao, pesos: dict[str, float]) -> list[dict[str, Any]]:
    """Explica cada parcela positiva da FO e preserva sua soma por componente."""
    detalhes = avaliacao.soft_detalhes
    eventos: list[dict[str, Any]] = []

    def adicionar(
        componente: str,
        entidade: str,
        penalidade: float,
        motivo: str,
        *,
        dia: int | None = None,
        horario: int | None = None,
        contexto: str = "",
    ) -> None:
        """Acrescenta uma ocorrência com penalidade bruta, peso, custo e motivo."""
        peso = float(pesos[componente])
        eventos.append(
            {
                "componente": componente,
                "componente_nome": NOMES_COMPONENTES[componente],
                "entidade": entidade,
                "dia": rotulo_dia(dia) if dia is not None else "",
                "horario": rotulo_horario(horario) if horario is not None else "",
                "penalidade": float(penalidade),
                "peso": peso,
                "custo": float(penalidade) * peso,
                "motivo": motivo,
                "contexto": contexto,
            }
        )

    for curso, info in detalhes["estabilidade_sala"]["por_curso"].items():
        if info["penalidade"]:
            adicionar(
                "estabilidade_sala",
                curso,
                info["penalidade"],
                "O curso utiliza mais de um recurso; penalidade = recursos distintos − 1.",
                contexto=", ".join(info["salas_distintas"]),
            )
    for curso, info in detalhes["estabilidade_horario"]["por_curso"].items():
        if info["penalidade"]:
            adicionar(
                "estabilidade_horario",
                curso,
                info["penalidade"],
                "Há encontros fora do horário modal semanal do curso.",
                contexto=(
                    f"horários={_fmt_periodos(info['periodos'])}; "
                    f"modal={rotulo_horario(info['periodo_modal'])} "
                    f"({info['freq_modal']} de {info['n_aulas']})"
                ),
            )
    for professor, info in detalhes["janelas_professor"]["por_professor"].items():
        for dia, item in info["dias"].items():
            for horario in item["periodos_vagos"]:
                adicionar(
                    "janelas_professor",
                    professor,
                    1,
                    "Período vazio entre aulas do professor no mesmo dia.",
                    dia=int(dia),
                    horario=horario,
                    contexto=f"encontros no dia: {_fmt_periodos(item['periodos'])}",
                )
    for curriculo, info in detalhes["compactacao_curriculo"]["por_curriculo"].items():
        for dia, item in info["por_dia"].items():
            for horario in item["isoladas"]:
                adicionar(
                    "compactacao_curriculo",
                    curriculo,
                    1,
                    "Aula do currículo sem encontro imediatamente anterior ou posterior.",
                    dia=int(dia),
                    horario=horario,
                    contexto=f"encontros no dia: {_fmt_periodos(item['periodos'])}",
                )
    for item in detalhes["optativas_turno"]["violacoes"]:
        adicionar(
            "optativas_turno",
            f"{item['curriculo']} / {item['id_aula']}",
            item["penalidade"],
            "Disciplina apenas optativa alocada fora do turno preferido do currículo.",
            dia=item["dia"],
            horario=item["horario"],
            contexto="turnos preferidos: " + ", ".join(item["turnos_preferidos"]),
        )
    for professor, info in detalhes["sobrecarga_professor"]["por_professor"].items():
        for item in info["dupla_jornada"]:
            adicionar(
                "sobrecarga_professor",
                professor,
                1,
                "Professor atua no matutino e no noturno do mesmo dia.",
                dia=item["dia"],
                contexto=(
                    f"matutino={_fmt_periodos(item['periodos_mat'])}; "
                    f"noturno={_fmt_periodos(item['periodos_not'])}"
                ),
            )
        for item in info["transicao_noturno_matutino"]:
            adicionar(
                "sobrecarga_professor",
                professor,
                1,
                "Professor atua no noturno e no matutino do dia seguinte.",
                dia=item["dia_noturno"],
                contexto=(
                    f"{rotulo_dia(item['dia_noturno'])} {_fmt_periodos(item['periodos_not'])} → "
                    f"{rotulo_dia(item['dia_matutino'])} {_fmt_periodos(item['periodos_mat'])}"
                ),
            )

    for componente in COMPONENTES:
        soma = sum(e["penalidade"] for e in eventos if e["componente"] == componente)
        esperada = float(avaliacao.soft_penalidades[componente])
        if abs(soma - esperada) > 1e-9:
            raise AssertionError(
                f"Detalhamento de {componente} soma {soma}, mas avaliação registra {esperada}"
            )
    return eventos


def _linhas_alocacoes(solucao, ctx, metadados: dict[str, dict[str, Any]], origem: str):
    """Enriquece as alocações com os metadados institucionais e identifica sua origem."""
    linhas = []
    for aula in sorted(ctx.aulas, key=lambda a: (a.codigo_curso, a.indice)):
        alocacao = solucao.alocacoes[aula.id_aula]
        meta = metadados[aula.codigo_curso]
        linhas.append(
            {
                "origem": origem,
                "id_aula": aula.id_aula,
                "curso": aula.codigo_curso,
                "disciplina": meta["disciplina"],
                "turma": meta["turma"],
                "professor": alocacao.professor,
                "alunos": aula.alunos,
                "curriculos": "+".join(aula.curriculos),
                "tipo": aula.tipo,
                "fixa": aula.eh_fixa,
                "dia_indice": alocacao.periodo.dia,
                "dia": rotulo_dia(alocacao.periodo.dia),
                "horario_indice": alocacao.periodo.horario,
                "horario": rotulo_horario(alocacao.periodo.horario),
                "recurso": alocacao.recurso.codigo,
            }
        )
    return linhas


def _grades(alocacoes: list[dict[str, Any]], curriculos: Iterable[str]):
    """Organiza as alocações por currículo em cinco dias e seis períodos."""
    saida = []
    for curriculo in sorted(curriculos):
        celulas: dict[tuple[int, int], list[str]] = defaultdict(list)
        for item in alocacoes:
            if curriculo not in item["curriculos"].split("+"):
                continue
            texto = (
                f"{item['curso']} · {item['disciplina']}\n"
                f"{item['professor']} · {item['recurso']}"
            )
            celulas[(item["horario_indice"], item["dia_indice"])].append(texto)
        matriz = []
        for horario in range(6):
            matriz.append(
                [rotulo_horario(horario)]
                + ["\n".join(celulas.get((horario, dia), [])) for dia in range(5)]
            )
        saida.append({"curriculo": curriculo, "matriz": matriz})
    return saida


def montar_relatorio(
    *,
    instancia: Path,
    referencia: Path,
    resultado_alns: Path,
    ctx,
) -> dict[str, Any]:
    """Reavalia referência e ALNS e reúne diferenças de grade e de componentes da FO."""
    sol_ref, linhas_ref = construir_solucao_referencia(referencia, ctx)
    sol_alns, execucao = carregar_solucao_alns(resultado_alns, instancia, ctx)
    aval_ref = ctx.avaliador.avaliar(sol_ref)
    aval_alns = ctx.avaliador.avaliar(sol_alns)
    metadados = {
        linha["curso"]: {"disciplina": linha["disciplina"], "turma": linha["turma"]}
        for linha in linhas_ref
    }
    aloc_ref = _linhas_alocacoes(sol_ref, ctx, metadados, "Referência UFES projetada")
    aloc_alns = _linhas_alocacoes(sol_alns, ctx, metadados, "Solução ALNS")

    componentes = []
    for nome in COMPONENTES:
        componentes.append(
            {
                "componente": nome,
                "nome": NOMES_COMPONENTES[nome],
                "peso": float(ctx.pesos_soft[nome]),
                "penalidade_ufes": float(aval_ref.soft_penalidades[nome]),
                "custo_ufes": float(aval_ref.soft_custos[nome]),
                "penalidade_alns": float(aval_alns.soft_penalidades[nome]),
                "custo_alns": float(aval_alns.soft_custos[nome]),
                "delta_custo": float(aval_alns.soft_custos[nome] - aval_ref.soft_custos[nome]),
            }
        )

    def resumo_curso(curso: str, linhas: list[dict[str, Any]]) -> dict[str, str]:
        """Resume horários, recursos e professores associados a uma disciplina."""
        itens = [item for item in linhas if item["curso"] == curso]
        return {
            "horarios": "; ".join(
                f"{item['dia'][:3]} {item['horario']}" for item in sorted(
                    itens, key=lambda x: (x["dia_indice"], x["horario_indice"])
                )
            ),
            "recursos": ", ".join(sorted({item["recurso"] for item in itens})),
            "professores": ", ".join(sorted({item["professor"] for item in itens})),
        }

    comparacao_cursos = []
    for curso in sorted(metadados):
        u = resumo_curso(curso, aloc_ref)
        a = resumo_curso(curso, aloc_alns)
        comparacao_cursos.append(
            {
                "curso": curso,
                **metadados[curso],
                "horarios_ufes": u["horarios"],
                "horarios_alns": a["horarios"],
                "mudou_horario": u["horarios"] != a["horarios"],
                "recursos_ufes": u["recursos"],
                "recursos_alns": a["recursos"],
                "mudou_recurso": u["recursos"] != a["recursos"],
                "professores_ufes": u["professores"],
                "professores_alns": a["professores"],
            }
        )

    reducao = aval_ref.objetivo - aval_alns.objetivo
    return {
        "metadados": {
            "instancia": str(instancia.resolve()),
            "instancia_sha256": sha256_arquivo(instancia),
            "referencia": str(referencia.resolve()),
            "referencia_sha256": sha256_arquivo(referencia),
            "resultado_alns": str(resultado_alns.resolve()),
            "resultado_alns_sha256": sha256_arquivo(resultado_alns),
            "run_id_alns": execucao["run_id"],
            "seed_alns": execucao["seed_alns"],
            "pythonhashseed": execucao.get("pythonhashseed"),
            "variante_janelas": ctx.avaliador.variante_janelas,
            "perfil_pesos": ctx.perfil_pesos,
            "observacao_salas": (
                "A referência não contém as salas reais. Foi atribuída uma sala/laboratório "
                "admissível e estável por curso, sem conflitos, de modo que estabilidade de "
                "sala vale zero. A FO da UFES é, portanto, favorável à referência nesse componente."
            ),
            "observacao_projecao": (
                "Intervalos oficiais são avaliados nos blocos de 2 horas usados pela instância; "
                "intervalos ímpares ocupam todos os blocos interceptados."
            ),
        },
        "resumo": {
            "fo_ufes": float(aval_ref.objetivo),
            "fo_alns": float(aval_alns.objetivo),
            "reducao": float(reducao),
            "reducao_percentual": 100 * reducao / aval_ref.objetivo if aval_ref.objetivo else None,
            "hard_ufes": aval_ref.hard_ok,
            "hard_alns": aval_alns.hard_ok,
            "aulas_ufes": aval_ref.stats["alocadas"],
            "aulas_alns": aval_alns.stats["alocadas"],
        },
        "componentes": componentes,
        "penalidades_ufes": detalhar_penalidades(aval_ref, ctx.pesos_soft),
        "penalidades_alns": detalhar_penalidades(aval_alns, ctx.pesos_soft),
        "comparacao_cursos": comparacao_cursos,
        "alocacoes": aloc_ref + aloc_alns,
        "grades_ufes": _grades(aloc_ref, ctx.problema.curriculos),
        "grades_alns": _grades(aloc_alns, ctx.problema.curriculos),
        "avaliacao_ufes": asdict(aval_ref),
        "avaliacao_alns": asdict(aval_alns),
    }
