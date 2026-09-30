"""Rodadas independentes de irace, cache por avaliação e coleta de elites."""

import csv
import json
import re
import subprocess
import sys
from dataclasses import asdict, is_dataclass
from pathlib import Path

from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.registros import ler_registro, listar_registros

from .adaptadores import custo_irace, executar, parametros, parametros_canonicos
from .campanha import conferir, gravar, ler
from .protocolo import identidade, nome_seguro

RAIZ = Path(__file__).resolve().parents[3]


def arquivo_parametros(plano: dict) -> Path:
    if plano["metodo"] == "brkga":
        return RAIZ / "tuning/irace/comparacao/brkga_parameters.txt"
    if plano["problema"] == "itc2007_cbctt":
        return RAIZ / "tuning/irace/comparacao/alns_itc_parameters.txt"
    return RAIZ / "tuning/irace/scenarios/alns_reativo_740_4inst/parameters.txt"


def dominios(plano: dict) -> dict:
    saida = {}
    for linha in arquivo_parametros(plano).read_text(encoding="utf-8").splitlines():
        m = re.match(r'^\s*(\w+)\s+"[^"]*"\s+([ir])', linha)
        if m:
            saida[m[1]] = int if m[2] == "i" else float
    if not saida:
        raise ValueError("Domínio de parâmetros vazio")
    return saida


def rodar_irace(pasta: Path, rscript: str) -> None:
    m = conferir(pasta)
    p = m["plano"]
    if p["etapa"] != "sintonia":
        raise ValueError("irace só pode executar a etapa sintonia")
    base, rcl = parametros(p, p["configuracoes"][0])
    base = asdict(base) if is_dataclass(base) else base
    base["rcl_tamanho"] = rcl
    nomes = list(dominios(p))
    with travar_diretorio(pasta / "coordenador"):
        for n, seed in enumerate(p["seeds_irace"], 1):
            rodada = pasta / "rodadas" / f"r{n:02d}"
            rodada.mkdir(parents=True, exist_ok=True)
            if (rodada / "concluida.json").exists():
                from timetable.experiments.persistencia import sha256_bytes

                meta = ler(rodada / "concluida.json")
                if meta["manifesto_sha256"] != m["sha256"] or meta["seed_irace"] != seed:
                    raise ValueError("Rodada concluída pertence a outro plano")
                for nome, sha in meta["sha256"].items():
                    if sha256_bytes((rodada / nome).read_bytes()) != sha:
                        raise ValueError("Rodada concluída alterada")
                from timetable.experiments.catalogo import registrar_tarefa

                registrar_tarefa(pasta, f"rodada{n:02d}", valido=True)
                continue
            # Escrever apenas na primeira preparação da rodada; recuperação preserva bytes.
            entradas = {
                "parameters.txt": arquivo_parametros(p).read_text(encoding="utf-8"),
                "default.txt": " ".join(nomes)
                + "\n"
                + " ".join(str(base[k]) for k in nomes)
                + "\n",
                "treino.txt": "\n".join(p["instancias"]) + "\n",
            }
            for nome, conteudo in entradas.items():
                arq = rodada / nome
                if arq.exists() and arq.read_text(encoding="utf-8") != conteudo:
                    raise ValueError("Entrada da rodada alterada")
                if not arq.exists():
                    arq.write_text(conteudo, encoding="utf-8", newline="\n")
            with (rodada / "execucao.log").open("ab") as log:
                subprocess.run(
                    [
                        rscript,
                        str(RAIZ / "tuning/irace/comparacao/executar.R"),
                        str(pasta),
                        str(rodada),
                        sys.executable,
                        str(RAIZ),
                        str(p["max_experiments"]),
                        str(seed),
                        str(p["parallel"]),
                    ],
                    stdout=log,
                    stderr=log,
                    check=True,
                )
            arquivos = ("irace.Rdata", "elites.csv", "sementes.csv", "versao_irace.txt")
            from timetable.experiments.persistencia import sha256_bytes

            gravar(
                rodada / "concluida.json",
                {
                    "manifesto_sha256": m["sha256"],
                    "seed_irace": seed,
                    "sha256": {n: sha256_bytes((rodada / n).read_bytes()) for n in arquivos},
                },
            )
            from timetable.experiments.catalogo import registrar_tarefa

            registrar_tarefa(pasta, f"rodada{n:02d}", valido=True)
            print(f'Rodada {n}/{len(p["seeds_irace"])} concluída.', flush=True)


def target(argumentos: list[str]) -> None:
    pasta, rodada = Path(argumentos[0]), Path(argumentos[1])
    m = conferir(pasta)
    p = m["plano"]
    if p["etapa"] != "sintonia":
        raise ValueError("Target só aceita plano de sintonia")
    if rodada.resolve().parent != (pasta / "rodadas").resolve():
        raise ValueError("Rodada fora da campanha")
    identificador, nome, seed = nome_seguro(argumentos[2]), argumentos[3], int(argumentos[4])
    if nome not in p["instancias"] or nome not in p["particoes"]["treino"]:
        raise ValueError("Target não pode acessar validação/teste")
    pares = argumentos[5:]
    if len(pares) % 2:
        raise ValueError("Parâmetros devem ser pares nome/valor")
    tipos = dominios(p)
    vals = {}
    for chave, valor in zip(pares[::2], pares[1::2], strict=True):
        if chave not in tipos or chave in vals:
            raise ValueError("Parâmetro desconhecido/repetido no target")
        vals[chave] = tipos[chave](valor)
    if set(vals) != set(tipos):
        raise ValueError("Configuração incompleta")
    cfg = {"id": identificador, "parametros": {**p["configuracoes"][0]["parametros"], **vals}}
    tarefa = {"id": identificador, "instancia": nome, "seed": seed}
    pedido = {"manifesto_sha256": m["sha256"], "tarefa": tarefa, "configuracao": cfg}
    base = rodada / "avaliacoes" / identificador
    with travar_diretorio(base):
        recibo = base / "conclusao.json"
        if recibo.exists():
            anterior = ler(recibo)
            if anterior["pedido"] != pedido:
                raise ValueError("Colisão de ID entre avaliações irace")
            from timetable.experiments.persistencia import caminho_interno

            r = ler_registro(caminho_interno(base, anterior["registro"]))
            if identidade(r) != anterior["registro_sha256"]:
                raise ValueError("Cache irace alterado")
        else:
            # Falha anterior conserva seu diagnóstico; novo attempt evita sobrescrita.
            tentativas = base / "tentativas"
            tentativas.mkdir(exist_ok=True)
            i = len(list(tentativas.iterdir())) + 1
            destino = tentativas / f"{i:04d}"
            r = executar(p, tarefa, cfg, codigo=m["codigo"], destino=destino)
            custo_irace(r)
            paths = listar_registros(destino)
            r = ler_registro(paths[0])
            gravar(
                recibo,
                {
                    "pedido": pedido,
                    "registro_sha256": identidade(r),
                    "registro": str(paths[0].relative_to(base)),
                },
            )
        print(custo_irace(r))
        print(r["tempos_s"]["total_contabilizado"])


def coletar_elites(pasta: Path) -> tuple[list[dict], list[int]]:
    m = ler(pasta / "manifesto.json")
    if identidade({k: v for k, v in m.items() if k != "sha256"}) != m["sha256"]:
        raise ValueError("Manifesto de sintonia adulterado")
    p = m["plano"]
    cfgs = [
        {"id": "referencia", "parametros": p["configuracoes"][0]["parametros"], "referencia": True}
    ]
    vistos = {identidade(parametros_canonicos(p, cfgs[0]))}
    sementes = set(p.get("sementes_utilizadas", [])) | set(p["sementes"])
    tipos = dominios(p)
    from timetable.experiments.persistencia import sha256_bytes

    for n, seed in enumerate(p["seeds_irace"], 1):
        rodada = pasta / "rodadas" / f"r{n:02d}"
        meta = ler(rodada / "concluida.json")
        if meta["manifesto_sha256"] != m["sha256"] or meta["seed_irace"] != seed:
            raise ValueError("Rodada pertence a outro plano")
        for nome, sha in meta["sha256"].items():
            if sha256_bytes((rodada / nome).read_bytes()) != sha:
                raise ValueError("Resultado irace alterado")
        with (rodada / "sementes.csv").open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                sementes.add(int(row["seed"]))
        with (rodada / "elites.csv").open(encoding="utf-8", newline="") as f:
            for i, row in enumerate(csv.DictReader(f), 1):
                valores = {
                    **p["configuracoes"][0]["parametros"],
                    **{k: tipo(row[k]) for k, tipo in tipos.items()},
                }
                chave = identidade(parametros_canonicos(p, {"parametros": valores}))
                if chave not in vistos:
                    cfgs.append({"id": f"r{n:02d}_elite{i:03d}", "parametros": valores})
                    vistos.add(chave)
    return cfgs, sorted(sementes)


def plano_selecao(pasta: Path, *, nome: str, sementes: list[int]) -> dict:
    m = ler(pasta / "manifesto.json")
    cfgs, usadas = coletar_elites(pasta)
    p = json.loads(json.dumps(m["plano"]))
    p.update(
        nome=nome,
        etapa="selecao",
        configuracoes=cfgs,
        sementes=sementes,
        sementes_utilizadas=usadas,
        instancias=p["particoes"]["validacao"],
        sintonia_origem={"pasta": str(pasta), "manifesto_sha256": m["sha256"]},
    )
    if not p["instancias"]:
        raise ValueError("Sem validação declarada; definir partição antes da seleção")
    return p
