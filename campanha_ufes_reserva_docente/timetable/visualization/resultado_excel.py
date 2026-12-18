"""Excel da solução final, derivado do registro canônico de cada problema."""
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

from timetable.experiments.artefatos import (
    assinatura_modelo_compativel,
    restaurar_solucao,
    sha256_arquivo,
)
from timetable.experiments.entradas import resolver_instancia_ufes
from timetable.problems.ufes.contexto import montar_contexto
from timetable.visualization.export_pipeline import exportar_excel_horarios


def exportar_resultado_excel(resultado: Mapping[str, Any], diretorio: Path) -> Path:
    """Revalida e exporta somente `depois`, preservando o layout já existente."""
    resultado = dict(resultado)
    if resultado.get("problema") == "itc2007_cbctt":
        from timetable.visualization.itc_excel import exportar_resultado_itc_excel

        return exportar_resultado_itc_excel(resultado, diretorio)
    if resultado.get("problema", "ufes") != "ufes":
        raise ValueError("Problema desconhecido para exportação Excel")
    milp = resultado.get('tipo') in {'execucao_milp', 'execucao_cplex'}
    brkga = resultado.get('tipo') == 'execucao_brkga' or milp
    if milp:
        from timetable.experiments.cplex import normalizar_legado
        resultado = normalizar_legado(resultado)
    if brkga:
        from timetable.experiments.brkga import instancia_salva
        if milp:
            from timetable.experiments.cplex import detalhar as detalhar_milp
            detalhar_milp(resultado)
        else:
            from timetable.experiments.brkga import detalhar as detalhar_brkga
            detalhar_brkga(resultado)
        if resultado['depois'] is None:
            raise ValueError('Sem solução final factível para Excel')
        instancia = instancia_salva(resultado)
    else:
        instancia = resolver_instancia_ufes(resultado["instancia"], resultado["instancia_sha256"])
    metodo = (f"MILP_{resultado['solver'].upper()}" if milp
              else 'BRKGA' if brkga else 'ALNS')
    destino = Path(diretorio) / f"{metodo}_{instancia.stem}.xlsx"
    if destino.exists():
        raise FileExistsError(f"Excel já existe; use outra pasta: {destino}")
    modelo = resultado['entrada'] if brkga else resultado.get('construcao', {})
    if not assinatura_modelo_compativel(modelo.get("modelo_sha256")):
        raise ValueError(
            "Modelo diferente do registro; exporte com os fontes congelados da campanha."
        )
    if sha256_arquivo(instancia) != resultado["instancia_sha256"]:
        raise ValueError("A instância mudou desde a execução; não exportar outra grade.")
    perfil = (resultado['entrada']['perfil_pesos'] if brkga else
              resultado["configuracao"]["extra"]["perfil_pesos"])
    ctx = montar_contexto(instancia, perfil_pesos=perfil)
    sol = restaurar_solucao(resultado["depois"]["solucao"], ctx)
    aval = ctx.avaliador.avaliar(sol)
    # A ordem das listas de eventos pode mudar ao reconstruir os índices.
    # Confere valores canônicos; os detalhes exportados são recalculados da grade.
    atual = asdict(aval)
    campos = ("hard_ok", "objetivo", "soft_custos", "soft_penalidades", "stats")
    if any(atual[c] != resultado["depois"]["avaliacao"][c] for c in campos):
        raise ValueError("Avaliação do Excel diverge do registro final.")
    if not aval.hard_ok:
        raise ValueError("Sem solução final factível para Excel; consulte o JSON da execução.")
    rotulo = (f"{metodo} final" if resultado["execucao_status"] == "concluida"
              else f"{metodo} interrompido: melhor factível")
    extras = None
    if milp:
        from timetable.visualization.milp_excel import escrever_aba_milp

        def extras(wb):
            escrever_aba_milp(wb.create_sheet("Resumo MILP"), resultado, aval, ctx.pesos_soft)
    return Path(exportar_excel_horarios(
        ctx.problema, ctx.aulas, sol, destino.parent, destino.name,
        res=aval, pesos_soft=ctx.pesos_soft, nome_construtivo=rotulo,
        variante_janelas=ctx.avaliador.variante_janelas, abas_extras=extras,
    ))
