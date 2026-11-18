"""Avaliações pareadas de orçamento, sempre a partir da mesma inicial salva."""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import sys
import tomllib
from contextlib import AbstractContextManager
from pathlib import Path
from uuid import uuid4

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from scripts.experimentos.apoio_orcamentos import (  # noqa: E402
    escrever_tabelas,
    exportar_melhores_excel,
)
from scripts.experimentos.apoio_orcamentos import (  # noqa: E402
    resumir_registros as resumir_registros,
)
from scripts.experimentos.apoio_orcamentos import (  # noqa: E402
    selecionar_melhores as selecionar_melhores,
)
from timetable.core.caminhos import caminho_projeto  # noqa: E402
from timetable.experiments.armazenamento import (  # noqa: E402
    area_preservada,
    area_teste,
    caminho_teste,
)
from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo  # noqa: E402
from timetable.experiments.brkga import assinatura_execucao  # noqa: E402
from timetable.experiments.catalogo import (  # noqa: E402
    caminho_output,
    registrar_tarefa,
    resolver_campanha,
)
from timetable.experiments.config_io import carregar_config_experimento  # noqa: E402
from timetable.experiments.iniciais import congelar_iniciais, resolver_inicial  # noqa: E402
from timetable.experiments.persistencia import escrever_atomico, serializar_json  # noqa: E402
from timetable.experiments.protocolo import congelar_protocolo_cli  # noqa: E402
from timetable.experiments.registros import consolidar_registros  # noqa: E402
from timetable.experiments.revisoes import raiz_dados, relancar  # noqa: E402
from timetable.experiments.runner import ExperimentConfig, run_instance  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos  # noqa: E402


def parametros_selecionados(path: Path, instancias: list[Path], sementes: list[int]) -> dict:
    """Admite o perfil UFES identificado, exclusivamente no treino e sem repetir a seleção."""
    dados = json.loads(path.read_bytes())
    if dados.get("tipo") != "configuracao_selecionada_ufes":
        raise ValueError("Use a configuração selecionada UFES identificada")
    protocolo = tomllib.loads((RAIZ / "config/ufes/protocolo.toml").read_text(encoding="utf-8"))
    if set(p.stem for p in instancias) - set(protocolo["treino"]):
        raise ValueError("O estudo do perfil selecionado admite somente o treino UFES")
    if set(sementes) & set(dados["sementes_alns"]):
        raise ValueError("Não repetir sementes usadas para selecionar a configuração")
    return dict(dados["parametros"])


def main(argv: list[str] | None = None) -> None:
    """Coordena o diagnóstico pareado de orçamentos usando as mesmas iniciais salvas."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instancias", nargs="+", required=True)
    parser.add_argument("--sementes", nargs="+", type=int, default=[42, 43, 44])
    parser.add_argument("--orcamentos", nargs="+", type=int, default=[740, 1500])
    parser.add_argument("--teto-s", type=float, default=3600)
    parser.add_argument("--config", type=Path,
                        default=RAIZ / "config" / "ufes" / "experimento.toml")
    parser.add_argument("--parametros-selecionados", type=Path,
                        help="JSON UFES selecionado pelo irace; admite somente o treino.")
    parser.add_argument("--conferir", action="store_true", help="Valida sem executar buscas.")
    parser.add_argument("--excel-melhores", action="store_true",
                        help="Exporta um Excel por instância: menor FO de todo o lote.")
    parser.add_argument("--exportar-zip", type=Path,
                        help="Arquiva o teste em ZIP novo, inclusive após interrupção.")
    parser.add_argument("--preservar", metavar="NOME",
                        help="Preserva uma campanha de sensibilidade; padrão reutiliza teste.")
    args = parser.parse_args(argv)
    execucao_id = str(uuid4())
    retorno = relancar(RAIZ, ["scripts/experimentos/avaliar_orcamentos.py",
                             *(argv if argv is not None else sys.argv[1:])],
                       preservar=bool(args.preservar))
    if retorno is not None:
        raise SystemExit(retorno)
    if args.preservar:
        from timetable.experiments.revisoes import conferir_entrada
        conferir_entrada(RAIZ, args.config)
        if args.parametros_selecionados:
            conferir_entrada(RAIZ, args.parametros_selecionados)
    if args.exportar_zip and args.preservar:
        parser.error("--exportar-zip atende testes exploratórios, sem --preservar")
    if args.exportar_zip and args.exportar_zip.exists() and not args.conferir:
        parser.error("ZIP já existe; escolha outro nome para preservar o resultado anterior")
    if any(i < 1 for i in args.orcamentos) or not math.isfinite(args.teto_s) or args.teto_s <= 0:
        parser.error("Orçamentos e teto devem ser positivos.")
    if (len(set(args.sementes)) != len(args.sementes)
            or len(set(args.orcamentos)) != len(args.orcamentos)
            or any(s < 1 for s in args.sementes)):
        parser.error("Use sementes positivas e não repita sementes ou orçamentos.")
    instancias = [caminho_projeto(p, raiz=RAIZ) for p in args.instancias]
    if len({p.stem for p in instancias}) != len(instancias):
        parser.error("As instâncias devem ter nomes únicos.")
    config = carregar_config_experimento(args.config)
    params = config["parametros"]["alns"]
    if args.parametros_selecionados:
        if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
            parser.error("Use a .venv Python 3.11.9 e PYTHONHASHSEED=0")
        params = parametros_selecionados(args.parametros_selecionados, instancias, args.sementes)
    dir_iniciais = Path(config["execucao"]["dir_construtivos"])
    if not dir_iniciais.is_absolute():
        dir_iniciais = RAIZ / dir_iniciais
    dir_iniciais = caminho_output(dir_iniciais)
    perfil_pesos = carregar_perfil_pesos(RAIZ / "config/ufes/pesos_soft.toml")
    hashes = {
        str(args.config.resolve()): sha256_arquivo(args.config),
        str(RAIZ / "config/ufes/pesos_soft.toml"): perfil_pesos["sha256"],
        str(Path(__file__).resolve()): sha256_arquivo(Path(__file__)),
        str(Path(__file__).with_name("apoio_orcamentos.py")):
            sha256_arquivo(Path(__file__).with_name("apoio_orcamentos.py")),
        str(RAIZ / "requirements-lock.txt"): sha256_arquivo(RAIZ / "requirements-lock.txt"),
    }
    if args.parametros_selecionados:
        hashes[str(args.parametros_selecionados.resolve())] = sha256_arquivo(
            args.parametros_selecionados)
        protocolo_path = RAIZ / "config/ufes/protocolo.toml"
        hashes[str(protocolo_path)] = sha256_arquivo(protocolo_path)
    iniciais = {}
    for path in instancias:
        inicial = dir_iniciais / path.stem / "melhor.json"
        fisico = resolver_inicial(inicial)
        ctx = montar_contexto(path, perfil_pesos=perfil_pesos)
        sol, origem = carregar_inicial(
            inicial, path, ctx, seed_esperada=config["execucao"]["seed_construcao"],
            manifesto_obrigatorio=True)
        av = ctx.avaliador.avaliar(sol)
        if not av.hard_ok:
            raise ValueError(f"Inicial não factível: {path.stem}")
        iniciais[path.stem] = {"arquivo": str(fisico), "sha256": sha256_arquivo(fisico),
                               "seed_construcao": origem["seed_construcao"], "fo": av.objetivo}
        hashes[str(path)] = sha256_arquivo(path)
        hashes[str(fisico)] = sha256_arquivo(fisico)
        manifesto = inicial.parent.parent / "manifesto.json"
        hashes[str(manifesto)] = sha256_arquivo(manifesto)
    tarefas = [
        {"id": f"{path.stem}:s{seed}:i{iters}", "instancia": path.stem,
         "seed_alns": seed, "iters": iters, "grupo": f"iters_{iters}"}
        for path in instancias for seed in args.sementes for iters in args.orcamentos
    ]
    print(f"{len(tarefas)} execuções sequenciais; orçamentos {args.orcamentos}; "
          f"sementes {args.sementes}; mesmas iniciais salvas.", flush=True)
    if args.conferir:
        for nome, ref in iniciais.items():
            print(f"{nome}: inicial factível; FO {ref['fo']}; SHA-256 {ref['sha256']}")
        print("Conferência concluída; nenhuma busca executada.")
        return
    assinatura = assinatura_execucao()
    area = (area_preservada(
        raiz_dados(), args.preservar, finalidade="sensibilidade", tarefas=tarefas,
        metadados={"estudo": "orcamentos", "parametros_base": params, "teto_s": args.teto_s,
                   "seed_construcao": config["execucao"]["seed_construcao"]},
    ) if args.preservar else area_teste(raiz_dados(), "orcamentos", finalidade="desempenho"))
    base_teste = caminho_teste(raiz_dados(), "orcamentos", finalidade="desempenho")
    try:
        executar_area(area, args, instancias, params, config, dir_iniciais, perfil_pesos,
                      iniciais, hashes, assinatura, execucao_id)
    except BaseException:
        parcial = base_teste / "falha/plano_orcamentos.json"
        if (args.exportar_zip and parcial.is_file()
                and json.loads(parcial.read_bytes()).get("execucao_id") == execucao_id):
            from scripts.manutencao.exportar_teste import exportar
            exportar(base_teste, args.exportar_zip, estado="falha")
            print(f"Evidência parcial arquivada: {args.exportar_zip.resolve()}", flush=True)
        raise
    final = (resolver_campanha(raiz_dados(), args.preservar) if args.preservar
             else base_teste / "atual")
    print(f"Avaliação de orçamentos: {final}")
    if args.exportar_zip:
        from scripts.manutencao.exportar_teste import exportar
        exportar(base_teste, args.exportar_zip)
        print(f"Evidências e tabelas arquivadas: {args.exportar_zip.resolve()}")
    print(f"Resumo: {final / 'resumo.csv'}")
    print(f"Diferença de FO negativa indica melhora: {final / 'comparacoes_pareadas.csv'}")
    if args.excel_melhores:
        print(f"Melhores por instância: {final / 'melhores_por_instancia.csv'}")
        print(f"Planilhas das melhores soluções: {final / 'excel'}")


def executar_area(
    area: AbstractContextManager[Path], args: argparse.Namespace, instancias: list[Path],
    params: dict, config: dict, dir_iniciais: Path, perfil_pesos: dict, iniciais: dict,
    hashes: dict[str, str], assinatura: str, execucao_id: str,
) -> None:
    with area as destino:
        escrever_atomico(destino / "plano_orcamentos.json", serializar_json({
            "tipo": "comparacao_orcamentos_ufes", "exploratorio": not bool(args.preservar),
            "execucao_id": execucao_id,
            "avaliacao_final": False, "parametros_base": params, "iniciais": iniciais,
            "instancias": [p.stem for p in instancias], "sementes": args.sementes,
            "orcamentos": args.orcamentos, "teto_s": args.teto_s, "hashes": hashes,
            "fontes_solver_sha256": assinatura, "python": platform.python_version(),
            "pythonhashseed": os.environ.get("PYTHONHASHSEED"), "maquina": platform.node(),
            "cronograma": "Recalculado para cada orçamento, mantendo razao_declinio",
            "parada_estagnacao": "max_iters_sem_melhoria = orçamento + 1, para cumprir o limite",
            "desvio": "Amostral, n-1; não definido para uma única semente",
            "pareamento": "Mesma instância, inicial e semente; FO_maior - FO_menor",
            "excel_melhores": args.excel_melhores,
            "selecao_excel": "Menor FO factível de todo o lote; empate: menor orçamento e semente",
        }))
        if args.preservar:
            congelar_protocolo_cli(destino, RAIZ, instancias)
            congelar_iniciais(
                {path: dir_iniciais / path.stem / "melhor.json" for path in instancias},
                destino / "construtivos", seed_esperada=config["execucao"]["seed_construcao"],
            )
            dir_iniciais = destino / "construtivos"
        completas = True
        for path in instancias:
            for seed in args.sementes:
                for iters in args.orcamentos:
                    parametros = {**params, "iters": iters,
                                  "max_iters_sem_melhoria": iters + 1,
                                  "tempo_max_s": args.teto_s}
                    resultado = run_instance(
                        caminho_instancia=path, run_id=f"s{seed}_i{iters}", args=args,
                        raiz=RAIZ, seed_utilizada=seed, construtivos_a_executar=[],
                        config=ExperimentConfig(
                            parametros_alns=parametros, dir_construtivos=str(dir_iniciais),
                            diretorio_resultados=str(destino / "resultados"),
                            inicial_sha256_esperado=iniciais[path.stem]["sha256"],
                            seed_construcao_esperada=config["execucao"]["seed_construcao"],
                            manifesto_iniciais_obrigatorio=True, perfil_pesos=perfil_pesos,
                        ),
                    )
                    avaliacao = resultado["depois"]["avaliacao"]
                    valida = (resultado["execucao_status"] == "concluida"
                              and resultado["orcamento"]["orcamento_completo"])
                    completas = completas and valida
                    escrever_tabelas(destino, [p.stem for p in instancias], args.sementes,
                                     args.orcamentos)
                    if args.preservar:
                        registrar_tarefa(
                            destino, f"{path.stem}:s{seed}:i{iters}",
                            estado=resultado["execucao_status"], valido=valida,
                            factivel=avaliacao["hard_ok"], fo=avaliacao["objetivo"],
                            componentes=avaliacao["soft_custos"],
                            orcamento=resultado["orcamento"], tempo_s=resultado["tempos_s"]["alns"],
                        )
                    if resultado["execucao_status"] == "interrompida":
                        raise SystemExit(130)
        consolidar_registros(destino / "resultados")
        if assinatura_execucao() != assinatura or any(
                sha256_arquivo(Path(p)) != h for p, h in hashes.items()):
            raise RuntimeError("Código, configuração ou entrada mudou durante o lote")
        if not completas and not args.preservar:
            raise RuntimeError("Teste de orçamento incompleto; última conclusão preservada.")
        if args.excel_melhores:
            resumo = json.loads((destino / "resumo.json").read_bytes())
            if not resumo["completo"]:
                raise RuntimeError("Excel das melhores exige matriz completa e factível.")
            exportar_melhores_excel(destino, [p.stem for p in instancias])
            if assinatura_execucao() != assinatura or any(
                    sha256_arquivo(Path(p)) != h for p, h in hashes.items()):
                raise RuntimeError("Código, configuração ou entrada mudou durante a exportação")


if __name__ == "__main__":
    main()
