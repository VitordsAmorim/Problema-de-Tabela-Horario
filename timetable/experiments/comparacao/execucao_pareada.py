"""Executa métodos sequencialmente, alternando a ordem em cada instância/semente."""

from contextlib import ExitStack
from pathlib import Path

from timetable.experiments.catalogo import registrar_tarefa
from timetable.experiments.persistencia import travar_diretorio

from .campanha import conferir, gravar, ler, resultado_tarefa, worker


def conferir_comparabilidade(manifestos: list[dict]) -> None:
    """Exige os mesmos dados, sementes, orçamento, ambiente e revisão entre métodos."""
    if len(manifestos) < 2:
        raise ValueError("Comparação exige pelo menos dois métodos")
    base = manifestos[0]
    metodos = []
    for m in manifestos:
        p = m["plano"]
        if p["parallel"] != 1 or len(p["configuracoes"]) != 1:
            raise ValueError("Congele uma configuração por método; execução sequencial")
        if p["etapa"] not in {"piloto", "avaliacao_final"}:
            raise ValueError("Comparação temporal usa piloto ou avaliação final")
        for k in ("problema", "etapa", "particoes", "instancias", "sementes", "tempo_total_s"):
            if p[k] != base["plano"][k]:
                raise ValueError(f"Comparações exigem o mesmo {k}")
        if m["ambiente"] != base["ambiente"] or m["codigo"] != base["codigo"]:
            raise ValueError("Comparação exige mesma máquina, ambiente e revisão")
        for nome in p["instancias"]:
            relativo = p["entradas"][nome]["arquivo"]
            outro = base["plano"]["entradas"][nome]["arquivo"]
            if m["entradas_sha256"][relativo] != base["entradas_sha256"][outro]:
                raise ValueError("Bytes das instâncias diferem")
            if p["problema"] == "ufes":
                ini = p["entradas"][nome]["inicial"]
                ini_base = base["plano"]["entradas"][nome]["inicial"]
                if m["entradas_sha256"][ini] != base["entradas_sha256"][ini_base]:
                    raise ValueError("Referência de aulas fixas difere entre métodos")
        metodos.append(p["metodo"])
    if len(metodos) != len(set(metodos)):
        raise ValueError("Método repetido")


def ordem_pareada(manifestos: list[dict]) -> list[tuple[int, dict]]:
    """Alterna a posição dos métodos em cada bloco de instância e semente."""
    conferir_comparabilidade(manifestos)
    p = manifestos[0]["plano"]
    saida = []
    bloco = 0
    for seed in p["sementes"]:
        for nome in p["instancias"]:
            indices = list(range(len(manifestos)))
            inicio = bloco % len(indices)
            for i in indices[inicio:] + indices[:inicio]:
                t = next(t for t in manifestos[i]["tarefas"]
                         if t["seed"] == seed and t["instancia"] == nome)
                saida.append((i, t))
            bloco += 1
    return saida


def executar_comparacao(pastas: list[Path]) -> None:
    """Executa o pareamento sequencial declarado e preserva sua ordem para retomadas."""
    if len({p.resolve() for p in pastas}) != len(pastas):
        raise ValueError("Pasta repetida")
    manifestos = [conferir(p) for p in pastas]
    ordem = ordem_pareada(manifestos)
    recibo = {
        "manifestos": [m["sha256"] for m in manifestos],
        "regra": "rotação dos métodos por bloco instância/semente; sem concorrência",
        "ordem": [{"metodo": manifestos[i]["plano"]["metodo"], **t} for i, t in ordem],
    }
    with ExitStack() as stack:
        for p in sorted(pastas, key=lambda p: str(p.resolve())):
            stack.enter_context(travar_diretorio(p / "coordenador"))
        arquivo = pastas[0] / "execucao_pareada.json"
        if arquivo.exists() and ler(arquivo) != recibo:
            raise ValueError("Ordem ou planos alterados: preparar outra comparação")
        if not arquivo.exists():
            if any(resultado_tarefa(pastas[i], t, manifestos[i]["sha256"]) for i, t in ordem):
                raise ValueError("Não certificar ordem de resultados executados antes deste plano")
            gravar(arquivo, recibo)
        for n, (i, t) in enumerate(ordem, 1):
            worker(pastas[i], t["id"])
            r = resultado_tarefa(pastas[i], t, manifestos[i]["sha256"])
            if r is None:
                raise RuntimeError(f"Tarefa sem conclusão: {t['id']}")
            obs = r["observacao"]
            registrar_tarefa(pastas[i], t["id"], valido=True,
                             factivel=obs["factivel"], fo=obs["fo"])
            print(f"{n}/{len(ordem)} {manifestos[i]['plano']['metodo']} {t['id']}", flush=True)
