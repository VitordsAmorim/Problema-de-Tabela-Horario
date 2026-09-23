#!/usr/bin/env python3
"""
tuning/irace/bin/resumir_piloto.py
==================================

Le os `irace.stdout.log` de um piloto (bin/piloto_racing.ps1) e resume, por
corrida, o que interessa decidir:

  nbConf1   configuracoes que o irace DERIVOU na iteracao 1. E o efeito de `mu`.
  elim      eventos de eliminacao (linhas `|-|` das tabelas de racing).
  vivas     configuracoes vivas ao final da ultima iteracao concluida.
  W_med     mediana do Kendall W do ULTIMO teste de cada iteracao. Mede o
            acordo entre blocos sobre a ordenacao das configuracoes. Perto de
            zero significa que a ordenacao em um bloco nao prediz a do
            seguinte, e nesse regime o Friedman nao tem como eliminar.
  exps      experimentos consumidos.

Serve tambem para reler campanhas reais: o formato do log e o mesmo.

USO
    python tuning/irace/bin/resumir_piloto.py
        Sem argumento: usa a pasta de piloto MAIS RECENTE em
        outputs/pilotos/racing/. E o uso normal, logo depois do piloto.

    python tuning/irace/bin/resumir_piloto.py <pasta>
        Uma pasta especifica. Serve tambem para reler campanhas reais, porque o
        formato do log e o mesmo:
        python tuning/irace/bin/resumir_piloto.py outputs/campanhas/irace/alns_proposto/20260901_114053
"""

from __future__ import annotations

import re
import statistics as st
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Linhas de racing: |x| ou |=| (teste feito, nada descartado) e |-| (descartou).
_RACING = re.compile(
    r"^\|(?P<marca>[x=\-\|])\|\s*(?P<inst>\d+)\|\s*(?P<vivas>\d+)\|\s*(?P<best>\d+)\|"
    r"\s*(?P<mean>[\d.e+-]+)\|\s*(?P<exp>\d+)\|\s*(?P<t>[\d:]+)\|\s*(?P<rho>[+\-\d.NA]+)\|"
    r"\s*(?P<w>[\d.NA]+)\|\s*(?P<qvar>[\d.NA]+)\|"
)


def ler_log(p: Path) -> str:
    """O PowerShell grava em UTF-16; o bash, em UTF-8. Aceita os dois."""
    b = p.read_bytes()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff") or b.count(b"\x00") > len(b) // 4:
        return b.decode("utf-16", errors="replace")
    return b.decode("utf-8", errors="replace")


def _num(s: str) -> Optional[float]:
    try:
        return float(s)
    except ValueError:
        return None


def resumir(log: Path) -> Dict[str, Any]:
    t = ler_log(log)
    # A fase de TESTE das elites imprime tabelas no mesmo formato do racing.
    # Contá-las inflaria `blocos_t` e `elim`, então o texto é cortado ali.
    corte = re.search(r"Testing of elite configurations|Finished testing|"
                      r"Testing configurations \(in no particular order\)", t)
    if corte:
        t = t[:corte.start()]
    nb_conf = [int(m) for m in re.findall(r"# nbConfigurations: (\d+)", t)]
    nb_iter = re.search(r"# nbIterations: (\d+)", t)
    exps = [int(m) for m in re.findall(r"# experimentsUsed: (\d+)", t)]

    iteracoes: List[List[Dict[str, Any]]] = []
    atual: List[Dict[str, Any]] = []
    for linha in t.splitlines():
        if re.search(r"Iteration \d+ of \d+", linha):
            if atual:
                iteracoes.append(atual)
            atual = []
        m = _RACING.match(linha.strip())
        if m:
            atual.append(dict(marca=m.group("marca"), vivas=int(m.group("vivas")),
                              w=_num(m.group("w")), rho=_num(m.group("rho"))))
    if atual:
        iteracoes.append(atual)

    elim = sum(1 for it in iteracoes for r in it if r["marca"] == "-")
    ws = [it[-1]["w"] for it in iteracoes if it and it[-1]["w"] is not None]
    rhos = [it[-1]["rho"] for it in iteracoes if it and it[-1]["rho"] is not None]
    vivas_fim = iteracoes[-1][-1]["vivas"] if iteracoes and iteracoes[-1] else None
    blocos = max((len(it) for it in iteracoes), default=0)

    return dict(
        nb_iter=(int(nb_iter.group(1)) if nb_iter else None),
        nb_conf1=(nb_conf[0] if nb_conf else None),
        nb_conf=nb_conf,
        elim=elim,
        vivas_fim=vivas_fim,
        blocos_testados=blocos,
        w_med=(st.median(ws) if ws else None),
        rho_med=(st.median(rhos) if rhos else None),
        exps=(max(exps) if exps else 0),
        n_iteracoes_com_tabela=len(iteracoes),
    )


def rotulo(d: Path) -> Dict[str, str]:
    m = re.match(r"mu(\d+)_blocos(\d+)_ef([\dp]+)_ru([\dp]+)", d.name)
    if not m:
        return {"corrida": d.name}
    return {"mu": m.group(1), "blocos": m.group(2),
            "efeito": m.group(3).replace("p", "."), "ruido": m.group(4).replace("p", ".")}


_RAIZ = Path(__file__).resolve().parents[3]
_PILOTOS = _RAIZ / "outputs" / "pilotos" / "racing"


def _mais_recente() -> Optional[Path]:
    """Pasta de piloto mais recente, quando o caminho nao e informado."""
    if not _PILOTOS.is_dir():
        return None
    cands = [d for d in _PILOTOS.iterdir() if d.is_dir() and any(d.rglob("irace.stdout.log"))]
    return max(cands, key=lambda d: d.name) if cands else None


def main(argv: List[str]) -> int:
    base: Optional[Path]
    if argv and argv[0] not in {"-h", "--help"}:
        base = Path(argv[0])
        if not base.exists():
            # Erro classico: colar o <carimbo> do exemplo em vez do nome real.
            alt = _mais_recente()
            print(f"caminho inexistente: {base}", file=sys.stderr)
            if alt:
                print(f"usando o piloto mais recente: {alt}", file=sys.stderr)
                base = alt
            else:
                print("Rode o piloto primeiro:\n"
                      "    .\\tuning\\irace\\bin\\piloto_racing.ps1\n"
                      "Ele imprime o caminho da pasta na ultima linha.", file=sys.stderr)
                return 1
    elif argv:
        print(__doc__)
        return 0
    else:
        base = _mais_recente()
        if base is None:
            print("Nenhum piloto encontrado em outputs/pilotos/racing/.\n"
                  "Rode primeiro:\n"
                  "    .\\tuning\\irace\\bin\\piloto_racing.ps1", file=sys.stderr)
            return 1
        print(f"(sem argumento) usando o piloto mais recente: {base}\n", file=sys.stderr)

    logs = sorted(base.rglob("irace.stdout.log"))
    if not logs:
        print(f"nenhum irace.stdout.log em {base}. A pasta existe mas o piloto "
              f"nao chegou a gravar log: confira a saida do piloto_racing.ps1.",
              file=sys.stderr)
        return 1

    linhas = []
    for log in logs:
        r = resumir(log)
        r.update(rotulo(log.parent))
        linhas.append(r)

    tem_rotulo = "mu" in linhas[0]
    if tem_rotulo:
        cab = f"{'mu':>3s} {'blocos':>6s} {'efeito':>6s} {'ruido':>6s} {'SNR':>5s}"
        linhas.sort(key=lambda r: (float(r["ruido"]), int(r["mu"]), int(r["blocos"])))
    else:
        cab = f"{'corrida':>28s}"
    print(f"{cab} {'nbConf1':>7s} {'iters':>5s} {'elim':>4s} {'vivas':>5s} "
          f"{'blocos_t':>8s} {'W_med':>6s} {'rho_med':>7s} {'exps':>5s}")
    print("-" * (len(cab) + 52))
    for r in linhas:
        if tem_rotulo:
            ef, ru = float(r["efeito"]), float(r["ruido"])
            snr = f"{ef/ru:.2f}" if ru else "inf"
            pre = (f"{r['mu']:>3s} {r['blocos']:>6s} {r['efeito']:>6s} "
                   f"{r['ruido']:>6s} {snr:>5s}")
        else:
            pre = f"{r['corrida'][:28]:>28s}"
        w = f"{r['w_med']:.2f}" if r["w_med"] is not None else "NA"
        rho = f"{r['rho_med']:+.2f}" if r["rho_med"] is not None else "NA"
        print(f"{pre} {str(r['nb_conf1']):>7s} {str(r['nb_iter']):>5s} {r['elim']:>4d} "
              f"{str(r['vivas_fim']):>5s} {r['blocos_testados']:>8d} {w:>6s} {rho:>7s} "
              f"{r['exps']:>5d}")

    print("\nLEITURA")
    print("  SNR      razao sinal/ruido = efeito/ruido. E a variavel de decisao: o valor em que")
    print("           `elim` desaba e o limiar que o solver real precisa superar.")
    print("  nbConf1  quantas configuracoes o irace derivou na iteracao 1. Sobe `mu`, cai nbConf1.")
    print("  elim     eventos de eliminacao. ZERO significa que o racing nao esta correndo:")
    print("           o orcamento inteiro vai reavaliando as mesmas configuracoes.")
    print("  W_med    Kendall W do ultimo teste de cada iteracao, mediana. Perto de 0 significa")
    print("           que a ordenacao muda de bloco para bloco, e ai o Friedman nao rejeita.")
    print("  blocos_t maior numero de testes de instancia que uma iteracao chegou a fazer.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
