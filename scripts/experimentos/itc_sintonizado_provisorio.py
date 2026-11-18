"""Executa somente o conjunto ITC sintonizado; resultados explicitamente provisórios."""

import argparse
import csv
import io
import json
import os
import platform
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from scripts.experimentos.itc_piloto_sintonia import assinatura_codigo  # noqa: E402
from scripts.manutencao.exportar_teste import exportar  # noqa: E402
from timetable.experiments.armazenamento import area_teste, caminho_teste  # noqa: E402
from timetable.experiments.itc import executar, ler_inicial  # noqa: E402
from timetable.experiments.itc_iniciais import preparar_inicial  # noqa: E402
from timetable.experiments.persistencia import (  # noqa: E402
    escrever_atomico,
    serializar_json,
    sha256_bytes,
)
from timetable.problems.itc2007.cb_ctt import ler_instancia  # noqa: E402
from timetable.solver.alns.itc2007.config import carregar  # noqa: E402
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao  # noqa: E402

NOMES = tuple(f"comp{i:02}" for i in (*range(1, 8), *range(15, 22)))
SEEDS = (31, 47)


def escrever_csv(path: Path, linhas: list[dict]) -> None:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(linhas[0]))
    writer.writeheader()
    writer.writerows(linhas)
    escrever_atomico(path, buffer.getvalue().encode("utf-8-sig"))


def main() -> None:
    """Executa o conjunto ITC selecionado mantendo explícito seu caráter provisório."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--conferir", action="store_true", help="Confere entradas sem executar buscas.")
    ap.add_argument("--preparar-iniciais", action="store_true",
                    help="Prepara novas iniciais em depósito separado, sem alterar as antigas.")
    args = ap.parse_args()
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        ap.error("Use a .venv Python 3.11.9 e PYTHONHASHSEED=0.")
    if os.environ.get("TIMETABLE_REPOSITORIO") or os.environ.get("TIMETABLE_CODIGO_JSON"):
        ap.error("Execute no checkout local, sem variáveis de campanha preservada.")
    config_path = RAIZ / "config/itc2007/cb_ctt/piloto_sintonizado.toml"
    _, params = carregar(config_path)
    if params.iters != 360 or params.criterio_parada != "iteracoes":
        ap.error("Este piloto exige a configuração sintonizada com 360 iterações.")
    manifesto_antigo = RAIZ / "outputs/itc/solucoes_construtivas/testes/atual/manifesto.json"
    manifesto = ({"iniciais": {}} if args.preparar_iniciais
                 else json.loads(manifesto_antigo.read_bytes()))
    existentes = {}
    for nome in NOMES:
        instancia = RAIZ / f"data/instances/itc2007/cb_ctt/{nome}.ctt"
        if not instancia.is_file():
            raise FileNotFoundError(instancia)
        ler_instancia(instancia)
        if nome in manifesto["iniciais"]:
            existentes[nome] = ler_inicial(manifesto_antigo, instancia, 42)[1]
    if not args.preparar_iniciais and len(existentes) != len(NOMES):
        ap.error("Faltam iniciais. Use --preparar-iniciais para preparar o conjunto explicitamente.")
    print(f"14 instâncias; 2 sementes; 360 iterações; {len(existentes)} iniciais reutilizadas.",
          flush=True)
    if args.conferir:
        print("Conferência concluída; nenhuma busca executada.")
        return
    assinatura = assinatura_codigo()
    codigo = {"tipo": "checkout_descartavel", "raiz": str(RAIZ), "fontes_sha256": assinatura}
    destino = RAIZ / "outputs/acervo/itc/derivados" / (
        "alns_sintonizado_provisorio_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    destino.mkdir(parents=True, exist_ok=False)
    base = caminho_teste(RAIZ, "piloto_sintonizado_provisorio", problema="itc",
                         algoritmo="alns", finalidade="diagnostico")
    if (base / "atual").is_dir():
        exportar(base, destino / "diagnostico_anterior.zip")
    linhas = []
    try:
        with area_teste(RAIZ, "piloto_sintonizado_provisorio", problema="itc",
                        algoritmo="alns", finalidade="diagnostico") as pasta:
            deposito = destino / "deposito"
            referencias = {}
            for nome in NOMES:
                instancia = RAIZ / f"data/instances/itc2007/cb_ctt/{nome}.ctt"
                if nome in existentes:
                    ref = existentes[nome]
                    # Copia somente o objeto de dados, preservando exatamente seus bytes e hash.
                    dados = (RAIZ / ref["origem"]).read_bytes()
                    if sha256_bytes(dados) != ref["sha256"]:
                        raise ValueError(f"Inicial alterada durante a preparação: {nome}")
                    escrever_atomico(deposito / "objetos" / f"{ref['sha256']}.json", dados)
                    ref = {"id": ref["id"], "sha256": ref["sha256"]}
                else:
                    ref, _ = preparar_inicial(instancia, deposito, seed=42,
                                               parametros=ParametrosConstrucao(), codigo=codigo)
                referencias[nome] = {**ref, "deposito": deposito.relative_to(RAIZ).as_posix(),
                                     "base_deposito": "repositorio",
                                     "seed_construcao": 42}
                print(f"Inicial pronta: {nome}", flush=True)
            iniciais = pasta / "iniciais.json"
            escrever_atomico(iniciais, serializar_json(
                {"problema": "itc2007_cbctt", "iniciais": referencias}))
            escrever_atomico(pasta / "config_sintonizado.toml", config_path.read_bytes())
            escrever_atomico(pasta / "manifesto.json", serializar_json({
                "tipo": "piloto_exploratorio_provisorio", "avaliacao_final_certificada": False,
                "instancias": NOMES, "seeds_alns": SEEDS, "seed_construcao": 42,
                "iters": 360, "codigo": codigo,
                "novas_iniciais": args.preparar_iniciais,
                "commit_referencia": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip(),
                "script_sha256": sha256_bytes(Path(__file__).read_bytes()),
                "config_sha256": sha256_bytes(config_path.read_bytes()),
            }))
            for nome in NOMES:
                for seed in SEEDS:
                    r = executar(RAIZ / f"data/instances/itc2007/cb_ctt/{nome}.ctt", iniciais,
                                 seed=seed, seed_construcao=42, parametros=params, codigo=codigo,
                                 destino=pasta / "resultados", run_id=f"provisorio_seed{seed}",
                                 protocolo={"etapa": "piloto_exploratorio_provisorio"})
                    if (not r["orcamento"]["orcamento_completo"]
                            or not r["depois"]["avaliacao"]["hard_ok"]):
                        raise RuntimeError(f"Execução incompleta ou infactível: {nome}/{seed}")
                    fo = r["depois"]["avaliacao"]["objetivo"]
                    linhas.append({"instancia": nome, "seed": seed, "fo": fo})
                    escrever_csv(pasta / "execucoes.csv", linhas)
                    print(f"{nome}, seed {seed}: FO={fo}", flush=True)
            medias = []
            for nome in NOMES:
                valores = [r["fo"] for r in linhas if r["instancia"] == nome]
                medias.append({"instancia": nome, "fo_seed31": valores[0],
                               "fo_seed47": valores[1], "fo_media": statistics.mean(valores),
                               "classificacao": "provisorio"})
            if assinatura_codigo() != assinatura:
                raise RuntimeError("Código ou configuração mudou durante o piloto.")
            escrever_csv(pasta / "fo_sintonizado_media.csv", medias)
    except BaseException:
        if (base / "falha").is_dir():
            exportar(base, destino / "execucao_incompleta.zip", estado="falha")
        print(f"Saída parcial: {destino}", flush=True)
        raise
    exportar(base, destino / "evidencias.zip")
    escrever_atomico(destino / "fo_sintonizado_media.csv",
                    (base / "atual/fo_sintonizado_media.csv").read_bytes())
    print(f"CSV para a tabela: {destino / 'fo_sintonizado_media.csv'}", flush=True)
    print(f"Evidências: {destino / 'evidencias.zip'}", flush=True)


if __name__ == "__main__":
    main()
