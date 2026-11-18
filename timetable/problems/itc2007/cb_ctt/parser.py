"""Leitor estrito do formato oficial: lê CRLF/LF e separadores TAB/espaço sem regravar."""

from pathlib import Path

from .modelo import Disciplina, Instancia, Sala


def ler_instancia(path: str | Path) -> Instancia:
    """Lê a entrada oficial CB-CTT e rejeita estrutura ou referências inconsistentes."""
    linhas = iter(linha.strip() for linha in Path(path).read_text(encoding="utf-8-sig").splitlines()
                  if linha.strip())

    def proxima() -> str:
        """Consome uma linha útil ou informa que a entrada terminou antes do esperado."""
        try:
            return next(linhas)
        except StopIteration as exc:
            raise ValueError("Instância incompleta") from exc

    def cabecalho(nome: str) -> str:
        """Exige a chave de cabeçalho esperada e devolve seu valor sem espaços externos."""
        chave, separador, valor = proxima().partition(":")
        if not separador or chave != nome or not valor.strip():
            raise ValueError(f"Cabeçalho esperado: {nome}")
        return valor.strip()

    def numero(texto: str, minimo: int = 0) -> int:
        """Converte um inteiro e verifica o limite inferior exigido pelo campo."""
        valor = int(texto)
        if valor < minimo:
            raise ValueError(f"Inteiro abaixo de {minimo}: {texto}")
        return valor

    def secao(nome: str) -> None:
        """Confere o marcador da próxima seção para preservar a ordem do formato."""
        if proxima() != nome + ":":
            raise ValueError(f"Seção esperada: {nome}")

    nome = cabecalho("Name")
    cursos = numero(cabecalho("Courses"), 1)
    salas_n = numero(cabecalho("Rooms"), 1)
    dias = numero(cabecalho("Days"), 1)
    periodos = numero(cabecalho("Periods_per_day"), 1)
    curriculos_n = numero(cabecalho("Curricula"))
    indisponiveis_n = numero(cabecalho("Constraints"))
    secao("COURSES")
    disciplinas = {}
    for _ in range(cursos):
        c, professor, aulas, minimo, alunos = proxima().split()
        if c in disciplinas:
            raise ValueError(f"Disciplina duplicada: {c}")
        disciplinas[c] = Disciplina(c, professor, numero(aulas, 1), numero(minimo, 1),
                                    numero(alunos))
    secao("ROOMS")
    salas = {}
    for _ in range(salas_n):
        r, capacidade = proxima().split()
        if r in salas:
            raise ValueError(f"Sala duplicada: {r}")
        salas[r] = Sala(r, numero(capacidade))
    secao("CURRICULA")
    curriculos = {}
    for _ in range(curriculos_n):
        cur, quantidade, *membros = proxima().split()
        if (cur in curriculos or numero(quantidade, 1) != len(membros)
                or len(set(membros)) != len(membros)
                or not set(membros) <= disciplinas.keys()):
            raise ValueError(f"Currículo inválido: {cur}")
        curriculos[cur] = tuple(membros)
    secao("UNAVAILABILITY_CONSTRAINTS")
    indisponibilidades = set()
    for _ in range(indisponiveis_n):
        c, d, p = proxima().split()
        dia, periodo = numero(d), numero(p)
        if c not in disciplinas or dia >= dias or periodo >= periodos:
            raise ValueError("Indisponibilidade com referência inválida")
        item = (c, dia, periodo)
        if item in indisponibilidades:
            raise ValueError("Indisponibilidade duplicada")
        indisponibilidades.add(item)
    if proxima() != "END." or next(linhas, None) is not None:
        raise ValueError("Fim da instância inválido")
    return Instancia(nome, dias, periodos, disciplinas, salas, curriculos,
                     frozenset(indisponibilidades))
