"""Validação dos planos de piloto e irace para fechamento sem novas buscas."""
from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

from timetable.core.caminhos import caminho_projeto
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.fechamento import REAVALIAR, _fontes, inventario, ler
from timetable.experiments.registros import listar_registros
from timetable.experiments.revisoes import fontes_campanha


def csv_bytes(linhas: list[dict]) -> bytes:
    out = io.StringIO(newline="")
    if linhas:
        writer = csv.DictWriter(out, fieldnames=list(linhas[0]))
        writer.writeheader()
        writer.writerows(linhas)
    return out.getvalue().encode("utf-8-sig")


def validar_piloto(pasta: Path, motivo: str | None) -> tuple[list[dict], str]:
    p = ler(pasta / "plano.json")
    if sha256_arquivo(pasta / "plano.json") != (pasta / "plano.sha256").read_text().strip():
        raise ValueError("Plano do piloto alterado.")
    if p.get("versao") not in {1, 2} or not p["tarefas"]:
        raise ValueError("Formato de piloto não reconhecido.")
    for nome, sha in p["hashes"].items():
        if sha256_arquivo(fontes_campanha(pasta, p) / nome) != sha:
            raise ValueError(f"Fonte do piloto alterada: {nome}")
    if (pasta / "fontes.zip").exists():
        _fontes(pasta, {"hashes": p["hashes"],
                        "fontes_zip_sha256": sha256_arquivo(pasta / "fontes.zip")})
    tarefas = {(Path(t["instancia"]).stem, f"{t['config']}_seed{t['seed']}"): t
               for t in p["tarefas"]}
    if len(tarefas) != len(p["tarefas"]):
        raise ValueError("Tarefas duplicadas no piloto.")
    registros = {}
    itens = []
    for path in listar_registros(pasta / "outputs/execucoes"):
        r = ler(path)
        chave = (Path(r["instancia"]).stem, r["run_id"])
        if chave not in tarefas or chave in registros:
            raise ValueError("Registro extra ou duplicado no piloto.")
        t = tarefas[chave]
        ini = (pasta / "construtivos" if p["versao"] == 2 else pasta / "fontes/iniciais")
        inicial = ini / chave[0] / "melhor.json"
        if p["versao"] == 2:
            sha = p["iniciais"][chave[0]]["sha256"]
        else:
            sha = p["hashes"][f"iniciais/{chave[0]}/melhor.json"]
        if sha256_arquivo(inicial) != sha or r["construcao"]["arquivo_sha256"] != sha:
            raise ValueError("Inicial do piloto divergente.")
        if (r["seed_alns"] != t["seed"] or r["pythonhashseed"] != p["pythonhashseed"]
                or r["parametros_alns"] != p["parametros_efetivos"][t["config"]]
                or r["construcao"]["seed"] != p["sementes_construcao"][t["instancia"]]):
            raise ValueError("Semente, parâmetros ou ambiente do piloto divergentes.")
        if sha256_arquivo(caminho_projeto(
            "data/instances/" + t["instancia"], raiz=fontes_campanha(pasta, p))) != r["instancia_sha256"]:
            raise ValueError("Instância do piloto divergente.")
        for nome, sha in r["configuracao"]["fontes_sha256"].items():
            if p["hashes"].get(nome) != sha:
                raise ValueError("Código do registro difere do plano do piloto.")
        if r["antes"]["solucao"]["alocacoes"] != ler(inicial)["melhor"]["solucao"]["alocacoes"]:
            raise ValueError("Estado inicial do piloto divergente.")
        registros[chave] = r
        itens.append({"arquivo": path.relative_to(pasta).as_posix(), "registro": r})
    linhas = []
    completo = True
    for chave, t in tarefas.items():
        r = registros.get(chave)
        valido = bool(r and r["execucao_status"] == "concluida"
                      and r["orcamento"]["orcamento_completo"]
                      and r["orcamento"]["iteracoes_executadas"] == r["parametros_alns"]["iters"]
                      and r["depois"]["avaliacao"]["hard_ok"])
        completo &= valido
        linhas.append({"instancia": chave[0], "configuracao": t["config"], "seed": t["seed"],
                       "estado": "concluida" if valido else "incompleta" if r else "ausente",
                       "fo": r["depois"]["avaliacao"]["objetivo"] if r else "",
                       "iteracoes": r["orcamento"]["iteracoes_executadas"] if r else "",
                       "tempo_s": r["tempos_s"]["alns"] if r else ""})
    if not completo and not motivo:
        raise ValueError("Piloto incompleto; não declarar conclusão. Use --interrompida MOTIVO.")
    if itens:
        proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c",
                               REAVALIAR, str(pasta), str(fontes_campanha(pasta, p))], input=json.dumps(itens),
                              capture_output=True, text=True, encoding="utf-8")
        if proc.returncode or "REAVALIACAO_OK" not in proc.stdout:
            raise ValueError("Reavaliação congelada do piloto falhou: " + proc.stderr[-3000:])
    return linhas, "interrompida" if motivo else "concluida"


def validar_irace(pasta: Path, motivo: str | None, rscript: str) -> tuple[list[dict], str]:
    from timetable.experiments.irace_campanha import inspecionar_rdata
    from timetable.experiments.irace_resultados import resumir_rodada

    m = ler(pasta / "manifesto.json")
    _fontes(pasta, m)
    if inventario(pasta / "construtivos") != m["iniciais_hashes"]:
        raise ValueError("Iniciais alteradas.")
    previstas = set(range(1, m["protocolo"]["rodadas"] + 1))
    encontradas = {}
    sementes = set()
    for base in sorted(pasta.glob("rodada_*")):
        tentativas = [base, *sorted(base.glob("tentativa_*"))]
        original = ler(base / "rodada.json")
        for i, tentativa in enumerate(tentativas):
            tmeta = ler(tentativa / "rodada.json")
            if (ler(tentativa / "execucao.json")["estado"] == "em_execucao"
                    or tmeta["seed_irace"] != original["seed_irace"]
                    or tmeta["rodada"] != original["rodada"]
                    or tmeta["manifesto_sha256"] != sha256_arquivo(pasta / "manifesto.json")):
                raise ValueError("Tentativa ativa ou incompatível.")
            if i:
                fonte = tentativas[i - 1] / "irace.Rdata"
                if (tmeta["retomada_de"] != fonte.relative_to(pasta).as_posix()
                        or sha256_arquivo(fonte) != tmeta["recuperacao_sha256"]
                        or sha256_arquivo(tentativa / "recuperacao.Rdata") != tmeta["recuperacao_sha256"]):
                    raise ValueError("Cadeia de retomada divergente.")
        rodada = tentativas[-1]
        meta = ler(rodada / "rodada.json")
        estado = ler(rodada / "execucao.json")["estado"]
        n = meta["rodada"]
        if (n not in previstas or n in encontradas or estado == "em_execucao"
                or meta["manifesto_sha256"] != sha256_arquivo(pasta / "manifesto.json")):
            raise ValueError("Rodada extra, ativa ou incompatível.")
        if meta["seed_irace"] in sementes:
            raise ValueError("Corridas independentes com a mesma semente.")
        sementes.add(meta["seed_irace"])
        linha = {"rodada": n, "seed": meta["seed_irace"], "estado": estado,
                 "avaliacoes": "", "elites": "", "tentativas": len(tentativas),
                 "avisos_orcamento": "", "retomada_de": meta["retomada_de"] or ""}
        if estado == "concluida":
            salvo = ler(rodada / "resultado_irace.json")
            if sha256_arquivo(rodada / "irace.Rdata") != salvo["rdata_sha256"]:
                raise ValueError("Rdata alterado após a execução.")
            atual = inspecionar_rdata(rodada / "irace.Rdata", rscript,
                                      fontes_campanha(pasta, m) / "tuning/irace/bin/registro_campanha.R")
            if any(atual[k] != salvo[k] for k in atual):
                raise ValueError("Resumo diverge do Rdata.")
            if int(atual["seed"]) != meta["seed_irace"]:
                raise ValueError("Semente do Rdata difere da rodada.")
            linha.update(avaliacoes=atual["avaliacoes"], elites=atual["elites"])
            linha["avisos_orcamento"] = salvo.get("avisos_orcamento", 0)
            if m.get("retencao", {}).get("captura_original"):
                captura = resumir_rodada(base)
                if captura != salvo.get("captura"):
                    raise ValueError("Captura original diverge do resumo da rodada irace.")
                elegivel = bool(
                    captura["avaliacoes"] >= int(atual["avaliacoes"])
                    and captura["elegiveis"] > 0 and captura["inelegiveis"] == 0
                    and linha["avisos_orcamento"] == 0)
                if elegivel != salvo.get("elegivel"):
                    raise ValueError("Elegibilidade divergente na rodada irace.")
                if not elegivel:
                    linha["estado"] = "incompleta"
            if linha["avisos_orcamento"]:
                linha["estado"] = "incompleta"
        encontradas[n] = linha
    for n in previstas - encontradas.keys():
        encontradas[n] = {"rodada": n, "seed": "", "estado": "ausente",
                          "avaliacoes": "", "elites": "", "tentativas": 0,
                          "avisos_orcamento": "", "retomada_de": ""}
    if not motivo and any(r["estado"] != "concluida" for r in encontradas.values()):
        raise ValueError("Campanha irace incompleta; use --interrompida MOTIVO para arquivar.")
    return [encontradas[n] for n in sorted(encontradas)], "interrompida" if motivo else "concluida"


def validar_adicional(pasta: Path, motivo: str | None, rscript: str) -> tuple[dict, bytes]:
    if (pasta / "em_uso.lock").exists():
        raise ValueError("Experimento em uso; fechamento recusado.")
    if (pasta / "execucao.json").exists():
        if ler(pasta / "execucao.json")["estado"] == "em_execucao":
            raise ValueError("Experimento ainda em execução.")
    if (pasta / "plano.json").exists():
        tipo = "piloto"
        linhas, estado = validar_piloto(pasta, motivo)
    else:
        tipo = "irace"
        linhas, estado = validar_irace(pasta, motivo, rscript)
    return {"tipo": tipo, "estado": estado, "motivo": motivo, "rodadas": len(linhas)}, csv_bytes(linhas)
