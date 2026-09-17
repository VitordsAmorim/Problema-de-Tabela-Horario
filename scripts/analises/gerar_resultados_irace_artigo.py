"""Gera uma fotografia exploratoria do irace para o artigo, sem executar ALNS.

Uso na raiz: python scripts/analises/gerar_resultados_irace_artigo.py --rscript CAMINHO
As fontes cientificas sao somente lidas; os derivados editoriais sao substituiveis.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import statistics as stats
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/resultados/provisorios_20260914"
RODADA = RAIZ / "outputs/campanhas/irace_oficial_2400/rodada_01"
PILOTOS = RAIZ / "outputs/pilotos"
INSTANCIAS = ["ALG_20232.txt", "VIX_20232.txt"]
SHA_RDATA = "8e7b4942a511097ce7395d35d2b69e0f1e9b8086cf32bf73d9e4cc1908dc5c14"
PARAMETROS = [
    ("fracao_destroy", r"$\rho_d$", 6),
    ("fracao_piora_inicial", "$X$", 6),
    ("razao_declinio", r"$\rho$", 6),
    ("penalidade_nao_alocada", r"$\pi$", 4),
    ("repair_k_regret", "$k_r$", 0),
    ("repair_noise_insercao", r"$\eta$", 6),
    ("repair_noise_prioridade", r"$\nu$", 0),
    ("selecao_reativa_delta", r"$\delta$", 6),
    ("destroy_kappa", r"$\kappa$", 6),
    ("selecao_reativa_b", "$B$", 0),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ler(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def numero(x: float, casas: int = 2) -> str:
    return f"{x:.{casas}f}".replace(".", "{,}")


def tabela(caption: str, label: str, colunas: str, linhas: list[str]) -> str:
    return "\n".join([
        r"\begin{table}[htbp]\centering\small",
        r"\caption{" + caption + "}", r"\label{" + label + "}",
        r"\begin{tabular}{" + colunas + "}", r"\toprule", *linhas,
        r"\bottomrule\end{tabular}\end{table}", "",
    ])


def piloto_validado(nome: str, origens: dict) -> dict:
    pasta = PILOTOS / nome
    plano = pasta / "plano.json"
    if sha(plano) != (pasta / "plano.sha256").read_text().strip():
        raise ValueError(f"Plano divergente: {nome}")
    resumo = ler(pasta / "resumo.json")
    registros = resumo["execucoes"]
    if not resumo["completo"] or len(registros) != resumo["previstas"]:
        raise ValueError(f"Piloto incompleto: {nome}")
    for r in registros:
        if not (r["hard_ok"] and r["orcamento_completo"] and r["iteracoes"] == 740):
            raise ValueError(f"Avaliacao invalida: {nome}/{r['registro']}")
    for g in resumo["grupos"]:
        amostra = [r["fo"] for r in registros if r["config"] == g["config"]
                   and r["instancia"] == g["instancia"]]
        if len(amostra) != g["n_validos"] or not math.isclose(stats.mean(amostra), g["fo_media"]):
            raise ValueError(f"Media inconsistente: {nome}/{g['config']}")
    for c in resumo.get("comparacoes_pareadas", []):
        ref = {r["seed"]: r["fo"] for r in registros if r["config"] == "referencia"
               and r["instancia"] == c["instancia"]}
        difs = [r["fo"] - ref[r["seed"]] for r in registros if r["config"] == c["config"]
                and r["instancia"] == c["instancia"]]
        if len(difs) != c["n_pares"] or not math.isclose(stats.mean(difs), c["diferenca_media"]):
            raise ValueError("Comparacao pareada inconsistente.")
    for path in [plano, pasta / "resumo.json"]:
        origens[path.relative_to(RAIZ).as_posix()] = sha(path)
    return resumo


def gerar(rscript: str) -> None:
    fontes = [RODADA / f for f in ["irace.Rdata", "resultado_irace.json", "execucao.json",
                                  "rodada.json", "avisos_orcamento.log"]]
    fontes += [RODADA.parent / "manifesto.json"]
    origens = {p.relative_to(RAIZ).as_posix(): sha(p) for p in fontes}
    if sha(RODADA / "irace.Rdata") != SHA_RDATA:
        raise ValueError("Esta fotografia editorial exige o Rdata original de 13-14/09/2026.")
    manifesto = ler(RODADA.parent / "manifesto.json")
    meta_rodada = ler(RODADA / "rodada.json")
    if meta_rodada["manifesto_sha256"] != sha(RODADA.parent / "manifesto.json"):
        raise ValueError("Manifesto difere do registrado na rodada.")
    for nome, esperado in manifesto["hashes"].items():
        if sha(RODADA.parent / "fontes" / nome) != esperado:
            raise ValueError(f"Fonte congelada divergente: {nome}")
    for nome, esperado in manifesto["iniciais_hashes"].items():
        if sha(RODADA.parent / "construtivos" / nome) != esperado:
            raise ValueError(f"Inicial congelada divergente: {nome}")
    resumo = ler(RODADA / "resultado_irace.json")
    if resumo["rdata_sha256"] != SHA_RDATA:
        raise ValueError("Resumo nao corresponde ao Rdata.")
    with tempfile.TemporaryDirectory(prefix="irace_artigo_") as tmp:
        subprocess.run([rscript, "--vanilla", str(RAIZ / "scripts/analises/exportar_irace_artigo.R"),
                        str(RODADA / "irace.Rdata"), tmp], check=True, cwd=RAIZ)
        def csv_linhas(nome: str) -> list[dict]:
            with (Path(tmp) / nome).open(encoding="utf-8", newline="") as f:
                return list(csv.DictReader(f))
        dados = csv_linhas("meta.csv")[0]
        elites = [{k: (int(v) if k in [".ID.", ".PARENT."] else float(v))
                   for k, v in e.items()} for e in csv_linhas("elites.csv")]
        log = [{k: (v if k == "instancia" else float(v) if k in ["cost", "time"]
                    else int(v)) for k, v in r.items()}
               for r in csv_linhas("avaliacoes.csv")]
    dados["elites"] = elites
    ids = [e[".ID."] for e in elites]
    if len(log) != int(resumo["avaliacoes"]) or len(elites) != int(resumo["elites"]):
        raise ValueError("Contagens do Rdata divergem do resumo.")
    if len(log) != 2399 or ids != [124, 88, 135, 105, 151]:
        raise ValueError("Identidade da corrida exploratoria inesperada.")

    cortes = []
    padrao = (r"(\d+) de (\d+) iteracoes \| config=(\d+) par=(\d+) "
              r"semente=(\d+) instancia=(.+)")
    for linha in (RODADA / "avisos_orcamento.log").read_text().splitlines():
        m = re.search(padrao, linha)
        if not m:
            raise ValueError(f"Aviso nao reconhecido: {linha}")
        iters, limite, config, par, seed, instancia = m.groups()
        matches = [r for r in log if r["configuration"] == int(config)
                   and r["seed"] == int(seed) and r["instancia"] == Path(instancia).name]
        if len(matches) != 1:
            raise ValueError("Corte sem correspondencia unica no Rdata.")
        cortes.append(dict(matches[0], iteracoes=int(iters), limite=int(limite)))
    if len(cortes) != resumo["avisos_orcamento"]:
        raise ValueError("Contagem de avisos inconsistente.")
    # Elites compartilham os mesmos pares instancia/semente; a selecao continua enviesada.
    selecionadas = [r for r in log if r["configuration"] in ids]
    pares = [{(r["instancia"], r["seed"]) for r in selecionadas
              if r["configuration"] == id_} for id_ in ids]
    if any(p != pares[0] for p in pares) or any(c["configuration"] in ids for c in cortes):
        raise ValueError("Amostras das elites nao comparaveis ou com cortes diretos.")
    grupos = []
    for id_ in ids:
        for instancia in INSTANCIAS:
            vals = [r["cost"] for r in selecionadas
                    if r["configuration"] == id_ and r["instancia"] == instancia]
            grupos.append(dict(config=id_, instancia=instancia, n=len(vals),
                               media=stats.mean(vals), desvio=stats.stdev(vals), minimo=min(vals)))
    etapas = []
    for i in sorted({r["iteration"] for r in log}):
        linhas = [r for r in log if r["iteration"] == i]
        etapas.append(dict(iteracao=i, avaliacoes=len(linhas),
                           configuracoes=len({r["configuration"] for r in linhas}),
                           cortes=sum(c["iteration"] == i for c in cortes)))
    piloto = piloto_validado("piloto_atual", origens)
    reavaliacao = piloto_validado("reavaliacao_elites_750", origens)
    # Guardar apenas campos usados nas figuras/tabelas; JSONs canonicos nao sao alterados.
    reavaliacao.pop("execucoes")
    ensaio_path = RAIZ / "outputs/campanhas/ensaio_irace_750/rodada_01/resultado_irace.json"
    ensaio = ler(ensaio_path)
    if int(ensaio["avaliacoes"]) != 750 or ensaio["avisos_orcamento"] != 0:
        raise ValueError("Ensaio preparatorio inesperado ou com avisos.")
    origens[ensaio_path.relative_to(RAIZ).as_posix()] = sha(ensaio_path)
    diagnostico = RAIZ / "outputs/testes/diagnostico_cortes_irace/atual"
    diagnostico_dados = ler(diagnostico / "diagnostico.json")
    if diagnostico_dados["origem_rdata"] != SHA_RDATA:
        raise ValueError("Diagnostico pertence a outra corrida.")
    for nome in ["diagnostico.json", "eventos_energia.json"]:
        path = diagnostico / nome
        origens[path.relative_to(RAIZ).as_posix()] = sha(path)
    estado = ler(RODADA / "execucao.json")
    parede = (datetime.fromisoformat(estado["fim"]) -
              datetime.fromisoformat(estado["inicio"])).total_seconds()
    dados.update(status="exploratorio_com_cortes_nao_integra_dez_corridas_validas",
                 origens_sha256=origens, protocolo=manifesto["protocolo"],
                 iniciais_sha256=manifesto["iniciais_hashes"],
                 computador={k: meta_rodada[k] for k in ["host", "plataforma", "processador", "cpus"]},
                 diagnostico_cortes=diagnostico_dados,
                 eventos_energia=ler(diagnostico / "eventos_energia.json"),
                 ambiente=manifesto["ambiente"], resumo=resumo, parede_s=parede,
                 grupos=grupos, avaliacoes_elites=selecionadas, etapas=etapas, cortes=cortes,
                 piloto={k: piloto[k] for k in ["previstas", "registradas", "completo"]},
                 ensaio_750=ensaio, reavaliacao_750=reavaliacao)
    DESTINO.mkdir(parents=True, exist_ok=True)
    (DESTINO / "dados.json").write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8")

    linhas = ["Parâmetro & " + " & ".join(f"ID {i}" for i in ids) + r" \\", r"\midrule"]
    for chave, simbolo, casas in PARAMETROS:
        linhas.append(simbolo + " & " + " & ".join(numero(e[chave], casas) for e in elites)
                      + r" \\")
    tex = tabela("Configurações de elite da corrida exploratória (ordem final do racing). "
                 "Valores arredondados somente para apresentação.", "tab:elites-provisorias",
                 "lrrrrr", linhas)
    linhas = [r"ID & $n$ por instância & ALG: média $\pm$ DP & VIX: média $\pm$ DP \\",
              r"\midrule"]
    for id_ in ids:
        gs = [g for g in grupos if g["config"] == id_]
        if gs[0]["n"] != gs[1]["n"]:
            raise ValueError("Tabela requer amostras equilibradas por instancia.")
        linhas.append(f"{id_} & {gs[0]['n']} & " + " & ".join(
            f"${numero(g['media'])} \\pm {numero(g['desvio'])}$" for g in gs) + r" \\")
    tex += tabela("FO observada nas elites finais, nos pares de treino do próprio racing. "
                  "DP é desvio-padrão amostral; não constitui validação externa.",
                  "tab:fo-elites", "lrrr", linhas)
    (DESTINO / "tabelas.tex").write_text(tex, encoding="utf-8")

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(7.4, 2.9), layout="constrained")
    xs = [e["iteracao"] for e in etapas]
    counts = [e["avaliacoes"] for e in etapas]
    ax.bar(xs, counts, color="#3d647a")
    for e in etapas:
        ax.text(e["iteracao"], e["avaliacoes"] + 10, str(e["avaliacoes"]),
                ha="center", fontsize=9)
        if e["cortes"]:
            ax.annotate(f"{e['cortes']} cortes", (e["iteracao"], e["avaliacoes"]),
                        xytext=(0, 35), textcoords="offset points", ha="center",
                        color="#a53632", arrowprops={"arrowstyle": "-", "color": "#a53632"})
    ax.set(xlabel="Etapa de racing", ylabel="Avaliações novas do ALNS", xticks=xs,
           ylim=(0, max(counts) * 1.15))
    ax.set_title("Corrida exploratória: 2.399 avaliações, incluindo seis cortes", fontsize=11)
    fig.savefig(DESTINO / "avaliacoes_racing.pdf", metadata={"CreationDate": None})
    plt.close(fig)

    comparacoes = reavaliacao["comparacoes_pareadas"]
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.1), layout="constrained")
    for ax, instancia in zip(axes, INSTANCIAS):
        cs = [c for c in comparacoes if c["instancia"] == instancia]
        ax.bar(range(len(cs)), [c["diferenca_media"] for c in cs], color="#3d647a")
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_xticks(range(len(cs)), [c["config"].replace("elite_", "") for c in cs])
        ax.set(xlabel="ID da elite do ensaio de 750 avaliações", title=instancia[:-4])
        ax.set_ylabel("Diferença média de FO")
        ax.grid(axis="y", alpha=0.2)
    fig.suptitle("Reavaliação independente: 10 sementes novas por instância", fontsize=11)
    fig.savefig(DESTINO / "reavaliacao_pareada.pdf", metadata={"CreationDate": None})
    plt.close(fig)
    for nome, esperado in origens.items():
        if sha(RAIZ / nome) != esperado:
            raise ValueError(f"Fonte alterada durante a exportacao: {nome}")
    print(json.dumps({"elites": ids, "grupos": grupos, "etapas": etapas,
                      "parede_h": parede / 3600, "destino": str(DESTINO)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rscript", required=True)
    gerar(parser.parse_args().rscript)
