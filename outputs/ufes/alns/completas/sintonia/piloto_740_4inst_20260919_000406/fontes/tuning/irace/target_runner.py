#!/usr/bin/env python3
"""
tuning/irace/target_runner.py
=============================

Avalia UMA configuracao de parametros em UMA instancia com UMA seed, e
imprime em stdout o custo (minimizado) que o irace vai usar no racing.

Este script e o unico ponto de acoplamento entre o irace e o codigo do
solver. Ele NAO modifica nada do pacote ``timetable``: apenas reusa as
portas publicas ja existentes:

    timetable.problems.ufes.contexto.montar_contexto   (parsing -> avaliador)
    timetable.solver.construtivos.ufes.construtivo.construir_solucao   (solucao inicial)
    timetable.solver.base.SOLVERS                    (adaptador uniforme)

Contrato do irace (targetRunner)
--------------------------------
Invocacao::

    target_runner.py <config_id> <instance_id> <seed> <instance> [--param valor ...]

Saida esperada em stdout (uma linha)::

    <custo> <tempo_s>

Qualquer erro deve ir para stderr e retornar exit code != 0, o irace
aborta e mostra a mensagem, o que e o comportamento desejado (falha
silenciosa mascarada como custo alto corromperia o racing).

Traducao dos parametros
-----------------------
Cada switch ``--nome-do-parametro`` e convertido para a chave
``nome_do_parametro`` do dict ``PARAMETROS_ALNS`` / ``PARAMETROS_ALNS_SBPO``
de ``timetable/solver/alns/ufes/config.py``. Chaves desconhecidas geram erro (mesma
filosofia anti-typo do ``config/ufes/experimento.toml``).

Funcao de custo
---------------
    custo = FO_best + PENALIDADE_NAO_ALOCADA_EXTERNA * nao_alocadas

A penalidade externa e MAIOR que a usada internamente pelo SA para
garantir ordenacao lexicografica de fato: qualquer solucao com aula nao
alocada perde para qualquer solucao completa. Solucao com hard violado
recebe custo INVIAVEL (constante grande), nao deve acontecer, mas se
acontecer o irace elimina a configuracao no racing em vez de quebrar.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import os
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict

# ── Raiz do projeto no sys.path (permite rodar sem instalar o pacote) ────────
_RAIZ = Path(__file__).resolve().parents[2]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.experiments.armazenamento import area_teste  # noqa: E402
from timetable.solver.base import SOLVERS  # noqa: E402
from timetable.solver.alns.ufes.config import (  # noqa: E402
    PARAMETROS_ALNS,
)
from timetable.solver.alns.ufes.algoritmo import REPAIR_OPERATOR_STATES  # noqa: E402
from timetable.solver.alns.ufes.destrutivos import DESTROY_OPS_DISPONIVEIS  # noqa: E402


def _registrar_aviso(nome: str, texto: str, *, acumular: bool = False) -> None:
    """Guarda avisos na campanha ou substitui o último aviso de teste direto."""
    try:
        execdir = os.environ.get("TT_IRACE_EXECDIR")
        if execdir:
            # Na campanha, conservar o primeiro diagnóstico ou acumular ocorrências.
            with (Path(execdir) / nome).open(
                "a" if acumular else "x", encoding="utf-8"
            ) as arquivo:
                arquivo.write(texto)
        else:
            with area_teste(_RAIZ, Path(nome).stem) as saida:
                (saida / nome).write_text(texto, encoding="utf-8")
    except (OSError, ValueError):
        pass  # Diagnóstico não pode derrubar a avaliação nem poluir stdout/stderr.

# ══════════════════════════════════════════════════════════════════════════════
# Constantes do protocolo de avaliacao (FIXAS durante toda a campanha irace)
# ══════════════════════════════════════════════════════════════════════════════

# ── ORCAMENTO POR AVALIACAO: ITERACOES, NAO TEMPO (decisao de 2026-09-01) ────
# Ate 31/08 o orcamento era `tempo_max_s`. A medicao feita com
# bin/medir_paralelismo.py na maquina do experimento (i5-1334U: 2 P-cores e
# 8 E-cores) mostrou que o tempo NAO e uma unidade valida ali. Rodando a MESMA
# configuracao, com a MESMA semente e o MESMO tempo_max_s, em processos
# simultaneos:
#     K=1  96 iteracoes                  (max/min 1,00)
#     K=2  72 a 74                       (max/min 1,03)
#     K=4  52 a 92                       (max/min 1,77)
#     K=6  47 a 73                       (max/min 1,55)
# A partir de 4 processos o escalonador espalha os workers entre P-cores e
# E-cores, e o orcamento efetivo varia ate 77%. O racing passaria a medir sorte
# de escalonamento junto com qualidade de parametro.
#
# Com orcamento em ITERACOES toda avaliacao executa o mesmo numero de iteracoes,
# em qualquer nucleo e em qualquer maquina: a heterogeneidade passa a afetar so
# a parede, que nao entra em nenhuma comparacao. Resolve tambem a limitacao de
# reprodutibilidade registrada no README (item 4).
#
# CONTRAPARTIDA, que vai declarada: configuracoes com `fracao_destroy` e
# `repair_k_regret` maiores fazem mais trabalho POR iteracao, entao o orcamento
# em CPU deixa de ser igual entre configuracoes. Essa diferenca e deterministica
# e atribuivel ao parametro, ao contrario do ruido de escalonamento. A unidade
# mais justa seria o numero de avaliacoes da funcao objetivo, que exigiria um
# contador em timetable/problems/ufes/evaluation/avaliador.py (nao existe hoje).
# ─────────────────────────────────────────────────────────────────────────────

# Peso externo de cada aula nao alocada no custo reportado ao irace.
# Deve dominar a FO soft de qualquer instancia do conjunto.
PENALIDADE_NAO_ALOCADA_EXTERNA = 1_000_000.0

# Custo atribuido quando a solucao final viola restricao hard.
CUSTO_INVIAVEL = 1e12

# Construtivo usado para gerar a solucao inicial de TODA rodada do tuning.
# Mantido fixo: o objeto do tuning e o ALNS, nao o construtivo.
CONSTRUTIVO_PADRAO = "fo_gulosa_cpp"

# Variante da soft janelas_professor (decisao de projeto: períodos vagos entre aulas).
VARIANTE_JANELAS = "periodos_vagos"

# Chaves cujo valor vem do irace como "0"/"1" e deve virar bool.
CHAVES_BOOL = {
    "destroy_limit_decrescente",
    "penalidade_adaptativa",
    "normalizar_pesos_por_tempo",
    "reheat_ativo",
    "usar_scores_kiefer",
    "debug",
    "checar_regras_de_dominio",
}

# Chaves que devem permanecer string (categoricas).
CHAVES_STR = {
    "selecao_operador",
    "temperatura_inicial_modo",
    "operador_referencia_tempo",
}

# Chaves inteiras.
CHAVES_INT = {
    "iters",
    "minimo_destroy",
    "tamanho_segmento",
    "selecao_reativa_b",
    "max_iters_sem_melhoria",
    "worst_sample_size",
    "reheat_iters",
    "repair_k_regret",
    "repair_noise_prioridade",
    "iters_por_ciclo",
    "k_regret",
}


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════


def _coagir(chave: str, valor: str) -> Any:
    """Converte o valor textual vindo do irace para o tipo esperado pelo solver."""
    if chave in CHAVES_STR:
        return valor
    if chave in CHAVES_BOOL:
        return valor.strip().lower() in {"1", "true", "sim", "yes"}
    if chave in CHAVES_INT:
        return int(round(float(valor)))
    return float(valor)


def _parse_overrides(extras: list[str], validos: Dict[str, Any]) -> Dict[str, Any]:
    """
    Converte ``["--fracao-destroy", "0.22", ...]`` em ``{"fracao_destroy": 0.22}``.

    Levanta ``SystemExit`` com mensagem clara se aparecer uma chave que nao
    existe no dict de parametros do solver (protecao contra typo no
    parameters.txt).
    """
    overrides: Dict[str, Any] = {}
    i = 0
    while i < len(extras):
        token = extras[i]
        if not token.startswith("--"):
            raise SystemExit(f"[target_runner] token inesperado (esperava --switch): {token!r}")
        chave = token[2:].replace("-", "_")
        if i + 1 >= len(extras):
            raise SystemExit(f"[target_runner] switch sem valor: {token!r}")
        if chave not in validos:
            raise SystemExit(
                f"[target_runner] parametro desconhecido: {chave!r}. "
                f"Chaves validas: {sorted(validos)}"
            )
        overrides[chave] = _coagir(chave, extras[i + 1])
        i += 2
    return overrides


def _custo(avaliacao: Any, nao_alocadas: int) -> float:
    if not avaliacao.hard_ok:
        return CUSTO_INVIAVEL
    return float(avaliacao.objetivo) + PENALIDADE_NAO_ALOCADA_EXTERNA * nao_alocadas


# ══════════════════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════════════════


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("config_id")
    parser.add_argument("instance_id")
    parser.add_argument("seed", type=int)
    parser.add_argument("instance")
    parser.add_argument(
        "--solver",
        default="alns_proposto",
        choices=["alns_proposto"],
        help="Qual solver esta sendo sintonizado. Define o dict base de parametros.",
    )
    parser.add_argument(
        "--construtivo",
        default=None,
        help="Obsoleto: iniciais são carregadas de --dir-construtivos.",
    )
    parser.add_argument(
        "--iters",
        type=int,
        default=None,
        help=(
            "ORCAMENTO POR AVALIACAO, em iteracoes do ALNS. Unidade adotada em "
            "2026-09-01 no lugar do tempo (ver o bloco ORCAMENTO no cabecalho). "
            "Quando informado, max_iters_sem_melhoria e desativado para que "
            "TODA avaliacao execute exatamente este numero de iteracoes."
        ),
    )
    parser.add_argument(
        "--tempo-max-s",
        type=float,
        default=None,
        help=(
            "Com --iters: TETO DE SEGURANCA em segundos, para que uma "
            "configuracao patologica nao trave a campanha. Nao e o orcamento. "
            "Sem --iters: orcamento de tempo por rodada (modo legado)."
        ),
    )
    parser.add_argument(
        "--selecao-operador",
        default=None,
        choices=["selecao_reativa"],
        help=(
            "Mecanismo de selecao de operadores. FIXADO pelo target-runner, fora "
            "do espaco de busca do irace: o irace sintoniza os PARAMETROS do "
            "metodo, nao ESCOLHE o metodo. Ver o cabecalho de parameters.txt."
        ),
    )
    parser.add_argument("--dir-construtivos", type=Path, default=None)
    parser.add_argument("--protocolo", type=Path, default=os.environ.get("TT_IRACE_PROTOCOLO"))
    args, extras = parser.parse_known_args(argv)
    if args.construtivo is not None:
        parser.error("--construtivo foi substituído pelo melhor construtivo salvo.")

    base = PARAMETROS_ALNS
    overrides = _parse_overrides(extras, base)
    manifesto_iniciais = os.environ.get("TT_IRACE_INICIAIS_MANIFESTO")
    exigir_manifesto = args.dir_construtivos is None or bool(manifesto_iniciais)
    if manifesto_iniciais:
        from timetable.experiments.artefatos import sha256_arquivo

        if sha256_arquivo(manifesto_iniciais) != os.environ.get("TT_IRACE_INICIAIS_SHA256"):
            raise ValueError("Manifesto de iniciais mudou durante a campanha irace.")
        pasta = Path(manifesto_iniciais).parent
        if args.dir_construtivos and args.dir_construtivos.resolve() != pasta.resolve():
            raise ValueError("Diretório explícito diverge das iniciais congeladas do irace.")
        args.dir_construtivos = pasta
    if args.dir_construtivos is None:
        from timetable.experiments.artefatos import diretorio_iniciais_padrao
        args.dir_construtivos = diretorio_iniciais_padrao()

    params: Dict[str, Any] = dict(base)
    params.update(overrides)
    params["debug"] = False
    if args.tempo_max_s is not None:
        params["tempo_max_s"] = args.tempo_max_s
    if args.iters is not None:
        # Orcamento por ITERACOES. `max_iters_sem_melhoria` PRECISA sair do
        # caminho: se a parada por estagnacao disparar antes, a avaliacao roda
        # menos iteracoes que as outras e a igualdade de orcamento, que e todo
        # o motivo desta unidade, se perde.
        params["iters"] = args.iters
        params["max_iters_sem_melhoria"] = args.iters + 1
    if args.selecao_operador is not None and "selecao_operador" in base:
        params["selecao_operador"] = args.selecao_operador

    protocolo = {}
    if args.protocolo is not None:
        from timetable.experiments.protocolo_irace import (
            carregar_protocolo, conferir_ambiente, parametros_protocolo,
        )
        protocolo = carregar_protocolo(args.protocolo)
        conferir_ambiente(protocolo)
        valores = dict(overrides)
        if args.selecao_operador is not None:
            valores["selecao_operador"] = args.selecao_operador
        params = parametros_protocolo(
            protocolo, valores, iters=args.iters, tempo_max_s=args.tempo_max_s,
        )

    # O irace executa o targetRunner com cwd = execDir. As instancias do
    # train.txt/test.txt sao relativas a RAIZ do projeto, entao resolvemos
    # aqui em vez de depender do cwd.
    caminho = Path(args.instance)
    if not caminho.is_absolute() and not caminho.exists():
        caminho = _RAIZ / caminho
    if not caminho.exists():
        raise SystemExit(f"[target_runner] instancia nao encontrada: {args.instance!r}")

    # ══════════════════════════════════════════════════════════════════════
    # GUARDA DO REGIME DA SELECAO REATIVA (2026-09-04)
    #
    # A selecao reativa recalcula as probabilidades a cada B iteracoes e estima
    # M_i com as amostras do segmento. Com P = max(|D|, |R|) operadores, um
    # segmento da B/P amostras por operador. Para o mecanismo ADAPTAR valem
    # duas condicoes ao mesmo tempo:
    #
    #       amostras por operador  m = B / P     >= 5
    #       recalculos             S = I / B     >= 5
    #
    # Alem disso, o `escolher()` gasta as primeiras |D| iteracoes em warm-up,
    # sorteando da fila de operadores nunca escolhidos, sem consultar
    # probabilidade nenhuma.
    #
    # POR QUE ESTE GUARDA EXISTE. Ate 2026-09-04 a campanha rodava com B = 100,
    # I = 200 e P = 16: 2 recalculos, 6 amostras por operador de destroy, e
    # metade da busca em regime uniforme. O mecanismo que e a contribuicao
    # central da dissertacao estava INERTE no regime sintonizado, e nada no
    # pipeline avisava. Este bloco faz o pipeline avisar.
    #
    # Como o aviso de orcamento, vai para ARQUIVO, nunca para stdout ou stderr:
    # o irace exige que o targetRunner imprima no maximo dois numeros.
    # ══════════════════════════════════════════════════════════════════════
    if params.get("selecao_operador") == "selecao_reativa" and args.iters:
        _B = int(params.get("selecao_reativa_b") or 0)
        _D = params.get("destroy_ops_ativos")
        _R = params.get("repair_ops_ativos")
        _P = max(
            len(_D) if _D else len(DESTROY_OPS_DISPONIVEIS),
            len(_R) if _R else len(REPAIR_OPERATOR_STATES),
        )
        if _B > 0:
            _m = _B / _P
            _S = args.iters // _B
            if _m < 5 or _S < 5:
                _registrar_aviso(
                    "avisos_selecao_reativa.log",
                    "POUCOS SEGMENTOS OU AMOSTRAS PARA A SELECAO REATIVA.\n"
                    f"  B = {_B} iteracoes por segmento\n"
                    f"  P = {_P} operadores na maior das duas distribuicoes\n"
                    f"  I = {args.iters} iteracoes por avaliacao\n"
                    f"  amostras por operador por segmento m = B/P = {_m:.2f}"
                    f"   (minimo recomendado 5)\n"
                    f"  recalculos S = I/B = {_S}"
                    f"   (minimo recomendado 5)\n"
                    f"  warm-up consome as primeiras {_P} iteracoes\n"
                    "\n"
                    "Para satisfazer as duas condicoes: B = 5*P e I = 5*B,\n"
                    f"ou seja B = {5 * _P} e I = {25 * _P} com o portfolio atual.\n"
                    "O caminho barato e reduzir P pela triagem de sensibilidade,\n"
                    "nao aumentar I: a parede da campanha e linear em I.\n"
                    "Ver docs/espaco_de_busca.md, secoes 7 e 7b.\n"
                )

    t0 = time.perf_counter()

    rng = random.Random(args.seed)
    from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos
    perfil = carregar_perfil_pesos(os.environ.get("TT_IRACE_PESOS_SOFT"))
    hash_esperado = os.environ.get("TT_IRACE_PESOS_SHA256")
    if hash_esperado and perfil["sha256"] != hash_esperado:
        raise ValueError("O perfil congelado de pesos da campanha foi modificado.")
    ctx = montar_contexto(caminho, variante_janelas=VARIANTE_JANELAS,
                         perfil_pesos=perfil)

    from timetable.experiments.construcao import caminho_inicial
    from timetable.experiments.artefatos import carregar_inicial
    inicial = caminho_inicial(_RAIZ, caminho, args.dir_construtivos)
    sol, inicial_dados = carregar_inicial(inicial, caminho, ctx,
                             seed_esperada=protocolo.get("seed_construcao"),
                             manifesto_obrigatorio=exigir_manifesto)
    # Mesma construção congelada para todas as configurações e sementes.
    res = SOLVERS[args.solver](sol, ctx, params=params, rng=rng)

    # Se o TETO de tempo cortou antes de completar as iteracoes, esta avaliacao
    # recebeu orcamento MENOR que as demais. Nao ha como desfazer, mas tem de
    # ficar registrado: se aparecer com frequencia, o teto esta baixo demais e
    # os resultados nao sao comparaveis.
    #
    # O AVISO VAI PARA ARQUIVO, NUNCA PARA stdout OU stderr. Defeito observado
    # em 31/08/2026: a versao anterior escrevia em stderr, o irace captura as
    # duas saidas juntas e exige no maximo dois numeros, e a campanha inteira
    # morreu com "The output of targetRunner should not be more than two
    # numbers!". Em caminho de SUCESSO este script nao imprime mais nada alem da
    # linha "<custo> <tempo>". So o caminho de FALHA escreve em stderr, e ali e
    # correto: o processo sai com codigo 1 e o irace deve tratar como falha.
    #
    # O arquivo vai para TT_IRACE_EXECDIR, que os wrappers capturam do cwd com que
    # o irace os chama (o execDir da campanha) ANTES de mudarem para a raiz do
    # projeto. Assim o aviso fica ao lado do irace.Rdata daquela corrida.
    if args.iters is not None and int(res.iteracoes) < args.iters:
        _registrar_aviso(
            "avisos_orcamento.log",
            f"orcamento cortado pelo teto de tempo: "
            f"{int(res.iteracoes)} de {args.iters} iteracoes | "
            f"config={args.config_id} par={args.instance_id} "
            f"semente={args.seed} instancia={args.instance}\n",
            acumular=True,
        )

    nao_alocadas = len(ctx.aulas) - res.solucao_best.total_alocadas()
    custo = _custo(res.avaliacao_best, nao_alocadas)
    tempo = time.perf_counter() - t0

    # Persistência ocorre depois da busca e da medição histórica de tempo.
    # O custo, o RNG e o critério de seleção do racing permanecem os mesmos.
    if os.environ.get("TT_IRACE_CAPTURAR_RESULTADOS") == "1":
        from timetable.experiments.artefatos import sha256_arquivo
        from timetable.experiments.irace_resultados import registrar_avaliacao
        from timetable.utils.solution_serializer import serializar_solucao

        aval = ctx.avaliador.avaliar(res.solucao_best)
        if (aval.hard_ok != res.avaliacao_best.hard_ok
                or aval.soft_custos != res.avaliacao_best.soft_custos
                or aval.objetivo != res.avaliacao_best.objetivo):
            raise ValueError("A validação completa diverge da avaliação retornada pelo ALNS.")
        orcamento_completo = args.iters is None or int(res.iteracoes) == args.iters
        factivel = bool(aval.hard_ok and nao_alocadas == 0)
        registrar_avaliacao(
            Path(os.environ["TT_IRACE_EXECDIR"]),
            {"versao": 1, "config_id": args.config_id, "instance_id": args.instance_id,
             "instancia": args.instance, "instancia_sha256": sha256_arquivo(caminho),
             "seed_alns": args.seed, "inicial_sha256": sha256_arquivo(inicial),
             "seed_construcao": inicial_dados["seed_construcao"],
             "custo_irace": custo, "fo": float(aval.objetivo),
             "soft_custos": aval.soft_custos, "soft_penalidades": aval.soft_penalidades,
             "hard_ok": bool(aval.hard_ok), "nao_alocadas": nao_alocadas,
             "factivel": factivel, "elegivel": factivel and orcamento_completo,
             "iteracoes_previstas": args.iters, "iteracoes_executadas": int(res.iteracoes),
             "teto_tempo_s": params.get("tempo_max_s"), "tempo_s": tempo,
             "historico_fo": res.resultado_bruto.historico_fo,
             "orcamento_completo": orcamento_completo,
             "motivo_termino": ("iteracoes" if args.iters and orcamento_completo else
                                "teto_tempo" if args.iters else "protocolo_tempo")},
            params, serializar_solucao(res.solucao_best, aulas=ctx.aulas), asdict(aval),
        )

    # Linha unica consumida pelo irace: "<custo> <tempo>"
    print(f"{custo:.6f} {tempo:.3f}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001  (falha deve ser visivel ao irace)
        print(f"[target_runner] ERRO: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
