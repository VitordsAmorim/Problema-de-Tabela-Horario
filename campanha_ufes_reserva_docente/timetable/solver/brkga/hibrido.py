"""Motor brkgaAPI C++ com decodificação e validação canônicas Python, uma thread."""

import ctypes as ct
import math
import time
from collections.abc import Callable
from copy import deepcopy

from .compilar_api import conferir_binario
from .motor import (
    DecodificacaoInterrompida,
    Decodificador,
    Individuo,
    ParametrosBRKGA,
    ResultadoBRKGA,
    conferir_cromossomo,
    janela_da_busca,
)


class AvaliacaoC(ct.Structure):
    _fields_ = [("nao_factivel", ct.c_uint32), ("violacoes", ct.c_uint32),
                ("faltantes", ct.c_uint32), ("objetivo", ct.c_double),
                ("identidade", ct.c_uint64)]


AVALIAR = ct.CFUNCTYPE(ct.c_int, ct.POINTER(ct.c_double), ct.c_uint, ct.c_uint,
                      ct.POINTER(AvaliacaoC))
REGISTRAR = ct.CFUNCTYPE(ct.c_int, ct.c_uint, ct.POINTER(AvaliacaoC), ct.c_uint)


def buscar(decodificador: Decodificador, *, seed: int, parametros: ParametrosBRKGA,
           relogio: Callable[[], float] = time.perf_counter,
           medir_desempenho: bool = False,
           janela: tuple[float, float] | None = None) -> ResultadoBRKGA:
    ne, nm = parametros.validar()
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("A semente da API deve ser inteira em [0, 2**32)")
    n = decodificador.tamanho
    if (type(n) is not int or not 0 < n < 2**32
            or parametros.populacao >= 2**31 or parametros.geracoes >= 2**32):
        raise ValueError("Dimensões fora dos limites da API")
    inicio, prazo = janela_da_busca(parametros, relogio, janela)
    binario, _ = conferir_binario()
    lib = ct.CDLL(str(binario))
    executar = lib.executar_brkga
    executar.argtypes = [ct.c_uint, ct.c_uint, ct.c_double, ct.c_double, ct.c_double,
                        ct.c_uint, ct.c_uint, ct.c_uint, AVALIAR, REGISTRAR,
                        ct.POINTER(ct.c_char), ct.c_uint]
    executar.restype = ct.c_int
    melhor = inicial = None
    geracoes = avaliacoes = iniciadas = n_iniciais = n_factiveis = 0
    identidades: dict[str, int] = {}
    historico, trajetoria = [], []
    motivo = "geracoes"
    falhas: list[BaseException] = []
    por_geracao: dict[int, int] = {}
    tempos = {k: {"n": 0, "total_s": 0.0, "max_s": 0.0}
              for k in ("avaliacao", "decodificacao", "validacao")}
    tempo_populacao = None

    def medir(nome: str, antes: float) -> None:
        dt = time.perf_counter() - antes
        t = tempos[nome]
        t["n"] += 1
        t["total_s"] += dt
        t["max_s"] = max(t["max_s"], dt)

    def esgotado() -> bool:
        return prazo is not None and relogio() >= prazo

    def avaliar(genes, tamanho, geracao, saida) -> int:
        nonlocal melhor, inicial, avaliacoes, iniciadas, n_iniciais, n_factiveis, motivo
        try:
            if esgotado():
                raise DecodificacaoInterrompida
            inicio_avaliacao = time.perf_counter() if medir_desempenho else None
            cromossomo = tuple(genes[:tamanho])
            conferir_cromossomo(cromossomo, n)
            iniciadas += 1
            antes = time.perf_counter()
            # Recebo os genes do C++ e monto a grade com o decodificador Python do problema.
            # É aqui que obtenho as parcelas da FO, como no motor inteiramente em Python.
            res = decodificador.decodificar(cromossomo, interromper=esgotado)
            if medir_desempenho:
                medir("decodificacao", antes)
            if (not math.isfinite(res.objetivo)
                    or any(type(v) is not int or not 0 <= v < 2**32
                           for v in (res.faltantes, res.violacoes))
                    or (res.factivel and (res.faltantes or res.violacoes))):
                raise ValueError("Avaliação do decodificador inconsistente")
            antes = time.perf_counter()
            decodificador.validar(res)
            if medir_desempenho:
                medir("validacao", antes)
            if parametros.criterio_parada == "tempo" and esgotado():
                raise DecodificacaoInterrompida
            avaliacoes += 1
            n_factiveis += int(res.factivel)
            identidade = identidades.setdefault(res.identidade, len(identidades))
            posicao = por_geracao.get(geracao, 0)
            etapa = ("inicial" if geracao == 0 else
                     "cruzamento" if posicao < parametros.populacao - ne - nm else "mutante")
            if res.factivel and (melhor is None or res.objetivo < melhor.resultado.objetivo):
                incumbente = deepcopy(Individuo(cromossomo, res))
                instante = relogio()
                if (parametros.criterio_parada == "tempo" and prazo is not None
                        and instante >= prazo):
                    raise DecodificacaoInterrompida
                melhor = incumbente
                historico.append({"geracao": geracao, "avaliacao": avaliacoes,
                                  "objetivo": res.objetivo, "tempo_s": instante - inicio,
                                  "etapa": etapa})
            if geracao == 0:
                n_iniciais += 1
                if inicial is None or res.chave < inicial.chave:
                    inicial = deepcopy(res)
            por_geracao[geracao] = posicao + 1
            # Devolvo os campos separados. No C++ (native/fitness.h), comparo primeiro
            # a factibilidade, depois as violações, as aulas faltantes e, só então, a FO.
            saida[0] = AvaliacaoC(not res.factivel, res.violacoes, res.faltantes,
                                  res.objetivo, identidade)
            if inicio_avaliacao is not None:
                medir("avaliacao", inicio_avaliacao)
            return 0
        except DecodificacaoInterrompida:
            motivo = "tempo"
        except KeyboardInterrupt:
            motivo = "interrompida"
        except BaseException as exc:
            falhas.append(exc)
        return 1

    def registrar(geracao, valores, tamanho) -> int:
        nonlocal geracoes, tempo_populacao, motivo
        try:
            geracoes = geracao
            pop = valores[:tamanho]
            tempo = relogio() - inicio
            if geracao == 0:
                tempo_populacao = tempo
            trajetoria.append({"geracao": geracao, "avaliacoes": avaliacoes,
                               "factiveis_populacao": sum(not v.nao_factivel for v in pop),
                               "distintas_populacao": len({v.identidade for v in pop}),
                               "melhor_fo": None if melhor is None else melhor.resultado.objetivo,
                               "menor_faltantes": min(v.faltantes for v in pop), "tempo_s": tempo})
            return 0
        except KeyboardInterrupt:
            motivo = "interrompida"
            return 1
        except BaseException as exc:
            falhas.append(exc)
            return 1

    erro = ct.create_string_buffer(2048)
    status = executar(n, parametros.populacao, parametros.fracao_elite,
                      parametros.fracao_mutantes, parametros.probabilidade_elite, seed,
                      parametros.geracoes, parametros.criterio_parada == "tempo",
                      AVALIAR(avaliar), REGISTRAR(registrar), erro, len(erro))
    if falhas:
        raise falhas[0]
    if status not in (0, 1):
        raise RuntimeError(f"Erro nativo BRKGA ({status}): {erro.value.decode(errors='replace')}")
    if melhor is not None:
        decodificador.validar(melhor.resultado)
    return ResultadoBRKGA(
        melhor, inicial, geracoes, avaliacoes, iniciadas, n_iniciais, n_factiveis,
        len(identidades), relogio() - inicio, motivo, tuple(historico), tuple(trajetoria),
        {"fases": tempos, "populacao_inicial_s": tempo_populacao,
         "populacao_inicial_completa": n_iniciais == parametros.populacao}
        if medir_desempenho else None)
