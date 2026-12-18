"""Componentes experimentais. A variante R conserva os dois seletores originais."""
import hashlib
import math
from collections import Counter
from typing import Any

VARIANTES = ("U", "U+", "K", "K+", "R", "R+")
SEGMENTO = 100
FATOR = 0.16


def identidade(sol: Any, problema: str) -> bytes:
    # A ordem das aulas indistinguíveis de uma disciplina ITC não muda a grade.
    if problema == "itc":
        itens = sorted((a.disciplina, a.sala, a.dia, a.periodo)
                       for a in sol.alocacoes.values())
    else:
        itens = sorted((i, a.periodo.dia, a.periodo.horario, a.recurso.tipo,
                        a.recurso.codigo, a.professor) for i, a in sol.alocacoes.items())
    return hashlib.sha256(repr(itens).encode()).digest()


def recompensa(aceita: bool, recorde: bool, nova: bool, delta: float) -> int:
    if not aceita:
        return 0
    if recorde:
        return 30
    if not nova or delta == 0:
        return 0
    return 15 if delta < 0 else 18


class Seletor:
    def __init__(self, original: Any, estrategia: str, referencia: str | None):
        self.rng = original.rng
        self.operadores = original.operadores
        self.uniforme = estrategia == "U"
        self.referencia = referencia
        if referencia and referencia not in self.operadores:
            raise ValueError(f"Reparo de referência ausente: {referencia}")
        self.pesos = dict.fromkeys(self.operadores, 1.0)
        self.prob = dict(original.prob)
        self.tempos: dict[str, float] = {}
        self.usos: Counter = Counter()
        self.creditos: Counter = Counter()
        self.duracoes: Counter = Counter()

    def escolher(self) -> str:
        if self.uniforme:
            return self.rng.choice(self.operadores)
        return self.rng.choices(self.operadores, weights=list(self.pesos.values()), k=1)[0]

    def registrar(self, nome: str, score: float) -> None:
        """A pontuação bruta alimenta apenas R. K recebe o resultado após a aceitação."""

    def atualizar(self) -> None:
        """O intervalo B é exclusivo de R. K atualiza ao completar seu segmento."""

    def snapshot_estatisticas(self) -> dict:
        return {n: dict(prob=p, pontuacao_media_execucao=None, ultima_atualizacao=None,
                        n_usos_pendentes=self.usos[n]) for n, p in self.prob.items()}

    def creditar(self, nome: str, pontos: int, duracao: float = 0) -> None:
        self.usos[nome] += 1
        self.creditos[nome] += pontos
        self.duracoes[nome] += duracao

    def fechar_segmento(self) -> None:
        for nome, usos in self.usos.items():
            media = self.duracoes[nome] / usos
            if media > 0:
                self.tempos[nome] = (1 - FATOR) * self.tempos.get(nome, media) + FATOR * media
        for nome, usos in self.usos.items():
            fator = 1.0
            if self.referencia in self.tempos and nome in self.tempos:
                fator = self.tempos[self.referencia] / self.tempos[nome]
            meta = fator * self.creditos[nome] / usos
            self.pesos[nome] = (1 - FATOR) * self.pesos[nome] + FATOR * meta
        soma = sum(self.pesos.values())
        self.prob = {nome: peso / soma for nome, peso in self.pesos.items()}
        self.usos.clear()
        self.creditos.clear()
        self.duracoes.clear()


class Estudo:
    def __init__(self, variante: str, problema: str, bloco: int, orcamento: Any, custo: float):
        if variante not in VARIANTES or problema not in ("itc", "ufes"):
            raise ValueError("Variante ou problema inválido")
        self.modo = variante[0]
        self.mais = variante.endswith("+")
        self.problema = problema
        self.bloco = bloco if self.modo == "R" else SEGMENTO
        self.orcamento = orcamento
        self.custo = custo
        self.duracao = orcamento.teto_tempo_s - custo
        self.ultimo = 0.0
        self.vistas: set[bytes] = set()
        self.serie: list[dict] = []
        self.movimentos: Counter = Counter(aceitos=0, rejeitados=0, pioras_aceitas=0)
        self.remocoes: Counter = Counter()
        self.reparos: Counter = Counter()
        self.tempos: Counter = Counter()
        self.pontos: Counter = Counter()
        self.evento: dict | None = None

    def iniciar(self, d: Any, r: Any, sol: Any, t0: float) -> tuple:
        self.t0 = t0
        if self.modo == "K":
            self.vistas.add(identidade(sol, self.problema))
        if self.modo != "R":
            ref = "greedy_repair" if self.problema == "itc" else "2stage_best_repair"
            d, r = Seletor(d, self.modo, None), Seletor(r, self.modo, ref)
        self.d, self.r = d, r
        self.registrar(0, self.custo)
        return d, r

    def registrar(self, i: int, tempo: float) -> None:
        registro = dict(iteracao=i, tempo_s=tempo, remocao=self.d.prob.copy(),
                        reparo=self.r.prob.copy())
        if self.modo == "K":
            registro.update(pesos_d=self.d.pesos.copy(), pesos_r=self.r.pesos.copy(),
                            tempo_medio_s=self.r.tempos.copy())
        self.serie.append(registro)

    def termico(self, i: int, tempo: float, t: float, melhor: float, recorde: bool) -> float:
        busca = tempo - self.custo
        if recorde:
            self.ultimo = busca
        if (self.mais and self.evento is None and 0.4 * self.duracao <= busca <= 0.8 * self.duracao
                and busca - self.ultimo >= 0.2 * self.duracao):
            nova = math.sqrt(self.t0 * t)
            if nova > t:
                self.evento = dict(iteracao=i, tempo_s=tempo, busca_s=busca, antes=t, depois=nova,
                                   fo_antes=melhor, estagnacao_s=busca - self.ultimo)
                return nova
        return t

    def passo(self, i: int, d: str, r: str, segundos: float, delta: float, aceito: bool,
              recorde: bool, sol: Any, melhor: float, t: float) -> float:
        self.movimentos["aceitos" if aceito else "rejeitados"] += 1
        self.movimentos["pioras_aceitas"] += int(aceito and delta > 0)
        self.remocoes[d] += 1
        self.reparos[r] += 1
        self.tempos[r] += segundos
        if self.modo == "K":
            nova = False
            if aceito:
                chave = identidade(sol, self.problema)
                nova = chave not in self.vistas
                self.vistas.add(chave)
            pontos = recompensa(aceito, recorde, nova, delta)
            self.pontos[pontos] += 1
            self.d.creditar(d, pontos)
            self.r.creditar(r, pontos, segundos)
            if i % SEGMENTO == 0:
                self.d.fechar_segmento()
                self.r.fechar_segmento()
        tempo = self.orcamento.relogio() - self.orcamento.inicio
        if self.modo != "U" and i % self.bloco == 0:
            self.registrar(i, tempo)
        return self.termico(i, tempo, t, melhor, recorde)

    def resumo(self, iteracoes: int, fo: int) -> dict:
        if (sum(self.remocoes.values()) != iteracoes or sum(self.reparos.values()) != iteracoes
                or self.movimentos["aceitos"] + self.movimentos["rejeitados"] != iteracoes):
            raise ValueError("Contadores divergentes")
        if self.evento:
            self.evento.update(fo_final=fo, ganho_posterior=self.evento["fo_antes"] - fo)
        return dict(movimentos=self.movimentos, remocoes=self.remocoes, reparos=self.reparos,
                    tempo_reparos_s=self.tempos, recompensas=self.pontos,
                    distintas_k=len(self.vistas), probabilidades=self.serie,
                    reaquecimento=self.evento)
