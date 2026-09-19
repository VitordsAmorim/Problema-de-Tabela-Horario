"""Le o piloto de horizonte (740/1480/2960) e responde: o orcamento esta apertando?

REESCRITO EM 2026-09-18 para o layout novo de outputs/. Duas mudancas obrigaram:

  1. Os registros nao ficam mais em outputs/results/execucoes. Cada campanha do
     avaliar_orcamentos.py guarda os seus em <campanha>/resultados/<instancia>/
     s<semente>_i<orcamento>.json, e depois do consolidar_registros esses JSON
     sao PONTEIROS para registros.jsonl.gz. Ler com json.loads devolve o
     ponteiro, nao o registro: usa-se timetable.experiments.registros.ler_registro.

  2. O perfil compacto DESCARTA alns.trajetoria. A iteracao da ultima melhoria
     nao sai mais da serie fo_best_global. Sai de alns.eventos_melhoria, que o
     gravador calcula ANTES do descarte e conserva nos dois perfis: uma entrada
     por vez que a incumbente melhorou, com a iteracao.

Uso:
    python tmp/exploratorio_20260917/ler_piloto_orcamento.py piloto_orc_c110_g1 ... g5
    python tmp/exploratorio_20260917/ler_piloto_orcamento.py --teste
    python tmp/exploratorio_20260917/ler_piloto_orcamento.py g1 g2 --csv piloto.csv
"""
from __future__ import annotations

import argparse
import itertools
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.armazenamento import caminho_teste          # noqa: E402
from timetable.experiments.catalogo import caminho_output, resolver_campanha  # noqa: E402
from timetable.experiments.registros import listar_registros, ler_registro    # noqa: E402

PADRAO = re.compile(r"^s(\d+)_i(\d+)$")


def bases(nomes: list[str], usar_teste: bool) -> list[Path]:
    saida = []
    if usar_teste:
        saida.append(caminho_teste(RAIZ, "orcamentos", finalidade="desempenho") / "atual")
    for nome in nomes:
        p = Path(nome)
        saida.append(caminho_output(p, raiz=RAIZ) if p.is_absolute() or p.exists()
                     else resolver_campanha(RAIZ, nome))
    vistos, unicas = set(), []
    for p in saida:
        alvo = (p / "resultados") if (p / "resultados").is_dir() else p
        if alvo.resolve() not in vistos:
            vistos.add(alvo.resolve())
            unicas.append(alvo)
    return unicas


def coletar(base: Path) -> list[dict]:
    linhas = []
    for path in listar_registros(base):
        m = PADRAO.match(path.stem)
        if not m:
            continue
        r = ler_registro(path)
        if r.get("tipo") != "execucao_alns":
            continue
        orc = r["orcamento"]
        eventos = r.get("alns", {}).get("eventos_melhoria")
        if eventos is None:
            raise SystemExit(
                f"{path}: registro sem alns.eventos_melhoria. Este piloto precisa "
                "de registros gravados pelo formato v2; regrave ou use --detalhar."
            )
        ultima = eventos[-1]["iteracao"] if eventos else None
        executadas = orc["iteracoes_executadas"]
        linhas.append({
            "campanha": base.parent.name,
            "instancia": path.parent.name,
            "semente": int(m.group(1)),
            "orcamento": int(m.group(2)),
            "fo": r["depois"]["avaliacao"]["objetivo"],
            "hard_ok": r["depois"]["avaliacao"]["hard_ok"],
            "nao_alocadas": r["depois"]["solucao"]["nao_alocadas"],
            "iters_exec": executadas,
            "completo": orc["orcamento_completo"],
            "motivo": orc["motivo_parada"],
            "n_melhorias": len(eventos),
            "ultima_melhoria": ultima,
            "frac_orcamento": (ultima / executadas) if ultima and executadas else None,
            "tempo_s": round(r["tempos_s"]["alns"], 1),
        })
    return linhas


# ── Wilcoxon dos postos sinalizados, EXATO por enumeracao de sinais ──────────
# Mesma abordagem do tuning/irace/bin/confrontar_configuracoes.py: sem scipy, e
# exato porque com <= 20 pares da para enumerar os 2^n padroes de sinal. Com
# empates de posto a enumeracao sobre os postos MEDIOS continua sendo um teste
# exato condicionado aos postos absolutos observados.

def _postos_medios(xs):
    ordem = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(ordem):
        j = i
        while j + 1 < len(ordem) and xs[ordem[j + 1]] == xs[ordem[i]]:
            j += 1
        p = (i + j) / 2 + 1
        for q in range(i, j + 1):
            r[ordem[q]] = p
        i = j + 1
    return r


def wilcoxon(a, b, max_exato=20):
    """Bilateral sobre a - b. `a` menor = `a` vence, porque e minimizacao."""
    d = [x - y for x, y in zip(a, b)]
    nz = [v for v in d if v != 0]
    n = len(nz)
    saida = {"n_pares": len(d), "empates": len(d) - n, "n": n,
             "vence_a": sum(1 for v in d if v < 0), "vence_b": sum(1 for v in d if v > 0)}
    if n == 0:
        saida.update(p=float("nan"), hl=0.0, metodo="degenerado: todas as diferencas sao zero")
        return saida
    if n > max_exato:
        saida.update(p=float("nan"), hl=float("nan"),
                     metodo=f"{n} pares nao nulos: acima do limite exato, nao calculado")
        return saida
    r = _postos_medios([abs(v) for v in nz])
    wp = sum(ri for ri, v in zip(r, nz) if v > 0)
    wm = sum(ri for ri, v in zip(r, nz) if v < 0)
    obs, tot = min(wp, wm), wp + wm
    piores = sum(1 for s in itertools.product((0, 1), repeat=n)
                 if min(sum(ri for ri, x in zip(r, s) if x),
                        tot - sum(ri for ri, x in zip(r, s) if x)) <= obs)
    walsh = [(nz[i] + nz[j]) / 2 for i in range(n) for j in range(i, n)]
    saida.update(p=piores / 2 ** n, hl=st.median(walsh),
                 metodo=f"exato, enumeracao de 2^{n} sinais")
    return saida


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("campanhas", nargs="*", help="nomes ou pastas das campanhas do piloto")
    ap.add_argument("--teste", action="store_true",
                    help="inclui a area substituivel outputs/testes/ufes/alns/desempenho/atual")
    ap.add_argument("--csv", default=None)
    args = ap.parse_args()
    if not args.campanhas and not args.teste:
        ap.error("informe ao menos uma campanha, ou use --teste")

    linhas = []
    for base in bases(args.campanhas, args.teste):
        if not base.is_dir():
            print(f"AVISO: pasta inexistente, ignorada: {base}")
            continue
        achadas = coletar(base)
        print(f"{len(achadas):3d} execucoes em {base}")
        linhas.extend(achadas)
    if not linhas:
        raise SystemExit("nenhuma execucao do piloto encontrada")
    print()

    chaves = [(r["instancia"], r["semente"], r["orcamento"]) for r in linhas]
    if len(set(chaves)) != len(chaves):
        dups = sorted({k for k in chaves if chaves.count(k) > 1})
        print(f"ATENCAO: {len(dups)} celula(s) (instancia, semente, orcamento) repetida(s) "
              f"entre campanhas: {dups[:8]}")
        print("   Duas execucoes da mesma celula entram duas vezes nas medias.\n")

    incompletas = [r for r in linhas if not r["completo"]]
    if incompletas:
        print(f"ATENCAO: {len(incompletas)} execucao(oes) nao completaram o orcamento:")
        for r in incompletas:
            print(f"   {r['instancia']:11s} sem={r['semente']} orc={r['orcamento']:5d} "
                  f"executou {r['iters_exec']:5d} ({r['motivo']})")
        print("   Comparar horizontes com orcamento truncado nao mede horizonte.\n")

    grupos = defaultdict(list)
    for r in linhas:
        grupos[(r["instancia"], r["orcamento"])].append(r)

    print("=" * 100)
    print("RESUMO POR INSTANCIA E ORCAMENTO")
    print("=" * 100)
    print(f"{'instancia':12s} {'orc':>5s} {'n':>3s} {'FO media':>10s} {'desvio':>8s} "
          f"{'melhor':>8s} {'pior':>8s} {'n.melh':>7s} {'ult.melh':>9s} {'% do orc':>9s} "
          f"{'t med':>8s}")
    for (inst, orc) in sorted(grupos):
        g = grupos[(inst, orc)]
        fos = [r["fo"] for r in g]
        ums = [r["ultima_melhoria"] for r in g if r["ultima_melhoria"]]
        fr = [r["frac_orcamento"] for r in g if r["frac_orcamento"]]
        dv = st.stdev(fos) if len(fos) > 1 else 0.0
        print(f"{inst:12s} {orc:5d} {len(g):3d} {st.mean(fos):10.1f} {dv:8.2f} "
              f"{min(fos):8.0f} {max(fos):8.0f} "
              f"{st.mean([r['n_melhorias'] for r in g]):7.1f} "
              f"{(st.mean(ums) if ums else float('nan')):9.0f} "
              f"{(100 * st.mean(fr) if fr else float('nan')):8.1f}% "
              f"{st.mean([r['tempo_s'] for r in g]):7.0f}s")

    orcs = sorted({r["orcamento"] for r in linhas})
    print("\n" + "=" * 100)
    print("PAREADO POR SEMENTE (a mesma linha = a mesma semente e a mesma inicial)")
    print("=" * 100)
    for inst in sorted({r["instancia"] for r in linhas}):
        print(f"\n{inst}")
        print("  " + f"{'semente':>8s}"
              + "".join(f"{'FO@' + str(o):>11s}" for o in orcs)
              + "   |" + "".join(f"{'ultmelh@' + str(o):>13s}" for o in orcs))
        for s in sorted({r["semente"] for r in linhas if r["instancia"] == inst}):
            cel = {r["orcamento"]: r for r in linhas
                   if r["instancia"] == inst and r["semente"] == s}
            fo = "".join(f"{cel[o]['fo']:11.0f}" if o in cel else f"{'.':>11s}" for o in orcs)
            um = "".join(f"{cel[o]['ultima_melhoria'] or 0:13d}" if o in cel else f"{'.':>13s}"
                         for o in orcs)
            print(f"  {s:8d}{fo}   |{um}")

    print("\n" + "=" * 100)
    print("TESTE PAREADO ENTRE ORCAMENTOS (Wilcoxon exato, bilateral, por instancia)")
    print("=" * 100)
    for inst in sorted({r["instancia"] for r in linhas}):
        print(f"\n{inst}")
        sementes = sorted({r["semente"] for r in linhas if r["instancia"] == inst})
        for maior, menor_o in [(orcs[i], orcs[j]) for i in range(len(orcs))
                               for j in range(i) ]:
            cel = {(s, o): r for r in linhas if r["instancia"] == inst
                   for s, o in [(r["semente"], r["orcamento"])]}
            pares = [s for s in sementes if (s, maior) in cel and (s, menor_o) in cel]
            if len(pares) < 2:
                print(f"  {maior:5d} contra {menor_o:5d}: pares insuficientes ({len(pares)})")
                continue
            w = wilcoxon([cel[(s, maior)]["fo"] for s in pares],
                         [cel[(s, menor_o)]["fo"] for s in pares])
            vered = ("empate" if w["hl"] == 0 or w["hl"] != w["hl"]
                     else (f"{maior} menor" if w["hl"] < 0 else f"{menor_o} menor"))
            sig = ("." if w["p"] != w["p"] else
                   ("significativo" if w["p"] < 0.05 else "NAO significativo"))
            print(f"  {maior:5d} contra {menor_o:5d}:  {maior} vence {w['vence_a']:2d}, "
                  f"{menor_o} vence {w['vence_b']:2d}, empates {w['empates']:2d}  "
                  f"HL={w['hl']:+7.2f}  p={w['p']:.4f}  {vered}, {sig}")
            print(f"{'':16s}{w['metodo']}")
        # Quantas sementes ja tinham terminado dentro do orcamento menor.
        for maior, menor_o in [(orcs[i], orcs[i - 1]) for i in range(1, len(orcs))]:
            dentro = [r for r in linhas if r["instancia"] == inst and r["orcamento"] == maior
                      and r["ultima_melhoria"] and r["ultima_melhoria"] <= menor_o]
            total = [r for r in linhas if r["instancia"] == inst and r["orcamento"] == maior]
            print(f"  no orcamento {maior}, {len(dentro)}/{len(total)} sementes tiveram a "
                  f"ultima melhoria ate a iteracao {menor_o}")

    menor = min(orcs)
    print("\n" + "-" * 100)
    print("COMO LER")
    print(f"  ult.melh   iteracao em que o melhor caiu pela ultima vez (de alns.eventos_melhoria).")
    print(f"  Se ela ficar bem abaixo de {menor} em TODOS os orcamentos, a busca para de achar")
    print( "  coisa nova antes do orcamento atual acabar: aumentar o horizonte nao compra nada.")
    print( "  Se crescer junto com o orcamento, e a % do orc continuar alta, o orcamento aperta.")
    print( "  A FO media sozinha nao separa os dois casos; por isso as duas colunas.")
    print( "  p          bilateral, exato. Com 10 pares o menor p alcancavel sem empates e")
    print( "             2/1024 = 0,002; com empates, maior. Empate NAO e evidencia de")
    print( "             igualdade, e ausencia de evidencia de diferenca.")
    print( "  razao_declinio esta ativa, entao mudar o orcamento muda tambem a trajetoria de")
    print( "  temperatura: o efeito medido aqui e de horizonte E cronograma, junto.")

    if args.csv:
        import csv as _csv
        destino = Path(args.csv)
        with destino.open("w", newline="", encoding="utf-8-sig") as fh:
            w = _csv.DictWriter(fh, fieldnames=list(linhas[0]))
            w.writeheader()
            w.writerows(linhas)
        print(f"\nCSV: {destino.resolve()}")


if __name__ == "__main__":
    main()
