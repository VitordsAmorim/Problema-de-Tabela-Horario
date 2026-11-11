"""Sensibilidade da compactação curricular: grade UFES x execuções do ALNS.

Somente leitura: não altera instâncias, avaliador, campanhas nem a FO oficial. Cada solução é
avaliada pelo avaliador do projeto e a compactação curricular é recontada de cinco formas:

  oficial    soma sobre todos os perfis (phi_4 atual, semântica do ITC-2007);
  media      perfis de expansão (turmas paralelas) com peso 1/|P_b| por período-base b;
  uma_vez    nos perfis de expansão, cada aula isolada conta uma vez por período-base;
  sem_artef  oficial sem os perfis de partição por conflito e sem os grupos de optativas;
  combinada  media + sem_artef.

As demais parcelas da FO não mudam; a FO de cada variante é a oficial menos o peso da
compactação vezes a diferença de aulas isoladas. Também conta pares de disciplinas de grupos
diferentes (partição e optativas) que ocorrem no mesmo horário.

Uso, da raiz do repositório, depois que a campanha terminar:
    python outputs/ufes/referencia_ufes/sensibilidade_compactacao.py --campanha ufes_20_sementes_180s_20261109

Saídas em resultados/: sensibilidade_<campanha>.csv (uma linha por solução) e
sensibilidade_<campanha>_resumo.csv (por instância: UFES, ALNS e razão por variante).
"""

from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import importlib.util
import itertools
import json
import re
import statistics
import sys
from pathlib import Path, PureWindowsPath

PASTA = Path(__file__).resolve().parent
ROOT = PASTA.parents[2]
sys.path.insert(0, str(ROOT))

from timetable.experiments.artefatos import restaurar_solucao  # noqa: E402
from timetable.experiments.registros import ler_registro, listar_registros  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402

INSTANCIAS = ("VIX_20251", "VIX_20252", "VIX_20261", "VIX_20262")
VARIANTES = ("oficial", "media", "uma_vez", "sem_artef", "combinada")
PADRAO = re.compile(r"^(CC|EC)_(\d+|OPT)([A-Z]?)$")


def disciplina(curso: str) -> str:
    return curso.split("_T")[0]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def classificar(ctx) -> tuple[dict, dict]:
    """Agrupa perfis por período-base e classifica o tipo de cada base."""
    bases: dict[str, dict[str, set[str]]] = collections.defaultdict(dict)
    for nome, cur in ctx.problema.curriculos.items():
        m = PADRAO.match(nome)
        base = f"{m[1]}_{m[2]}" if m else nome
        bases[base][nome] = set(cur.codigos_cursos)
    tipos = {}
    for base, perfis in bases.items():
        conjuntos = list(perfis.values())
        disjuntos = all(not (a & b) for a, b in itertools.combinations(conjuntos, 2))
        varias = len({disciplina(c) for s in conjuntos for c in s}) > 1
        if base.endswith("OPT"):
            tipos[base] = "optativas"
        elif len(perfis) == 1:
            tipos[base] = "regular"
        elif disjuntos and varias:
            tipos[base] = "particao"
        else:
            tipos[base] = "expansao"
    return bases, tipos


def medir(sol, aval, ctx, bases, tipos) -> dict:
    """Aulas isoladas por variante e sobreposições entre grupos."""
    det = aval.soft_detalhes["compactacao_curriculo"]["por_curriculo"]
    horarios = collections.defaultdict(set)
    for id_aula, al in sol.alocacoes.items():
        horarios[id_aula.split("#")[0]].add((al.periodo.dia, al.periodo.horario))

    def isoladas(perfil: str, cursos: set[str]) -> set[tuple[str, int, int]]:
        saida = set()
        for dia, info in det.get(perfil, {"por_dia": {}})["por_dia"].items():
            for h in info["isoladas"]:
                dono = [c for c in cursos if (int(dia), h) in horarios[c]]
                saida.add((dono[0], int(dia), h))
        return saida

    r = collections.Counter()
    for base, perfis in bases.items():
        iso = {q: isoladas(q, cs) for q, cs in perfis.items()}
        soma = sum(len(v) for v in iso.values())
        tipo = tipos[base]
        r[f"isoladas_{tipo}"] += soma
        r["oficial"] += soma
        if tipo == "expansao":
            media = statistics.mean(len(v) for v in iso.values())
            uma = len(set().union(*iso.values()))
        else:
            media = uma = soma
        r["media"] += media
        r["uma_vez"] += uma
        artefato = tipo in ("particao", "optativas")
        r["sem_artef"] += 0 if artefato else soma
        r["combinada"] += 0 if artefato else media
        if tipo in ("particao", "optativas") and len(perfis) > 1:
            nomes = list(perfis)
            for i, j in itertools.combinations(range(len(nomes)), 2):
                for a in perfis[nomes[i]]:
                    for b in perfis[nomes[j]]:
                        if a != b and horarios[a] & horarios[b]:
                            r[f"sobrepostos_{tipo}"] += 1
    return r


def linha(origem: str, inst: str, id_: str, aval, med: dict, peso: float) -> dict:
    out = {"origem": origem, "instancia": inst, "solucao": id_, "factivel": aval.hard_ok,
           "fo_oficial": aval.objetivo}
    for v in VARIANTES[1:]:
        out[f"fo_{v}"] = aval.objetivo - peso * (med["oficial"] - med[v])
    for v in VARIANTES:
        out[f"isoladas_{v}"] = med[v]
    for t in ("regular", "expansao", "particao", "optativas"):
        out[f"isoladas_tipo_{t}"] = med.get(f"isoladas_{t}", 0)
    out["sobrepostos_particao"] = med.get("sobrepostos_particao", 0)
    out["sobrepostos_optativas"] = med.get("sobrepostos_optativas", 0)
    return out


def escrever(path: Path, linhas: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as arq:
        w = csv.DictWriter(arq, fieldnames=list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--campanha", default="ufes_20_sementes_180s_20261109",
                    help="nome em outputs/ufes/alns/campanhas/")
    ap.add_argument("--dir-instancias", type=Path, default=ROOT / "data/instances/ufes",
                    help="instâncias com os bytes usados pela campanha (versões antigas)")
    ap.add_argument("--mesmo-em-andamento", action="store_true",
                    help="permite ler uma campanha em execução (disputa CPU com o ALNS)")
    args = ap.parse_args()

    pasta = ROOT / "outputs/ufes/alns/campanhas" / args.campanha
    estado = json.loads((pasta / "estado.json").read_text(encoding="utf-8")).get("estado")
    if estado == "em_andamento" and not args.mesmo_em_andamento:
        print(f"Campanha {args.campanha} em andamento: rode ao final para não disputar CPU "
              "com o ALNS, ou use --mesmo-em-andamento.")
        return 2

    spec = importlib.util.spec_from_file_location("fo_ufes", PASTA / "calcular_fo_ufes.py")
    fo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fo)

    registros = collections.defaultdict(list)
    for path in listar_registros(pasta / "resultados"):
        r = ler_registro(path)
        nome = PureWindowsPath(r.get("instancia", "")).stem
        if (r.get("tipo") == "execucao_alns" and r.get("execucao_status") == "concluida"
                and r.get("orcamento", {}).get("orcamento_completo", True) and nome in INSTANCIAS):
            registros[nome].append(r)

    por_solucao, resumo = [], []
    for inst in INSTANCIAS:
        # Grade UFES: sempre na versão atual da instância.
        ctx = montar_contexto(ROOT / f"data/instances/ufes/{inst}.txt")
        bases, tipos = classificar(ctx)
        peso = float(ctx.pesos_soft["compactacao_curriculo"])
        sol = fo.montar_solucao(fo.ler_txt(PASTA / "solucoes" / f"{inst}.txt"), ctx)
        aval = ctx.avaliador.avaliar(sol)
        ufes = linha("UFES", inst, "grade_publicada", aval, medir(sol, aval, ctx, bases, tipos), peso)
        por_solucao.append(ufes)

        # ALNS: instância com os bytes registrados na execução.
        arquivo = args.dir_instancias / f"{inst}.txt"
        ctx_a = montar_contexto(arquivo)
        if classificar(ctx_a) != (bases, tipos):
            raise ValueError(f"{inst}: currículos da campanha diferem da versão atual")
        hash_a = sha256(arquivo)
        alns, ignoradas, divergentes = [], 0, 0
        for r in sorted(registros[inst], key=lambda x: x.get("seed_alns", 0)):
            if r.get("instancia_sha256") != hash_a:
                ignoradas += 1
                continue
            s = restaurar_solucao(r["depois"]["solucao"], ctx_a)
            a = ctx_a.avaliador.avaliar(s)
            divergentes += a.objetivo != r["depois"]["avaliacao"]["objetivo"]
            alns.append(linha("ALNS", inst, r["run_id"], a, medir(s, a, ctx_a, bases, tipos), peso))
        por_solucao.extend(alns)
        if ignoradas or divergentes:
            print(f"{inst}: {ignoradas} execuções com outra versão da instância ignoradas; "
                  f"{divergentes} com FO recalculada diferente da registrada")

        for v in VARIANTES:
            chave = f"fo_{v}"
            valores = [x[chave] for x in alns]
            item = {"instancia": inst, "variante": v, "fo_ufes": ufes[chave], "alns_n": len(valores)}
            if valores:
                media = statistics.mean(valores)
                item.update({
                    "alns_media": round(media, 2),
                    "alns_dp": round(statistics.stdev(valores), 2) if len(valores) > 1 else "",
                    "alns_min": min(valores), "alns_max": max(valores),
                    "razao_ufes_alns": round(ufes[chave] / media, 3) if media else "",
                    "reducao_pct": round(100 * (1 - media / ufes[chave]), 1) if ufes[chave] else "",
                    "alns_melhor_que_ufes": f"{sum(x < ufes[chave] for x in valores)}/{len(valores)}",
                })
            resumo.append(item)
        print(f"{inst}: UFES {ufes['fo_oficial']:.0f} | ALNS n={len(alns)}")

    destino = PASTA / "resultados"
    escrever(destino / f"sensibilidade_{args.campanha}.csv", por_solucao)
    escrever(destino / f"sensibilidade_{args.campanha}_resumo.csv", resumo)
    print(f"Gravado em {destino.relative_to(ROOT).as_posix()}/sensibilidade_{args.campanha}*.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
