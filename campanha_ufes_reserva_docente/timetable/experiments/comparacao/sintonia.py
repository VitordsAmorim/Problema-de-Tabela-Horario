"""Rodadas independentes de irace, cache por avaliação e coleta de elites."""

import csv
import json
import math
import re
import subprocess
import sys
from dataclasses import asdict, is_dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.registros import ler_registro, listar_registros

from .adaptadores import custo_irace, executar, parametros, parametros_canonicos
from .campanha import conferir, gravar, ler
from .protocolo import identidade, nome_seguro

RAIZ = Path(__file__).resolve().parents[3]
SEED_CHECK_IRACE = 1234567
ARQUIVOS_RODADA = ("irace.Rdata", "elites.csv", "sementes.csv", "versao_irace.txt")


def arquivo_parametros(plano: dict) -> Path:
    espaco = plano.get("espaco_parametros", "padrao")
    if plano.get("decisoes_experimentais", {}).get("revisao_comp05") is not None:
        from .motor_brkga import conferir_motor

        conferir_motor(plano)
        return RAIZ / "tuning/irace/comparacao/brkga_itc_uma_chave_rcl3_parameters.txt"
    if plano["problema"] == "itc2007_cbctt" and plano["metodo"] == "alns":
        if espaco != "alns_itc_absoluto":
            raise ValueError("Plano histórico ALNS-ITC: use a revisão da coleta")
        return RAIZ / "tuning/irace/comparacao/alns_itc_parameters.txt"
    if espaco not in {"padrao", "alns_ufes_11", "brkga_api_ufes",
                      "brkga_api_ufes_uma_chave"}:
        raise ValueError("Espaço de parâmetros desconhecido")
    if espaco == "alns_ufes_11":
        if plano["problema"] != "ufes" or plano["metodo"] != "alns":
            raise ValueError("Espaço de 11 parâmetros pertence somente ao ALNS UFES")
        return RAIZ / "tuning/irace/comparacao/alns_ufes_11_parameters.txt"
    if espaco in {"brkga_api_ufes", "brkga_api_ufes_uma_chave"}:
        from .motor_brkga import conferir_motor

        conferir_motor(plano)
        if plano.get("motor_brkga") != "api_cpp":
            raise ValueError("Espaço brkga_api_ufes exige API C++")
        return RAIZ / f"tuning/irace/comparacao/{espaco}_parameters.txt"
    if plano["metodo"] == "brkga":
        if plano["problema"] == "itc2007_cbctt":
            from .motor_brkga import conferir_motor

            conferir_motor(plano)
            return RAIZ / "tuning/irace/comparacao/brkga_itc_parameters.txt"
        return RAIZ / "tuning/irace/comparacao/brkga_parameters.txt"
    return RAIZ / "tuning/irace/scenarios/alns_reativo_740_4inst/parameters.txt"


def dominios(plano: dict) -> dict:
    saida = {}
    for linha in arquivo_parametros(plano).read_text(encoding="utf-8").splitlines():
        m = re.match(r'^\s*(\w+)\s+"[^"]*"\s+([irc])', linha)
        if m:
            saida[m[1]] = {"i": int, "r": float, "c": str}[m[2]]
    if not saida:
        raise ValueError("Domínio de parâmetros vazio")
    return saida


def texto_parametros(plano: dict) -> str:
    """Aplica o domínio do protocolo temporal registrado para B ou população."""
    texto = arquivo_parametros(plano).read_text(encoding="utf-8")
    calibracao = plano.get("calibracao_temporal") or plano.get("perfil_direto")
    if calibracao:
        nome = "populacao" if plano["metodo"] == "brkga" else "selecao_reativa_b"
        minimo, maximo = calibracao["dominio"]
        texto = re.sub(
            rf'(?m)^(\s*{nome}\s+"[^"]*"\s+i\s+)\([^)]*\)',
            rf'\g<1>({minimo}, {maximo})', texto,
        )
    return texto


def valores_configuracao(plano: dict, valores: dict, *, csv_irace: bool = False) -> dict:
    """Confere os valores dos parâmetros exigidos pelo espaço da campanha."""
    tipos = dominios(plano)
    vals = {k: v for k, v in valores.items() if not (
        csv_irace and k in tipos and str(v).strip() in {"", "NA"}
    )}
    if set(vals) != set(tipos):
        raise ValueError("Configuração incompleta ou com parâmetro inativo/desconhecido")
    try:
        convertidos = {k: tipos[k](v) for k, v in vals.items()}
    except (TypeError, OverflowError) as exc:
        raise ValueError("Configuração contém valor numérico inválido") from exc
    if ((plano.get("problema") == "itc2007_cbctt" and plano["metodo"] == "brkga")
            or plano.get("espaco_parametros") in {"alns_ufes_11", "alns_itc_absoluto",
                                                  "brkga_api_ufes", "brkga_api_ufes_uma_chave"}):
        # O target também valida os limites; não confiar somente na amostragem do R.
        intervalos = {}
        for linha in texto_parametros(plano).splitlines():
            m = re.match(r'^\s*(\w+)\s+"[^"]*"\s+[ir](?:,log)?\s+\(([^,]+),\s*([^)]*)\)',
                         linha)
            if m:
                intervalos[m[1]] = (float(m[2]), float(m[3]))
        for nome, valor in convertidos.items():
            if (isinstance(vals[nome], bool) or not math.isfinite(valor)
                    or tipos[nome] is int and float(vals[nome]) != valor):
                raise ValueError(f"Valor inválido para {nome}")
            minimo, maximo = intervalos[nome]
            if not minimo <= valor <= maximo:
                raise ValueError(f"{nome} fora do domínio [{minimo}, {maximo}]")
    return convertidos


def _conferir_rodada(pasta: Path, manifesto_sha256: str, seed: int) -> None:
    from timetable.experiments.persistencia import sha256_bytes

    meta = ler(pasta / "concluida.json")
    if meta["manifesto_sha256"] != manifesto_sha256 or meta["seed_irace"] != seed:
        raise ValueError("Rodada concluída pertence a outro plano")
    if (not set(ARQUIVOS_RODADA) <= set(meta["sha256"])
            or set(meta["sha256"]) - {*ARQUIVOS_RODADA, "orcamento_irace.json"}):
        raise ValueError("Comprovante da rodada incompleto")
    for nome, sha in meta["sha256"].items():
        if sha256_bytes((pasta / nome).read_bytes()) != sha:
            raise ValueError("Rodada concluída alterada")


def _entradas_rodada(plano: dict) -> dict[str, str]:
    base, rcl = parametros(plano, plano["configuracoes"][0])
    base = asdict(base) if is_dataclass(base) else base
    base["rcl_tamanho"] = rcl
    nomes = list(dominios(plano))
    return {
        "parameters.txt": texto_parametros(plano),
        "default.txt": " ".join(nomes) + "\n" + " ".join(str(base[k]) for k in nomes) + "\n",
        "treino.txt": "\n".join(plano["instancias"]) + "\n",
    }


def _comando_rodada(
    plano: dict, rscript: str, pasta: Path, rodada: Path, seed: int,
) -> list[str]:
    racing = plano["racing"]
    valores = [racing[k] for k in ("firstTest", "blockSize", "eachTest", "mu", "confidence",
                                    "elitist", "postselection", "testType")]
    if "nbIterations" in racing:
        valores.extend([racing["nbIterations"], racing["minNbSurvival"]])
    return [
        rscript, "--vanilla", str(RAIZ / "tuning/irace/comparacao/executar.R"), str(pasta),
        str(rodada), sys.executable, str(RAIZ), str(plano["max_experiments"]), str(seed),
        str(plano["parallel"]), *(str(int(v)) if type(v) is bool else str(v) for v in valores),
    ]


def conferir_orcamento_irace(plano: dict, rscript: str) -> dict[str, int]:
    """Confere no pacote instalado o cenário, a referência e o piso, sem executar o target."""
    with TemporaryDirectory() as temporario:
        pasta = Path(temporario)
        for nome, texto in _entradas_rodada(plano).items():
            (pasta / nome).write_text(texto, encoding="utf-8", newline="\n")
        comando = _comando_rodada(plano, rscript, pasta, pasta, plano["seeds_irace"][0])
        proc = subprocess.run(
            [*comando, "--conferir-orcamento"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=90,
        )
        if proc.returncode:
            raise ValueError(f"Conferência do orçamento irace falhou: {proc.stdout}{proc.stderr}")
        return json.loads(proc.stdout.strip().splitlines()[-1])


def rodar_irace(
    pasta: Path, rscript: str, *, numero_rodada: int | None = None, check: bool = False
) -> None:
    """Executa/retoma rodadas; a checagem usa somente a primeira se não houver índice."""
    m = conferir(pasta)
    p = m["plano"]
    if p["etapa"] != "sintonia":
        raise ValueError("irace só pode executar a etapa sintonia")
    if numero_rodada is not None and (
        type(numero_rodada) is not int or not 1 <= numero_rodada <= len(p["seeds_irace"])
    ):
        raise ValueError(f'Rodada deve estar entre 1 e {len(p["seeds_irace"])}')
    rodadas = list(enumerate(p["seeds_irace"], 1))
    if numero_rodada is not None:
        rodadas = [rodadas[numero_rodada - 1]]
    elif check:
        rodadas = rodadas[:1]
    entradas = _entradas_rodada(p)
    with travar_diretorio(pasta / "coordenador"):
        for n, seed in rodadas:
            area = "verificacao_irace" if check else "rodadas"
            rodada = pasta / area / f"r{n:02d}"
            rodada.mkdir(parents=True, exist_ok=True)
            if not check and (rodada / "concluida.json").exists():
                _conferir_rodada(rodada, m["sha256"], seed)
                from timetable.experiments.catalogo import registrar_tarefa

                registrar_tarefa(pasta, f"rodada{n:02d}", valido=True)
                continue
            # Escrever apenas na primeira preparação da rodada; recuperação preserva bytes.
            for nome, conteudo in entradas.items():
                arq = rodada / nome
                if arq.exists() and arq.read_text(encoding="utf-8") != conteudo:
                    raise ValueError("Entrada da rodada alterada")
                if not arq.exists():
                    arq.write_text(conteudo, encoding="utf-8", newline="\n")
            print(f"{'Verificando target' if check else 'Executando irace'}: rodada {n}, "
                  f"orçamento de {p['max_experiments']} avaliações; "
                  f"log: {rodada / 'execucao.log'}",
                  flush=True)
            comando = _comando_rodada(p, rscript, pasta, rodada, seed)
            with (rodada / "execucao.log").open("ab") as log:
                processo = subprocess.run(
                    [*comando, "--check"] if check else comando,
                    stdout=log,
                    stderr=log,
                    check=False,
                )
            if processo.returncode:
                diagnostico = (rodada / "execucao.log").read_text(
                    encoding="utf-8", errors="replace")[-4000:]
                logs_target = sorted(rodada.glob("target_*.log"),
                                     key=lambda path: path.stat().st_mtime)
                if logs_target:
                    diagnostico += "\n" + logs_target[-1].read_text(
                        encoding="utf-8", errors="replace")[-4000:]
                if p.get("perfil_direto") and "PrazoAtingido" in diagnostico:
                    from .prazo import conferir_prazo

                    conferir_prazo(p["perfil_direto"]["janela"])
                raise RuntimeError(f"irace falhou; consulte {rodada}:\n{diagnostico}")
            if check:
                gravar(rodada / "verificada.json", {
                    "manifesto_sha256": m["sha256"], "seed_irace": seed,
                    "seed_target": SEED_CHECK_IRACE,
                })
                print(f"Verificação irace da rodada {n} concluída; racing não iniciado.", flush=True)
                continue
            from timetable.experiments.persistencia import sha256_bytes

            gravar(
                rodada / "concluida.json",
                {
                    "manifesto_sha256": m["sha256"],
                    "seed_irace": seed,
                    "sha256": {
                        n: sha256_bytes((rodada / n).read_bytes())
                        for n in (*ARQUIVOS_RODADA, *(
                            ["orcamento_irace.json"]
                            if (rodada / "orcamento_irace.json").exists() else []))
                    },
                },
            )
            from timetable.experiments.catalogo import registrar_tarefa

            registrar_tarefa(pasta, f"rodada{n:02d}", valido=True)
            if (rodada / "orcamento_irace.json").exists():
                orcamento = ler(rodada / "orcamento_irace.json")
                print(f"Chamadas realizadas/solicitadas: {orcamento['realizadas']}/"
                      f"{orcamento['solicitadas']}.", flush=True)
            print(f'Rodada {n}/{len(p["seeds_irace"])} concluída.', flush=True)


def target(argumentos: list[str]) -> None:
    from timetable.experiments.execucao_dedicada import vincular_worker

    vincular_worker()
    pasta, rodada = Path(argumentos[0]), Path(argumentos[1])
    m = conferir(pasta)
    p = m["plano"]
    if p["etapa"] != "sintonia":
        raise ValueError("Target só aceita plano de sintonia")
    if rodada.resolve().parent not in {
        (pasta / "rodadas").resolve(), (pasta / "verificacao_irace").resolve()
    }:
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
        vals[chave] = valor
    vals = valores_configuracao(p, vals)
    cfg = {"id": identificador, "parametros": {**p["configuracoes"][0]["parametros"], **vals}}
    tarefa = {"id": identificador, "instancia": nome, "seed": seed}
    if p.get("espaco_parametros") == "alns_ufes_11" or p.get("perfil_direto"):
        indice_rodada = int(rodada.name.removeprefix("r"))
        if not 1 <= indice_rodada <= len(p["seeds_irace"]):
            raise ValueError("Índice de rodada fora do plano")
        tarefa.update(rodada_irace=indice_rodada,
                      seed_irace=p["seeds_irace"][indice_rodada - 1])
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
            if p.get("perfil_direto"):
                from .prazo import conferir_prazo

                conferir_prazo(p["perfil_direto"]["janela"])
            # Falha anterior conserva seu diagnóstico; novo attempt evita sobrescrita.
            tentativas = base / "tentativas"
            tentativas.mkdir(exist_ok=True)
            i = len(list(tentativas.iterdir())) + 1
            destino = tentativas / f"{i:04d}"
            custo_irace(executar(p, tarefa, cfg, codigo=m["codigo"], destino=destino))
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
    if p["etapa"] != "sintonia":
        raise ValueError("Coleta de elites exige uma campanha de sintonia")
    cfgs = [
        {"id": "referencia", "parametros": p["configuracoes"][0]["parametros"], "referencia": True}
    ]
    vistos = {identidade(parametros_canonicos(p, cfgs[0]))}
    sementes = set(p.get("sementes_utilizadas", [])) | set(p["sementes"]) | {SEED_CHECK_IRACE}
    tipos = dominios(p)
    for n, seed in enumerate(p["seeds_irace"], 1):
        rodada = pasta / "rodadas" / f"r{n:02d}"
        if not (rodada / "concluida.json").exists():
            raise ValueError(f"Conclua a rodada {n} antes de coletar todas as elites")
        _conferir_rodada(rodada, m["sha256"], seed)
        with (rodada / "sementes.csv").open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                sementes.add(int(row["seed"]))
        with (rodada / "elites.csv").open(encoding="utf-8", newline="") as f:
            for i, row in enumerate(csv.DictReader(f), 1):
                valores = {
                    **p["configuracoes"][0]["parametros"],
                    **valores_configuracao(
                        p, {k: row[k] for k in tipos}, csv_irace=True
                    ),
                }
                chave = identidade(parametros_canonicos(p, {"parametros": valores}))
                if chave not in vistos:
                    cfgs.append({"id": f"r{n:02d}_elite{i:03d}", "parametros": valores})
                    vistos.add(chave)
    return cfgs, sorted(sementes)


def plano_selecao(pasta: Path, *, nome: str, sementes: list[int]) -> dict:
    from .planejamento import conferir_sementes_planejadas

    m = ler(pasta / "manifesto.json")
    cfgs, usadas = coletar_elites(pasta)
    p = json.loads(json.dumps(m["plano"]))
    conferir_sementes_planejadas(p, "selecao", sementes)
    p.update(
        nome=nome,
        etapa="selecao",
        configuracoes=cfgs,
        sementes=sementes,
        sementes_utilizadas=usadas,
        instancias=p["particoes"][
            "treino" if p.get("escopo_selecao") == "treino" else "validacao"
        ],
        sintonia_origem={"pasta": str(pasta), "manifesto_sha256": m["sha256"]},
    )
    if not p["instancias"]:
        raise ValueError("Sem instâncias declaradas para o escopo de seleção")
    return p


def plano_final(pasta: Path, *, nome: str, sementes: list[int]) -> dict:
    from .analise import resumir
    from .planejamento import conferir_sementes_planejadas

    m = ler(pasta / "manifesto.json")
    r = resumir(pasta)
    p = m["plano"]
    if p["etapa"] != "selecao" or r["vencedor_sem_empate"] is None:
        raise ValueError("É necessária seleção concluída, factível e sem empate no primeiro posto")
    conferir_sementes_planejadas(p, "avaliacao_final", sementes)
    return {
        **p, "nome": nome, "etapa": "avaliacao_final", "parallel": 1,
        "configuracoes": [c for c in p["configuracoes"] if c["id"] == r["vencedor_sem_empate"]],
        "sementes_utilizadas": sorted(set(p.get("sementes_utilizadas", []) + p["sementes"])),
        "sementes": sementes, "instancias": p["particoes"]["avaliacao_final"],
        "selecao_origem": {"pasta": str(pasta), "manifesto_sha256": m["sha256"],
                           "resumo_sha256": identidade(r)},
    }
