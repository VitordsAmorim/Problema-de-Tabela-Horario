"""Execução das etapas de construção e ALNS UFES nas áreas de teste e campanha."""

from __future__ import annotations

from argparse import Namespace
from dataclasses import replace
from pathlib import Path
from typing import Any

from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos
from timetable.utils.run_logger import gerar_run_id

from . import runner
from .armazenamento import area_preservada, area_teste, caminho_teste
from .catalogo import registrar_tarefa, resolver_campanha
from .registros import consolidar_registros
from .runner import ExperimentConfig


def _preparar_iniciais(
    args: Namespace,
    cfg: ExperimentConfig,
    instancias: list[Path],
    diretorio: Path,
    destino: Path,
) -> Path:
    if cfg.etapa == "construir" and not args.dir_construtivos:
        # O teste escreve sua inicial no slot e preserva o conjunto declarado no TOML.
        return destino / ("construtivos" if args.preservar else "iniciais")
    if cfg.etapa == "alns" and args.preservar:
        from .iniciais import congelar_iniciais

        fontes = {p: args.solucao_inicial or diretorio / p.stem / "melhor.json" for p in instancias}
        diretorio = destino / "construtivos"
        congelar_iniciais(fontes, diretorio, seed_esperada=cfg.seed_construcao_esperada)
    return diretorio


def _config_instancia(
    args: Namespace,
    cfg: ExperimentConfig,
    instancia: Path,
    dir_iniciais: Path,
    destino: Path,
    raiz_saidas: Path,
) -> ExperimentConfig:
    inicial = None if args.preservar else args.solucao_inicial
    if cfg.etapa == "alns" and not args.preservar and not args.dir_construtivos and not inicial:
        inicial_teste = (
            caminho_teste(raiz_saidas, "construtivo")
            / "atual/iniciais"
            / instancia.stem
            / "melhor.json"
        )
        if inicial_teste.exists():
            inicial = inicial_teste
    return replace(
        cfg,
        perfil_pesos=carregar_perfil_pesos(),
        dir_construtivos=str(dir_iniciais),
        solucao_inicial=str(inicial) if inicial else None,
        diretorio_resultados=str(destino / "resultados"),
        manifesto_iniciais_obrigatorio=bool(args.preservar)
        or (cfg.manifesto_iniciais_obrigatorio and not inicial and not args.dir_construtivos),
    )


def _registrar_resultado(
    resultado: dict[str, Any], args: Namespace, etapa: str, instancia: Path, destino: Path
) -> None:
    if args.preservar:
        av = resultado["melhor" if etapa == "construir" else "depois"]["avaliacao"]
        valido = etapa == "construir" or (
            resultado["execucao_status"] == "concluida"
            and resultado["orcamento"]["orcamento_completo"]
        )
        registrar_tarefa(
            destino,
            instancia.stem,
            valido=valido,
            factivel=av["hard_ok"],
            fo=av["objetivo"],
            estado=resultado.get("execucao_status", "concluida"),
            componentes=av["soft_custos"],
            motivo=resultado.get("orcamento", {}).get("motivo_parada"),
        )
    if args.dir_excel or args.excel:
        from timetable.visualization.resultado_excel import exportar_resultado_excel

        arquivo_excel = exportar_resultado_excel(resultado, args.dir_excel or destino / "excel")
        print(f"Excel final: {arquivo_excel.resolve()}")
    if resultado.get("execucao_status") == "interrompida":
        raise SystemExit(130)
    if etapa == "alns" and not args.preservar and not resultado["orcamento"]["orcamento_completo"]:
        raise RuntimeError("Teste truncado; última execução completa preservada.")


def executar(
    args: Namespace,
    cfg: ExperimentConfig,
    instancias: list[Path],
    construtivos: list[str],
    *,
    dir_iniciais: Path,
    raiz: Path,
    raiz_saidas: Path,
) -> Path:
    """Executa as instâncias no mesmo slot e devolve o diretório publicado ao concluir."""
    categoria = "construtivo" if cfg.etapa == "construir" else "alns"
    if args.preservar:
        area = area_preservada(
            raiz_saidas,
            args.preservar,
            algoritmo=categoria,
            tarefas=[{"id": p.stem, "instancia": p.stem, "seed": args.seed} for p in instancias],
            finalidade="construcao" if cfg.etapa == "construir" else "avaliacao_final",
            metadados={
                "etapa": cfg.etapa,
                "parametros_alns": cfg.parametros_alns,
                "criterio_parada": cfg.criterio_parada,
                "seed_construcao": cfg.seed_construcao_esperada,
                "perfil_armazenamento": cfg.perfil_armazenamento,
            },
        )
    else:
        area = area_teste(raiz_saidas, categoria)
    with area as destino:
        if args.preservar:
            from .protocolo import congelar_protocolo_cli

            congelar_protocolo_cli(destino, raiz, instancias)
        dir_iniciais = _preparar_iniciais(args, cfg, instancias, dir_iniciais, destino)
        run_id = gerar_run_id(args.seed) if args.preservar else "ultimo"
        for instancia in instancias:
            resultado = runner.run_instance(
                caminho_instancia=instancia,
                run_id=run_id,
                args=args,
                raiz=raiz,
                seed_utilizada=args.seed,
                construtivos_a_executar=construtivos,
                config=_config_instancia(args, cfg, instancia, dir_iniciais, destino, raiz_saidas),
            )
            _registrar_resultado(resultado, args, cfg.etapa, instancia, destino)
        if args.preservar and cfg.etapa == "construir" and not args.dir_construtivos:
            from .iniciais import registrar_manifesto

            registrar_manifesto(dir_iniciais)
        if cfg.etapa == "alns":
            consolidar_registros(destino / "resultados")
    if args.preservar:
        return resolver_campanha(raiz_saidas, args.preservar, algoritmo=categoria)
    return caminho_teste(raiz_saidas, categoria) / "atual"
