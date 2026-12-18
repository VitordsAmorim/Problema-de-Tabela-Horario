"""Executa métodos sequencialmente, alternando a ordem em cada instância/semente."""

from contextlib import ExitStack
from pathlib import Path

from timetable.experiments.catalogo import registrar_tarefa
from timetable.experiments.persistencia import travar_diretorio

from .campanha import conferir, gravar, ler, resultado_tarefa, worker


def identificar_braco(plano: dict) -> str:
    """Conserva o nome histórico se o manifesto não declarou a representação."""
    if plano["metodo"] == "brkga" and "genes_por_aula" in plano:
        genes = plano["genes_por_aula"]
        if type(genes) is not int or genes not in {1, 2}:
            raise ValueError("BRKGA exige um ou dois genes por aula")
        return "brkga_uma_chave" if genes == 1 else "brkga_duas_chaves"
    return plano["metodo"]


def conferir_comparabilidade(manifestos: list[dict]) -> None:
    if len(manifestos) < 2:
        raise ValueError("Comparação exige pelo menos dois métodos")
    base = manifestos[0]
    bracos = set()
    planos_brkga = []
    decisoes_ufes = set()
    for m in manifestos:
        p = m["plano"]
        if p["parallel"] != 1 or len(p["configuracoes"]) != 1:
            raise ValueError("Congele uma configuração por método; execução sequencial")
        if p["etapa"] not in {"piloto", "avaliacao_final"}:
            raise ValueError("Comparação temporal usa piloto ou avaliação final")
        for k in ("problema", "etapa", "particoes", "instancias", "sementes", "tempo_total_s"):
            if p[k] != base["plano"][k]:
                raise ValueError(f"Comparações exigem o mesmo {k}")
        equivalencias = base["plano"].get("equivalencias_declaradas", [])
        if p.get("equivalencias_declaradas", []) != equivalencias:
            raise ValueError("Comparações exigem as mesmas equivalências declaradas")
        if p.get("avaliacao_ufes", "independente") != base["plano"].get(
            "avaliacao_ufes", "independente"
        ):
            raise ValueError("Comparações exigem a mesma modalidade de avaliação UFES")
        origem = p.get("selecao_origem", {})
        if origem.get("tipo") == "elites_iccsa_ufes":
            decisao = origem["decisao"]
            decisoes_ufes.add((decisao, m["entradas_sha256"][decisao]))
        else:
            decisoes_ufes.add(None)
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
        braco = identificar_braco(p)
        if braco in bracos:
            raise ValueError(f"Braço repetido na comparação: {braco}")
        bracos.add(braco)
        if p["metodo"] == "brkga":
            planos_brkga.append(p)
    if len(decisoes_ufes) > 1:
        raise ValueError("As duas elites UFES exigem a mesma decisão pós-piloto")
    if len(planos_brkga) > 1:
        if "brkga" in bracos:
            raise ValueError("Comparar representações exige genes_por_aula nos dois planos")
        primeiro, segundo = planos_brkga
        for campo in ("motor_brkga", "compilacao_api"):
            if primeiro.get(campo) != segundo.get(campo):
                raise ValueError(f"Comparar representações exige o mesmo {campo}")
        if primeiro["problema"] == "itc2007_cbctt" and primeiro.get("motor_brkga") != "api_cpp":
            raise ValueError("Comparar representações ITC exige a API C++ nos dois braços")


def ordem_pareada(manifestos: list[dict], *, legado: bool = False) -> list[tuple[int, dict]]:
    conferir_comparabilidade(manifestos)
    p = manifestos[0]["plano"]
    saida = []
    for s, seed in enumerate(p["sementes"]):
        for n, nome in enumerate(p["instancias"]):
            indices = list(range(len(manifestos)))
            bloco = s * len(p["instancias"]) + n if legado else s + n
            inicio = bloco % len(indices)
            for i in indices[inicio:] + indices[:inicio]:
                t = next(t for t in manifestos[i]["tarefas"]
                         if t["seed"] == seed and t["instancia"] == nome)
                saida.append((i, t))
    return saida


def executar_comparacao(pastas: list[Path]) -> None:
    if len(pastas) < 2:
        raise ValueError("Comparação exige pelo menos dois braços")
    if len({p.resolve() for p in pastas}) != len(pastas):
        raise ValueError("Pasta repetida")
    manifestos = [conferir(p) for p in pastas]
    with ExitStack() as stack:
        for p in sorted(pastas, key=lambda p: str(p.resolve())):
            stack.enter_context(travar_diretorio(p / "coordenador"))
        arquivo = pastas[0] / "execucao_pareada.json"
        anterior = ler(arquivo) if arquivo.is_file() else None
        legado = anterior is not None and "versao" not in anterior
        metodos = [m["plano"]["metodo"] for m in manifestos]
        if legado and len(set(metodos)) != len(metodos):
            raise ValueError("O recibo antigo não identifica dois braços do BRKGA")
        ordem = ordem_pareada(manifestos, legado=legado)
        bracos = [identificar_braco(m["plano"]) for m in manifestos]
        linhas = [{"metodo": metodos[i], **t} for i, t in ordem]
        recibo = {
            "manifestos": [m["sha256"] for m in manifestos],
            "regra": "rotação dos métodos por bloco instância/semente; sem concorrência",
            "ordem": linhas,
        }
        if not legado:
            recibo.update(versao=2, regra="rotação dos braços por semente em cada instância")
            for linha, (i, _) in zip(linhas, ordem, strict=True):
                linha["braco"] = bracos[i]
        if anterior is not None and anterior != recibo:
            raise ValueError("Ordem ou planos alterados: preparar outra comparação")
        if anterior is None:
            if any(resultado_tarefa(pastas[i], t, manifestos[i]["sha256"]) for i, t in ordem):
                raise ValueError("Não certificar ordem de resultados executados antes deste plano")
            gravar(arquivo, recibo)
        for n, (i, t) in enumerate(ordem, 1):
            r = resultado_tarefa(pastas[i], t, manifestos[i]["sha256"])
            if r is None:
                worker(pastas[i], t["id"])
                r = resultado_tarefa(pastas[i], t, manifestos[i]["sha256"])
                if r is None:
                    raise RuntimeError(f"Tarefa sem conclusão: {t['id']}")
            obs = r["observacao"]
            registrar_tarefa(pastas[i], t["id"], valido=True,
                             factivel=obs["factivel"], fo=obs["fo"])
            print(f"{n}/{len(ordem)} {bracos[i]} {t['id']}", flush=True)
