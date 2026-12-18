"""Aba "Resumo MILP": execução do solver, restrições soft infringidas e evolução da incumbente.

Tudo vem do registro validado (FO e penalidades do avaliador canônico, não do solver). As
tabelas detalhadas por componente continuam na aba "Análise FO"; aqui fica o resumo que
permite comparar os solvers execução a execução.
"""

from __future__ import annotations

from typing import Any

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from timetable.visualization.nomes_curriculos import nome_curriculo

_COR_TITULO = "FF2F5496"
_COR_CABECALHO = "FFD6E4F0"
_COR_ZEBRA = "FFEBF3FB"
_BORDA = Border(left=Side(style="thin"), right=Side(style="thin"),
                top=Side(style="thin"), bottom=Side(style="thin"))
_MAX_ITENS = 20

NOMES_SOFT = {
    "estabilidade_sala": "Estabilidade de sala",
    "estabilidade_horario": "Estabilidade de horário",
    "janelas_professor": "Períodos vagos do professor",
    "compactacao_curriculo": "Compactação de currículo (aulas isoladas)",
    "optativas_turno": "Optativas fora do turno",
    "sobrecarga_professor": "Sobrecarga do professor",
}
DESCRICAO_STATUS = {
    "otimo_comprovado": "Ótimo comprovado: limite inferior igual à FO",
    "otimo_por_tolerancia": "Ótimo dentro da tolerância de gap configurada",
    "factivel_sem_prova": "Factível, sem prova de ótimo",
    "sem_solucao_encontrada": "Nenhuma solução encontrada (não prova inviabilidade)",
    "inviavel_comprovado": "Inviabilidade comprovada",
    "limite_licenca": "Recusado pelo limite da licença",
    "modelo_montado": "Somente montagem, sem resolução",
}


def _lista(itens: list[str]) -> str:
    if not itens:
        return "-"
    resto = len(itens) - _MAX_ITENS
    texto = "; ".join(itens[:_MAX_ITENS])
    return texto + (f"; (+{resto}, ver aba Análise FO)" if resto > 0 else "")


def resumir_violacoes(componente: str, detalhe: dict[str, Any]) -> str:
    """Uma linha legível por ocorrência; dias e horários com o índice 0 do modelo."""
    itens: list[str] = []
    if componente == "estabilidade_sala":
        for curso, info in sorted((detalhe.get("por_curso") or {}).items()):
            if info.get("penalidade"):
                itens.append(f"{curso}: {', '.join(map(str, info.get('salas_distintas', [])))}")
    elif componente == "estabilidade_horario":
        for curso, info in sorted((detalhe.get("por_curso") or {}).items()):
            if info.get("penalidade"):
                itens.append(f"{curso}: horários {info.get('periodos')} "
                             f"(modal {info.get('periodo_modal')})")
    elif componente == "janelas_professor":
        for prof, info in sorted((detalhe.get("por_professor") or {}).items()):
            for dia, dados in sorted((info.get("dias") or {}).items(), key=lambda x: int(x[0])):
                if dados.get("gaps"):
                    itens.append(f"{prof} dia {dia}: vagos {dados.get('periodos_vagos')}")
    elif componente == "compactacao_curriculo":
        for cur, info in sorted((detalhe.get("por_curriculo") or {}).items()):
            for dia, dados in sorted((info.get("por_dia") or {}).items()):
                if dados.get("penalidade"):
                    itens.append(f"{nome_curriculo(cur)}, dia {dia}: isolada(s) {dados.get('isoladas')}")
    elif componente == "optativas_turno":
        for v in detalhe.get("violacoes") or []:
            itens.append(f"{nome_curriculo(v.get('curriculo'))}, {v.get('id_aula')} "
                         f"dia {v.get('dia')} horário {v.get('horario')}")
    elif componente == "sobrecarga_professor":
        for prof, info in sorted((detalhe.get("por_professor") or {}).items()):
            for oc in info.get("dupla_jornada") or []:
                itens.append(f"{prof} dia {oc.get('dia')}: manhã e noite")
            for oc in info.get("transicao_noturno_matutino") or []:
                itens.append(f"{prof}: noite dia {oc.get('dia_noturno')}, "
                             f"manhã dia {oc.get('dia_matutino')}")
    return _lista(itens)


def _titulo(ws, linha: int, texto: str, colunas: int) -> int:
    ws.merge_cells(start_row=linha, start_column=1, end_row=linha, end_column=colunas)
    c = ws.cell(row=linha, column=1, value=texto)
    c.font = Font(bold=True, color="FFFFFFFF", size=11)
    c.fill = PatternFill(fill_type="solid", fgColor=_COR_TITULO)
    c.alignment = Alignment(horizontal="left", vertical="center")
    return linha + 1


def _linha(ws, linha: int, valores: list, *, cabecalho: bool = False, zebra: bool = False,
           formatos: dict[int, str] | None = None) -> int:
    for j, valor in enumerate(valores, start=1):
        c = ws.cell(row=linha, column=j, value=valor)
        c.border = _BORDA
        c.alignment = Alignment(vertical="top", wrap_text=True)
        if cabecalho:
            c.font = Font(bold=True)
            c.fill = PatternFill(fill_type="solid", fgColor=_COR_CABECALHO)
        elif zebra:
            c.fill = PatternFill(fill_type="solid", fgColor=_COR_ZEBRA)
        if isinstance(valor, float):
            # Seis casas bastam para FO e limites (pesos inteiros); evita 19.99999999999999.
            c.value = round(valor, 6)
        if formatos and j in formatos and isinstance(valor, (int, float)):
            c.number_format = formatos[j]
    return linha + 1


def escrever_aba_milp(ws, resultado: dict, aval: Any, pesos_soft: dict[str, float]) -> None:
    from timetable.experiments.cplex import metricas_milp

    m = resultado["milp"]
    met = metricas_milp(resultado)
    amb = m.get("ambiente") or {}
    params = resultado.get("parametros_solver") or {}
    tempos = resultado.get("tempos_s") or {}
    solver = resultado["solver"]
    versao = amb.get(f"{solver}_runtime")
    instancia = resultado.get("instancia", "")
    nome = instancia.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]

    for coluna, largura in zip("ABCDEF", (38, 22, 14, 18, 12, 90), strict=True):
        ws.column_dimensions[coluna].width = largura
    linha = _titulo(ws, 1, f"Resumo MILP: {nome}, solver {solver.upper()}", 6)
    linha = _linha(ws, linha + 1, ["Indicador", "Valor", "Observação"], cabecalho=True)
    s = "s"
    indicadores: list[tuple[str, Any, str, str | None]] = [
        ("Solver", solver.upper(), f"versão {versao}", None),
        ("Formulação", resultado.get("entrada", {}).get("formulacao"), "comum aos solvers", None),
        ("Papel", met["papel"], "referência ou comparação entre solvers", None),
        ("Status", resultado["status"], DESCRICAO_STATUS.get(resultado["status"], ""), None),
        ("Motivo de parada", met["motivo_parada"], "", None),
        ("Restrições hard", "atendidas" if aval.hard_ok else "violadas",
         "validação canônica, independente do solver", None),
        ("FO final", met["fo"], "avaliador canônico", "General"),
        ("Limite inferior", met["limite_inferior"], "", "General"),
        ("Gap absoluto", met["gap_absoluto"], "FO menos limite inferior", "General"),
        ("Gap relativo", met["gap_relativo"], "(FO - LB) / |FO|, definição do CPLEX", "0.00%"),
        ("Tempo do solver", met["tempo_solver_s"], s, "0.00"),
        ("Tempo até a 1ª solução", met["tempo_primeira_solucao_s"], s, "0.00"),
        ("FO da 1ª solução", met["fo_primeira_solucao"], "", "General"),
        ("Tempo até a melhor solução", met["tempo_melhor_solucao_s"], s, "0.00"),
        ("Melhorias da incumbente", met["melhorias_incumbente"], "", None),
        ("Nós processados", met["nos_processados"], "", None),
        ("Tempo determinístico", met["tempo_deterministico"], "ticks, só CPLEX", "0.00"),
        ("Tempo de montagem", tempos.get("montagem"), s, "0.00"),
        ("Conversão para o HiGHS", tempos.get("conversao_highs"), s, "0.00"),
        ("Conversão para o GLPK", tempos.get("conversao_glpk"), s, "0.00"),
        ("Tempo total da execução", tempos.get("total_sem_persistencia"),
         "s, preparação, montagem, solver e validação", "0.00"),
        ("Variáveis", met["variaveis"], "antes do pré-processamento", None),
        ("Restrições", met["restricoes"], "antes do pré-processamento", None),
        ("Variáveis de alocação", met["variaveis_alocacao"], "", None),
        ("Limite de tempo", params.get("tempo_max_s"), s, "General"),
        ("Threads", params.get("threads"), "", None),
        ("Semente", params.get("seed"), "não aplicada no GLPK" if solver == "glpk" else "", None),
        ("Gap relativo alvo", params.get("gap_relativo"), "", None),
        ("Gap absoluto alvo", params.get("gap_absoluto"), "", None),
        ("Início MIP", "sim" if met["inicio_mip"] else "não", "", None),
        ("Pico de memória do processo", met["pico_rss_processo_mb"], "MB, só Windows", "0.0"),
        ("Python", amb.get("python"), amb.get("plataforma", ""), None),
        ("Execução", resultado.get("run_id"), resultado.get("execucao_status", ""), None),
    ]
    for i, (rotulo, valor, obs, fmt) in enumerate(indicadores):
        if valor is None and rotulo.startswith("Conversão para o "):
            continue
        linha = _linha(ws, linha, [rotulo, "-" if valor is None else valor, obs],
                       zebra=i % 2 == 1, formatos={2: fmt} if fmt else None)

    linha = _titulo(ws, linha + 1, "Restrições soft", 6)
    linha = _linha(ws, linha, ["Componente", "Peso", "Ocorrências", "Custo ponderado",
                               "% da FO", "O que foi infringido"], cabecalho=True)
    total = float(aval.objetivo) or 0.0
    detalhes = getattr(aval, "soft_detalhes", {}) or {}
    for i, comp in enumerate(NOMES_SOFT):
        custo = float(aval.soft_custos.get(comp, 0.0))
        linha = _linha(ws, linha, [
            NOMES_SOFT[comp], float(pesos_soft.get(comp, 0.0)),
            float(aval.soft_penalidades.get(comp, 0.0)), custo,
            custo / total if total else 0.0,
            resumir_violacoes(comp, detalhes.get(comp, {})) if custo or
            aval.soft_penalidades.get(comp) else "-",
        ], zebra=i % 2 == 1, formatos={2: "General", 3: "General", 4: "General", 5: "0.0%"})
    linha = _linha(ws, linha, ["TOTAL", "-", "-", float(aval.objetivo), 1.0 if total else 0.0,
                               ""], cabecalho=True, formatos={4: "General", 5: "0.0%"})

    eventos = m.get("eventos_melhoria") or []
    linha = _titulo(ws, linha + 1, "Evolução da incumbente", 6)
    linha = _linha(ws, linha, ["Tempo (s)", "FO do solver", "Limite inferior", "Nós"],
                   cabecalho=True)
    if not eventos:
        _linha(ws, linha, ["-", "-", "-", "-"])
    for i, e in enumerate(eventos):
        linha = _linha(ws, linha, [e.get("tempo_s"), e.get("fo_solver"),
                                   "-" if e.get("limite_inferior") is None
                                   else e["limite_inferior"], e.get("nos")],
                       zebra=i % 2 == 1, formatos={1: "0.00", 2: "General", 3: "General"})
    ws.freeze_panes = "A3"
    ws.sheet_properties.tabColor = _COR_TITULO[2:]
