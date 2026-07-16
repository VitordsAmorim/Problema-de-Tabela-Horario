"""
app/components/estado.py
========================
Gerenciamento centralizado do session_state do Streamlit.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import streamlit as st

# ---------------------------------------------------------------------------
# Chaves do session_state
# ---------------------------------------------------------------------------
_K_PROBLEMA      = "instancia_problema"
_K_AULAS         = "instancia_aulas"
_K_PATH          = "instancia_path"
_K_SOLUCAO       = "solucao_atual"
_K_RESULTADO     = "resultado_atual"
_K_CONFIG        = "config_solver"
_K_LOG           = "log_execucao"

# Nomes canonicos dos componentes soft
COMPONENTES_SOFT = [
    "compactacao_curriculo",
    "estabilidade_horario",
    "estabilidade_sala",
    "janelas_professor",
    "optativas_turno",
    "sobrecarga_professor",
]


def _init() -> None:
    """Inicializa todas as chaves com valores padrao, se ainda nao existirem."""
    defaults: dict[str, Any] = {
        _K_PROBLEMA:  None,
        _K_AULAS:     [],
        _K_PATH:      None,
        _K_SOLUCAO:   None,
        _K_RESULTADO: None,
        _K_CONFIG:    _config_padrao(),
        _K_LOG:       [],
    }
    for chave, valor in defaults.items():
        if chave not in st.session_state:
            st.session_state[chave] = valor


def _config_padrao() -> dict:
    """Retorna a configuracao padrao do solver."""
    return {
        "construtivo": "aleatorio",
        "variante_janelas": "v3",
        "seed": 42,
        "percentual_elite": 0.3,
        "pesos_soft": {c: 1.0 for c in COMPONENTES_SOFT},
        "explosao": {
            "ativada": True,
            "max_profundidade": None,
            "fator_limite": 0.5,
        },
        "tabu": {
            "ativada": False,
            "iters": 200,
            "tenure": 12,
            "amostras_por_iter": 1000,
            "max_iters_sem_melhoria": 12,
        },
        "alns": {
            "ativada": False,
            "iters": 200,
            "fracao_destroy": 0.18,
            "temperatura_inicial": 5.0,
            "taxa_resfriamento": 0.97,
        },
    }


# ---------------------------------------------------------------------------
# Getters / Setters publicos
# ---------------------------------------------------------------------------

def instancia_carregada() -> bool:
    _init()
    return st.session_state[_K_PROBLEMA] is not None


def get_problema():
    _init()
    return st.session_state[_K_PROBLEMA]


def get_aulas() -> list:
    _init()
    return st.session_state[_K_AULAS]


def get_path() -> Optional[Path]:
    _init()
    return st.session_state[_K_PATH]


def set_instancia(problema, aulas: list, path: Path) -> None:
    _init()
    st.session_state[_K_PROBLEMA]  = problema
    st.session_state[_K_AULAS]     = aulas
    st.session_state[_K_PATH]      = path
    st.session_state[_K_SOLUCAO]   = None
    st.session_state[_K_RESULTADO] = None
    st.session_state[_K_LOG]       = []
    # Atualiza pesos com os lidos do arquivo.
    # Alem do config, atualiza tambem os keys dos widgets (caso a pagina
    # Configurar ja tenha sido renderizada antes do carregamento, o Streamlit
    # usa o valor do widget em session_state e ignora o parametro "value".
    pesos_arquivo = getattr(problema, "pesos_soft", {}) or {}
    if pesos_arquivo:
        cfg = st.session_state[_K_CONFIG]
        if "pesos_soft" not in cfg:
            cfg["pesos_soft"] = {c: 1.0 for c in COMPONENTES_SOFT}
        for comp, valor in pesos_arquivo.items():
            v = float(valor)
            cfg["pesos_soft"][comp] = v
            # Forca o widget correspondente a usar o novo valor
            st.session_state[f"peso_{comp}"] = v


def get_solucao():
    _init()
    return st.session_state[_K_SOLUCAO]


def get_resultado():
    _init()
    return st.session_state[_K_RESULTADO]


def set_resultado(solucao, resultado) -> None:
    _init()
    st.session_state[_K_SOLUCAO]   = solucao
    st.session_state[_K_RESULTADO] = resultado


def get_config() -> dict:
    _init()
    return st.session_state[_K_CONFIG]


def set_config(config: dict) -> None:
    _init()
    st.session_state[_K_CONFIG] = config


def get_pesos_soft() -> dict:
    _init()
    return st.session_state[_K_CONFIG].get("pesos_soft", {c: 1.0 for c in COMPONENTES_SOFT})


def get_log() -> list[str]:
    _init()
    return st.session_state[_K_LOG]


def adicionar_log(mensagem: str) -> None:
    _init()
    st.session_state[_K_LOG].append(mensagem)


def limpar_log() -> None:
    _init()
    st.session_state[_K_LOG] = []
