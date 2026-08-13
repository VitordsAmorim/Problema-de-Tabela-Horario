#!/usr/bin/env python3
"""
tuning/irace/aplicar_config.py
==============================

Converte a melhor configuracao encontrada pelo irace em um arquivo TOML no
formato de ``config/experimento.toml``, pronto para ser usado com::

    python -m timetable.cli --config config/experimento_tuned_alns_proposto.toml

Fluxo completo apos a campanha::

    Rscript tuning/irace/bin/extrair_melhor.R outputs/tuning/irace/<...>/irace.Rdata
    python  tuning/irace/aplicar_config.py \
            outputs/tuning/irace/<...>/melhores_configuracoes.csv \
            --solver alns_proposto \
            --saida config/experimento_tuned_alns_proposto.toml

Por que gerar TOML em vez de editar solver/config.py
----------------------------------------------------
``timetable/solver/config.py`` guarda os DEFAULTS de referencia do projeto
(inclusive os do artigo SBPO). Sobrescrever aquele arquivo apagaria a linha de
base e quebraria a rastreabilidade dos experimentos ja publicados. A camada de
override por TOML ja existe justamente para isso — o tuning entra por ela.

O script NAO escreve fora de --saida e nunca toca em codigo do pacote.
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import sys
from pathlib import Path
from typing import Any, Dict

_RAIZ = Path(__file__).resolve().parents[2]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from timetable.solver.config import PARAMETROS_ALNS, PARAMETROS_ALNS_SBPO  # noqa: E402

_TABELA_TOML = {
    "alns_proposto": "parametros.alns",
    "alns_sbpo": "parametros.alns_sbpo",
}
_BASE = {
    "alns_proposto": PARAMETROS_ALNS,
    "alns_sbpo": PARAMETROS_ALNS_SBPO,
}
_BOOL = {
    "destroy_limit_decrescente",
    "penalidade_adaptativa",
    "normalizar_pesos_por_tempo",
    "reheat_ativo",
    "usar_scores_kiefer",
}


def _formatar(chave: str, valor: str) -> str | None:
    """Devolve o literal TOML do valor, ou None se o parametro estiver inativo."""
    v = valor.strip().strip('"')
    if v in {"", "NA", "<NA>"}:
        return None  # condicional desativada nesta configuracao
    if chave in _BOOL:
        return "true" if v in {"1", "true", "TRUE"} else "false"
    try:
        f = float(v)
    except ValueError:
        return f'"{v}"'  # categorico textual
    return str(int(f)) if f.is_integer() and "." not in v else repr(f)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[3])
    ap.add_argument("csv", help="melhores_configuracoes.csv gerado por extrair_melhor.R")
    ap.add_argument("--solver", choices=sorted(_TABELA_TOML), default="alns_proposto")
    ap.add_argument("--linha", type=int, default=0, help="Indice da elite a usar (0 = a 1a).")
    ap.add_argument("--saida", required=True, help="Caminho do TOML a gerar.")
    ap.add_argument(
        "--base-toml",
        default="config/experimento.toml",
        help="TOML de referencia citado no cabecalho (nao e lido nem modificado).",
    )
    args = ap.parse_args()

    with open(args.csv, newline="", encoding="utf-8") as fh:
        linhas = list(csv.DictReader(fh))
    if not linhas:
        raise SystemExit(f"CSV vazio: {args.csv}")
    if args.linha >= len(linhas):
        raise SystemExit(f"--linha {args.linha} fora do intervalo (0..{len(linhas)-1})")

    config: Dict[str, Any] = linhas[args.linha]
    validos = _BASE[args.solver]

    itens: list[tuple[str, str]] = []
    ignorados: list[str] = []
    inativos: list[str] = []
    for chave, bruto in config.items():
        if chave.startswith(".") or chave in {"ID", "id"}:
            continue
        if chave not in validos:
            ignorados.append(chave)
            continue
        lit = _formatar(chave, str(bruto))
        if lit is None:
            inativos.append(chave)
            continue
        itens.append((chave, lit))

    if ignorados:
        print(f"AVISO: colunas fora de PARAMETROS_* ignoradas: {ignorados}", file=sys.stderr)

    tabela = _TABELA_TOML[args.solver]
    largura = max((len(k) for k, _ in itens), default=1)

    linhas_out = [
        "# " + "=" * 76,
        f"# {Path(args.saida).name}",
        "#",
        f"# GERADO AUTOMATICAMENTE por tuning/irace/aplicar_config.py em",
        f"# {_dt.datetime.now().isoformat(timespec='seconds')}.",
        f"# Fonte: {args.csv} (elite #{args.linha})",
        "#",
        "# NAO EDITAR A MAO: reexecute o script apos uma nova campanha de irace.",
        f"# Este arquivo contem apenas os OVERRIDES de [{tabela}]; todo o resto",
        f"# (instancias, construtivos, modo do ALNS) deve ser copiado de",
        f"# {args.base_toml} conforme o experimento que voce quer rodar.",
        "#",
        "# Uso:",
        f"#     python -m timetable.cli --config {args.saida}",
        "# " + "=" * 76,
        "",
    ]
    if inativos:
        linhas_out += [
            "# Parametros condicionais INATIVOS nesta configuracao (mantem o default",
            "# do codigo): " + ", ".join(sorted(inativos)),
            "",
        ]
    linhas_out += [f"[{tabela}]"]
    linhas_out += [f"{k.ljust(largura)} = {v}" for k, v in sorted(itens)]
    linhas_out.append("")

    destino = Path(args.saida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(linhas_out), encoding="utf-8")

    print(f"OK — {len(itens)} parametros escritos em {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
