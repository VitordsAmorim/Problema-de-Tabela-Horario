"""Reconstrói o retorno observado do irace UFES; não executa novas buscas.

As curvas são prefixos históricos de corridas de 10.000 avaliações, não simulações
de corridas com orçamento menor. A qualidade posterior cobre só as elites finais.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from timetable.experiments.derivados import gravar_origem  # noqa: E402
from timetable.experiments.irace_colecao import ler_metadado  # noqa: E402
from timetable.experiments.irace_resultados import listar_avaliacoes  # noqa: E402
from timetable.experiments.selecao_elites import ler_linhas, ler_plano  # noqa: E402
from timetable.experiments.selecao_resumo import resumir_linhas  # noqa: E402

CAMPANHA = RAIZ / "outputs/ufes/alns/irace/irace_ufes_4inst_10000_20260920_003026"
SELECAO = RAIZ / "outputs/ufes/alns/irace/selecao_irace_10000_bloco01"
DATA_LOG = re.compile(r"^# (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d\d): (.*)")


def sha(path: Path) -> str:
    """Calcula a identidade dos bytes de uma fonte científica ou arquivo derivado."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ler_csv(path: Path) -> list[dict]:
    """Carrega uma tabela CSV aceitando o BOM usado na exportação para Excel."""
    with path.open(encoding="utf-8-sig", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def ler_lotes(texto: str, inicio: datetime) -> tuple[list[dict], dict[int, dict]]:
    """Usa contagens exatas; W time arredondado só fornece aproximação temporal."""
    etapas: dict[int, dict] = {}
    lotes = []
    it = 0
    acumulado = 0
    anterior = 0
    ultimo_horario = 0.0
    tempo_lotes = 0
    for linha in texto.splitlines():
        data = DATA_LOG.match(linha)
        if data:
            instante = datetime.strptime(data[1] + "00", "%Y-%m-%d %H:%M:%S %z")
            ultimo_horario = (instante - inicio).total_seconds()
            m = re.fullmatch(r"Iteration (\d+) of \d+", data[2])
            if m:
                it = int(m[1])
                acumulado += anterior
                anterior = 0
                etapas[it] = {"inicio_s": ultimo_horario, "pos_selecao": False}
            if data[2] in {"Launch race", "Starting post-selection:"}:
                etapas[it]["inicio_race_s"] = ultimo_horario
                tempo_lotes = 0
            if re.fullmatch(r"End of iteration \d+", data[2]):
                etapas[it]["fim_s"] = ultimo_horario
            if data[2].startswith("Elite configurations"):
                etapas[it]["fim_elites_s"] = ultimo_horario
        m = re.fullmatch(r"# Iteration: (\d+)", linha)
        if m:
            it = int(m[1])
            acumulado += anterior
            anterior = 0
            etapas[it] = {"inicio_s": ultimo_horario, "pos_selecao": True}
        if not re.match(r"^\|[xc=!.:-]\|", linha):
            continue
        campos = [s.strip() for s in linha.split("|")]
        caso, usados = int(campos[2]), int(campos[6])
        horas, minutos, segundos = map(int, campos[7].split(":"))
        tempo_lotes += horas * 3600 + minutos * 60 + segundos
        if usados < anterior:
            raise ValueError("Contagem de avaliações não monotônica dentro da etapa.")
        lotes.append({
            "iteracao": it, "caso": caso, "novas": usados - anterior,
            "avaliacoes_antes": acumulado + anterior,
            "avaliacoes": acumulado + usados,
            "tempo_aprox_s": etapas[it]["inicio_race_s"] + tempo_lotes,
        })
        anterior = usados
    for etapa in etapas.values():
        etapa.setdefault("fim_s", etapa["fim_elites_s"])
    return lotes, etapas


def extrair_rodada(pasta: Path, rscript: Path, ranking: dict) -> dict:
    """Confere a rodada e reconstrói seu progresso observado a partir do Rdata e dos registros."""
    meta = ler_metadado(pasta / "resultado_irace.json")
    execucao = ler_metadado(pasta / "execucao.json")
    numero = int(pasta.name.removeprefix("rodada_"))
    if execucao["estado"] != "concluida" or sha(pasta / "irace.Rdata") != meta["rdata_sha256"]:
        raise ValueError("Rodada incompleta ou Rdata divergente.")
    with tempfile.TemporaryDirectory(prefix="retorno_irace_") as temporario:
        proc = subprocess.run([
            str(rscript), "--vanilla", str(Path(__file__).with_name("exportar_progresso_irace.R")),
            str(pasta / "irace.Rdata"), temporario,
        ], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if proc.returncode:
            raise RuntimeError(proc.stdout + proc.stderr)
        temp = Path(temporario)
        linhas = ler_csv(temp / "avaliacoes.csv")
        configs = ler_csv(temp / "configuracoes.csv")
        elites = ler_csv(temp / "elites.csv")
        ambiente = ler_csv(temp / "meta.csv")[0]
    registros = listar_avaliacoes(pasta)
    def chave(r: dict) -> tuple[int, int, int]:
        """Identifica uma avaliação pelo trio configuração, instância e semente ALNS."""
        return int(r["config_id"]), int(r["instance_id"]), int(r["seed_alns"])

    por_chave = {chave(r): r for r in registros}
    if len(por_chave) != len(registros) or len(linhas) != len(registros):
        raise ValueError("Avaliações ausentes ou repetidas.")
    grupos: dict[tuple[int, int], list[dict]] = defaultdict(list)
    vistas = set()
    for linha in linhas:
        k = tuple(int(linha[n]) for n in ("configuration", "instance_id", "seed"))
        r = por_chave[k]
        if k in vistas:
            raise ValueError("Repetição no experiment_log.")
        vistas.add(k)
        if (float(linha["cost"]) != r["custo_irace"] or r["fo"] != r["custo_irace"]
                or Path(r["instancia"]).name != linha["instancia"]
                or not all(r[n] for n in ("hard_ok", "elegivel", "orcamento_completo"))
                or r["nao_alocadas"] != 0 or r["iteracoes_executadas"] != 740
                or abs(float(linha["time"]) - r["tempo_s"]) > 0.00051):
            raise ValueError(f"Rdata e avaliação canônica divergem: {k}.")
        grupos[(int(linha["iteration"]), int(linha["instance"]))].append(linha)
    inicio = datetime.fromisoformat(execucao["inicio"])
    lotes, etapas_log = ler_lotes((pasta / "irace.stdout.log").read_text(), inicio)
    curvas, primeiras, melhorias, etapas = [], {}, [], []
    melhores: dict[str, float] = {}
    grupos_vistos = set()
    config_vistas = set()
    por_etapa = defaultdict(list)
    for lote in lotes:
        k = (lote["iteracao"], lote["caso"])
        grupo = grupos.get(k, [])
        if len(grupo) != lote["novas"] or (grupo and k in grupos_vistos):
            raise ValueError(f"Contagem Rdata/stdout divergente no lote {k}.")
        if not grupo:
            continue
        grupos_vistos.add(k)
        for linha in grupo:
            config = int(linha["configuration"])
            config_vistas.add(config)
            primeiras.setdefault(config, dict(lote))
        instancia = grupo[0]["instancia"]
        if any(r["instancia"] != instancia for r in grupo):
            raise ValueError("Lote mistura instâncias.")
        melhor = min(float(r["cost"]) for r in grupo)
        if melhor < melhores.get(instancia, float("inf")):
            melhores[instancia] = melhor
            melhorias.append({**lote, "instancia": instancia, "fo": melhor})
        curva = {**lote, "configuracoes": len(config_vistas), "minimos": dict(melhores)}
        curvas.append(curva)
        por_etapa[lote["iteracao"]].append(curva)
    if grupos_vistos != set(grupos) or len(config_vistas) != len(configs):
        raise ValueError("Log não cobre todas as avaliações/configurações do Rdata.")
    for it, pontos in por_etapa.items():
        elite = [int(r["configuration"]) for r in elites if int(r["iteration"]) == it]
        etapas.append({
            **pontos[-1], **etapas_log[it], "elites": elite,
            "desvio_fechamento_tempo_s": etapas_log[it]["fim_s"]
            - pontos[-1]["tempo_aprox_s"],
        })
    total = curvas[-1]["avaliacoes"]
    if total != int(meta["avaliacoes"]):
        raise ValueError("Contagem final divergente.")
    finalistas = []
    for c, avaliacao in ranking.items():
        if c.startswith(f"r{numero:02d}_c"):
            config = int(c.split("_c")[1])
            primeiro = primeiras[config]
            it = primeiro["iteracao"]
            aparicoes = [e for e in etapas if config in e["elites"]]
            finalistas.append({
                **avaliacao, "primeiro_lote": primeiro,
                "primeira_etapa_elite": aparicoes[0]["iteracao"],
                "fim_primeira_etapa_elite_s": aparicoes[0]["fim_s"],
                "avaliacoes_primeira_etapa_elite": aparicoes[0]["avaliacoes"],
                "intervalo_etapa_primeiro_teste_s": [
                    etapas_log[it]["inicio_s"], etapas_log[it]["fim_s"]],
            })
    finalistas.sort(key=lambda r: (r["rank_medio"], r["config"]))
    return {
        "rodada": numero, "ambiente": ambiente, "avaliacoes": total,
        "configuracoes": len(configs), "tempo_parede_s": (
            datetime.fromisoformat(execucao["fim"]) - inicio).total_seconds(),
        "soma_tempos_avaliacoes_s": sum(r["tempo_s"] for r in registros),
        "curvas": curvas, "etapas": etapas, "melhorias_minimos": melhorias,
        "ultimos_minimos": {i: [m for m in melhorias if m["instancia"] == i][-1]
                            for i in melhores},
        "finalistas": finalistas,
    }


def analisar(rscript: Path) -> dict:
    """Relaciona o histórico das rodadas à reavaliação completa das configurações."""
    plano = ler_plano(SELECAO)
    linhas = ler_linhas(SELECAO, plano)
    resumo = resumir_linhas(linhas, list(plano["configuracoes"]), plano["instancias"],
                            plano["sementes_alns"])
    if not resumo["completo"]:
        raise ValueError("Reavaliação incompleta.")
    ranking = {r["config"]: r for r in resumo["ranking"]}
    rodadas = [extrair_rodada(CAMPANHA / f"rodada_{n:02d}", rscript, ranking)
               for n in range(1, 4)]
    return {"rodadas": rodadas, "selecao": resumo, "instancias": plano["instancias"],
            "nota": "Análise retrospectiva condicional ao treino; não estima ótimo, energia "
                    "elétrica ou resultado contrafactual de corridas menores."}


def main() -> None:
    """Exporta a análise retrospectiva com hashes das fontes, sem simular corridas menores."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rscript", type=Path, required=True)
    args = parser.parse_args()
    fontes = [CAMPANHA / "manifesto.json", SELECAO / "plano.json",
              SELECAO / "plano.sha256", SELECAO / "resumo.json"]
    for rodada in sorted(CAMPANHA.glob("rodada_*")):
        fontes.extend(p for p in rodada.iterdir() if p.is_file() and p.suffix != ".lock")
    hashes = {p.relative_to(RAIZ).as_posix(): sha(p) for p in fontes}
    dados = analisar(args.rscript)
    # Confere também que a análise não modificou nenhuma fonte congelada.
    if any(sha(RAIZ / p) != digest for p, digest in hashes.items()):
        raise ValueError("Uma fonte mudou durante a análise.")
    destino = CAMPANHA / "derivadas/retorno_orcamento"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "dados.json").write_text(
        json.dumps(dados, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    from relatorio_orcamento_irace import renderizar
    arquivos = renderizar(dados, destino)
    for nome in ("analisar_orcamento_irace.py", "exportar_progresso_irace.R",
                 "relatorio_orcamento_irace.py"):
        p = Path(__file__).with_name(nome)
        hashes[p.relative_to(RAIZ).as_posix()] = sha(p)
    gravar_origem(
        destino, campanha={"id": CAMPANHA.name}, fontes=hashes,
        parametros={"selecao": SELECAO.name, "sem_novas_buscas": True,
                    "tempo_lote": "aproximado; âncoras por início de race; W time arredondado"},
        arquivos=[destino / "dados.json", *arquivos],
    )
    print(json.dumps({"destino": str(destino), "rodadas": [
        {k: r[k] for k in ("rodada", "avaliacoes", "configuracoes", "tempo_parede_s")}
        for r in dados["rodadas"]]},
        ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
