"""Intercâmbio oficial: uma linha 'disciplina sala dia período' por aula."""

from pathlib import Path

from .modelo import Alocacao, Instancia, Solucao


def validar_estrutura(instancia: Instancia, solucao: Solucao) -> None:
    """Rejeita disciplinas, salas ou posições temporais desconhecidas antes de avaliar a grade."""
    vistos = set()
    for a in solucao.alocacoes:
        if (a.disciplina not in instancia.disciplinas or a.sala not in instancia.salas
                or type(a.dia) is not int or type(a.periodo) is not int
                or not 0 <= a.dia < instancia.dias
                or not 0 <= a.periodo < instancia.periodos_por_dia):
            raise ValueError(f"Alocação com referência inválida: {a}")
        chave = (a.disciplina, a.dia, a.periodo)
        if chave in vistos:
            # O validador oficial ignora esse caso com warning; nunca aceitar perda de aula.
            raise ValueError(f"Disciplina repetida no mesmo período: {chave}")
        vistos.add(chave)


def ler_solucao(path: str | Path, instancia: Instancia) -> Solucao:
    """Lê as alocações no formato oficial e confere sua estrutura contra a instância."""
    alocacoes = []
    for linha in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if not linha.strip():
            continue
        c, r, d, p = linha.split()
        alocacoes.append(Alocacao(c, r, int(d), int(p)))
    solucao = Solucao(tuple(alocacoes))
    validar_estrutura(instancia, solucao)
    return solucao


def escrever_solucao(path: str | Path, instancia: Instancia, solucao: Solucao) -> None:
    """Exporta a grade para o formato textual de soluções CB-CTT."""
    validar_estrutura(instancia, solucao)
    with Path(path).open("x", encoding="utf-8", newline="\n") as arquivo:
        for a in sorted(solucao.alocacoes):
            arquivo.write(f"{a.disciplina} {a.sala} {a.dia} {a.periodo}\n")
