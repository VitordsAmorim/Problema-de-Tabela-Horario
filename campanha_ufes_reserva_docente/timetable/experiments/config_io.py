"""Valida TOML e aplica precedência: valores-base, arquivo, CLI."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Dict, Optional, cast

from timetable.core.caminhos import caminho_projeto
from timetable.experiments.contratos import ConfiguracaoExperimento
from timetable.solver.alns.ufes.config import (
    PARAMETROS_ALNS,
    PARAMETROS_ALNS_LEGADOS,
)
from timetable.solver.alns.ufes.parametros import CAMPOS_TEMPERATURA_LEGADA

# ──────────────────────────────────────────────────────────────────────────────
# ──────────────────────────────────────────────────────────────────────────────

DEFAULTS: Dict[str, Dict[str, Any]] = {
    "execucao": {
        "instancias": [
            "data/instances/ufes/ALG_20232.txt",
            "data/instances/ufes/ALG_20241.txt",
            "data/instances/ufes/VIX_20232.txt",
            "data/instances/ufes/VIX_20241.txt",
            "data/instances/ufes/toy_UFES.ctt",
        ],
        "variantes_janelas": ["periodos_vagos"],
        "etapa": "alns",
        "seed_construcao": None,
        "manifesto_iniciais_obrigatorio": False,
        "dir_construtivos": "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos",
    },
    "construtivos": {
        "guloso_restricao_mrv_lcv": True,
        "aleatorio": True,
        "fo_gulosa_cpp": True,
        "fo_elite": True,
    },
    "alns": {
        "executar": True,
        "variante": "proposto",
        "modo": "unico",
    },
}

# Dicts-base de parametros de solver (fonte: timetable/solver/config.py).
_PARAMETROS_BASE: Dict[str, Dict[str, Any]] = {
    "alns": PARAMETROS_ALNS,
}


def _carregar_toml(caminho: Path) -> Dict[str, Any]:
    """Le um arquivo TOML, com fallback tomllib (3.11+) -> tomli (3.10)."""
    try:
        import tomllib  # Python >= 3.11
    except ImportError:
        try:
            import tomli as tomllib  # type: ignore[no-redef]
        except ImportError as exc:  # pragma: no cover - depende do ambiente
            raise ImportError(
                "Nenhum leitor de TOML disponivel: este Python nao tem 'tomllib' "
                "(stdlib a partir do 3.11) e o pacote 'tomli' nao esta instalado. "
                "Instale com:  pip install tomli"
            ) from exc

    with open(caminho, "rb") as f:
        return tomllib.load(f)


def _validar_chaves(
    recebidas: Dict[str, Any],
    validas: Dict[str, Any],
    contexto: str,
) -> None:
    """Erro se ``recebidas`` contiver chave fora do conjunto de ``validas``."""
    desconhecidas = sorted(set(recebidas) - set(validas))
    if desconhecidas:
        raise ValueError(
            f"Chave(s) desconhecida(s) em [{contexto}]: {', '.join(desconhecidas)}. "
            f"Chaves validas: {', '.join(sorted(validas))}."
        )


def carregar_config_experimento(caminho: Optional[Path]) -> ConfiguracaoExperimento:
    """
    Carrega a configuracao do experimento a partir de um TOML opcional.

    Parameters
    ----------
    caminho : Path | None
        Caminho do arquivo TOML. ``None`` = usar apenas os defaults do
        codigo (equivalente ao comportamento historico do cli.py).

    Returns
    -------
    dict
        Configuracao efetiva com as secoes:

        - ``"execucao"``, ``"construtivos"``, ``"alns"``: dicts completos
          (defaults do codigo + valores do TOML por cima).
        - ``"parametros"``, ``{"alns": ..., "alns_sbpo": ..., "tabu": ...}``,
          cada um sendo uma COPIA do dict correspondente de
          ``timetable/solver/config.py`` com o merge raso dos overrides do
          TOML aplicado (tabela vazia/ausente = copia identica ao default).
        - ``"origem"``: caminho do arquivo lido (str) ou ``None``.
        - ``"overrides_parametros"``: apenas os overrides brutos vindos do
          TOML, util para registro no snapshot de configuracao.

    Raises
    ------
    ValueError
        Se o TOML contiver secao ou chave desconhecida (a mensagem lista as
        chaves validas).
    ImportError
        Se nao houver leitor de TOML disponivel (``pip install tomli``).
    """
    bruto: Dict[str, Any] = {}
    if caminho is not None:
        caminho = caminho_projeto(caminho)
        if not caminho.exists():
            raise FileNotFoundError(f"Arquivo de configuracao nao encontrado: {caminho}")
        bruto = _carregar_toml(caminho)

    # ── Validacao das secoes de nivel superior ───────────────────────────
    secoes_validas = {**DEFAULTS, "parametros": {}}
    _validar_chaves(bruto, secoes_validas, contexto="raiz do TOML")

    # ── Merge raso: defaults do codigo < TOML ────────────────────────────
    config: Dict[str, Any] = {}
    for secao, defaults_secao in DEFAULTS.items():
        recebido = bruto.get(secao, {})
        if not isinstance(recebido, dict):
            raise ValueError(f"Secao [{secao}] deve ser uma tabela TOML.")
        _validar_chaves(recebido, defaults_secao, contexto=secao)
        config[secao] = {**copy.deepcopy(defaults_secao), **recebido}

    # ── Overrides parciais dos parametros de solver ──────────────────────
    overrides_param = bruto.get("parametros", {})
    if not isinstance(overrides_param, dict):
        raise ValueError("Secao [parametros] deve ser uma tabela TOML.")
    _validar_chaves(overrides_param, _PARAMETROS_BASE, contexto="parametros")

    parametros: Dict[str, Dict[str, Any]] = {}
    for nome, base in _PARAMETROS_BASE.items():
        override = overrides_param.get(nome, {})
        if not isinstance(override, dict):
            raise ValueError(f"Secao [parametros.{nome}] deve ser uma tabela TOML.")
        _validar_chaves(override, PARAMETROS_ALNS_LEGADOS, contexto=f"parametros.{nome}")
        # Merge raso sobre uma COPIA profunda, o dict de solver/config.py
        # permanece intacto (outros consumidores dependem dos defaults).
        base_termica = (
            PARAMETROS_ALNS_LEGADOS
            if CAMPOS_TEMPERATURA_LEGADA.intersection(override)
            else base
        )
        efetivo = copy.deepcopy(base_termica)
        efetivo.update(override)
        parametros[nome] = efetivo

    config["parametros"] = parametros
    config["origem"] = str(caminho) if caminho is not None else None
    config["overrides_parametros"] = copy.deepcopy(overrides_param)
    if config["execucao"]["variantes_janelas"] != ["periodos_vagos"]:
        raise ValueError(
            "Produção usa variantes_janelas = ['periodos_vagos']. "
            "As variantes numeradas são históricas; não reutilize iniciais/campanhas antigas."
        )
    if config["alns"] != {"executar": True, "variante": "proposto", "modo": "unico"}:
        raise ValueError(
            "Use apenas ALNS proposto, modo unico; para gerar iniciais use etapa=construir."
        )
    if config["parametros"]["alns"]["selecao_operador"] != "selecao_reativa":
        raise ValueError("O ALNS UFES exige selecao_reativa.")
    # Limite entre o TOML dinâmico e o contrato consumido pela CLI. Mantém as
    # validações e os campos históricos; TypedDict não converte valores em runtime.
    return cast(ConfiguracaoExperimento, config)
