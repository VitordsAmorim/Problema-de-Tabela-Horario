"""Seleção auditável dos menores custos observados por instância no racing."""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.catalogo import caminho_output
from timetable.experiments.fechamento import _fontes, inventario, ler
from timetable.experiments.irace_resultados import carregar_parametros
from timetable.experiments.revisoes import fontes_campanha

RAIZ = Path(__file__).resolve().parents[2]


def selecionar_minimos(observacoes: list[dict]) -> list[dict]:
    """Empates: primeira rodada, menor configuração, menor semente e menor par."""
    grupos: dict[str, list[dict]] = {}
    for item in observacoes:
        custo = item["cost"]
        if not math.isfinite(custo) or custo < 0:
            raise ValueError("Custo inválido no log irace.")
        grupos.setdefault(item["instancia"], []).append(item)
    if not grupos:
        raise ValueError("Nenhuma observação no racing.")
    resultado = []
    for nome, itens in sorted(grupos.items()):
        minimo = min(itens, key=lambda r: (
            r["cost"], r["rodada"], r["configuration"], r["seed"], r["instance"],
        ))
        # O target UFES penaliza incompletude em 1e6 e hard violado em 1e12.
        if minimo["cost"] >= 1_000_000:
            raise ValueError(f"{nome}: mínimo penalizado; factibilidade não estabelecida.")
        resultado.append({**minimo, "empates": sum(r["cost"] == minimo["cost"] for r in itens)})
    return resultado


def ler_observacoes(campanha: Path, rscript: str) -> tuple[list[dict], dict]:
    campanha = caminho_output(campanha)
    manifesto = ler(campanha / "manifesto.json")
    if manifesto.get("tipo") != "campanha_irace":
        raise ValueError("Formato de campanha não reconhecido.")
    _fontes(campanha, manifesto)
    if inventario(campanha / "construtivos") != manifesto["iniciais_hashes"]:
        raise ValueError("Iniciais divergem do manifesto congelado.")
    observacoes = []
    for rodada in range(1, manifesto["protocolo"]["rodadas"] + 1):
        base = campanha / f"rodada_{rodada:02d}"
        pasta = [base, *sorted(base.glob("tentativa_*"))][-1]
        if ler(pasta / "execucao.json")["estado"] != "concluida":
            raise ValueError(f"Rodada {rodada} não está concluída.")
        meta = ler(pasta / "rodada.json")
        if meta["manifesto_sha256"] != sha256_arquivo(campanha / "manifesto.json"):
            raise ValueError("Manifesto não corresponde à rodada.")
        resumo = ler(pasta / "resultado_irace.json")
        if manifesto.get("retencao", {}).get("captura_original") and not resumo.get("elegivel"):
            raise ValueError("Rodada com captura inelegível; exige análise específica.")
        if resumo["avisos_orcamento"]:
            raise ValueError("Campanha com cortes de orçamento; exige análise específica.")
        if sha256_arquivo(pasta / "irace.Rdata") != resumo["rdata_sha256"]:
            raise ValueError("Rdata alterado desde o encerramento.")
        with tempfile.TemporaryDirectory(prefix="horarios_irace_") as temporario:
            csv_path = Path(temporario) / "observacoes.csv"
            proc = subprocess.run(
                [rscript, "--vanilla", str(RAIZ / "scripts/analises/exportar_execucoes_irace.R"),
                 str(pasta / "irace.Rdata"), str(csv_path)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
            )
            if proc.returncode:
                raise ValueError("Extração do Rdata falhou: " + proc.stderr[-3000:])
            linhas = list(csv.DictReader(io.StringIO(csv_path.read_text(encoding="utf-8-sig"))))
        if len(linhas) != int(resumo["avaliacoes"]):
            raise ValueError("Contagem de observações diverge do resumo.")
        for linha in linhas:
            params = {}
            for chave, valor in linha.items():
                if not chave.startswith("param__"):
                    continue
                if valor == "NA":
                    raise ValueError("Parâmetro condicional ausente não suportado neste exportador.")
                try:
                    numero = float(valor)
                except ValueError:
                    params[chave[7:]] = valor
                else:
                    if not math.isfinite(numero):
                        raise ValueError("Parâmetro não finito.")
                    params[chave[7:]] = int(numero) if numero.is_integer() else numero
            observacoes.append({
                "rodada": rodada, "instancia": linha["instancia"], "parametros": params,
                **{k: int(linha[k]) for k in ("iteration", "instance", "configuration", "seed")},
                **{k: float(linha[k]) for k in ("cost", "time")},
            })
    return observacoes, manifesto


def caminho_fonte(manifesto: dict, sufixo: str) -> str:
    encontrados = [p for p in manifesto["hashes"] if p.endswith(sufixo)]
    if len(encontrados) != 1:
        raise ValueError(f"Fonte congelada ambígua ou ausente: {sufixo}")
    return encontrados[0]


def localizar_original(campanha: Path, selecao: dict, manifesto: dict) -> dict:
    """Encontra e verifica o campeão original correspondente ao mínimo do Rdata."""
    base = campanha / f"rodada_{selecao['rodada']:02d}"
    ultima = [base, *sorted(base.glob("tentativa_*"))][-1]
    resumo = ler(ultima / "resultado_irace.json")
    nome_fonte = caminho_fonte(manifesto, "/" + selecao["instancia"])
    sha = manifesto["hashes"][nome_fonte]
    item = resumo["captura"]["melhores"].get(sha)
    if not item:
        raise ValueError("A grade original do mínimo selecionado está ausente.")
    path = (base / item["arquivo"]).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError("Caminho ou hash da grade original divergente.")
    if item.get("formato") == "sqlite":
        from .irace_colecao import carregar_melhor

        original = carregar_melhor(path.parent, item["chave"], item["sha256"])
    elif sha256_arquivo(path) != item["sha256"]:
        raise ValueError("Caminho ou hash da grade original divergente.")
    elif "chave" in item:
        original = json.loads(path.read_bytes())[item["chave"]]
    else:
        with gzip.open(path, "rt", encoding="utf-8") as arquivo:
            original = json.load(arquivo)
    registro = original["registro"]
    if (registro["instancia_sha256"] != sha or not registro["elegivel"]
            or registro["fo"] != selecao["cost"]
            or registro["seed_alns"] != selecao["seed"]
            or int(registro["config_id"]) != selecao["configuration"]
            or int(registro["instance_id"]) != selecao["instance"]):
        raise ValueError("A grade original não corresponde ao mínimo do Rdata.")
    params = carregar_parametros(path.parent if "chave" in item else path.parent.parent,
                                 registro["configuracao_sha256"])
    if any(params.get(chave) != valor for chave, valor in selecao["parametros"].items()):
        raise ValueError("Configuração original diverge dos parâmetros selecionados no Rdata.")
    return {"arquivo": str(path), "sha256": item["sha256"], "parametros": params,
            **({"formato": item["formato"]} if "formato" in item else {}),
            **({"chave": item["chave"]} if "chave" in item else {})}


def preparar_registros(campanha: Path, rscript: str, evidencias: Path) -> tuple[list[dict], dict]:
    campanha = caminho_output(campanha)
    observacoes, manifesto = ler_observacoes(campanha, rscript)
    selecoes = selecionar_minimos(observacoes)
    ambiente = dict(os.environ, PYTHONHASHSEED=manifesto["ambiente"]["pythonhashseed"],
                    PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    registros = []
    for selecao in selecoes:
        print(f"Validando {selecao['instancia']}: R{selecao['rodada']:02d} "
              f"C{selecao['configuration']}, seed {selecao['seed']}, FO {selecao['cost']:g}.",
              flush=True)
        original = (localizar_original(campanha, selecao, manifesto)
                    if manifesto.get("retencao", {}).get("captura_original") else None)
        tarefa = {
            "fontes": str(fontes_campanha(campanha, manifesto)),
            "campanha": str(campanha), "selecao": selecao,
            "protocolo": (None if original else caminho_fonte(
                manifesto, f"scenarios/{manifesto['cenario']}/protocolo.toml")),
            "original": original,
            "pesos": caminho_fonte(manifesto, "/pesos_soft.toml"),
            "instancia": caminho_fonte(manifesto, "/" + selecao["instancia"]),
            "cache": str(evidencias / f"reproducao_{Path(selecao['instancia']).stem}.json"),
        }
        # -I ignoraria PYTHONHASHSEED; usar -s e importar explicitamente o snapshot.
        proc = subprocess.run(
            [sys.executable, "-s", "-B", "-X", "utf8",
             str(RAIZ / "scripts/analises/reproduzir_horario_irace.py")],
            input=json.dumps(tarefa), capture_output=True, text=True, encoding="utf-8",
            env=ambiente, check=False,
        )
        if proc.returncode:
            raise ValueError("Revalidação/exportação falhou: " + proc.stderr[-3000:])
        registros.append(json.loads(proc.stdout))
    origem = {
        "campanha": str(campanha), "manifesto_sha256": sha256_arquivo(campanha / "manifesto.json"),
        "criterio": "menor_custo_observado_por_instancia_no_treino",
        "avaliacoes": len(observacoes), "selecoes": selecoes,
        "rdata_sha256": {p.parent.name: sha256_arquivo(p)
                         for p in sorted(campanha.glob("rodada_*/irace.Rdata"))},
        "modos": [r["modo_exportacao"] for r in registros],
    }
    return registros, origem
