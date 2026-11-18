"""Registra e compara controles da migração sem alterar acervos científicos.

Executar via teste_rapido.py com --saida {saida}; --referencia compara com um
registro anterior. O controle institucional é uma autocomparação, sem busca.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from timetable.experiments.artefatos import (  # noqa: E402
    assinatura_modelo,
    escrever_json,
    estado_solucao,
)
from timetable.experiments.construcao import preparar_construtivos  # noqa: E402
from timetable.experiments.entradas import resolver_instancia_ufes  # noqa: E402
from timetable.experiments.runner import ExperimentConfig, run_instance  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.problems.ufes.referencia_institucional import (  # noqa: E402
    construir_solucao_referencia,
    montar_relatorio,
)
from timetable.visualization.comparacao_excel import gerar_comparacao_excel  # noqa: E402


def arquivo(rel: str) -> Path:
    """Aceita a árvore original e, após a migração, seus caminhos equivalentes."""
    try:
        from timetable.core.caminhos import caminho_projeto
    except ImportError:
        return ROOT / rel
    from timetable.experiments.catalogo import caminho_output

    return caminho_output(caminho_projeto(rel))


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def controles(saida: Path) -> dict:
    assert platform.python_version() == "3.11.9"
    assert os.environ.get("PYTHONHASHSEED") == "0"
    saida.mkdir(parents=True, exist_ok=True)
    base = json.loads(arquivo("tests/fixtures/regressao_toy_740/referencia.json").read_bytes())
    iniciais = arquivo("outputs/campanhas/iniciais_producao_20260909/construtivos")
    resultado = {"modelo_sha256": assinatura_modelo(), "python": platform.python_version(),
                 "pythonhashseed": "0", "execucoes": {}, "tempos": {}}
    for nome in ("toy_UFES", "ALG_20232", "VIX_20232", "ALG_20241", "VIX_20241"):
        params = dict(base["parametros_alns"])
        iters = 740 if nome == "toy_UFES" else 40
        params.update(iters=iters, max_iters_sem_melhoria=iters + 1, tempo_max_s=2400)
        inicial = iniciais / nome / "melhor.json"
        instancia = resolver_instancia_ufes(
            arquivo(f"data/instances/{nome}." + ("ctt" if nome == "toy_UFES" else "txt")),
            json.loads(inicial.read_bytes())["instancia_sha256"],
        )
        registro = run_instance(
            caminho_instancia=instancia,
            run_id="controle_migracao", args=argparse.Namespace(), raiz=saida,
            seed_utilizada=42, construtivos_a_executar=[],
            config=ExperimentConfig(parametros_alns=params,
                                    solucao_inicial=str(inicial),
                                    seed_construcao_esperada=42, manifesto_iniciais_obrigatorio=True),
        )
        registro = json.loads(json.dumps(registro))
        assert registro["orcamento"]["iteracoes_executadas"] == iters
        assert registro["depois"]["avaliacao"]["hard_ok"]
        resultado["execucoes"][nome] = {
            "antes": registro["antes"], "depois": registro["depois"],
            "trajetoria": registro["alns"]["trajetoria"], "orcamento": registro["orcamento"],
            "comparacao": registro["comparacao"], "seed_alns": registro["seed_alns"],
        }
        resultado["tempos"][nome] = registro["tempos_s"]
        if nome == "toy_UFES":
            assert registro["depois"] == base["depois"]
            assert registro["alns"]["trajetoria"] == base["alns"]["trajetoria"]
    toy = arquivo("data/instances/toy_UFES.ctt")
    construida = preparar_construtivos(montar_contexto(toy), toy, saida / "construcao_toy.json")
    resultado["construcao"] = {
        "melhor": construida["melhor"], "escolhido": construida["construtivo_escolhido"],
        "resultados": {n: {k: v for k, v in r.items() if k != "tempo_s"}
                       for n, r in construida["resultados_construtivos"].items()},
    }
    instancia = arquivo("data/instances/VIX_20262.txt")
    referencia = arquivo("data/pacotes_instancias/VIX_20262/referencia_ufes.csv")
    ctx = montar_contexto(instancia)
    sol, _ = construir_solucao_referencia(referencia, ctx)
    controle = saida / "controle_institucional_sem_busca.json"
    escrever_json(controle, {
        "run_id": "CONTROLE_INSTITUCIONAL_SEM_BUSCA", "seed_alns": 0, "pythonhashseed": "0",
        "construcao": {"modelo_sha256": assinatura_modelo()}, "instancia_sha256": sha(instancia),
        "configuracao": {"pesos_soft": ctx.pesos_soft}, "depois": estado_solucao(sol, ctx),
    })
    relatorio = montar_relatorio(instancia=instancia, referencia=referencia,
                                resultado_alns=controle, ctx=ctx)
    escrever_json(saida / "institucional.json", relatorio)
    gerar_comparacao_excel(relatorio, saida / "institucional.xlsx")
    resultado["institucional"] = {k: v for k, v in relatorio.items() if k != "metadados"}
    return resultado


def main() -> int:
    """Registra ou compara controles da migração sem modificar acervos científicos."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", required=True, type=Path)
    parser.add_argument("--referencia", type=Path)
    args = parser.parse_args()
    resultado = json.loads(json.dumps(controles(args.saida)))
    if args.referencia:
        anterior = json.loads((args.referencia / "controle.json").read_bytes())
        for campo in ("execucoes", "construcao", "institucional", "python", "pythonhashseed"):
            assert resultado[campo] == anterior[campo], f"Controle divergente: {campo}"
        protegidos = json.loads((args.referencia / "protegidos.json").read_bytes())
        for rel, esperado in protegidos.items():
            assert sha(arquivo(rel)) == esperado, f"Arquivo protegido alterado: {rel}"
        resultado["igual_referencia"] = True
        resultado["arquivos_protegidos_conferidos"] = len(protegidos)
    else:
        pastas = ("data", "outputs/ufes", "outputs/itc",
                  "outputs/acervo/ufes/derivados", "tests/fixtures")
        arquivos = {p for pasta in pastas for p in (ROOT / pasta).rglob("*")
                    if p.is_file() and "__pycache__" not in p.parts}
        arquivos.add(arquivo("config/pesos_soft.toml"))
        # READMEs ativos podem mudar na reorganização; dados e acervos permanecem íntegros.
        arquivos = {p for p in arquivos if not (p.is_relative_to(ROOT / "data") and p.suffix == ".md")}
        escrever_json(args.saida / "protegidos.json", {
            p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(arquivos)
        })
    escrever_json(args.saida / "controle.json", resultado)
    print(json.dumps({"igual_referencia": resultado.get("igual_referencia"),
                      "FOs": {n: r["depois"]["avaliacao"]["objetivo"]
                              for n, r in resultado["execucoes"].items()},
                      "institucional": resultado["institucional"]["resumo"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
