"""
scripts/sensibilidade_alns.py
=============================

Análise de sensibilidade do ALNS (Kiefer et al. 2017) — replica as
**Tabelas 10 e 11** do artigo.

Tabela 10 — Operator statistics
    Para cada operador (destroy ou repair), executa o ALNS com aquele
    operador **removido** da roleta e compara a FO média com a baseline
    (ALNS completo). Reporta a deterioração percentual.

Tabela 11 — Sensitivity analysis
    Executa o ALNS com cada **feature** desligada uma de cada vez:
        - ALNS without noise operators           (sem 2stage_*_noise / *_noise)
        - ALNS without decreasing the destroy    (n_max constante)
        - ALNS without temperature reheats       (reheats desligados)
        - ALNS without accepting infeasible      (rejeita inviáveis)
        - Uniform operator selection             (pesos fixos em 1.0)
        - Uniform + sem ruído                    (combinação da Tabela 11)
    Reporta a deterioração percentual de cada variante.

Convenção:
    deterioration_pct = (FO_media_variante - FO_media_baseline)
                        / max(FO_media_baseline, eps) * 100

Uso
---
    python -m scripts.sensibilidade_alns \\
        --instancia data/instances/toy_UFES.ctt \\
        --tempo 60 \\
        --n-runs 3 \\
        --saida outputs/sensibilidade/sensibilidade_alns.xlsx

Para uma rodada longa reproduzindo o protocolo do artigo (10 runs,
480 s por run nas 21 instâncias comp01..comp21), recomenda-se invocar
em loop externo (Makefile, snakemake, etc.).
"""
from __future__ import annotations

import argparse
import copy
import logging
import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd

from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios as construir_dominios
from timetable.evaluation.avaliador import Avaliador
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.parsing.parser_ctt import load_ctt
from timetable.solver.alns_kiefer import (
    ResultadoALNSKiefer,
    alns_kiefer_search,
)
from timetable.solver.alns_kiefer.parametros import (
    PARAMETROS_ALNS_KIEFER,
)
from timetable.solver.construtivo import (
    construir_solucao_guloso_restricao_mrv_lcv,
)


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------
# Definições das ablations (Tabela 11)
# ---------------------------------------------------------------------

@dataclass(frozen=True)
class FeatureAblation:
    """Descreve uma ablation a aplicar sobre PARAMETROS_ALNS_KIEFER."""

    nome: str
    descricao: str
    # Mutações sobre os parâmetros (chave → valor). Aplicadas como
    # ``parametros.update(mutacoes)`` antes de cada run.
    mutacoes: Dict[str, Any]


def _features_padrao() -> List[FeatureAblation]:
    """Lista das ablations da Tabela 11 do artigo."""
    # Listas-base
    repair_padrao = list(PARAMETROS_ALNS_KIEFER["repair_operadores"])
    repair_sem_ruido = [r for r in repair_padrao if "noise" not in r]

    return [
        FeatureAblation(
            nome="sem_ruido",
            descricao="ALNS without noise operators",
            mutacoes={"repair_operadores": tuple(repair_sem_ruido)},
        ),
        FeatureAblation(
            nome="sem_destroy_decrescente",
            descricao="ALNS without decreasing the destroy limit",
            mutacoes={"destroy_limit_decrescente": False},
        ),
        FeatureAblation(
            nome="sem_reheats",
            descricao="ALNS without temperature reheats",
            mutacoes={"reheats_ativados": False},
        ),
        FeatureAblation(
            nome="sem_aceitar_inviaveis",
            descricao="ALNS without accepting infeasible solutions",
            mutacoes={"aceitar_inviaveis": False},
        ),
        FeatureAblation(
            nome="selecao_uniforme",
            descricao="Uniform operator selection (no adaptation)",
            mutacoes={"adaptar_pesos": False},
        ),
        FeatureAblation(
            nome="selecao_uniforme_sem_ruido",
            descricao="Uniform operator selection, without noise operators",
            mutacoes={
                "adaptar_pesos": False,
                "repair_operadores": tuple(repair_sem_ruido),
            },
        ),
    ]


# ---------------------------------------------------------------------
# Bundle de contexto da instância
# ---------------------------------------------------------------------

@dataclass
class ContextoInstancia:
    nome: str
    caminho: Path
    problema: Any
    aulas: List[Any]
    doms: Dict[str, List[Any]]
    cache: Any
    avaliador: Avaliador
    sol_inicial: Any
    pesos_soft: Dict[str, float]


def _carregar_contexto(
    caminho_instancia: Path,
    *,
    variante_janelas: str,
    seed_construtivo: int,
) -> ContextoInstancia:
    """Carrega instância, expande aulas, monta domínios, gera solução inicial."""
    problema = load_ctt(str(caminho_instancia))
    aulas = expandir_aulas(problema)
    doms = construir_dominios(problema, aulas)
    cache = construir_cache_hard(problema)

    pesos_soft = problema.pesos_soft if problema.pesos_soft else {
        "estabilidade_sala":     2.0,
        "janelas_professor":     1.0,
        "estabilidade_horario":  3.0,
        "compactacao_curriculo": 1.0,
        "optativas_turno":       1.0,
    }
    avaliador = Avaliador(
        problema, aulas, cache_hard=cache,
        pesos_soft=pesos_soft, variante_janelas=variante_janelas,
    )

    rng_c = random.Random(seed_construtivo)
    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=problema, aulas=aulas, doms=doms,
        cache=cache, avaliador=avaliador, rng=rng_c,
    )
    return ContextoInstancia(
        nome=caminho_instancia.stem,
        caminho=caminho_instancia,
        problema=problema,
        aulas=aulas,
        doms=doms,
        cache=cache,
        avaliador=avaliador,
        sol_inicial=resc.solucao,
        pesos_soft=pesos_soft,
    )


# ---------------------------------------------------------------------
# Bloco de runs
# ---------------------------------------------------------------------

@dataclass
class SumarioVariante:
    nome: str
    descricao: str
    fos: List[float] = field(default_factory=list)
    iters: List[int] = field(default_factory=list)
    tempos: List[float] = field(default_factory=list)

    @property
    def fo_media(self) -> float:
        return sum(self.fos) / len(self.fos) if self.fos else float("inf")

    @property
    def fo_min(self) -> float:
        return min(self.fos) if self.fos else float("inf")

    @property
    def fo_max(self) -> float:
        return max(self.fos) if self.fos else float("inf")


def _rodar_variante(
    *,
    ctx: ContextoInstancia,
    parametros: Dict[str, Any],
    seeds: Sequence[int],
    tempo_max_s: float,
    rotulo: str,
) -> SumarioVariante:
    sumario = SumarioVariante(nome=rotulo, descricao=parametros.get("_descricao", rotulo))
    for seed in seeds:
        sol_run = copy.deepcopy(ctx.sol_inicial)
        t0 = time.perf_counter()
        res: ResultadoALNSKiefer = alns_kiefer_search(
            sol=sol_run,
            problema=ctx.problema,
            aulas=ctx.aulas,
            doms=ctx.doms,
            avaliador=ctx.avaliador,
            cache=ctx.cache,
            parametros={k: v for k, v in parametros.items() if not k.startswith("_")},
            tempo_max_s=tempo_max_s,
            seed=seed,
            pre_estimar_iters=False,  # mais rápido e determinístico
        )
        dt = time.perf_counter() - t0
        sumario.fos.append(float(res.avaliacao_best_global.objetivo))
        sumario.iters.append(int(res.iteracoes_executadas))
        sumario.tempos.append(dt)
        logger.info(
            "[%s] seed=%d  FO=%.4f  iters=%d  t=%.1fs",
            rotulo, seed, res.avaliacao_best_global.objetivo,
            res.iteracoes_executadas, dt,
        )
    return sumario


# ---------------------------------------------------------------------
# Driver principal
# ---------------------------------------------------------------------

def _deterioracao_pct(fo_media: float, fo_baseline: float) -> Optional[float]:
    if fo_baseline <= 1e-12:
        # Quando a baseline já é zero (ótimo), reportar deterioração
        # percentual perde sentido. Usa-se delta absoluto.
        if abs(fo_media - fo_baseline) < 1e-9:
            return 0.0
        return None
    return round((fo_media - fo_baseline) / fo_baseline * 100.0, 4)


def _df_baseline(
    *,
    instancia: str,
    sumario_baseline: SumarioVariante,
) -> pd.DataFrame:
    s = sumario_baseline
    return pd.DataFrame([{
        "instancia":   instancia,
        "variante":    s.nome,
        "n_runs":      len(s.fos),
        "fo_media":    round(s.fo_media, 4),
        "fo_min":      round(s.fo_min, 4),
        "fo_max":      round(s.fo_max, 4),
        "iters_media": int(round(sum(s.iters) / max(1, len(s.iters)))),
        "tempo_medio_s": round(
            sum(s.tempos) / max(1, len(s.tempos)), 2
        ),
    }])


def _df_ablations(
    *,
    instancia: str,
    rotulo_tabela: str,
    sumario_baseline: SumarioVariante,
    sumarios: Sequence[SumarioVariante],
) -> pd.DataFrame:
    linhas = []
    fo_baseline = sumario_baseline.fo_media
    for s in sumarios:
        linhas.append({
            "instancia":         instancia,
            "tabela":            rotulo_tabela,
            "variante":          s.nome,
            "descricao":         s.descricao,
            "n_runs":            len(s.fos),
            "fo_media":          round(s.fo_media, 4),
            "fo_min":            round(s.fo_min, 4),
            "fo_max":            round(s.fo_max, 4),
            "fo_baseline":       round(fo_baseline, 4),
            "deterioration_pct": _deterioracao_pct(s.fo_media, fo_baseline),
            "iters_media":       int(round(sum(s.iters) / max(1, len(s.iters)))),
            "tempo_medio_s":     round(sum(s.tempos) / max(1, len(s.tempos)), 2),
        })
    return pd.DataFrame(linhas)


def rodar_sensibilidade(
    *,
    caminho_instancia: Path,
    tempo_max_s: float,
    n_runs: int,
    seeds: Optional[Sequence[int]] = None,
    saida_xlsx: Optional[Path] = None,
    variante_janelas: str = "v1",
    pular_operadores: bool = False,
    pular_features: bool = False,
) -> Dict[str, pd.DataFrame]:
    """
    Executa todo o pipeline de sensibilidade.

    Args:
        caminho_instancia: arquivo .ctt da instância.
        tempo_max_s: orçamento de tempo por run.
        n_runs: número de runs por variante.
        seeds: seeds explícitas (default: 1..n_runs).
        saida_xlsx: caminho do XLSX a ser gerado (None desativa export).
        variante_janelas: variante do avaliador (v1, v2, ...).
        pular_operadores: pula análise da Tabela 10.
        pular_features: pula análise da Tabela 11.

    Returns:
        Dicionário com DataFrames produzidos:
            "baseline"          → linha-resumo da baseline
            "tabela10_operadores"
            "tabela11_features"
    """
    if seeds is None:
        seeds = list(range(1, n_runs + 1))
    seeds = list(seeds)

    logger.info(
        "[sensibilidade] instancia=%s  tempo=%.1fs  n_runs=%d  seeds=%s",
        caminho_instancia.name, tempo_max_s, n_runs, seeds,
    )

    ctx = _carregar_contexto(
        caminho_instancia,
        variante_janelas=variante_janelas,
        seed_construtivo=seeds[0],
    )

    parametros_base = dict(PARAMETROS_ALNS_KIEFER)

    # -----------------------------------------------------------------
    # Baseline (ALNS completo)
    # -----------------------------------------------------------------
    logger.info("[sensibilidade] baseline (ALNS completo)…")
    sumario_baseline = _rodar_variante(
        ctx=ctx, parametros={**parametros_base, "_descricao": "ALNS completo"},
        seeds=seeds, tempo_max_s=tempo_max_s, rotulo="baseline",
    )
    logger.info(
        "[sensibilidade] baseline FO média = %.4f sobre %d runs",
        sumario_baseline.fo_media, n_runs,
    )

    df_base = _df_baseline(
        instancia=ctx.nome, sumario_baseline=sumario_baseline,
    )

    # -----------------------------------------------------------------
    # Tabela 10 — remover um operador de cada vez
    # -----------------------------------------------------------------
    sumarios_op: List[SumarioVariante] = []
    if not pular_operadores:
        destroys = list(parametros_base["destroy_operadores"])
        repairs = list(parametros_base["repair_operadores"])

        for op in destroys:
            ablation = {
                **parametros_base,
                "destroy_operadores": tuple(o for o in destroys if o != op),
                "_descricao": f"sem destroy operator '{op}'",
            }
            if not ablation["destroy_operadores"]:
                logger.warning("Skip — não dá para remover o único destroy '%s'", op)
                continue
            logger.info("[sensibilidade] removendo destroy=%s", op)
            sumarios_op.append(_rodar_variante(
                ctx=ctx, parametros=ablation,
                seeds=seeds, tempo_max_s=tempo_max_s,
                rotulo=f"sem_destroy_{op}",
            ))

        for op in repairs:
            ablation = {
                **parametros_base,
                "repair_operadores": tuple(o for o in repairs if o != op),
                "_descricao": f"sem repair operator '{op}'",
            }
            if not ablation["repair_operadores"]:
                logger.warning("Skip — não dá para remover o único repair '%s'", op)
                continue
            logger.info("[sensibilidade] removendo repair=%s", op)
            sumarios_op.append(_rodar_variante(
                ctx=ctx, parametros=ablation,
                seeds=seeds, tempo_max_s=tempo_max_s,
                rotulo=f"sem_repair_{op}",
            ))

    df_t10 = _df_ablations(
        instancia=ctx.nome, rotulo_tabela="Tabela10_operadores",
        sumario_baseline=sumario_baseline, sumarios=sumarios_op,
    )

    # -----------------------------------------------------------------
    # Tabela 11 — desligar uma feature de cada vez
    # -----------------------------------------------------------------
    sumarios_feat: List[SumarioVariante] = []
    if not pular_features:
        for feat in _features_padrao():
            ablation = {**parametros_base, **feat.mutacoes, "_descricao": feat.descricao}
            logger.info("[sensibilidade] feature=%s (%s)", feat.nome, feat.descricao)
            sumarios_feat.append(_rodar_variante(
                ctx=ctx, parametros=ablation,
                seeds=seeds, tempo_max_s=tempo_max_s,
                rotulo=feat.nome,
            ))

    df_t11 = _df_ablations(
        instancia=ctx.nome, rotulo_tabela="Tabela11_features",
        sumario_baseline=sumario_baseline, sumarios=sumarios_feat,
    )

    # -----------------------------------------------------------------
    # Exportação
    # -----------------------------------------------------------------
    if saida_xlsx is not None:
        saida_xlsx = Path(saida_xlsx)
        saida_xlsx.parent.mkdir(parents=True, exist_ok=True)
        with pd.ExcelWriter(saida_xlsx, engine="openpyxl") as writer:
            df_base.to_excel(writer, sheet_name="Baseline", index=False)
            df_t10.to_excel(writer, sheet_name="Tabela10_Operadores", index=False)
            df_t11.to_excel(writer, sheet_name="Tabela11_Features", index=False)
        logger.info("[sensibilidade] resultados gravados em %s", saida_xlsx)

    return {
        "baseline": df_base,
        "tabela10_operadores": df_t10,
        "tabela11_features": df_t11,
    }


# ---------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description=(
            "Análise de sensibilidade do ALNS Kiefer "
            "(Tabelas 10 e 11 do artigo)."
        ),
    )
    p.add_argument(
        "--instancia", type=Path, required=True,
        help="Arquivo .ctt da instância (formato ITC-2007).",
    )
    p.add_argument(
        "--tempo", type=float, default=60.0,
        help="Tempo máximo por run em segundos (default: 60).",
    )
    p.add_argument(
        "--n-runs", type=int, default=3,
        help="Número de runs por variante (default: 3; artigo usa 10).",
    )
    p.add_argument(
        "--seeds", type=int, nargs="+", default=None,
        help="Seeds explícitas (default: 1..n_runs).",
    )
    p.add_argument(
        "--saida", type=Path,
        default=Path("outputs/sensibilidade/sensibilidade_alns.xlsx"),
        help="Caminho do XLSX de saída.",
    )
    p.add_argument(
        "--variante-janelas", type=str, default="v1",
        help="Variante do avaliador de janelas (default: v1).",
    )
    p.add_argument(
        "--pular-operadores", action="store_true",
        help="Pula a Tabela 10 (análise por operador).",
    )
    p.add_argument(
        "--pular-features", action="store_true",
        help="Pula a Tabela 11 (análise de features).",
    )
    p.add_argument(
        "--log-level", type=str, default="INFO",
        help="DEBUG / INFO / WARNING (default: INFO).",
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(message)s",
    )
    if args.seeds is not None and len(args.seeds) != args.n_runs:
        raise SystemExit(
            f"--seeds tem {len(args.seeds)} valores mas --n-runs é {args.n_runs}."
        )

    if not args.instancia.exists():
        raise SystemExit(f"Instância não encontrada: {args.instancia}")

    rodar_sensibilidade(
        caminho_instancia=args.instancia,
        tempo_max_s=args.tempo,
        n_runs=args.n_runs,
        seeds=args.seeds,
        saida_xlsx=args.saida,
        variante_janelas=args.variante_janelas,
        pular_operadores=args.pular_operadores,
        pular_features=args.pular_features,
    )


if __name__ == "__main__":
    main()
