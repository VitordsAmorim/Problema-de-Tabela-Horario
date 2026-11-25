"""Exercício do caderno BRKGA UFES. Executar na .venv a partir da raiz do projeto."""

from collections.abc import Callable
from pathlib import Path

from timetable.experiments.brkga import preparar
from timetable.solver.brkga.hibrido import buscar
from timetable.solver.brkga.motor import Decodificacao, ParametrosBRKGA
from timetable.solver.brkga.ufes import DecodificadorUFES


class Observador:
    """Guarda o primeiro vetor recebido da DLL e delega todo o cálculo ao projeto."""

    def __init__(self, dec: DecodificadorUFES) -> None:
        self.dec = dec
        self.tamanho = dec.tamanho
        self.primeiro: tuple[float, ...] | None = None

    def decodificar(self, cromossomo: tuple[float, ...], *,
                    interromper: Callable[[], bool]) -> Decodificacao:
        if self.primeiro is None:
            self.primeiro = cromossomo
        return self.dec.decodificar(cromossomo, interromper=interromper)

    def validar(self, resultado: Decodificacao) -> None:
        self.dec.validar(resultado)


def main() -> None:
    raiz = Path(__file__).resolve().parents[2]
    instancia = raiz / "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
    referencia = (raiz / "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909"
                  / "construtivos/toy_UFES/melhor.json")
    dec, _ = preparar("ufes", instancia, referencia=referencia, seed_referencia=42,
                      rcl_tamanho=3, chave_compartilhada=True)

    # A API cria a população com MTRand. O observador guarda o primeiro envio ao Python.
    parametros = ParametrosBRKGA(populacao=10, fracao_elite=0.2, fracao_mutantes=0.1,
                                 probabilidade_elite=0.7, geracoes=2, criterio_parada="geracoes",
                                 tempo_max_s=None)
    observador = Observador(dec)
    busca = buscar(observador, seed=7, parametros=parametros)

    # Reproduza a grade do primeiro indivíduo e leia cada gene junto à respectiva aula.
    vetor = observador.primeiro
    if vetor is None:
        raise RuntimeError("A API encerrou antes de enviar o primeiro cromossomo.")
    resultado = dec.decodificar(vetor)
    dec.validar(resultado)
    print("Primeiro cromossomo da DLL | índices a partir de zero")
    for i, aula in enumerate(dec.aulas):
        item = resultado.solucao.alocacoes.get(aula.id_aula)
        destino = "faltante" if item is None else (
            f"dia {item.periodo.dia}, horário {item.periodo.horario}, "
            f"recurso {item.recurso.codigo}, docente {item.professor}")
        print(f"x[{i:2d}] = {vetor[i]!r:20}  {aula.id_aula:18s}  {destino}")
    print("\nComponente | unidades × peso = custo")
    for nome, unidades in resultado.avaliacao.soft_penalidades.items():
        peso = dec.ctx.pesos_soft[nome]
        custo = resultado.avaliacao.soft_custos[nome]
        print(f"{nome:30s} {unidades:g} × {peso:g} = {custo:g}")
    print(f"FO do vetor = {resultado.objetivo:g} | factível = {resultado.factivel} | "
          f"faltantes = {resultado.faltantes} | outras violações = {resultado.violacoes}")

    # Mude só a chave de ArcTec#3 e conte quantas aulas mudam de alocação.
    alterado = list(vetor)
    alterado[2] = 0.10
    variante = dec.decodificar(tuple(alterado))
    dec.validar(variante)
    antes = resultado.solucao.alocacoes
    depois = variante.solucao.alocacoes
    mudancas = sum(antes.get(a.id_aula) != depois.get(a.id_aula) for a in dec.aulas)
    print(f"\nCom x[2] = 0.10 | FO = {variante.objetivo:g} | "
          f"factível = {variante.factivel} | aulas com alocação diferente = {mudancas}")

    print("\nGeração | avaliações acumuladas | factíveis na população | melhor FO até aqui")
    for etapa in busca.trajetoria:
        print(f"{etapa['geracao']:7} | {etapa['avaliacoes']:20} | "
              f"{etapa['factiveis_populacao']:22} | {etapa['melhor_fo']}")
    if busca.melhor is None:
        print("Busca concluída sem grade factível.")
        return
    refeito = dec.decodificar(busca.melhor.cromossomo)
    dec.validar(refeito)
    if (not refeito.factivel or refeito.identidade != busca.melhor.resultado.identidade
            or refeito.objetivo != busca.melhor.resultado.objetivo):
        raise ValueError("A reprodução do melhor cromossomo divergiu da grade da busca.")
    print(f"Melhor grade reproduzida e validada | FO = {refeito.objetivo:g}")


if __name__ == "__main__":
    main()
