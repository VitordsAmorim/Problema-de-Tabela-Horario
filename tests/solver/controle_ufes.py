"""Controle independente do armazenamento: inclui todos os sorteios primitivos do ALNS."""

import hashlib
import json
import os
import platform
import random
from dataclasses import asdict
from pathlib import Path

from scripts.manutencao.controle_toy import entrada_controle
from timetable.experiments.artefatos import (
    assinatura_modelo,
    carregar_inicial,
    estado_solucao,
    sha256_arquivo,
)
from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.base import SOLVERS

RAIZ = Path(__file__).resolve().parents[2]


def digest(valor: object) -> str:
    return hashlib.sha256(json.dumps(valor, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode()).hexdigest()


class RandomAuditado(random.Random):
    """Mesmos algoritmos de Random, com digest ordenado de random/getrandbits."""

    def __init__(self, seed: int):
        super().__init__(seed)
        self.hash = hashlib.sha256()
        self.chamadas = 0

    def _registrar(self, evento: tuple) -> None:
        self.chamadas += 1
        self.hash.update((repr(evento) + "\n").encode())

    def random(self) -> float:
        valor = super().random()
        self._registrar(("random", valor.hex()))
        return valor

    def getrandbits(self, k: int) -> int:
        valor = super().getrandbits(k)
        self._registrar(("getrandbits", k, valor))
        return valor


def executar_controle() -> dict:
    if platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Controle congelado exige Python 3.11.9 e PYTHONHASHSEED=0")
    referencia_path = RAIZ / "tests/fixtures/regressao_toy_740/referencia.json"
    ref = json.loads(referencia_path.read_bytes())
    instancia = entrada_controle(RAIZ, ref)
    inicial = (RAIZ / "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909"
               / "construtivos/toy_UFES/melhor.json")
    ctx = montar_contexto(instancia)
    sol, _ = carregar_inicial(inicial, instancia, ctx, seed_esperada=42,
                              manifesto_obrigatorio=True)
    rng = RandomAuditado(42)
    resultado = SOLVERS["alns_proposto"](sol, ctx, params=ref["parametros_alns"], rng=rng)
    depois = json.loads(json.dumps(estado_solucao(sol, ctx)))
    trajetoria = asdict(resultado.resultado_bruto.trajetoria)
    assert depois == ref["depois"]
    assert trajetoria == ref["alns"]["trajetoria"]
    return {
        "python": platform.python_version(), "pythonhashseed": "0",
        "seed_construcao": 42, "seed_alns": 42, "iteracoes": resultado.iteracoes,
        "referencia_sha256": sha256_arquivo(referencia_path),
        "instancia_sha256": sha256_arquivo(instancia),
        "inicial_sha256": sha256_arquivo(inicial), "modelo_sha256": assinatura_modelo(),
        "parametros_sha256": digest(ref["parametros_alns"]),
        "solucao_sha256": digest(depois["solucao"]),
        "trajetoria_sha256": digest(trajetoria),
        "fo": depois["avaliacao"]["objetivo"],
        "componentes": depois["avaliacao"]["soft_custos"],
        "hard_ok": depois["avaliacao"]["hard_ok"],
        "rng_chamadas": rng.chamadas, "rng_sequencia_sha256": rng.hash.hexdigest(),
        "rng_estado_final_sha256": digest(rng.getstate()),
    }
