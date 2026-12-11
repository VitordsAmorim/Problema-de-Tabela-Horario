"""Reconstitui os blocos de treino a partir dos resumos e do manifesto dos pilotos na VIX."""

from collections import Counter
from itertools import product
from pathlib import Path
from statistics import median

from timetable.solver.brkga.motor import ParametrosBRKGA

from .artefatos import sha256_arquivo
from .comparacao.campanha import ler
from .comparacao.piloto import recomendacoes
from .comparacao.protocolo import identidade
from .irace_vix import inventario
from .pilotos_iccsa import ITC, pasta_braco
from .registros import ler_registro

DERIVADO = Path("outputs/acervo/ufes/derivados/pilotos_iccsa_vix/selecionados")
BRACOS = ("alns", "brkga_uma_chave", "brkga_duas_chaves")


def analisar_ufes(marcos: list[dict], manifesto: dict) -> dict:
    plano = manifesto["planos"]["ufes"]["alns"]
    por_chave = {(m["instancia"], m["seed"], m["braco"]): m for m in marcos}
    pares = list(product(plano["instancias"], plano["sementes"]))
    if (set(por_chave) != {(*par, b) for par in pares for b in BRACOS[:2]}
            or len(por_chave) != len(marcos)):
        raise ValueError("Marcos UFES incompletos, duplicados ou fora do treino")
    pisos, comparacoes = [], Counter()
    por_instancia = {nome: {} for nome in plano["instancias"]}
    for nome, seed in pares:
        a, b = (por_chave[nome, seed, braco]["fo_480s"] for braco in BRACOS[:2])
        if a is None or b is None:
            comparacoes["sem_par_factivel"] += 1
        elif a == b:
            comparacoes["empate"] += 1
        else:
            comparacoes["alns" if a < b else "brkga_uma_chave"] += 1
        alns = por_chave[nome, seed, "alns"]
        if alns["situacao_piso"] == "atingido_no_prazo":
            pisos.append(alns["tempo_total_piso_s"])
    for nome, bracos in por_instancia.items():
        for braco in BRACOS[:2]:
            grupo = [por_chave[nome, s, braco] for s in plano["sementes"]]
            linha = {"buscas": len(grupo)}
            for fim in (180, 360, 480):
                fos = [m[f"fo_{fim}s"] for m in grupo if m[f"fo_{fim}s"] is not None]
                linha[f"factiveis_{fim}s"] = len(fos)
                linha[f"mediana_fo_{fim}s"] = median(fos) if fos else None
            for ini, fim in ((180, 360), (360, 480), (180, 480)):
                valores = [(m[f"fo_{ini}s"], m[f"fo_{fim}s"]) for m in grupo]
                comuns = [(a, b) for a, b in valores if a is not None and b is not None]
                ganhos = [100 * (a - b) / a for a, b in comuns if a > 0]
                linha[f"ganho_{ini}_{fim}s"] = {
                    "melhorias": sum(b < a for a, b in comuns),
                    "novas_factiveis": sum(a is None and b is not None for a, b in valores),
                    "pares_com_percentual": len(ganhos),
                    "mediana_pct": median(ganhos) if ganhos else None,
                }
            bracos[braco] = linha
    return {
        "comparacoes_pareadas_480s": dict(comparacoes),
        "horizonte_resfriamento_iteracoes": plano["horizonte_resfriamento_iteracoes"],
        "temperatura_minima": plano["configuracoes"][0]["parametros"]["temperatura_minima"],
        "piso_atingido_no_prazo": len(pisos),
        "iteracoes_de_chegada": dict(Counter(m["iteracao_piso"] for m in marcos
                                            if m["situacao_piso"] == "atingido_no_prazo")),
        "piso_ate_180s": sum(t <= 180 for t in pisos),
        "tempo_piso_s": {"min": min(pisos), "mediana": median(pisos), "max": max(pisos)}
        if pisos else None,
        "por_instancia": por_instancia,
    }


def conferir_braco(resumo: dict, manifesto: dict, braco: str) -> list[dict]:
    plano = manifesto["planos"][ITC][braco]
    campos_codigo = {k: resumo["codigo"].get(k) for k in manifesto["codigo"]}
    if (plano["instancias"] != plano["particoes"]["treino"]
            or identidade({k: v for k, v in resumo.items() if k != "sha256"}) != resumo["sha256"]
            or not resumo["completo"] or resumo["ambiente"] != manifesto["ambiente"]
            or campos_codigo != manifesto["codigo"] or resumo["plano"] != plano):
        raise ValueError(f"Resumo, ambiente ou revisão incompatível com o manifesto de {braco}")
    medicoes = resumo["medicoes"]
    tarefas = {t["id"]: t for t in manifesto["ordem"] if t["problema"] == ITC
               and t["braco"] == braco}
    esperadas = set(product(plano["instancias"], plano["sementes"],
                            [c["id"] for c in plano["configuracoes"]]))
    chaves = {(m["instancia"], m["seed"], m["configuracao"]) for m in medicoes}
    if (chaves != esperadas or len(medicoes) != len(esperadas)
            or {m["id"] for m in medicoes} != set(tarefas)):
        raise ValueError(f"Matriz incompleta ou duplicada para {braco}")
    for m in medicoes:
        t = tarefas[m["id"]]
        campos = ("problema", "braco", "instancia", "metodo", "seed", "parallel", "limite_s")
        if (any(m[k] != t[k] for k in campos) or m["configuracao"] != t["cfg"]["id"]
                or m["factivel"] != (m["fo"] is not None) or m["fo"] != m["fo_em_100pct"]):
            raise ValueError(f"Identidade ou incumbente no prazo divergente em {m['id']}")
    if recomendacoes(plano, medicoes) != resumo["recomendacoes"]:
        raise ValueError(f"Domínio de {braco} diverge da vazão medida")
    return medicoes


def conferir_ausencia(raiz: Path, m: dict) -> dict:
    tarefas = pasta_braco(raiz, ITC, m["braco"]) / "tarefas"
    recibo = ler(tarefas / f"{m['id']}.json")
    pasta = (tarefas / recibo["pasta"]).resolve()
    if pasta.parent != (tarefas / m["id"]).resolve() or not pasta.name.isdigit():
        raise ValueError(f"Tentativa incompatível em {m['id']}")
    if inventario(pasta) != recibo["arquivos"] or recibo["resultado"] != m:
        raise ValueError(f"Recibo ou inventário divergente em {m['id']}")
    prova = ler(pasta / "validacao.json")
    path = pasta / m["id"] / "resultado" / m["instancia"] / f"{m['id']}.json"
    registro = ler_registro(path)
    if (path.relative_to(raiz).as_posix() != m["registro"]
            or identidade(registro) != m["registro_sha256"]
            or prova["registro"] != m["registro"]
            or prova["registro_sha256"] != m["registro_sha256"]
            or prova["status_validacao"] != "sem_solucao" or registro["depois"] is not None
            or registro["execucao_status"] != "concluida"
            or not registro["orcamento"]["orcamento_completo"]
            or registro["brkga"]["avaliacoes_factiveis"] or registro["brkga"]["eventos_melhoria"]):
        raise ValueError(f"Ausência de incumbente não confirmada em {m['id']}")
    return {"id": m["id"], "validacao_sha256": sha256_arquivo(pasta / "validacao.json"),
            "status_validacao": prova["status_validacao"], "registro_sha256": m["registro_sha256"]}


def _comparavel(m: dict, plano: dict) -> dict:
    campos = ("id", "instancia", "braco", "genes_por_aula", "configuracao", "seed", "factivel",
              "fo", "preparacao_s", "limite_busca_s", "tempo_real_s", "avaliacoes",
              "populacao_inicial_avaliada", "registro", "registro_sha256", "decodificador_brkga")
    cfg = next(c for c in plano["configuracoes"] if c["id"] == m["configuracao"])
    desempenho = m["desempenho_brkga"]
    motor = ParametrosBRKGA(**m["parametros"])
    elite, mutantes = motor.validar()
    return {
        **{k: m[k] for k in campos}, "parametros_motor": m["parametros"],
        "parametros_perfil": cfg["parametros"], "geracoes_completas": m["passos"],
        "composicao_por_geracao": {"elite": elite, "mutantes": mutantes,
                                  "descendentes": motor.populacao - elite - mutantes},
        "populacao_inicial_s": desempenho["populacao_inicial_s"],
        "populacao_inicial_completa": desempenho["populacao_inicial_completa"],
        "decodificacao_total_s": desempenho["fases"]["decodificacao"]["total_s"],
        "primeira_factivel_s": min((e["tempo_total_s"] for e in m["eventos_melhoria"]),
                                   default=None),
    }


def diagnosticar(raiz: Path, certificados: bool = False) -> dict:
    raiz = raiz.resolve()
    base = pasta_braco(raiz, "ufes", "alns")
    arquivos = [base / "manifesto.json", raiz / DERIVADO / "resumo_pilotos.json"]
    if not arquivos[1].is_file():
        arquivos[1] = base / "resumo_pilotos.json"
    manifesto, consolidado = map(ler, arquivos)
    detalhe, linhas = {}, []
    dominio = {r["braco"]: r for r in consolidado["recomendacoes_itc"]}
    for braco in BRACOS:
        arq = pasta_braco(raiz, ITC, braco) / "resumo.json"
        arquivos.append(arq)
        resumo = ler(arq)
        grupo = conferir_braco(resumo, manifesto, braco)
        factiveis = sum(m["factivel"] for m in grupo)
        rec, = resumo["recomendacoes"]
        if {"braco": braco, "buscas": len(grupo), "factiveis": factiveis, **rec} != dominio[braco]:
            raise ValueError(f"Consolidado diverge do resumo detalhado em {braco}")
        detalhe[braco] = {"buscas": len(grupo), "factiveis": factiveis,
                          "sem_grade": len(grupo) - factiveis, "recomendacao": rec}
        perfis = {}
        for cfg in resumo["plano"]["configuracoes"]:
            g = [m for m in grupo if m["configuracao"] == cfg["id"]]
            primeiras = [min(e["tempo_total_s"] for e in m["eventos_melhoria"])
                         for m in g if m["factivel"]]
            perfis[cfg["id"]] = {
                "buscas": len(g), "factiveis": sum(m["factivel"] for m in g),
                "unidade": g[0]["unidade"], "min_passos": min(m["passos"] for m in g),
                "mediana_passos": median(m["passos"] for m in g),
                "mediana_primeira_grade_nas_factiveis_s": median(primeiras) if primeiras else None,
            }
        detalhe[braco]["por_perfil"] = perfis
        linhas.extend(grupo)
    if len(linhas) + len(consolidado["marcos_ufes"]) != consolidado["buscas"]:
        raise ValueError("O número total de buscas diverge do consolidado")
    ausencias = sorted((m for m in linhas if not m["factivel"]), key=lambda m: m["id"])
    instancias = {m["instancia"] for m in ausencias}
    return {
        "revisao_pilotos": manifesto["codigo"], "ambiente_pilotos": manifesto["ambiente"],
        "fontes_sha256": {a.relative_to(raiz).as_posix(): sha256_arquivo(a) for a in arquivos},
        "ufes": analisar_ufes(consolidado["marcos_ufes"], manifesto), "itc": detalhe,
        "itc_sem_grade": [m["id"] for m in ausencias],
        "comparacoes_brkga_nas_instancias_com_ausencia": [
            _comparavel(m, manifesto["planos"][ITC][m["braco"]])
            for m in sorted(linhas, key=lambda m: m["id"])
            if m["instancia"] in instancias and m["metodo"] == "brkga"
        ],
        "certificados_sem_grade_conferidos": (
            [conferir_ausencia(raiz, m) for m in ausencias] if certificados else None
        ),
    }
