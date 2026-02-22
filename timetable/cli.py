"""
timetable.cli
=============

CLI (Command Line Interface) do projeto de Tabela-Horário.

Este módulo é o ponto de entrada do sistema. Seu papel é orquestrar as etapas do processo, desde a leitura da instância até a geração de artefatos de saída (grades em PDF). Ele roda um pipeline completo:

1) Ler instância (arquivo .ctt no formato do ITC-2007 / CCTT).
2) Parsear o arquivo em um objeto `Problema` (estrutura interna do projeto).
3) Expandir cursos em aulas individuais (ex.: "TecCos" vira "TecCos#1", "TecCos#2"...).
4) Construir o domínio de alocação de cada aula (quais slots e recursos são possíveis).
5) Pré-processar estruturas para checagens HARD (cache para validações rápidas).
6) Executar um algoritmo construtivo guloso para montar uma solução inicial.
7) Exportar grades em PDF (por sala/lab, por currículo e por professor).

Como executar (na raiz do repositório):
    python -m timetable.cli

Observações:
- O trabalho não está finalizado, não foi realizada a construção da “solução” em si: o presente código apenas orquestra as etapas, desde a leitura, até uma primeira solução, para a partir daí, desenvolver uma solução completa.
- Para melhorar, o próximo passo natural consiste em implementar movimentações e melhora da solução, bem como, trocar prints por logging e parametrizar a instância/saídas via argumentos.
"""

from __future__ import annotations

from pathlib import Path
from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.parsing.parser_ctt import load_ctt
from timetable.solver.construtivo import construir_solucao_gulosa

from timetable.utils.random_utils import configurar_seed
from timetable.utils.metrics import Timer
from timetable.utils.run_logger import gerar_run_id, salvar_run_summary
from timetable.visualization.export_pipeline import exportar_pdfs

from timetable.evaluation.avaliador import Avaliador
# from timetable.solver.busca_local import melhorar_busca_local 

from timetable.solver.tabu_search import tabu_search



def main() -> None:
    """
    Executar o pipeline principal do projeto.

    Esta função funciona como “script executável” e demonstra, em sequência,
    como as partes do projeto se conectam:

    - Localiza a raiz do repositório a partir deste arquivo.
    - Lê uma instância `.ctt` (neste momento fixa em `data/brutos/toy_UFES.ctt`).
    - Constrói a solução inicial usando um construtivo guloso.
    - Gera PDFs com grades para análise visual.

    Saídas geradas:
        outputs/horarios_pdf/horarios_por_sala.pdf
        outputs/horarios_pdf/grades_curriculos.pdf
        outputs/horarios_pdf/grades_professores.pdf

    Notes:
        - O modo debug está ligado em algumas etapas para facilitar inspeção.
        - O construtivo guloso tenta alocar aulas respeitando restrições HARD;
          quando falha, registra motivos e número de tentativas.

    Returns:
        None. (Efeitos colaterais: prints no console e arquivos PDF no disco.)
    """
    # ---------------------------------------------------------------------
    # CONFIG DE LOGS 
    # ---------------------------------------------------------------------
    ENABLE_RUN_LOGS = True   # durante desenvolvimento: False
    MAX_RUN_LOGS = 2          # guarda só os últimos 20

    # ---------------------------------------------------------------------
    # CONFIG DE EXPORTAÇÃO DE PDFs (para acelerar testes)
    # ---------------------------------------------------------------------
    EXPORTAR_PDF_GULOSO = True      # exporta logo após o construtivo guloso
    EXPORTAR_PDF_FINAL  = True      # exporta após a busca local

    # ---------------------------------------------------------------------
    # SEED + MÉTRICAS
    # ---------------------------------------------------------------------
    timer = Timer()

    seed_utilizada = configurar_seed(seed=42)  # pode trocar depois
    print(f"Seed utilizada: {seed_utilizada}")
    run_id = gerar_run_id(seed_utilizada)


    # ---------------------------------------------------------------------
    # 0) Descobrir caminhos do projeto
    # ---------------------------------------------------------------------
    # Este arquivo está em: timetable/cli.py
    # parent = timetable/
    # parent.parent = raiz do repositório

    raiz = Path(__file__).resolve().parent.parent

    # Instância de entrada
    caminho_instancia = raiz / "data" / "brutos" / "toy_UFES.ctt"

    print("Lendo:", caminho_instancia)
    print("Existe:", caminho_instancia.exists(), "\n")

    dir_logs = raiz / "outputs" / "logs"
    dir_logs.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------------
    # 1) Parse da instância .ctt -> objeto Problema
    # ---------------------------------------------------------------------
    # `load_ctt` converte o arquivo ITC-2007 (CCTT) para estruturas internas.
    timer.start("Parsing instância")
    problema = load_ctt(caminho_instancia, debug=True)
    timer.stop("Parsing instância")

    print("\n--- SALAS LIDAS DO PROBLEMA ---")
    for cod, sala in problema.salas.items():
        print(f"{cod} | capacidade={sala.capacidade}")


    # ---------------------------------------------------------------------
    # 2) Expansão: cursos -> aulas individuais
    # ---------------------------------------------------------------------
    # Exemplo conceitual:
    #   curso "ArcTec" com 3 aulas vira: ArcTec#1, ArcTec#2, ArcTec#3
    # A variável `aulas` contém entidades do tipo Aula.
    #
    # Cada Aula representa uma ocorrência específica que deve ser alocada
    # exatamente uma vez em um slot de tempo e em um recurso compatível.
    #
    # Embora seja implementada como um objeto Python, conceitualmente trata-se
    # de uma entidade do modelo de domínio.
    timer.start("Expansão de aulas")
    aulas = expandir_aulas(problema)
    timer.stop("Expansão de aulas")

    print("\n--- EXPANSÃO DAS AULAS ---")
    print("Total de aulas:", len(aulas))
    print()

    W_ID     = max(len(a.id_aula) for a in aulas)
    W_CURSO  = max(len(a.codigo_curso) for a in aulas)
    W_PROF   = max(len(str(a.professores)) for a in aulas)
    W_TIPO   = 4
    W_ALUNOS = max(len(str(a.alunos)) for a in aulas)
    W_CURR   = max(len(str(a.curriculos)) for a in aulas)
    W_OBRIG  = max(len(str(getattr(a, "curriculos_obrigatorios", []))) for a in aulas)
    # W_OPT    = max(len(str(getattr(a, "curriculos_optativos", []))) for a in aulas)
    W_TURNO  = max(len(str(getattr(a, "turnos_curriculos", []))) for a in aulas)
    W_FIXA   = 5  # True/False

    for a in aulas:
        print(
            f"{a.id_aula:<{W_ID}} | "
            f"curso={a.codigo_curso:<{W_CURSO}} | "
            f"prof={str(a.professores):<{W_PROF}} | "
            f"tipo={a.tipo:<{W_TIPO}} | "
            f"alunos={a.alunos:>{W_ALUNOS}} | "
            f"curr={str(a.curriculos):<{W_CURR}} | "
            f"obrig={str(getattr(a, 'curriculos_obrigatorios', [])):<{W_OBRIG}} | "
            # f"opt={str(getattr(a, 'curriculos_optativos', [])):<{W_OPT}} | "
            f"turnoH={str(getattr(a, 'turnos_curriculos', [])):<{W_TURNO}} | "
            f"fixa={str(getattr(a, 'eh_fixa', False)):<{W_FIXA}}"
        )

    # ---------------------------------------------------------------------
    # 3) Construção de domínios: opções possíveis de (slot, recurso) por aula
    # ---------------------------------------------------------------------
    # O domínio define “onde cada aula pode acontecer” (com base em regras e recursos -que são capacidade das salas de aula, quantidade de professores disponíveis para lecionar a data disciplina, e assim por diante -).
    timer.start("Construção de domínios")
    doms = dominios(problema, aulas)
    timer.stop("Construção de domínios")


    print("\n--- VERIFICAÇÃO DE USO DA SALA rC NOS DOMÍNIOS ---")
    cont = 0
    for aula in aulas:
        for op in doms[aula.id_aula]:
            if op.recurso.codigo == "rC":
                cont += 1
                break

    print("Quantidade de aulas com rC no domínio:", cont)


    largura_id = max(len(a.id_aula) for a in aulas) # Formatação do print

    print("\n--- DOMÍNIOS ---")
    for a in aulas:
        opcoes = doms[a.id_aula]
        print(f"{a.id_aula:<{largura_id}} -> {len(opcoes):>4} opções")
        # if opcoes:
        #     exemplo = opcoes[0]
        #     print(
        #         "   exemplo:",
        #         (exemplo.slot.dia, exemplo.slot.periodo),
        #         exemplo.recurso.tipo,
        #         exemplo.recurso.codigo,
        #     )

    # ---------------------------------------------------------------------
    # 4) Pré-processamento HARD: cache para checagens rápidas
    # ---------------------------------------------------------------------
    # Esse cache evita recomputar estruturas usadas em validações HARD.
    cache = construir_cache_hard(problema)

    # ---------------------------------------------------------------------
    # 5) Construtivo guloso: montar uma solução inicial
    # ---------------------------------------------------------------------
    # - tenta alocar aulas uma a uma;
    # - valida restrições HARD;
    # - registra falhas (quando não encontra alocação viável).
    timer.start("Construtivo guloso")
    print("\n--- CONSTRUTIVO GULOSO ---")
    resultado = construir_solucao_gulosa(
        problema,
        aulas,
        doms,
        cache=cache,
        debug=True,
        checar_regras_de_dominio=True,
    )
    timer.stop("Construtivo guloso")


    sol = resultado.solucao

    # ---------------------------------------------------------------------
    # PDFs - solução gulosa (antes da busca local)
    # ---------------------------------------------------------------------
    saidas_guloso = {}

    if EXPORTAR_PDF_GULOSO:
        timer.start("Exportando PDFs (guloso)")
        print("\n--- EXPORTANDO GRADES (GULOSO) ---")

        dir_pdf_base = raiz / "outputs" / "horarios_pdf"
        dir_pdf_guloso = dir_pdf_base / "01_guloso"
        saidas_guloso = exportar_pdfs(problema, aulas, sol, dir_pdf_guloso)

        print("PDF[GULOSO] - Horário por sala:", saidas_guloso["por_sala"])
        print("PDF[GULOSO] - Currículos:", saidas_guloso["curriculos"])
        print("PDF[GULOSO] - Professores:", saidas_guloso["professores"])

        timer.stop("Exportando PDFs (guloso)")

    falhas = resultado.falhas

    avaliador = Avaliador(
        problema,
        aulas,
        cache_hard=cache,
        pesos_soft={
            "estabilidade_sala": 3.0,
            "janelas_professor": 2.0,
            "estabilidade_horario": 2.0,
        },
    )

    # # Avaliação ANTES
    # res_antes = avaliador.avaliar(sol)

    # # ------------------ BUSCA LOCAL (SWAP + SOFT) ------------------
    # timer.start("Busca local (swaps)")
    # print("\n--- BUSCA LOCAL (SWAPS) ---")

    # bl = melhorar_busca_local(
    #     sol=sol,
    #     problema=problema,
    #     aulas=aulas,
    #     doms=doms,
    #     avaliador=avaliador,
    #     cache=cache,
    #     max_iter=50,
    #     vizinhanca_por_iter=400,
    #     p_relocate=0.5,
    #     debug=True,
    #     checar_regras_de_dominio=True,
    # )
    # timer.stop("Busca local (swaps)")

    # # Avaliação DEPOIS
    # res = bl.avaliacao_final

    # print(f"Objetivo antes: {res_antes.objetivo:.4f}")
    # print(f"Objetivo depois: {res.objetivo:.4f}")
    # print(
    #     f"Swaps tentados={bl.swaps_tentados} | viáveis={bl.swaps_viaveis} | aceitos={bl.swaps_aceitos} | melhorias={bl.melhorias}"
    # )

    timer.start("Tabu Search")
    print("\n--- TABU SEARCH ---")

    res_antes = avaliador.avaliar(sol)

    tabu = tabu_search(
        sol=sol,
        problema=problema,
        aulas=aulas,
        doms=doms,
        avaliador=avaliador,
        cache=cache,
        iters=200,
        amostras_por_iter=1200,
        tenure=25,
        p_relocate=0.7,
        debug=True,
        checar_regras_de_dominio=True,
    )

    timer.stop("Tabu Search")

    res = avaliador.avaliar(sol)

    print(f"Objetivo antes: {res_antes.objetivo:.4f}")
    print(f"Objetivo depois: {res.objetivo:.4f}")
    print(
        f"Tabu: iters={tabu.iters} | viz_avaliada={tabu.vizinhanca_avaliada} | "
        f"mov_aplicados={tabu.movimentos_aplicados} | melhoras_best={tabu.melhorias_best_global}"
    )














    # ---------------------------------------------------------------------
    # PDFs - solução final (após busca local)
    # ---------------------------------------------------------------------
    saidas_final = {}

    if EXPORTAR_PDF_FINAL:
        timer.start("Exportando PDFs (final)")
        print("\n--- EXPORTANDO GRADES (FINAL) ---")

        dir_pdf_base = raiz / "outputs" / "horarios_pdf"
        dir_pdf_final = dir_pdf_base / "02_final"
        saidas_final = exportar_pdfs(problema, aulas, sol, dir_pdf_final)

        print("PDF[FINAL] - Horário por sala:", saidas_final["por_sala"])
        print("PDF[FINAL] - Currículos:", saidas_final["curriculos"])
        print("PDF[FINAL] - Professores:", saidas_final["professores"])

        timer.stop("Exportando PDFs (final)")

    def print_estabilidade(det, titulo):
        if not det:
            return

        print("\n" + "-"*60)
        print(titulo)
        print("-"*60)
        print(f"{'Curso':<15} {'Qtd Salas':>10} {'Salas':>25}")
        print("-"*60)

        for curso, info in sorted(det.get("por_curso", {}).items()):
            print(
                f"{curso:<15} "
                f"{info.get('qtd_salas', 0):>10} "
                f"{str(info.get('salas_distintas', [])):>25}"
            )

        print("-"*60)
        print(f"Penalidade total: {det.get('penalidade_total', 0)}")
        print("-"*60)


    print_estabilidade(
        res_antes.soft_detalhes.get("estabilidade_sala"),
        "ESTABILIDADE SALA (ANTES)"
    )

    print_estabilidade(
        res.soft_detalhes.get("estabilidade_sala"),
        "ESTABILIDADE SALA (DEPOIS)"
    )

    def print_estabilidade_horario(det, titulo):
        if not det:
            print(f"\n{titulo} - sem dados")
            return

        por_curso = det.get("por_curso", {})

        print("\n" + "-"*70)
        print(titulo)
        print("-"*70)
        print(f"{'Curso':<12} {'Períodos':>18} {'Moda':>6} {'Freq':>6} {'Pen':>6} {'FreqPorPer':>18}")
        print("-"*70)

        for curso, info in sorted(por_curso.items()):
            periodos = info.get("periodos", [])
            moda = info.get("periodo_modal", None)
            freq = info.get("freq_modal", 0)
            pen = info.get("penalidade", 0.0)
            freq_map = info.get("freq_por_periodo", {})

            print(
                f"{curso:<12} "
                f"{str(periodos):>18} "
                f"{str(moda):>6} "
                f"{freq:>6} "
                f"{pen:>6.0f} "
                f"{str(freq_map):>18}"
            )

        print("-"*70)
        print(f"Penalidade total: {det.get('penalidade_total', 0.0)}")
        print("-"*70)



    print_estabilidade_horario(
        res_antes.soft_detalhes.get("estabilidade_horario"),
        "ESTABILIDADE HORÁRIO (ANTES)"
    )
    print_estabilidade_horario(
        res.soft_detalhes.get("estabilidade_horario"),
        "ESTABILIDADE HORÁRIO (DEPOIS)"
    )








    def print_janelas_professor(det, titulo):
        if not det:
            print(f"\n{titulo} - sem dados")
            return

        print("\n" + "="*70)
        print(titulo)
        print("="*70)

        print(f"{'Professor':<15} {'Dia':>5} {'Períodos':>20} {'Gaps':>8}")
        print("-"*70)

        total_geral = 0

        for prof, info in sorted(det.get("por_professor", {}).items()):
            penalidade_prof = info.get("penalidade", 0)
            total_geral += penalidade_prof

            dias_info = info.get("dias", {})

            for dia, dados in sorted(dias_info.items()):
                periodos = dados.get("periodos", [])
                gaps = dados.get("gaps", 0)

                print(
                    f"{prof:<15} "
                    f"{dia:>5} "
                    f"{str(periodos):>20} "
                    f"{gaps:>8}"
                )

            print(f"{'':<15} {'':>5} {'Penalidade prof:':>20} {penalidade_prof:>8}")
            print("-"*70)

        print(f"{'TOTAL GERAL':<15} {'':>5} {'':>20} {total_geral:>8}")
        print("="*70)

    print("\n")
    print_janelas_professor(
        res_antes.soft_detalhes.get("janelas_professor"),
        "JANELAS PROFESSOR (ANTES)"
    )

    print_janelas_professor(
        res.soft_detalhes.get("janelas_professor"),
        "JANELAS PROFESSOR (DEPOIS)"
    )
    print("\n")














    print("\n" + "="*70)
    print("SOFT CONSTRAINTS - RESUMO")
    print("="*70)

    print(f"{'Componente':<25} {'Antes':>12} {'Depois':>12} {'Δ':>12}")
    print("-"*70)

    for nome in sorted(set(res_antes.soft_penalidades) | set(res.soft_penalidades)):
        antes = res_antes.soft_penalidades.get(nome, 0)
        depois = res.soft_penalidades.get(nome, 0)
        delta = depois - antes

        print(f"{nome:<25} {antes:>12.4f} {depois:>12.4f} {delta:>12.4f}")

    print("-"*70)
    print(f"{'OBJETIVO':<25} {res_antes.objetivo:>12.4f} {res.objetivo:>12.4f} {(res.objetivo - res_antes.objetivo):>12.4f}")
    print("="*70)







    # ---------------------------------------------------------------------
    # 6) Resumo do resultado no terminal
    # ---------------------------------------------------------------------
    print("\n--- RESULTADO ---")
    print(f"Total de aulas: {len(aulas)}")
    print(f"Alocadas: {sol.total_alocadas()}")
    print(f"Não alocadas: {len(falhas)}")

    if falhas:
        print("\nExemplos de falhas:")
        for f in falhas[:10]:
            print(f" - {f.id_aula} | tentativas={f.tentativas} | motivo={f.motivo_exemplo}")

    # # ---------------------------------------------------------------------
    # # 7) Exportação de PDFs (grades) para inspeção visual
    # # ---------------------------------------------------------------------

    # timer.start("Exportando PDFs")
    # print("\n--- EXPORTANDO GRADES ---")

    # dir_pdf = raiz / "outputs" / "horarios_pdf"
    # saidas = exportar_pdfs(problema, aulas, sol, dir_pdf)

    # print("PDF - Horário por sala:", saidas["por_sala"])
    # print("PDF - Currículos:", saidas["curriculos"])
    # print("PDF - Professores:", saidas["professores"])

    # timer.stop("Exportando PDFs")


    # # ---------------------------------------------------------------------
    # # 8) Resumo do que compoem o arquivo de log da execução
    # # ---------------------------------------------------------------------

    summary = {
        "run_id": run_id,
        "seed": seed_utilizada,
        "instancia": str(caminho_instancia),
        "tempos_s": timer.as_dict(),
        "resultado": {
            "total_aulas": len(aulas),
            "alocadas": sol.total_alocadas(),
            "nao_alocadas": len(falhas),
        },
        "saidas": {
            "guloso": {
                "por_sala": str(saidas_guloso.get("por_sala", "")),
                "curriculos": str(saidas_guloso.get("curriculos", "")),
                "professores": str(saidas_guloso.get("professores", "")),
            },
            "final": {
                "por_sala": str(saidas_final.get("por_sala", "")),
                "curriculos": str(saidas_final.get("curriculos", "")),
                "professores": str(saidas_final.get("professores", "")),
            },
        },
        "avaliacao": {
            "antes": {
                "hard_ok": res_antes.hard_ok,
                "violacoes_hard": res_antes.violacoes_hard[:50],
                "objetivo": res_antes.objetivo,
                "soft_custos": res_antes.soft_custos,
                "soft_penalidades": res_antes.soft_penalidades,
            },
            "depois": {
                "hard_ok": res.hard_ok,
                "violacoes_hard": res.violacoes_hard[:50],
                "objetivo": res.objetivo,
                "soft_custos": res.soft_custos,
                "soft_penalidades": res.soft_penalidades,
            },
            "tabu_search": {
                "iters": tabu.iters,
                "vizinhanca_avaliada": tabu.vizinhanca_avaliada,
                "movimentos_aplicados": tabu.movimentos_aplicados,
                "melhorias_best_global": tabu.melhorias_best_global,
                "best_global_objetivo": tabu.avaliacao_best_global.objetivo,
            },
        },
    }

    path_run = salvar_run_summary(
        dir_logs=dir_logs,
        run_id=run_id,
        payload=summary,
        enabled=ENABLE_RUN_LOGS,
        salvar_latest=True,
        max_runs=MAX_RUN_LOGS,
    )

    if path_run is not None:
        print("Log da execução salvo em:", path_run)

    timer.resumo()


if __name__ == "__main__":
    # Permite a execução direta do módulo quando chamado via:
    # python -m timetable.cli
    main()