#!/usr/bin/env python3
"""
tuning/irace/aplicar_config.py
==============================

Converte a melhor configuracao encontrada pelo irace em um arquivo TOML
AUTOCONTIDO no formato de ``config/ufes/experimento.toml``, pronto para::

    python -m timetable.cli --config config/ufes/experimento_tuned_alns_proposto.toml

Fluxo completo apos a campanha::

    Rscript tuning/irace/bin/extrair_melhor.R outputs/tuning/irace/<...>/irace.Rdata
    python  tuning/irace/aplicar_config.py \
            outputs/tuning/irace/<...>/melhores_configuracoes.csv \
            --solver alns_proposto \
            --saida config/ufes/experimento_tuned_alns_proposto.toml

Por que gerar TOML em vez de editar solver/config.py
----------------------------------------------------
``timetable/solver/alns/ufes/config.py`` guarda os DEFAULTS de referencia do projeto
(inclusive os do artigo SBPO). Sobrescrever aquele arquivo apagaria a linha de
base e quebraria a rastreabilidade dos experimentos ja publicados. A camada de
override por TOML ja existe justamente para isso: o tuning entra por ela.

Por que o TOML gerado e AUTOCONTIDO (revisao de 2026-08-31)
-----------------------------------------------------------
A versao anterior escrevia SO a tabela ``[parametros.<solver>]``. Como a CLI
resolve ``defaults do codigo < TOML < flags`` e o ``--config`` SUBSTITUI o
arquivo padrao (nao o complementa), as secoes ausentes vinham do dict
``DEFAULTS`` de ``timetable/experiments/config_io.py``, e nao do
``config/ufes/experimento.toml``. Isso produzia tres defeitos silenciosos:

1. ORCAMENTO DESIGUAL. O ``experimento.toml`` sobrescreve ``tempo_max_s``; o
   TOML gerado nao. Comparar default contra sintonizado rodava os dois com
   orcamentos diferentes, o que invalida a comparacao.
2. ORCAMENTO DIFERENTE DO USADO NA SINTONIA. Os parametros de trajetoria sao
   sintonizados PARA UM HORIZONTE, e aplicar num horizonte outro nao tem
   garantia nenhuma. O ``tempo_max_s`` agora e obrigatorio e sai do
   ``manifesto.txt`` da propria campanha quando nao informado.

   ATUALIZACAO 2026-09-02 (decisao D9): ``taxa_resfriamento`` e
   ``temperatura_minima`` NAO sao mais sintonizados e nao aparecem no CSV do
   irace. No lugar dos dois vem ``razao_declinio`` (rho = T_final/T_0), do qual
   ambos sao DERIVADOS em tempo de execucao pelo ``alns.py``:
   ``T_min = rho*T_0`` e ``beta = rho^(1/I)``. O rho E invariante ao horizonte,
   o que melhora a transferencia, MAS a derivacao pressupoe orcamento em
   ITERACOES: o TOML gerado precisa levar ``iters`` (o que este script ja faz
   no modo por iteracoes, ver abaixo). No modo legado por TEMPO, o ``iters`` do
   TOML e so um limite nominal e o declinio pode ficar truncado. Ver o item de
   coerencia de horizonte em docs/PENDENCIAS.md.
3. AVALIACAO NO CONJUNTO DE TREINO. O ``DEFAULTS["execucao"]["instancias"]``
   inclui as instancias de treino do irace. Reportar resultado nelas e
   overfitting de parametro. A lista de instancias agora vem do
   ``test.txt`` da campanha, e o script ABORTA se alguma delas aparecer
   tambem no ``train.txt``.

O script NAO escreve fora de --saida e nunca toca em codigo do pacote.
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_RAIZ = Path(__file__).resolve().parents[2]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from timetable.experiments.config_io import DEFAULTS  # noqa: E402
from timetable.solver.alns.ufes.config import PARAMETROS_ALNS  # noqa: E402

_TABELA_TOML = {
    "alns_proposto": "parametros.alns",
}
_BASE = {
    "alns_proposto": PARAMETROS_ALNS,
}
_BOOL = {
    "destroy_limit_decrescente",
    "penalidade_adaptativa",
    "normalizar_pesos_por_tempo",
    "reheat_ativo",
    "usar_scores_kiefer",
}

# Secoes de nivel superior copiadas do --base-toml para o arquivo gerado, na
# ordem em que devem aparecer.
_SECOES_COPIADAS = ("execucao", "construtivos", "alns")


# ---------------------------------------------------------------------------
# Leitura de arquivos auxiliares
# ---------------------------------------------------------------------------


def _ler_toml(caminho: Path) -> Dict[str, Any]:
    try:
        import tomllib  # Python >= 3.11
    except ModuleNotFoundError:  # pragma: no cover
        try:
            import tomli as tomllib  # type: ignore[no-redef]
        except ModuleNotFoundError:
            raise SystemExit(
                "Nenhum leitor de TOML disponivel. Instale com: pip install tomli"
            )
    with open(caminho, "rb") as fh:
        return tomllib.load(fh)


def _ler_lista_instancias(caminho: Path) -> List[str]:
    """
    Le um train.txt/test.txt do irace: um caminho por linha, '#' comenta.

    DEDUPLICA preservando a ordem. Os arquivos do irace repetem a mesma
    instancia de proposito (cada ocorrencia recebe uma semente diferente), mas
    `[execucao].instancias` do pipeline e uma LISTA DE INSTANCIAS A RESOLVER:
    repeti-la ali rodaria a mesma instancia N vezes com a mesma configuracao,
    que nao e o que a repeticao do irace significa.
    """
    itens: List[str] = []
    vistos = set()
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        s = linha.strip()
        if not s or s.startswith("#"):
            continue
        if s in vistos:
            continue
        vistos.add(s)
        itens.append(s)
    return itens


def _campo_do_manifesto(caminho_csv: Path, chave: str) -> Optional[float]:
    """Le um campo numerico do manifesto.txt que fica ao lado do CSV."""
    rodada = caminho_csv.parent / "rodada.json"
    if rodada.exists():
        import json
        from timetable.experiments.artefatos import sha256_arquivo
        meta = json.loads(rodada.read_text(encoding="utf-8"))
        path = rodada.parent.parent / "manifesto.json"
        if sha256_arquivo(path) != meta["manifesto_sha256"]:
            raise ValueError("Manifesto da campanha alterado.")
        plano = json.loads(path.read_text(encoding="utf-8"))["protocolo"]
        return plano.get({"teto_tempo_s": "tempo", "tempo_max_s": "tempo"}.get(chave, chave))
    manifesto = caminho_csv.parent / "manifesto.txt"
    if not manifesto.exists():
        return None
    for linha in manifesto.read_text(encoding="utf-8-sig").splitlines():
        if linha.strip().startswith(chave):
            _, _, valor = linha.partition("=")
            try:
                return float(valor.strip())
            except ValueError:
                return None
    return None


# ---------------------------------------------------------------------------
# Formatacao TOML
# ---------------------------------------------------------------------------


def _formatar(chave: str, valor: str) -> Optional[str]:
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


def _literal(valor: Any) -> str:
    """Literal TOML de um valor Python vindo do --base-toml."""
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)):
        return repr(valor)
    if isinstance(valor, str):
        return '"' + valor.replace('"', '\\"') + '"'
    if isinstance(valor, list):
        if not valor:
            return "[]"
        corpo = ",\n".join("    " + _literal(v) for v in valor)
        return "[\n" + corpo + ",\n]"
    raise SystemExit(f"tipo nao suportado no TOML gerado: {type(valor).__name__}")


def _bloco(nome: str, tabela: Dict[str, Any]) -> List[str]:
    if not tabela:
        return [f"[{nome}]", ""]
    largura = max(len(k) for k in tabela)
    out = [f"[{nome}]"]
    for chave, valor in tabela.items():
        out.append(f"{chave.ljust(largura)} = {_literal(valor)}")
    out.append("")
    return out


# ---------------------------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[3])
    ap.add_argument("csv", help="melhores_configuracoes.csv gerado por extrair_melhor.R")
    ap.add_argument("--solver", choices=sorted(_TABELA_TOML), default="alns_proposto")
    ap.add_argument("--linha", type=int, default=0, help="Indice da elite a usar (0 = a 1a).")
    ap.add_argument("--saida", required=True, help="Caminho do TOML a gerar.")
    ap.add_argument(
        "--base-toml",
        default="config/ufes/experimento.toml",
        help=(
            "TOML de referencia. As secoes [execucao], [construtivos] e [alns] sao "
            "COPIADAS dele para o arquivo gerado, para que o resultado seja "
            "autocontido. O arquivo nao e modificado."
        ),
    )
    ap.add_argument(
        "--instancias-de",
        default="tuning/irace/instances/test.txt",
        help=(
            "Arquivo de instancias do irace que define a lista de [execucao].instancias "
            "do TOML gerado. Use 'base' para manter a lista do --base-toml (NAO "
            "recomendado: ela inclui o treino do irace)."
        ),
    )
    ap.add_argument(
        "--train-de",
        default="tuning/irace/instances/train.txt",
        help="Arquivo de treino do irace, usado so para checar vazamento treino/teste.",
    )
    ap.add_argument(
        "--iters",
        type=int,
        default=None,
        help=(
            "ORCAMENTO por avaliacao, em iteracoes do ALNS, escrito no TOML "
            "gerado. Omitido, e lido do manifesto.txt da campanha."
        ),
    )
    ap.add_argument(
        "--tempo-max-s",
        type=float,
        default=None,
        help=(
            "Orcamento por rodada, escrito explicitamente no TOML gerado. Omitido, "
            "e lido do manifesto.txt da campanha (ao lado do CSV). DEVE ser o mesmo "
            "orcamento usado na sintonia: os parametros de trajetoria sao "
            "sintonizados para um horizonte."
        ),
    )
    ap.add_argument(
        "--permitir-treino",
        action="store_true",
        help="Escreve o TOML mesmo com instancia de treino na lista (declare o motivo).",
    )
    args = ap.parse_args()

    caminho_csv = Path(args.csv)
    if (caminho_csv.parent / "rodada.json").exists():
        fontes = caminho_csv.resolve().parent.parent / "fontes"
        if "--base-toml" not in sys.argv:
            from timetable.core.caminhos import caminho_projeto
            args.base_toml = str(caminho_projeto("config/experimento.toml", raiz=fontes))
        if "--instancias-de" not in sys.argv:
            args.instancias_de = str(fontes / "tuning/irace/instances/test.txt")
        if "--train-de" not in sys.argv:
            args.train_de = str(fontes / "tuning/irace/instances/train.txt")
    if Path(args.saida).exists() or Path(args.saida).with_suffix(".origem.json").exists():
        raise SystemExit("TOML de destino já existe; use outro nome para preservar sua origem.")
    with open(caminho_csv, newline="", encoding="utf-8") as fh:
        linhas = list(csv.DictReader(fh))
    if not linhas:
        raise SystemExit(f"CSV vazio: {args.csv}")
    if args.linha < 0 or args.linha >= len(linhas):
        raise SystemExit(f"--linha {args.linha} fora do intervalo (0..{len(linhas)-1})")

    config: Dict[str, Any] = linhas[args.linha]
    validos = _BASE[args.solver]

    # ---- Parametros sintonizados -------------------------------------------
    itens: List[tuple[str, str]] = []
    ignorados: List[str] = []
    inativos: List[str] = []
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

    # ---- Orcamento ---------------------------------------------------------
    # Unidade adotada em 2026-09-01: ITERACOES. O manifesto de campanhas novas
    # traz `iters`; o de campanhas antigas traz `tempo_max_s`. As duas formas
    # sao aceitas, e o TOML gerado escreve a que a campanha usou, para que o
    # pipeline rode no mesmo orcamento em que os parametros foram sintonizados.
    iters = args.iters
    origem_orc = "--iters"
    if iters is None:
        v = _campo_do_manifesto(caminho_csv, "iters")
        if v is not None:
            iters = int(v)
            origem_orc = "manifesto.txt da campanha"

    tempo_max_s = args.tempo_max_s
    if iters is not None:
        unidade = f"{iters} iteracoes"
        itens.append(("iters", str(iters)))
        # Sem isso a parada por estagnacao pode cortar antes das iteracoes, e o
        # orcamento deixa de ser o declarado.
        itens.append(("max_iters_sem_melhoria", str(iters + 1)))
        if tempo_max_s is None:
            tempo_max_s = _campo_do_manifesto(caminho_csv, "teto_tempo_s")
        if tempo_max_s is not None and "tempo_max_s" in validos:
            itens.append(("tempo_max_s", _formatar("tempo_max_s", str(tempo_max_s))))
    else:
        # Modo legado: orcamento por tempo.
        if tempo_max_s is None:
            tempo_max_s = _campo_do_manifesto(caminho_csv, "tempo_max_s")
            origem_orc = "manifesto.txt da campanha (modo legado, por tempo)"
        if tempo_max_s is None:
            raise SystemExit(
                "Nao foi possivel determinar o orcamento: o manifesto.txt nao "
                "traz nem `iters` nem `tempo_max_s`, e nem --iters nem "
                "--tempo-max-s foram informados. Informe um EXPLICITAMENTE, com "
                "o mesmo valor usado na campanha."
            )
        unidade = f"{tempo_max_s} s (por tempo, modo legado)"
        if "tempo_max_s" in validos:
            itens.append(("tempo_max_s", _formatar("tempo_max_s", str(tempo_max_s))))

    # ---- Secoes copiadas do --base-toml ------------------------------------
    base_path = Path(args.base_toml)
    if not base_path.is_absolute():
        base_path = _RAIZ / base_path
    if not base_path.exists():
        raise SystemExit(f"--base-toml nao encontrado: {base_path}")
    base = _ler_toml(base_path)

    copiadas: Dict[str, Dict[str, Any]] = {}
    for secao in _SECOES_COPIADAS:
        recebido = base.get(secao, {})
        if not isinstance(recebido, dict):
            raise SystemExit(f"[{secao}] no --base-toml deve ser uma tabela.")
        # Mesma protecao anti-typo do config_io: chave desconhecida e erro.
        desconhecidas = set(recebido) - set(DEFAULTS.get(secao, {}))
        if desconhecidas:
            raise SystemExit(
                f"[{secao}] no --base-toml tem chave(s) desconhecida(s): "
                f"{sorted(desconhecidas)}. Validas: {sorted(DEFAULTS.get(secao, {}))}"
            )
        copiadas[secao] = {**DEFAULTS.get(secao, {}), **recebido}

    # ---- Instancias: conjunto de TESTE, com guarda de vazamento ------------
    origem_instancias = f"[execucao] de {args.base_toml}"
    if args.instancias_de.lower() != "base":
        p_test = Path(args.instancias_de)
        if not p_test.is_absolute():
            p_test = _RAIZ / p_test
        if not p_test.exists():
            raise SystemExit(f"--instancias-de nao encontrado: {p_test}")
        instancias = _ler_lista_instancias(p_test)
        if not instancias:
            raise SystemExit(f"{p_test} nao lista nenhuma instancia ativa.")
        copiadas["execucao"]["instancias"] = instancias
        origem_instancias = args.instancias_de

    # Guarda de vazamento: vale para as DUAS origens. Com --instancias-de base a
    # lista do experimento.toml inclui o treino do irace, e e justamente esse o
    # caso que passava despercebido.
    p_train = Path(args.train_de)
    if not p_train.is_absolute():
        p_train = _RAIZ / p_train
    if p_train.exists():
        treino = set(_ler_lista_instancias(p_train))
        vazamento = sorted(treino.intersection(copiadas["execucao"]["instancias"]))
        if vazamento:
            msg = (
                "VAZAMENTO TREINO/TESTE: as instancias abaixo foram usadas na "
                "sintonia (estao em "
                f"{args.train_de}) e o resultado nelas nao mede generalizacao:\n  "
                + "\n  ".join(vazamento)
            )
            if not args.permitir_treino:
                raise SystemExit(msg + "\nUse --permitir-treino para forcar.")
            print("AVISO: " + msg, file=sys.stderr)

    # ---- Montagem do arquivo -----------------------------------------------
    tabela = _TABELA_TOML[args.solver]
    largura = max((len(k) for k, _ in itens), default=1)

    out = [
        "# " + "=" * 76,
        f"# {Path(args.saida).name}",
        "#",
        "# GERADO AUTOMATICAMENTE por tuning/irace/aplicar_config.py em",
        f"# {_dt.datetime.now().isoformat(timespec='seconds')}.",
        f"# Fonte: {args.csv} (elite #{args.linha})",
        "#",
        "# ARQUIVO AUTOCONTIDO: a CLI resolve `defaults do codigo < TOML < flags` e",
        "# o --config SUBSTITUI config/ufes/experimento.toml, nao o complementa. Por isso",
        f"# as secoes [execucao], [construtivos] e [alns] vem copiadas de {args.base_toml}",
        "# e o tempo_max_s vem escrito explicitamente: sem isso o arquivo herdaria os",
        "# defaults do codigo e rodaria com outro orcamento e com as instancias de",
        "# treino do irace.",
        "#",
        f"# orcamento ......... {unidade} (origem: {origem_orc})",
        f"# instancias ........ {origem_instancias}",
        "#",
        "# NAO EDITAR A MAO: reexecute o script apos uma nova campanha de irace.",
        "#",
        "# Uso:",
        f"#     python -m timetable.cli --config {args.saida}",
        "# " + "=" * 76,
        "",
    ]
    if inativos:
        out += [
            "# Parametros condicionais INATIVOS nesta configuracao (mantem o default",
            "# do codigo): " + ", ".join(sorted(inativos)),
            "",
        ]
    for secao in _SECOES_COPIADAS:
        out += _bloco(secao, copiadas[secao])

    out += [
        "# Parametros sintonizados pelo irace. tempo_max_s NAO foi sintonizado: e o",
        "# orcamento da campanha, repetido aqui para que a comparacao default contra",
        "# sintonizado rode com o mesmo budget.",
        f"[{tabela}]",
    ]
    out += [f"{k.ljust(largura)} = {v}" for k, v in sorted(itens)]
    out.append("")

    destino = Path(args.saida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("x", encoding="utf-8") as arquivo:
        arquivo.write("\n".join(out))
    from timetable.experiments.artefatos import escrever_json, sha256_arquivo
    escrever_json(destino.with_suffix(".origem.json"), {
        "tipo": "configuracao_sintonizada", "csv": str(caminho_csv.resolve()),
        "csv_sha256": sha256_arquivo(caminho_csv), "linha_elite": args.linha,
        "toml_sha256": sha256_arquivo(destino), "base_sha256": sha256_arquivo(base_path),
    }, exclusivo=True)

    print(f"OK - {len(itens)} parametros escritos em {destino}")
    print(f"     orcamento = {unidade} ({origem_orc})")
    print(f"     {len(copiadas['execucao']['instancias'])} instancia(s) de {origem_instancias}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
