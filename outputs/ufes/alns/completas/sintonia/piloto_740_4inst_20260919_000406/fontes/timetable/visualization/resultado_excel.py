"""Excel da solução final, derivado do mesmo registro canônico do ALNS."""
from dataclasses import asdict
from pathlib import Path
from timetable.core.caminhos import caminho_projeto

from timetable.experiments.artefatos import assinatura_modelo, assinatura_modelo_compativel, restaurar_solucao, sha256_arquivo
from timetable.problems.ufes.contexto import montar_contexto
from timetable.visualization.export_pipeline import exportar_excel_horarios


def exportar_resultado_excel(resultado: dict, diretorio: Path) -> Path:
    """Revalida e exporta somente `depois`, preservando o layout já existente."""
    instancia = caminho_projeto(resultado["instancia"])
    destino = Path(diretorio) / f"{instancia.stem}.xlsx"
    if destino.exists():
        raise FileExistsError(f"Excel já existe; use outra pasta: {destino}")
    if not assinatura_modelo_compativel(resultado.get("construcao", {}).get("modelo_sha256")):
        raise ValueError("Modelo diferente do registro; exporte com os fontes congelados da campanha.")
    if sha256_arquivo(instancia) != resultado["instancia_sha256"]:
        raise ValueError("A instância mudou desde a execução; não exportar outra grade.")
    perfil = resultado["configuracao"]["extra"]["perfil_pesos"]
    ctx = montar_contexto(instancia, perfil_pesos=perfil)
    sol = restaurar_solucao(resultado["depois"]["solucao"], ctx)
    aval = ctx.avaliador.avaliar(sol)
    # A ordem das listas de eventos pode mudar ao reconstruir os índices.
    # Confere valores canônicos; os detalhes exportados são recalculados da grade.
    atual = asdict(aval)
    campos = ("hard_ok", "objetivo", "soft_custos", "soft_penalidades", "stats")
    if any(atual[c] != resultado["depois"]["avaliacao"][c] for c in campos):
        raise ValueError("Avaliação do Excel diverge do registro final do ALNS.")
    if not aval.hard_ok:
        raise ValueError("Sem solução final factível para Excel; consulte o JSON da execução.")
    rotulo = ("ALNS final" if resultado["execucao_status"] == "concluida"
              else "ALNS interrompido: melhor factível")
    return Path(exportar_excel_horarios(
        ctx.problema, ctx.aulas, sol, destino.parent, destino.name,
        res=aval, pesos_soft=ctx.pesos_soft, nome_construtivo=rotulo,
        variante_janelas=ctx.avaliador.variante_janelas,
    ))
