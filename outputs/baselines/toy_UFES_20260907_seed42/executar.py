"""Registro experimental; invoca a CLI existente sem alterar o solver."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import zipfile

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
if (BASE / "baseline.json").exists():
    raise SystemExit("Baseline já existe; preserve-a e use outra pasta para nova execução.")
env = dict(os.environ, PYTHONHASHSEED="0", PYTHONIOENCODING="utf-8")


def gravar(nome, objeto):
    (BASE / nome).write_text(json.dumps(objeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def fontes():
    paths = list((ROOT / "timetable").rglob("*.py"))
    paths += list((ROOT / "config").glob("*.toml"))
    paths += [ROOT / p for p in ("pyproject.toml", "requirements.txt", "data/instances/toy_UFES.ctt")]
    return {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in sorted(paths)}


originais = fontes()
assinaturas = {p: hashlib.sha256(b).hexdigest() for p, b in originais.items()}
with zipfile.ZipFile(BASE / "fontes.zip", "x", compression=zipfile.ZIP_DEFLATED) as z:
    for p, conteudo in originais.items():
        z.writestr(p, conteudo)
gravar("sha256_fontes.json", assinaturas)
freeze = subprocess.run([sys.executable, "-m", "pip", "freeze", "--all"], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", check=True)
(BASE / "dependencias.txt").write_text(freeze.stdout, encoding="utf-8")
comandos = []


def executar(etapa, rotulo):
    cmd = [sys.executable, "-m", "timetable.cli", "data/instances/toy_UFES.ctt",
           "--config", "config/experimento.toml", "--etapa", etapa, "--seed", "42",
           "--dir-construtivos", (BASE / "construtivos").relative_to(ROOT).as_posix()]
    comandos.append(cmd)
    gravar("comandos.json", {"cwd": str(ROOT), "ambiente": {k: env[k] for k in ("PYTHONHASHSEED", "PYTHONIOENCODING")}, "comandos": comandos})
    print(f"Executando {rotulo}...", flush=True)
    t = time.perf_counter()
    r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    duracao = time.perf_counter() - t
    (BASE / (rotulo + ".log")).write_text(r.stdout + r.stderr, encoding="utf-8")
    print(r.stdout, flush=True)
    if r.returncode:
        raise RuntimeError(f"{rotulo}: código {r.returncode}: {r.stderr}")
    registro = next((line.removeprefix("Registro: ") for line in r.stdout.splitlines() if line.startswith("Registro: ")), None)
    return duracao, Path(registro) if registro else None


tempo_construcao, _ = executar("construir", "construcao")
construcao = json.loads((BASE / "construtivos/toy_UFES/melhor.json").read_text(encoding="utf-8"))
_, caminho = executar("alns", "alns")
execucao = json.loads(caminho.read_text(encoding="utf-8"))
_, caminho_rep = executar("alns", "repeticao")
repeticao = json.loads(caminho_rep.read_text(encoding="utf-8"))
iguais = {k: execucao[k] == repeticao[k] for k in ("antes", "depois", "comparacao", "parametros_alns", "orcamento")}
iguais["trajetoria"] = execucao["alns"]["trajetoria"] == repeticao["alns"]["trajetoria"]
assert fontes() == originais, "Fontes/configuração mudaram durante a execução."
assert execucao["orcamento"]["orcamento_completo"] and repeticao["orcamento"]["orcamento_completo"]
assert all(iguais.values()), iguais
nome = construcao["construtivo_escolhido"]
tempos = {
    "construtivo_escolhido_s": construcao["resultados_construtivos"][nome]["tempo_s"],
    "soma_quatro_construtivos_s": sum(r["tempo_s"] for r in construcao["resultados_construtivos"].values()),
    "etapa_construcao_parede_s": tempo_construcao,
    "busca_local_s": None, "busca_tabu_s": None,
    "buscas_nao_executadas_motivo": "Arquivadas em legacy/solvers; ausentes do fluxo de produção atual.",
    "alns_s": execucao["tempos_s"]["alns"],
}
baseline = {
    "semente_construcao": 42, "semente_alns": 42, "pythonhashseed": 0,
    "python": sys.version, "plataforma": platform.platform(), "maquina": platform.node(),
    "processadores_logicos": os.cpu_count(), "tempos": tempos,
    "registro_original": str(caminho), "execucao": execucao,
    "reprodutibilidade": {"registro_repeticao": str(caminho_rep), "igualdades": iguais,
                          "tempo_alns_repeticao_s": repeticao["tempos_s"]["alns"],
                          "nota": "Tempos não são determinísticos. Código, entrada e configuração preservados em fontes.zip."},
    "sha256_fontes": assinaturas,
}
gravar("baseline.json", baseline)
antes, depois = execucao["antes"]["avaliacao"], execucao["depois"]["avaliacao"]
linhas = ["# Linha de base — Toy_UFES", "", "Configuração atual, sem alteração dos algoritmos.",
          "", "Sementes: construção=42; ALNS=42; PYTHONHASHSEED=0. Python " + platform.python_version() + ".",
          f"ALNS reativo: {execucao['orcamento']['iteracoes_executadas']} iterações; teto de 1500 s.",
          f"Inicial: {nome}; {execucao['antes']['solucao']['alocadas']} aulas alocadas.", "",
          "| Penalidade | Peso | Bruta inicial | Bruta final | Custo inicial | Custo final |",
          "| --- | ---: | ---: | ---: | ---: | ---: |"]
for k, valor in antes["soft_penalidades"].items():
    linhas.append(f"| {k} | {construcao['pesos_soft'][k]} | {valor} | {depois['soft_penalidades'][k]} | {antes['soft_custos'][k]} | {depois['soft_custos'][k]} |")
linhas += ["", f"FO: {antes['objetivo']} → {depois['objetivo']}; violações duras: {len(antes['violacoes_hard'])} → {len(depois['violacoes_hard'])}.",
           f"Aulas alteradas: {execucao['comparacao']['aulas_alteradas']}.", "", "## Tempos", "",
           f"- Construtivo escolhido: {tempos['construtivo_escolhido_s']:.6f} s.",
           f"- Soma dos quatro construtivos: {tempos['soma_quatro_construtivos_s']:.6f} s.",
           f"- Etapa construir, incluindo inicialização do processo, leitura e gravação: {tempo_construcao:.6f} s.",
           "- Busca Local: não executada (tempo null).", "- Busca Tabu: não executada (tempo null).",
           f"- ALNS: {tempos['alns_s']:.6f} s.", "", "## Soluções completas", "",
           "Dias e horários abaixo são índices do arquivo, começando em zero.", ""]
for chave, titulo in (("antes", "Inicial"), ("depois", "Melhor encontrada")):
    linhas += [f"### {titulo}", "", "| Aula | Disciplina | Professor | Dia | Horário | Recurso |",
               "| --- | --- | --- | --- | --- | --- |"]
    for a in execucao[chave]["solucao"]["alocacoes"]:
        linhas.append("| " + " | ".join(str(a[k]) for k in ("id_aula", "curso", "professor", "dia", "horario", "recurso")) + " |")
    linhas.append("")
linhas += ["## Reprodução", "", "Uma segunda execução em processo separado, com a mesma inicial e sementes, reproduziu os estados, penalidades, comparação, parâmetros, orçamento e trajetória. Os tempos foram excluídos dessa comparação.",
           "", "Comandos exatos: comandos.json. Ambiente: dependencias.txt. Fontes, entrada e configuração: fontes.zip, com assinaturas em sha256_fontes.json.",
           "", "baseline.json contém o registro completo da execução principal, incluindo alocações e detalhes de cada penalidade, e a referência à repetição.",
           "", "Esta linha de base não certifica ótimo global nem compara o desempenho das buscas arquivadas. Tempos dependem da carga e da máquina."]
(BASE / "RELATORIO.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print(json.dumps({"baseline": str(BASE / "baseline.json"), "tempos": tempos, "fo_inicial": antes["objetivo"], "fo_final": depois["objetivo"], "repeticao": iguais}, ensure_ascii=False, indent=2), flush=True)
