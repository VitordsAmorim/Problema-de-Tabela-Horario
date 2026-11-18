"""BRKGA clássico de uma população, sem busca local e sem regras UFES/ITC."""

import math
import random
import time
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Protocol


class DecodificacaoInterrompida(Exception):
    """Uma avaliação abortada não recebe fitness nem substitui a melhor solução."""


@dataclass(frozen=True)
class Decodificacao:
    """Reúne a grade decodificada, sua qualidade e a identidade usada para contar diversidade."""
    solucao: Any
    avaliacao: Any
    objetivo: float
    faltantes: int
    violacoes: int
    factivel: bool
    identidade: str

    @property
    def chave(self) -> tuple:
        # A FO oficial permanece separada da classificação de indivíduos incompletos.
        """Prioriza factibilidade, violações, faltantes e FO, nessa ordem; menor é melhor."""
        return not self.factivel, self.violacoes, self.faltantes, self.objetivo


class Decodificador(Protocol):
    """Contrato que liga os cromossomos do motor às regras e à validação de cada problema."""
    tamanho: int

    def decodificar(self, cromossomo: tuple[float, ...], *,
                    interromper: Callable[[], bool]) -> Decodificacao:
        """Converte as chaves em uma grade, consultando a interrupção durante o trabalho."""
        ...

    def validar(self, resultado: Decodificacao) -> None:
        """Confere a grade e suas métricas com o avaliador independente do problema."""
        ...


@dataclass(frozen=True)
class ParametrosBRKGA:
    """Controla a composição da população, a herança dos genes e o orçamento da busca."""
    populacao: int = 30
    geracoes: int = 30
    fracao_elite: float = 0.2
    fracao_mutantes: float = 0.1
    probabilidade_elite: float = 0.7
    tempo_max_s: float | None = 120.0
    criterio_parada: str = 'geracoes'

    def validar(self) -> tuple[int, int]:
        """Rejeita combinações inválidas e devolve as quantidades inteiras de elites e mutantes."""
        if (type(self.populacao) is not int or self.populacao < 3
                or type(self.geracoes) is not int or self.geracoes < 0):
            raise ValueError('População deve ser >= 3; gerações devem ser >= 0')
        for nome in ('fracao_elite', 'fracao_mutantes', 'probabilidade_elite'):
            valor = getattr(self, nome)
            if not isinstance(valor, (int, float)) or not math.isfinite(valor):
                raise ValueError(f'Parâmetro BRKGA inválido: {nome}')
        if not (0 < self.fracao_elite < 1 and 0 <= self.fracao_mutantes < 1
                and 0.5 < self.probabilidade_elite < 1):
            raise ValueError('Frações ou probabilidade de herança BRKGA inválidas')
        elites = max(1, math.floor(self.populacao * self.fracao_elite))
        mutantes = math.floor(self.populacao * self.fracao_mutantes)
        if elites + mutantes >= self.populacao:
            raise ValueError('A população deve conter descendentes e pais não elite')
        if self.criterio_parada not in {'geracoes', 'tempo'}:
            raise ValueError('Critério BRKGA deve ser geracoes ou tempo')
        if self.tempo_max_s is not None and (
                not math.isfinite(self.tempo_max_s) or self.tempo_max_s <= 0):
            raise ValueError('Tempo BRKGA deve ser positivo')
        if self.criterio_parada == 'tempo' and self.tempo_max_s is None:
            raise ValueError('Parada por tempo exige tempo_max_s')
        return elites, mutantes


@dataclass(frozen=True)
class Individuo:
    """Associa um cromossomo à grade e à avaliação obtidas em sua decodificação."""
    cromossomo: tuple[float, ...]
    resultado: Decodificacao


@dataclass(frozen=True)
class ResultadoBRKGA:
    """Preserva a melhor factível, os contadores e a trajetória observada até a parada."""
    melhor: Individuo | None
    inicial: Decodificacao | None
    geracoes: int
    avaliacoes: int
    avaliacoes_iniciadas: int
    populacao_inicial_avaliada: int
    avaliacoes_factiveis: int
    solucoes_distintas: int
    tempo_s: float
    motivo_parada: str
    historico: tuple[dict, ...]
    trajetoria: tuple[dict, ...]
    desempenho: dict | None = None


def conferir_cromossomo(cromossomo: tuple[float, ...], tamanho: int) -> None:
    """Rejeita tamanho incorreto ou chaves não finitas e fora do intervalo [0, 1)."""
    if len(cromossomo) != tamanho or any(
            not isinstance(v, (float, int)) or not math.isfinite(v) or not 0 <= v < 1
            for v in cromossomo):
        raise ValueError('Cromossomo deve ter tamanho declarado e chaves finitas em [0, 1)')


def cruzar(elite: tuple[float, ...], outro: tuple[float, ...], rho: float,
            rng: random.Random) -> tuple[float, ...]:
    """Sorteia cada gene entre os pais; rho é a probabilidade de herdar do pai elite."""
    return tuple(a if rng.random() < rho else b for a, b in zip(elite, outro, strict=False))


def buscar(decodificador: Decodificador, *, seed: int, parametros: ParametrosBRKGA,
           rng: random.Random | None = None,
           relogio: Callable[[], float] = time.perf_counter,
           medir_desempenho: bool = False) -> ResultadoBRKGA:
    """Evolui uma população e devolve a melhor solução factível validada no orçamento.

    O tempo inclui a população inicial. Um rng fornecido substitui a criação
    do gerador pela seed; avaliações interrompidas não publicam incumbentes.
    """
    ne, nm = parametros.validar()
    if type(decodificador.tamanho) is not int or decodificador.tamanho < 0:
        raise ValueError('Tamanho de cromossomo inválido')
    rng = rng if rng is not None else random.Random(seed)
    inicio = relogio()
    melhor = inicial = None
    geracao = avaliacoes = iniciadas = n_iniciais = n_factiveis = 0
    identidades: set[str] = set()
    historico, trajetoria = [], []
    populacao: list[Individuo] = []
    motivo = 'geracoes'
    medidas = {n: {'n': 0, 'total_s': 0.0, 'max_s': 0.0}
               for n in ('avaliacao', 'decodificacao', 'validacao', 'geracao')}
    inicio_populacao = time.perf_counter() if medir_desempenho else None
    tempo_populacao = None

    def medir(nome: str, inicio_medida: float) -> None:
        """Acumula duração e número de chamadas da fase instrumentada."""
        tempo_medida = time.perf_counter() - inicio_medida
        m = medidas[nome]
        m['n'] += 1
        m['total_s'] += tempo_medida
        m['max_s'] = max(m['max_s'], tempo_medida)

    def esgotado() -> bool:
        """Indica se o relógio já consumiu o limite temporal, quando ele foi definido."""
        return (parametros.tempo_max_s is not None
                and relogio() - inicio >= parametros.tempo_max_s)

    def novo() -> tuple[float, ...]:
        """Gera um cromossomo uniforme usando exclusivamente o RNG desta execução."""
        return tuple(rng.random() for _ in range(decodificador.tamanho))

    def avaliar(cromossomo: tuple[float, ...], etapa: str) -> Individuo:
        """Decodifica, valida e contabiliza um indivíduo; publica melhorias apenas dentro do
        prazo.
        """
        nonlocal melhor, avaliacoes, iniciadas, n_factiveis
        if esgotado():
            raise DecodificacaoInterrompida
        conferir_cromossomo(cromossomo, decodificador.tamanho)
        iniciadas += 1
        inicio_avaliacao = time.perf_counter() if medir_desempenho else None
        inicio_dec = time.perf_counter() if medir_desempenho else None
        res = decodificador.decodificar(cromossomo, interromper=esgotado)
        if medir_desempenho:
            medir('decodificacao', inicio_dec)
        if (not math.isfinite(res.objetivo) or res.faltantes < 0 or res.violacoes < 0
                or (res.factivel and (res.faltantes or res.violacoes))):
            raise ValueError('Avaliação do decodificador inconsistente')
        # Verificação completa independente inclusive para soluções parciais.
        inicio_validacao = time.perf_counter() if medir_desempenho else None
        decodificador.validar(res)
        if medir_desempenho:
            medir('validacao', inicio_validacao)
        if parametros.criterio_parada == 'tempo' and esgotado():
            raise DecodificacaoInterrompida
        avaliacoes += 1
        n_factiveis += int(res.factivel)
        identidades.add(res.identidade)
        ind = Individuo(cromossomo, res)
        if res.factivel and (melhor is None or res.objetivo < melhor.resultado.objetivo):
            incumbente = deepcopy(ind)
            tempo_publicacao = relogio() - inicio
            if (parametros.criterio_parada == 'tempo'
                    and tempo_publicacao >= parametros.tempo_max_s):
                raise DecodificacaoInterrompida
            melhor = incumbente
            historico.append({'geracao': geracao + int(etapa != 'inicial'),
                              'avaliacao': avaliacoes, 'objetivo': res.objetivo,
                              'tempo_s': tempo_publicacao, 'etapa': etapa})
        if medir_desempenho:
            medir('avaliacao', inicio_avaliacao)
        return ind

    def ordenar(ind: Individuo) -> tuple:
        """Desempata avaliações iguais pelos genes para estabilizar a ordem da população."""
        return ind.resultado.chave, ind.cromossomo

    def registrar() -> None:
        """Acrescenta um retrato da população e da incumbente à trajetória da geração."""
        trajetoria.append({'geracao': geracao, 'avaliacoes': avaliacoes,
                           'factiveis_populacao': sum(i.resultado.factivel for i in populacao),
                           'distintas_populacao': len({i.resultado.identidade for i in populacao}),
                           'melhor_fo': None if melhor is None else melhor.resultado.objetivo,
                           'menor_faltantes': min(i.resultado.faltantes for i in populacao),
                           'tempo_s': relogio() - inicio})

    try:
        for _ in range(parametros.populacao):
            ind = avaliar(novo(), 'inicial')
            populacao.append(ind)
            n_iniciais += 1
            if inicial is None or ind.resultado.chave < inicial.chave:
                inicial = deepcopy(ind.resultado)
        populacao.sort(key=ordenar)
        registrar()
        if medir_desempenho:
            tempo_populacao = time.perf_counter() - inicio_populacao
        while parametros.criterio_parada == 'tempo' or geracao < parametros.geracoes:
            if esgotado():
                raise DecodificacaoInterrompida
            inicio_geracao = time.perf_counter() if medir_desempenho else None
            elites, outros = populacao[:ne], populacao[ne:]
            proxima = list(elites)
            for _ in range(nm):
                proxima.append(avaliar(novo(), 'mutante'))
            for _ in range(parametros.populacao - ne - nm):
                filho = cruzar(rng.choice(elites).cromossomo, rng.choice(outros).cromossomo,
                               parametros.probabilidade_elite, rng)
                proxima.append(avaliar(filho, 'cruzamento'))
            populacao = sorted(proxima, key=ordenar)
            geracao += 1
            registrar()
            if medir_desempenho:
                medir('geracao', inicio_geracao)
    except DecodificacaoInterrompida:
        motivo = 'tempo'
    except KeyboardInterrupt:
        motivo = 'interrompida'
    if melhor is not None:
        decodificador.validar(melhor.resultado)
    if medir_desempenho and tempo_populacao is None:
        tempo_populacao = time.perf_counter() - inicio_populacao
    return ResultadoBRKGA(melhor, inicial, geracao, avaliacoes, iniciadas, n_iniciais,
                           n_factiveis, len(identidades), relogio() - inicio, motivo,
                           tuple(historico), tuple(trajetoria),
                           {'fases': medidas, 'populacao_inicial_s': tempo_populacao,
                            'populacao_inicial_completa': n_iniciais == parametros.populacao}
                           if medir_desempenho else None)
