"""Piloto descartável de orçamento, apenas no treino, sem iniciar irace."""

import argparse
import copy
import json
import math
import os
import platform
import sys
import time
from pathlib import Path

from timetable.experiments.brkga import assinatura_execucao
from timetable.experiments.persistencia import sha256_bytes
from timetable.experiments.registros import ler_registro, listar_registros

from .adaptadores import executar, observacao
from .analise import eventos, salvar_csv
from .campanha import gravar
from .dados import modelo
from .protocolo import ambiente

RAIZ = Path(__file__).resolve().parents[3]


def plano_piloto(
    problema: str, tempo: float, sementes: list[int], instancias: list[str] | None = None
) -> dict:
    p = modelo(problema, "alns")
    if not math.isfinite(tempo) or tempo <= 0:
        raise ValueError("Tempo total deve ser positivo e finito")
    if not sementes or len(set(sementes)) != len(sementes) or any(s < 1 for s in sementes):
        raise ValueError("Use sementes positivas únicas")
    nomes = instancias if instancias is not None else p["particoes"]["treino"]
    if not nomes or len(set(nomes)) != len(nomes) or set(nomes) - set(p["particoes"]["treino"]):
        raise ValueError("Piloto aceita somente instâncias únicas do treino")
    p.update(instancias=nomes, sementes=sementes, tempo_total_s=tempo, parallel=1)
    return p


def conferir(p: dict) -> dict:
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Exige Python 3.11.9 e PYTHONHASHSEED=0")
    if os.environ.get("TIMETABLE_CODIGO_JSON"):
        raise ValueError("Piloto descartável deve usar o checkout, sem ambiente de campanha")
    if Path(os.environ.get("TIMETABLE_REPOSITORIO", RAIZ)).resolve() != RAIZ.resolve():
        raise ValueError("Código e dados do piloto devem pertencer à mesma pasta de trabalho")
    import matplotlib  # noqa: F401

    for nome in p["instancias"]:
        arq = RAIZ / p["entradas"][nome]["arquivo"]
        if not arq.is_file():
            raise FileNotFoundError(arq)
    n = len(p["instancias"]) * len(p["sementes"]) * 2
    return {
        "raiz": str(RAIZ),
        "python": sys.executable,
        "ambiente": ambiente(),
        "tipo": "diagnostico_descartavel",
        "problema": p["problema"],
        "instancias_treino": p["instancias"],
        "sementes": p["sementes"],
        "execucoes": n,
        "tempo_total_por_execucao_s": p["tempo_total_s"],
        "minutos_nominais_buscas": n * p["tempo_total_s"] / 60,
        "aviso": "Acrescentar preparação das iniciais e persistência; não é prazo garantido.",
    }


def preparar_iniciais(p: dict, pasta: Path, codigo: dict) -> tuple[dict, dict]:
    entradas = copy.deepcopy(p["entradas"])
    custos = {}
    if p["problema"] == "ufes":
        from timetable.experiments.construcao import preparar_construtivos
        from timetable.experiments.iniciais import registrar_manifesto
        from timetable.problems.ufes.contexto import montar_contexto

        base = pasta / "iniciais_ufes"
        for nome in p["instancias"]:
            arq = RAIZ / entradas[nome]["arquivo"]
            print(f"Preparando inicial UFES de diagnóstico: {nome}", flush=True)
            inicial = base / nome / "melhor.json"
            payload = preparar_construtivos(
                montar_contexto(arq), arq, inicial, seed=42, exclusivo=True
            )
            if not payload["melhor"]["avaliacao"]["hard_ok"]:
                raise ValueError(f"Construção UFES incompleta: {nome}; consultar inicial salva")
            custos[nome] = sum(r["tempo_s"] for r in payload["resultados_construtivos"].values())
            entradas[nome].update(
                inicial=inicial.relative_to(RAIZ).as_posix(),
                seed_construcao=42,
                maquina_construcao=platform.node(),
            )
        registrar_manifesto(base)
    else:
        from timetable.experiments.itc_iniciais import preparar_inicial
        from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

        base = pasta / "iniciais_itc"
        manifesto = base / "manifesto.json"
        referencias = {}
        for nome in p["instancias"]:
            print(f"Preparando inicial ITC de diagnóstico: {nome}", flush=True)
            ref, payload = preparar_inicial(
                RAIZ / entradas[nome]["arquivo"],
                base / "deposito",
                seed=42,
                parametros=ParametrosConstrucao(),
                codigo=codigo,
            )
            referencias[nome] = {**ref, "base_deposito": "manifesto", "deposito": "deposito"}
            custos[nome] = payload["construcao"]["tempo_s"]
            entradas[nome].update(
                manifesto=manifesto.relative_to(RAIZ).as_posix(),
                seed_construcao=42,
                maquina_construcao=platform.node(),
            )
        gravar(manifesto, {"problema": p["problema"], "iniciais": referencias})
    return entradas, custos


def executar_piloto(p: dict, pasta: Path) -> dict:
    """O gerenciador teste_rapido fornece e publica a área descartável."""
    pasta = pasta.resolve()
    if not pasta.is_relative_to((RAIZ / ".tmp/testes").resolve()):
        raise ValueError("Execute pelo gerenciador teste_rapido, em .tmp/testes")
    info = conferir(p)
    assinatura = assinatura_execucao()
    fontes = {
        p["entradas"][n]["arquivo"]: sha256_bytes((RAIZ / p["entradas"][n]["arquivo"]).read_bytes())
        for n in p["instancias"]
    }
    if p["problema"] == "ufes":
        fontes["config/ufes/pesos_soft.toml"] = sha256_bytes(
            (RAIZ / "config/ufes/pesos_soft.toml").read_bytes()
        )
    codigo = {"tipo": "checkout_descartavel", "fontes_sha256": assinatura}
    gravar(
        pasta / "plano_piloto.json",
        {
            **info,
            "plano": p,
            "codigo": codigo,
            "entradas_sha256": fontes,
            "limite": "Medição preliminar; repetir na revisão científica antes de publicar.",
        },
    )
    inicio = time.perf_counter()
    entradas, custos = preparar_iniciais(p, pasta, codigo)
    gravar(
        pasta / "construcao.json",
        {
            "tempos_s": custos,
            "seed_construcao": 42,
            "maquina": platform.node(),
        },
    )
    for nome, custo in custos.items():
        if custo >= p["tempo_total_s"]:
            raise ValueError(
                f"Construção de {nome} consumiu {custo:.1f}s; "
                "aumente -TempoTotalS para haver tempo de busca."
            )
    linhas, pontos, registros = [], [], []
    total = info["execucoes"]
    for i_seed, seed in enumerate(p["sementes"]):
        for i_nome, nome in enumerate(p["instancias"]):
            metodos = ("alns", "brkga") if (i_seed + i_nome) % 2 == 0 else ("brkga", "alns")
            for metodo in metodos:
                atual = copy.deepcopy(p)
                atual.update(metodo=metodo, entradas=entradas)
                atual["configuracoes"] = modelo(p["problema"], metodo)["configuracoes"]
                cfg = atual["configuracoes"][0]
                tarefa = {"id": f"{nome}_{metodo}_s{seed}", "instancia": nome, "seed": seed}
                print(f"{len(linhas) + 1}/{total} {nome} {metodo} seed={seed}", flush=True)
                destino = pasta / "resultados" / metodo / nome / f"s{seed}"
                executar(atual, tarefa, cfg, codigo=codigo, destino=destino)
                paths = listar_registros(destino)
                if len(paths) != 1:
                    raise ValueError("Execução não produziu um registro canônico")
                r = ler_registro(paths[0])
                obs = observacao(r)
                conta, orc = r["contabilidade"], r["orcamento"]
                historico = eventos(r)
                linha = {
                    "instancia": nome,
                    "metodo": metodo,
                    "seed": seed,
                    "factivel": obs["factivel"],
                    "fo": obs["fo"],
                    "tempo_real_s": obs["tempo"],
                    "construcao_creditada_s": conta["construcao_creditada_s"],
                    "preparacao_s": conta["preparacao_s"],
                    "limite_busca_s": conta["limite_busca_s"],
                    "passos": orc.get(
                        "geracoes_completas",
                        orc.get("iteracoes_executadas", orc.get("iters_executadas")),
                    ),
                    "unidade": "iteracoes" if metodo == "alns" else "geracoes",
                    "avaliacoes": orc.get("avaliacoes"),
                    "populacao_inicial_avaliada": orc.get("populacao_inicial_avaliada"),
                    "ultima_melhoria_s": historico[-1][0] if historico else None,
                }
                for fracao in (0.25, 0.5, 1.0):
                    valores = [fo for t, fo, _ in historico if t <= p["tempo_total_s"] * fracao]
                    linha[f"fo_em_{int(100 * fracao)}pct"] = min(valores) if valores else None
                linhas.append(linha)
                registros.append(
                    {
                        "arquivo": paths[0].relative_to(pasta).as_posix(),
                        "componentes": obs["componentes"],
                    }
                )
                pontos.extend(
                    {
                        "instancia": nome,
                        "metodo": metodo,
                        "seed": seed,
                        "tempo_total_s": t,
                        "fo": fo,
                        "passo": passo,
                        "unidade": linha["unidade"],
                    }
                    for t, fo, passo in historico
                )
                salvar_csv(pasta / "medicoes.csv", linhas)
                salvar_csv(pasta / "eventos_melhoria.csv", pontos)
    if assinatura_execucao() != assinatura or any(
        sha256_bytes((RAIZ / n).read_bytes()) != sha for n, sha in fontes.items()
    ):
        raise ValueError("Código ou entradas mudaram durante o piloto")
    resumo = {
        **info,
        "duracao_real_s": time.perf_counter() - inicio,
        "construcao_s": custos,
        "medicoes": linhas,
        "registros": registros,
        "limitacoes": [
            "Piloto descartável: não é sintonia nem comparação científica final.",
            "Uma semente mede custo inicial; não estima estabilidade estatística.",
            "Marcos de tempo são prefixos da mesma execução, não repetições independentes.",
            "Iniciais novas exclusivas do diagnóstico; produção permanece intacta.",
        ],
    }
    gravar(pasta / "resumo.json", resumo)
    return resumo


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=["conferir", "executar", "resumir"])
    ap.add_argument("--problema", choices=["ufes", "itc2007_cbctt"], required=True)
    ap.add_argument("--tempo-total-s", type=float, default=60)
    ap.add_argument("--sementes", type=int, nargs="+", default=[101])
    ap.add_argument("--instancias", nargs="+")
    ap.add_argument("--saida", type=Path)
    args = ap.parse_args()
    if args.etapa == "resumir":
        if args.saida is None:
            ap.error("resumir exige --saida")
        r = json.loads((args.saida / "resumo.json").read_bytes())
        print(f'Problema: {r["problema"]}; duração real: {r["duracao_real_s"] / 60:.1f} min')
        for linha in r["medicoes"]:
            print(
                f'{linha["instancia"]} {linha["metodo"]} seed={linha["seed"]}: '
                f'FO={linha["fo"]}; factível={linha["factivel"]}; '
                f'{linha["passos"]} {linha["unidade"]}; '
                f'tempo={linha["tempo_real_s"]:.1f}s'
            )
        print(f"Arquivos: {args.saida.resolve()}")
        return 0
    p = plano_piloto(args.problema, args.tempo_total_s, args.sementes, args.instancias)
    if args.etapa == "conferir":
        print(json.dumps(conferir(p), ensure_ascii=False, indent=2))
    else:
        if args.saida is None:
            ap.error("executar exige --saida do gerenciador de testes")
        r = executar_piloto(p, args.saida)
        print(
            f'Piloto concluído: {len(r["medicoes"])} execuções. Consulte resumo.json e medicoes.csv.'
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
