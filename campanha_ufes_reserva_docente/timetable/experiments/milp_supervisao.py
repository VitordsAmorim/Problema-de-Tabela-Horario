"""Relógio independente da resolução nativa na campanha complementar MILP."""

from __future__ import annotations

import multiprocessing
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from multiprocessing.connection import Connection

# O limite científico é exato. Esta margem só permite ao solver devolver a incumbente.
MARGEM_RETORNO_S = 5.0


class PrazoExcedido(RuntimeError):
    def __init__(self, limite_s: float, decorrido_s: float):
        self.limite_s = limite_s
        self.decorrido_s = decorrido_s
        super().__init__(f"Supervisor interrompeu a resolução após {decorrido_s:.2f} s "
                         f"(limite {limite_s:g} s, margem de retorno {MARGEM_RETORNO_S:g} s).")


class RelogioResolucao:
    def __init__(self, emissor: Connection, limite_s: float):
        self.emissor = emissor
        self.limite_s = limite_s
        self.medicoes: dict[str, float | str] = {}

    @contextmanager
    def medir(self) -> Iterator[None]:
        inicio = time.perf_counter()
        self.emissor.send(("inicio", inicio))
        self.medicoes["inicio_resolucao_utc"] = datetime.now(timezone.utc).isoformat()
        cpu = time.process_time()
        try:
            yield
        finally:
            fim = time.perf_counter()
            self.emissor.send(("fim", fim))
            if fim - inicio > self.limite_s + MARGEM_RETORNO_S:
                raise PrazoExcedido(self.limite_s, fim - inicio)
            self.medicoes.update(tempo_parede_supervisionado_s=fim - inicio,
                                 tempo_cpu_processo_s=time.process_time() - cpu,
                                 fim_resolucao_utc=datetime.now(timezone.utc).isoformat())


def supervisionar(funcao: Callable, argumentos: tuple, limite_s: float) -> int:
    """Supervisiona só a chamada ao solver. A montagem e a persistência ficam fora."""
    contexto = multiprocessing.get_context("spawn")
    leitor, emissor = contexto.Pipe(duplex=False)
    processo = contexto.Process(target=funcao, args=(*argumentos, emissor))
    try:
        processo.start()
        emissor.close()
        inicio = None
        while True:
            if leitor.poll(0.5):
                try:
                    fase, instante = leitor.recv()
                except EOFError:
                    break
                if fase == "inicio":
                    inicio = instante
                elif fase == "fim" and inicio is not None:
                    if instante - inicio > limite_s + MARGEM_RETORNO_S:
                        raise PrazoExcedido(limite_s, instante - inicio)
                    inicio = None
                else:
                    raise ValueError(f"Evento de supervisão fora de sequência: {fase!r}")
            elif not processo.is_alive():
                break
            elif inicio is not None:
                decorrido = time.perf_counter() - inicio
                if decorrido > limite_s + MARGEM_RETORNO_S:
                    raise PrazoExcedido(limite_s, decorrido)
        processo.join()
        codigo = processo.exitcode
        if codigo is None:
            raise RuntimeError("Processo de resolução terminou sem código de saída")
        return codigo
    finally:
        if processo.pid is not None and processo.is_alive():
            processo.terminate()
            processo.join()
        processo.close()
        leitor.close()
        emissor.close()
