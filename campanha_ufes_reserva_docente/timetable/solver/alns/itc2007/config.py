"""Parâmetros próprios ITC; não herda defaults, pesos ou portfólio UFES."""

import math
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

from timetable.solver.alns.mecanismos import preparar_cronograma_absoluto

from .operadores import DESTRUTIVOS, REPAROS


@dataclass(frozen=True)
class ParametrosALNS:
    criterio_parada: str = 'tempo'
    horizonte_resfriamento_iteracoes: int = 740
    tempo_max_s: float = 180.0
    destroy_fracao_min: float = 0.02
    destroy_fracao_max: float = 0.08
    destroy_kappa: float = 5.0
    regret_k: int = 5
    ruido: float = 0.1
    selecao_reativa_b: int = 60
    selecao_reativa_delta: float = 2.0
    temperatura_inicial: float = 50.0
    temperatura_minima: float = 0.05
    penalidade_nao_alocada: float = 1000.0
    verificar_cada: int = 25
    destroy_ops: tuple[str, ...] = DESTRUTIVOS
    repair_ops: tuple[str, ...] = REPAROS

    def validar(self) -> None:
        if self.criterio_parada != 'tempo':
            raise ValueError('ALNS-ITC exige parada por tempo')
        for nome in ('regret_k', 'selecao_reativa_b', 'verificar_cada'):
            valor = getattr(self, nome)
            if type(valor) is not int or valor < (0 if nome == 'verificar_cada' else 1):
                raise ValueError(f'Parâmetro ITC inválido: {nome}')
        for nome in ('destroy_fracao_min', 'destroy_fracao_max', 'destroy_kappa', 'ruido',
                     'selecao_reativa_delta', 'penalidade_nao_alocada', 'tempo_max_s',
                     'temperatura_inicial', 'temperatura_minima'):
            valor = getattr(self, nome)
            if type(valor) not in (int, float) or not math.isfinite(valor) or valor < 0:
                raise ValueError(f'Parâmetro ITC inválido: {nome}')
        if (not 0 < self.destroy_fracao_min <= self.destroy_fracao_max <= 1
                or self.destroy_kappa <= 0 or self.penalidade_nao_alocada <= 0
                or self.tempo_max_s == 0 or self.selecao_reativa_delta <= 0):
            raise ValueError('Limites ALNS-ITC inválidos')
        self.cronograma()
        for selecionados, permitidos in ((self.destroy_ops, DESTRUTIVOS),
                                         (self.repair_ops, REPAROS)):
            if (not selecionados or len(set(selecionados)) != len(selecionados)
                    or set(selecionados) - set(permitidos)):
                raise ValueError('Portfólio ITC vazio, repetido ou com operador de outro problema')

    def cronograma(self) -> tuple[float, float, float, dict]:
        return preparar_cronograma_absoluto(
            temperatura_inicial=self.temperatura_inicial,
            temperatura_minima=self.temperatura_minima,
            iters=self.horizonte_resfriamento_iteracoes,
        )


def carregar(path: Path) -> tuple[dict, ParametrosALNS]:
    config = tomllib.loads(path.read_text(encoding='utf-8'))
    if config.get('problema') != 'itc2007_cbctt' or config.get('variante') != 'UD2':
        raise ValueError('Configuração não é ITC2007 CB-CTT/UD2')
    valores = config['parametros']['alns']
    if ({'iters', 'razao_declinio', 'fracao_piora_inicial'}.intersection(valores)
            or valores.get('criterio_parada') == 'iteracoes'):
        raise ValueError('Perfil histórico ITC por iterações: use a revisão da coleta.')
    if set(valores) - {f.name for f in fields(ParametrosALNS)}:
        raise ValueError('Parâmetro desconhecido na configuração ITC')
    valores = {k: tuple(v) if k in {'destroy_ops', 'repair_ops'} else v
               for k, v in valores.items()}
    params = ParametrosALNS(**valores)
    params.validar()
    return config, params
