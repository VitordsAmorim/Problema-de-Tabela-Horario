#!/usr/bin/env python3
"""
tuning/irace/bin/conferir_config_tuned.py
=========================================

Confere o TOML gerado pelo `aplicar_config.py` contra o `irace.stdout.log` da
propria campanha, valor por valor.

POR QUE ISTO EXISTE
-------------------
O caminho da configuracao vencedora ate o TOML tem tres saltos:

    irace.Rdata  --extrair_melhor.R-->  melhores_configuracoes.csv
                 --aplicar_config.py->  experimento_tuned_<solver>.toml

Cada salto tem indice de elite (`--linha`), nome de coluna e formatacao de
numero. Um indice trocado produz um TOML sintaticamente perfeito com a
configuracao ERRADA, e nada acusa: o solver roda, os numeros saem, e o resultado
de dezenas de horas de campanha fica atribuido a parametros que nao venceram.

Este script confere contra o `irace.stdout.log`, que **nao passa por nenhum dos
tres saltos**: e a saida direta do irace. Se o log e o TOML concordam, a cadeia
inteira esta certa; se discordam, o script diz em qual parametro.

O QUE E CONFERIDO
-----------------
1. Os valores da melhor configuracao, contra o bloco
   "Best configurations as commandlines" do log.
2. O `iters` do TOML contra o `iters` do `manifesto.txt` da campanha, porque os
   parametros de trajetoria foram sintonizados PARA UM HORIZONTE (decisao D9) e
   aplicar noutro nao tem garantia.
3. Se alguma instancia de `[execucao].instancias` aparece no `train.txt`, que
   seria avaliar no treino. O `aplicar_config.py` ja checa isso; aqui a checagem
   e repetida de proposito, porque e o tipo de erro que nao deve depender de um
   unico guarda.

O log do irace no Windows sai em UTF-16 com BOM. O script detecta a codificacao
em vez de supor UTF-8.

USO
    python tuning/irace/bin/conferir_config_tuned.py \
        --toml config/ufes/experimento_tuned_alns_proposto.toml \
        --log  outputs/tuning/irace/alns_proposto/20260904_201625/irace.stdout.log
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_AQUI = Path(__file__).resolve().parent
_RAIZ = _AQUI.parents[2]

try:
    import tomllib as _toml
except ModuleNotFoundError:
    import tomli as _toml  # type: ignore[no-redef]


def ler_texto(caminho: Path) -> str:
    """Le o arquivo detectando UTF-16 pelo BOM. O irace no Windows grava UTF-16."""
    b = caminho.read_bytes()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16")
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"{caminho}: nao consegui decodificar")


def melhores_do_log(texto: str) -> List[Tuple[str, Dict[str, float]]]:
    """Extrai as configuracoes do bloco 'as commandlines', em ordem.

    Formato de cada linha: `<id> --switch valor --switch valor ...`.
    Le do bloco de COMMANDLINES e nao da tabela alinhada porque a tabela depende
    de largura de coluna, e a linha de comando e nome-valor explicito.
    """
    marca = "Best configurations as commandlines"
    i = texto.find(marca)
    if i < 0:
        raise SystemExit(
            "nao achei o bloco 'Best configurations as commandlines' no log. "
            "A campanha terminou a fase de teste?"
        )
    saida: List[Tuple[str, Dict[str, float]]] = []
    for linha in texto[i:].splitlines()[1:]:
        s = linha.strip()
        if not s:
            break
        m = re.match(r"^(\d+)\s+(--.*)$", s)
        if not m:
            if saida:
                break
            continue
        cid, resto = m.group(1), m.group(2)
        tok = resto.split()
        cfg: Dict[str, float] = {}
        for k in range(0, len(tok) - 1, 2):
            if not tok[k].startswith("--"):
                raise SystemExit(f"linha de commandline inesperada no log: {s!r}")
            cfg[tok[k][2:].replace("-", "_")] = float(tok[k + 1])
        saida.append((cid, cfg))
    if not saida:
        raise SystemExit("bloco de commandlines vazio no log")
    return saida


def iters_do_manifesto(caminho: Path) -> Optional[int]:
    if not caminho.exists():
        return None
    for linha in ler_texto(caminho).splitlines():
        m = re.match(r"^\s*iters\s*=\s*(\d+)", linha)
        if m:
            return int(m.group(1))
    return None


def instancias_de(caminho: Path) -> List[str]:
    if not caminho.exists():
        return []
    fora: List[str] = []
    for linha in ler_texto(caminho).splitlines():
        s = linha.strip()
        if s and not s.startswith("#") and s not in fora:
            fora.append(s)
    return fora


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[4])
    ap.add_argument("--toml", required=True, help="TOML gerado pelo aplicar_config.py")
    ap.add_argument("--log", required=True, help="irace.stdout.log da campanha")
    ap.add_argument("--solver", default="alns_proposto")
    ap.add_argument("--linha", type=int, default=0,
                    help="indice da elite que se espera no TOML (0 = a melhor). "
                         "Tem de ser o MESMO --linha usado no aplicar_config.py.")
    ap.add_argument("--tol", type=float, default=1e-6,
                    help="tolerancia relativa na comparacao de floats")
    ap.add_argument("--train-de", default="tuning/irace/instances/train.txt")
    args = ap.parse_args(argv)

    p_toml = Path(args.toml)
    p_log = Path(args.log)
    if not p_toml.exists():
        raise SystemExit(f"TOML nao encontrado: {p_toml}. Rode o aplicar_config.py antes.")
    if not p_log.exists():
        raise SystemExit(f"log nao encontrado: {p_log}")

    dados = _toml.loads(p_toml.read_text(encoding="utf-8"))
    tab = dados.get("parametros", {}).get(args.solver)
    if not isinstance(tab, dict):
        raise SystemExit(f"{p_toml}: nao achei a tabela [parametros.{args.solver}]")

    elites = melhores_do_log(ler_texto(p_log))
    if args.linha >= len(elites):
        raise SystemExit(f"--linha {args.linha} fora do intervalo (0..{len(elites)-1})")
    cid, esperado = elites[args.linha]

    print(f"TOML ......... {p_toml}")
    print(f"log .......... {p_log}")
    print(f"elite ........ indice {args.linha}, configuracao ID {cid} "
          f"(de {len(elites)} elites no log)")
    print(f"parametros ... {len(esperado)} na linha de comando do log\n")

    problemas: List[str] = []

    # ── 1. valores ────────────────────────────────────────────────────────
    print(f"{'parametro':28s} {'no log':>16s} {'no TOML':>16s}  situacao")
    for k in sorted(esperado):
        v_log = esperado[k]
        if k not in tab:
            print(f"{k:28s} {v_log:16.6f} {'AUSENTE':>16s}  FALTA no TOML")
            problemas.append(f"{k}: ausente no TOML")
            continue
        try:
            v_toml = float(tab[k])
        except (TypeError, ValueError):
            print(f"{k:28s} {v_log:16.6f} {str(tab[k]):>16s}  nao numerico")
            problemas.append(f"{k}: valor nao numerico no TOML ({tab[k]!r})")
            continue
        ref = max(abs(v_log), 1.0)
        if abs(v_toml - v_log) <= args.tol * ref:
            print(f"{k:28s} {v_log:16.6f} {v_toml:16.6f}  ok")
        else:
            print(f"{k:28s} {v_log:16.6f} {v_toml:16.6f}  DIVERGE")
            problemas.append(f"{k}: log {v_log} contra TOML {v_toml}")

    extras = sorted(set(tab) - set(esperado))
    if extras:
        print(f"\nchaves no TOML que NAO estao na linha de comando do log: {extras}")
        print("  Isso e esperado se o aplicar_config.py copia parametros fixos do")
        print("  --base-toml. Confira que nenhuma delas e parametro do espaco de busca.")

    # ── 2. orcamento ──────────────────────────────────────────────────────
    print()
    it_toml = tab.get("iters", dados.get("parametros", {}).get(args.solver, {}).get("iters"))
    it_man = iters_do_manifesto(p_log.parent / "manifesto.txt")
    if it_man is None:
        print("manifesto.txt nao encontrado ao lado do log: nao confiro o orcamento.")
    elif it_toml is None:
        print(f"iters AUSENTE no TOML; a campanha usou {it_man}.")
        problemas.append("iters ausente no TOML")
    elif int(it_toml) == it_man:
        print(f"iters: TOML {it_toml} = campanha {it_man}  ok")
    else:
        print(f"iters: TOML {it_toml} contra campanha {it_man}  DIFERENTE")
        print("  Nao e necessariamente erro: rodar noutro horizonte e legitimo, e a")
        print("  razao de declinio (D9) foi escolhida para ser invariante ao horizonte.")
        print("  Mas e transferencia, nao aplicacao, e tem de ser declarada como tal.")

    # ── 3. vazamento treino/teste ─────────────────────────────────────────
    inst_toml = dados.get("execucao", {}).get("instancias", [])
    treino = set(instancias_de(_RAIZ / args.train_de))
    if inst_toml and treino:
        vaz = sorted(set(inst_toml) & treino)
        if vaz:
            print(f"\nVAZAMENTO treino/teste: {vaz}")
            problemas.append(f"instancia de treino na lista de execucao: {vaz}")
        else:
            print(f"\ninstancias do TOML ({len(inst_toml)}): nenhuma e de treino  ok")

    print("\n" + "=" * 72)
    if problemas:
        print(f"FALHOU  {len(problemas)} problema(s):")
        for p in problemas:
            print(f"  - {p}")
        print("\nNAO use este TOML antes de resolver. Confira o --linha do")
        print("aplicar_config.py e se o CSV veio da campanha certa.")
        return 1
    print(f"OK  o TOML corresponde a configuracao {cid} do log, parametro por parametro.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
