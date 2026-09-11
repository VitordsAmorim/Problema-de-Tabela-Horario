"""
random_utils.py
================

Controle centralizado de seed e reprodutibilidade.

Evita espalhar random.seed() pelo código.
"""

from __future__ import annotations

import random
import numpy as np


def configurar_seed(seed: int | None) -> int:
    """
    Configura seed global para reprodutibilidade.

    Args:
        seed:
            Se None, gera uma seed aleatória.
            Se inteiro, usa essa seed.

    Returns:
        Seed efetivamente utilizada.

    Observação:
        O uso de `random` aqui é intencional e NÃO criptográfico.
        Serve apenas para experimentos reprodutíveis.
    """
    if seed is None:
        # nosec B311  (não é uso criptográfico)
        seed = random.randint(0, 10_000_000)

    random.seed(seed)
    np.random.seed(seed)

    return seed
