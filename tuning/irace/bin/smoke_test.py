#!/usr/bin/env python3
"""
tuning/irace/bin/smoke_test.py
==============================

Valida o ENCANAMENTO da campanha de irace **sem precisar de R/irace**.

Por que existe
--------------
O ``irace --check`` só roda se R e o pacote irace estiverem instalados, e o
primeiro erro costuma aparecer só depois de minutos de corrida. Este script
reproduz localmente o que o irace faz a cada avaliação:

1. lê o ``parameters.txt`` real do cenário (tipos, domínios e **condições**);
2. sorteia N configurações válidas, respeitando as condições de ativação
   (parâmetro cuja condição é falsa simplesmente não é passado, como no irace);
3. chama o ``target-runner`` exatamente com o contrato do irace
   (``<config_id> <instance_id> <seed> <instancia> --switches...``);
4. confere que a saída é ``<custo> <tempo>`` numérico e não vazio;
5. valida o ``default.txt`` contra o ``parameters.txt`` (nomes, ordem, NA nas
   condicionais desativadas).

Se isto passa, o que sobra de risco é do lado do R, não do projeto.

Uso
---
    python tuning/irace/bin/smoke_test.py                      # cenário smoke_toy
    python tuning/irace/bin/smoke_test.py --cenario alns_proposto -n 5
    python tuning/irace/bin/smoke_test.py --iters 20 -n 10

Saída: relatório por configuração e um veredito final. Código de saída != 0
quando alguma avaliação falha.
"""

from __future__ import annotations

import argparse
import math
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_RAIZ = Path(__file__).resolve().parents[3]

_LINHA = re.compile(
    r'^(?P<nome>\w+)\s+"(?P<switch>[^"]+)"\s+(?P<tipo>[roci])(?P<escala>,log)?\s+'
    r'(?P<dominio>.+?)(?:\s*\|\s*(?P<cond>.+))?$'
)

# Secoes do formato irace 4.x ([global], [forbidden], [conditions]): nao contem
# declaracao de parametro e sao ignoradas pelo smoke test.
_SECAO = re.compile(r'^\[\w+\]')


# ══════════════════════════════════════════════════════════════════════════════
# Leitura do parameters.txt
# ══════════════════════════════════════════════════════════════════════════════


def ler_parametros(caminho: Path) -> List[Dict[str, Any]]:
    """Interpreta tipos, domínios e condições do arquivo de parâmetros irace."""
    params: List[Dict[str, Any]] = []
    for n_linha, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), 1):
        s = linha.strip()
        if not s or s.startswith("#"):
            continue
        if _SECAO.match(s):
            break  # a partir daqui e [global]/[forbidden], nao ha mais parametro
        m = _LINHA.match(s)
        if not m:
            raise SystemExit(f"{caminho.name}:{n_linha}: linha nao parseada:\n  {s}")
        d = m.groupdict()
        d["dominio"] = d["dominio"].strip()
        # Escala logaritmica: irace 4.x declara no TIPO ("r,log"); versoes
        # antigas do projeto declaravam no dominio. Aceita as duas formas.
        d["log"] = bool(d.pop("escala")) or d["dominio"].endswith(",log")
        if d["dominio"].endswith(",log"):
            d["dominio"] = d["dominio"][:-4].strip()
        params.append(d)
    return params


def _valores_categoricos(dominio: str) -> List[str]:
    """Extrai as categorias textuais declaradas no domínio."""
    interno = dominio.strip().lstrip("(").rstrip(")")
    return [v.strip().strip('"') for v in interno.split(",")]


def _faixa(dominio: str) -> tuple[float, float]:
    """Converte os dois limites textuais de um domínio numérico."""
    interno = dominio.strip().lstrip("(").rstrip(")")
    lo, hi = interno.split(",")
    return float(lo), float(hi)


# ══════════════════════════════════════════════════════════════════════════════
# Condições (subconjunto do que o irace aceita)
# ══════════════════════════════════════════════════════════════════════════════


def condicao_satisfeita(cond: Optional[str], config: Dict[str, str]) -> bool:
    """
    Avalia condições do tipo ``a == "x"`` e ``a == "x" & b == "y"``.

    É o subconjunto usado nos cenários do projeto. Uma condição que referencie
    parâmetro ainda não sorteado (ou desativado) é considerada FALSA, mesmo
    comportamento do irace.
    """
    if not cond:
        return True
    for termo in cond.split("&"):
        termo = termo.strip()
        m = re.match(r'(\w+)\s*==\s*"?([^"\s]+)"?', termo)
        if not m:
            raise SystemExit(f"condicao nao suportada pelo smoke test: {termo!r}")
        nome, esperado = m.group(1), m.group(2)
        if config.get(nome) != esperado:
            return False
    return True


def sortear_config(params: List[Dict[str, Any]], rng: random.Random) -> Dict[str, str]:
    """Sorteia uma configuração respeitando as condições de ativação."""
    config: Dict[str, str] = {}
    for p in params:
        if not condicao_satisfeita(p["cond"], config):
            continue  # inativo: o irace não passa o switch
        if p["tipo"] == "c" or p["tipo"] == "o":
            valor = rng.choice(_valores_categoricos(p["dominio"]))
        elif p["tipo"] == "i":
            lo, hi = _faixa(p["dominio"])
            if p["log"]:
                valor = str(int(round(math.exp(rng.uniform(math.log(lo), math.log(hi))))))
            else:
                valor = str(rng.randint(int(lo), int(hi)))
        else:  # real
            lo, hi = _faixa(p["dominio"])
            if p["log"]:
                valor = f"{math.exp(rng.uniform(math.log(lo), math.log(hi))):.6f}"
            else:
                valor = f"{rng.uniform(lo, hi):.6f}"
        config[p["nome"]] = valor
    return config


# ══════════════════════════════════════════════════════════════════════════════
# Validação do default.txt
# ══════════════════════════════════════════════════════════════════════════════


def validar_default(caminho: Path, params: List[Dict[str, Any]]) -> List[str]:
    """Confere ordem, valores e condições da configuração de referência contra o domínio."""
    problemas: List[str] = []
    linhas = [
        linha for linha in caminho.read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.lstrip().startswith("#")
    ]
    if len(linhas) < 2:
        return [f"{caminho.name}: esperava cabecalho + >=1 linha de valores"]

    nomes_default = linhas[0].split()
    nomes_params = [p["nome"] for p in params]
    if nomes_default != nomes_params:
        faltando = set(nomes_params) - set(nomes_default)
        sobrando = set(nomes_default) - set(nomes_params)
        if faltando:
            problemas.append(f"default.txt nao tem: {sorted(faltando)}")
        if sobrando:
            problemas.append(f"default.txt tem a mais: {sorted(sobrando)}")
        if not faltando and not sobrando:
            problemas.append("default.txt tem os mesmos nomes, mas em ORDEM diferente")

    for i, linha in enumerate(linhas[1:], 1):
        vals = linha.split()
        if len(vals) != len(nomes_default):
            problemas.append(
                f"default.txt linha {i}: {len(vals)} valores para "
                f"{len(nomes_default)} colunas"
            )
            continue
        cfg = {n: v for n, v in zip(nomes_default, vals, strict=False) if v != "NA"}
        for p in params:
            ativo = condicao_satisfeita(p["cond"], cfg)
            valor = dict(zip(nomes_default, vals, strict=False)).get(p["nome"])
            if ativo and valor == "NA":
                problemas.append(
                    f"default.txt linha {i}: {p['nome']} esta ATIVO pela condicao "
                    "mas vale NA"
                )
            if not ativo and valor != "NA":
                problemas.append(
                    f"default.txt linha {i}: {p['nome']} esta INATIVO "
                    f"(cond: {p['cond']}) mas vale {valor}"
                )
    return problemas


# ══════════════════════════════════════════════════════════════════════════════
# Execução
# ══════════════════════════════════════════════════════════════════════════════


def montar_argv(config: Dict[str, str], params: List[Dict[str, Any]]) -> List[str]:
    """Traduz os valores da configuração para os switches esperados pelo target."""
    por_nome = {p["nome"]: p for p in params}
    argv: List[str] = []
    for nome, valor in config.items():
        argv.append(por_nome[nome]["switch"].strip())
        argv.append(valor)
    return argv


def escolher_runner(modo: str, tempo_max_s: float, iters: int) -> tuple:
    """
    Decide COMO invocar o target-runner, respeitando a plataforma.

    O wrapper `tuning/irace/target-runner` é um script bash com shebang, o
    Windows não sabe executá-lo (`WinError 2`), e o próprio irace esbarra no
    mesmo limite. Por isso existe o `target-runner.bat`, equivalente nativo.

    Retorna ``(prefixo_do_comando, rótulo_para_o_relatório)``.

    Modos:
      ``auto``   (padrão), bash se houver; senão o .bat no Windows; senão
                 chama o ``target_runner.py`` direto, com os mesmos switches
                 fixos que os wrappers aplicam.
      ``bash``: força o wrapper bash (Linux/macOS/Git Bash/WSL).
      ``bat``: força o wrapper .bat (Windows).
      ``python``: pula os wrappers. Útil para isolar: se o .py passa e o
                 wrapper falha, o defeito está no wrapper, não no solver.
    """
    base = _RAIZ / "tuning" / "irace"
    sh = base / "target-runner"
    bat = base / "target-runner.bat"
    py = base / "target_runner.py"

    def _via_python() -> tuple:
        """Monta a chamada direta do target usando o Python e o orçamento selecionados."""
        import os

        return (
            [
                os.environ.get("TT_PYTHON") or sys.executable,
                str(py),
                "--solver", os.environ.get("TT_IRACE_SOLVER", "alns_proposto"),
                "--iters", str(iters),
                "--tempo-max-s", str(tempo_max_s),
                "--selecao-operador", os.environ.get("TT_IRACE_SELECAO", "selecao_reativa"),
            ],
            "target_runner.py (direto)",
        )

    if modo == "python":
        return _via_python()
    if modo == "bat":
        if not bat.exists():
            raise SystemExit(f"wrapper .bat inexistente: {bat}")
        return ([str(bat)], "target-runner.bat")
    if modo == "bash":
        if shutil.which("bash") is None:
            raise SystemExit(
                "bash nao encontrado no PATH. No Windows use --runner bat "
                "(ou rode por Git Bash / WSL)."
            )
        return (["bash", str(sh)], "target-runner (bash)")

    # auto
    if shutil.which("bash") is not None:
        return (["bash", str(sh)], "target-runner (bash)")
    if bat.exists():
        return ([str(bat)], "target-runner.bat")
    return _via_python()


def main() -> int:
    """Valida o cenário e testa chamadas do target sem depender de uma instalação do irace."""
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--cenario", default="smoke_toy")
    ap.add_argument("-n", "--n-configs", type=int, default=3)
    ap.add_argument("--instancia", default="data/instances/ufes/toy_UFES.ctt")
    ap.add_argument("--iters", type=int, default=20,
                    help="ORCAMENTO por avaliacao, em iteracoes do ALNS "
                         "(unidade adotada em 2026-09-01).")
    ap.add_argument("--tempo-max-s", type=float, default=60.0,
                    help="TETO DE SEGURANCA em segundos, nao o orcamento.")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument(
        "--runner",
        choices=["auto", "bash", "bat", "python"],
        default="auto",
        help=(
            "Como invocar o target-runner. 'auto' usa bash quando disponivel, "
            "o .bat no Windows, e o target_runner.py como ultimo recurso."
        ),
    )
    args = ap.parse_args()

    cen_dir = _RAIZ / "tuning" / "irace" / "scenarios" / args.cenario
    scenario = cen_dir / "scenario.txt"
    if not scenario.exists():
        raise SystemExit(f"cenario inexistente: {scenario}")

    # O cenario pode apontar para o parameters.txt de OUTRO cenario (o smoke_toy
    # reusa o do alns_proposto de proposito): segue a referencia declarada.
    txt = scenario.read_text(encoding="utf-8")

    def _campo(chave: str) -> Optional[Path]:
        """Resolve um caminho declarado no cenário relativamente à raiz do repositório."""
        m = re.search(rf'^{chave}\s*=\s*"([^"]+)"', txt, re.M)
        return _RAIZ / m.group(1) if m else None

    p_params = _campo("parameterFile")
    p_default = _campo("configurationsFile")
    if p_params is None or not p_params.exists():
        raise SystemExit(f"parameterFile nao encontrado: {p_params}")

    print(f"cenario ......... {args.cenario}")
    print(f"parameterFile ... {p_params.relative_to(_RAIZ)}")
    print(f"instancia ....... {args.instancia}")
    print(f"orcamento ....... {args.iters} iteracoes por avaliacao")
    print(f"teto de tempo ... {args.tempo_max_s}s\n")

    params = ler_parametros(p_params)
    print(f"[1/3] parameters.txt ....... {len(params)} parametros lidos, sintaxe OK")

    if p_default and p_default.exists():
        problemas = validar_default(p_default, params)
        if problemas:
            print(f"[2/3] default.txt .......... {len(problemas)} PROBLEMA(S):")
            for p in problemas:
                print(f"        - {p}")
            return 1
        print("[2/3] default.txt .......... coerente com parameters.txt")
    else:
        print("[2/3] default.txt .......... ausente (opcional)")

    prefixo, rotulo = escolher_runner(args.runner, args.tempo_max_s, args.iters)
    rng = random.Random(args.seed)
    falhas = 0

    print(f"[3/3] {rotulo} ........ {args.n_configs} configuracao(oes) sorteada(s)\n")
    for i in range(1, args.n_configs + 1):
        config = sortear_config(params, rng)
        argv = montar_argv(config, params)
        cmd = prefixo + [str(i), "1", str(1000 + i), args.instancia] + argv
        env_extra = {
            "TT_IRACE_ITERS": str(args.iters),
            "TT_IRACE_TEMPO_MAX_S": str(args.tempo_max_s),
        }
        import os

        env = {**os.environ, **env_extra}
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
        saida = proc.stdout.strip()
        ok = proc.returncode == 0 and len(saida.split()) == 2
        if ok:
            try:
                custo, tempo = (float(x) for x in saida.split())
            except ValueError:
                ok = False
        if ok:
            print(f"  config {i}: {len(config):2d} switches ativos -> custo={custo:.4f} tempo={tempo:.2f}s")
        else:
            falhas += 1
            print(f"  config {i}: FALHOU (exit={proc.returncode})")
            print(f"    stdout: {saida[:200]!r}")
            print(f"    stderr: {proc.stderr.strip()[:400]}")

    print()
    if falhas:
        print(f"VEREDITO: {falhas}/{args.n_configs} avaliacoes FALHARAM.")
        return 1
    print(f"VEREDITO: OK, {args.n_configs}/{args.n_configs} avaliacoes bem-sucedidas.")
    print("O encanamento esta funcional. O risco restante e do lado do R/irace:")
    if shutil.which("bash") is not None:
        print("  bash tuning/irace/bin/run_irace.sh " + args.cenario + " --check")
    else:
        print("  (sem bash no PATH, no Windows chame o irace direto:)")
        print(
            "  irace --scenario tuning/irace/scenarios/"
            + args.cenario
            + "/scenario.txt --target-runner tuning/irace/target-runner.bat --check"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
