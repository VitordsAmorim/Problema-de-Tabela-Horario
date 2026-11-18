"""Estudo dos construtivos UFES por sementes: factibilidade, FO e tempo de cada construtivo.

Somente leitura das instâncias. Conserva grades do estudo, sem publicar iniciais oficiais.

Para cada instância, semente e construtivo, roda o construtivo com ``random.Random(semente)``,
os mesmos parâmetros da etapa de construção (elite 0,5 e reparo por explosão padrão) e a
avaliação canônica, e grava uma linha em ``execucoes.csv``. A ordem dos quatro construtivos gira a
cada semente, para que a posição na sequência não favoreça nenhum deles no tempo medido.

O padrão é 100 sementes compartilhadas pelos quatro métodos, somente no treino.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import os
import random
import sys
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from timetable.experiments.artefatos import assinatura_modelo, estado_solucao, sha256_arquivo
from timetable.experiments.construcao import CONSTRUTIVOS
from timetable.experiments.persistencia import escrever_atomico, serializar_json, sha256_bytes
from timetable.experiments.registros import ler_registro, registro_existe
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos
from timetable.solver.construtivos.ufes.config import PARAMETROS_EXPLOSAO

ELITE = 0.5
SEMENTES_PADRAO = (1001, 1100)
SEMENTE_REFERENCIA = 42
NOME_CSV = "execucoes.csv"
NOME_MANIFESTO = "manifesto_estudo.json"
SEMENTE_PERMUTACAO = 20261112
PERMUTACOES_MONTE_CARLO = 100_000
COMPONENTES = ("compactacao_curriculo", "estabilidade_horario", "estabilidade_sala",
               "janelas_professor", "optativas_turno", "sobrecarga_professor")
COLUNAS = ("instancia", "particao", "semente", "referencia", "construtivo", "posicao",
           "factivel", "nao_alocadas", "fo", *COMPONENTES, "violacoes_hard",
           "violacao_alem_rf1", "tempo_construcao_s", "tempo_avaliacao_s",
           "explosoes_tentadas", "explosoes_sucesso", "registro", "registro_sha256")


def _agora() -> str:
    """Produz a marca de tempo UTC usada na procedência do estudo."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def particoes(raiz: Path) -> dict[str, str]:
    """Partição de cada instância UFES segundo ``config/ufes/protocolo.toml``."""
    protocolo = tomllib.loads((raiz / "config/ufes/protocolo.toml").read_text(encoding="utf-8"))
    saida = {nome: "treino" for nome in protocolo["treino"]}
    saida.update({nome: "teste" for nome in protocolo["avaliacao_final"]})
    return saida


def caminho_instancia(raiz: Path, nome: str) -> Path:
    """Localiza a entrada UFES pelo nome, procurando TXT antes de CTT."""
    for extensao in (".txt", ".ctt"):
        caminho = raiz / "data/instances/ufes" / f"{nome}{extensao}"
        if caminho.is_file():
            return caminho
    raise FileNotFoundError(f"Instância não encontrada: {nome} em data/instances/ufes")


def ordem_construtivos(semente: int) -> list[str]:
    """Alterna a posição dos métodos por semente para distribuir efeitos de ordem no tempo."""
    deslocamento = semente % len(CONSTRUTIVOS)
    return list(CONSTRUTIVOS[deslocamento:] + CONSTRUTIVOS[:deslocamento])


def validar_amostra(raiz: Path, instancias: list[str], sementes: list[int],
                    referencia: int | None, *, permitir_toy: bool = False) -> None:
    """Exige instâncias de treino e sementes únicas, separando a referência opcional."""
    treino = {n for n, p in particoes(raiz).items() if p == "treino"}
    permitidas = treino | ({"toy_UFES"} if permitir_toy else set())
    if (not instancias or len(set(instancias)) != len(instancias)
            or not set(instancias) <= permitidas):
        raise ValueError("O estudo de escolha aceita somente instâncias únicas de treino")
    if (not sementes or len(set(sementes)) != len(sementes)
            or any(type(s) is not int or s < 0 for s in sementes)):
        raise ValueError("Informe sementes inteiras, não negativas e distintas")
    if referencia is not None and (type(referencia) is not int or referencia < 0
                                   or referencia in sementes):
        raise ValueError("A referência deve ser uma semente distinta da amostra")


# --------------------------------------------------------------------------- execução


def _manifesto(raiz: Path, instancias: list[str], sementes: list[int], referencia: int | None,
               codigo: dict, ambiente: dict) -> dict:
    """Descreve a matriz e congela identidades de código, entradas, pesos e ambiente."""
    parts = particoes(raiz)
    return {
        "tipo": "estudo_construtivos_ufes",
        "versao": 2,
        "criado_em": _agora(),
        "codigo": codigo,
        "ambiente": ambiente,
        "modelo_sha256": assinatura_modelo(),
        "perfil_pesos": carregar_perfil_pesos(raiz / "config/ufes/pesos_soft.toml"),
        "protocolo_sha256": sha256_arquivo(raiz / "config/ufes/protocolo.toml"),
        "variante_janelas": "periodos_vagos",
        "instancias": {
            nome: {
                "arquivo": caminho_instancia(raiz, nome).relative_to(raiz).as_posix(),
                "sha256": sha256_arquivo(caminho_instancia(raiz, nome)),
                "particao": parts.get(nome, "fora_do_protocolo"),
            }
            for nome in instancias
        },
        "sementes": sementes,
        "semente_referencia": referencia,
        "construtivos": list(CONSTRUTIVOS),
        "ordem": "rotação de CONSTRUTIVOS pelo resto da semente por 4",
        "elite": ELITE,
        "explosao": dict(PARAMETROS_EXPLOSAO),
        "colunas": list(COLUNAS),
    }


def _conferir_retomada(anterior: dict, atual: dict) -> None:
    """Recusa retomar um estudo com configuração, código ou ambiente divergentes."""
    campos = ("versao", "modelo_sha256", "instancias", "sementes", "semente_referencia",
              "construtivos", "elite", "explosao", "colunas", "perfil_pesos",
              "protocolo_sha256", "variante_janelas", "codigo")
    divergentes = [c for c in campos if anterior.get(c) != atual.get(c)]
    if anterior["codigo"].get("commit") != atual["codigo"].get("commit"):
        divergentes.append("codigo.commit")
    for chave in set(anterior["ambiente"]) | set(atual["ambiente"]):
        if anterior["ambiente"].get(chave) != atual["ambiente"].get(chave):
            divergentes.append(f"ambiente.{chave}")
    if divergentes:
        raise ValueError(
            "Retomada recusada: o estudo foi iniciado com outra configuração ou em outra máquina "
            f"({', '.join(divergentes)}). Use um nome novo."
        )


def _ler_concluidas(csv_path: Path) -> set[tuple[str, int, str]]:
    """Recupera as tarefas do CSV e descarta somente sua eventual última linha incompleta."""
    if not csv_path.exists():
        return set()
    dados = csv_path.read_bytes()
    if dados and not dados.endswith(b"\n"):
        # Linha parcial de uma interrupção durante a escrita: descartada e refeita.
        with csv_path.open("r+b") as arquivo:
            arquivo.truncate(dados.rfind(b"\n") + 1)
    with csv_path.open(encoding="utf-8", newline="") as arquivo:
        return {(r["instancia"], int(r["semente"]), r["construtivo"])
                for r in csv.DictReader(arquivo)}


def _uma_execucao(ctx, nome: str, semente: int) -> dict:
    """Constrói com RNG próprio da semente e mede construção e avaliação separadamente."""
    from timetable.solver.construtivos.ufes.construtivo import construir_solucao

    inicio = time.perf_counter()
    resultado = construir_solucao(
        nome, ctx.problema, ctx.aulas, ctx.doms, cache=ctx.cache, avaliador=ctx.avaliador,
        rng=random.Random(semente), percentual_elite=ELITE,
        explosao_config=dict(PARAMETROS_EXPLOSAO),
    )
    meio = time.perf_counter()
    estado = estado_solucao(resultado.solucao, ctx)
    fim = time.perf_counter()
    avaliacao = estado["avaliacao"]
    violacoes = avaliacao["violacoes_hard"]
    nao_alocadas = estado["solucao"]["nao_alocadas"]
    if isinstance(nao_alocadas, list):
        nao_alocadas = len(nao_alocadas)
    return {
        "factivel": bool(avaliacao["hard_ok"]),
        "nao_alocadas": int(nao_alocadas),
        "fo": float(avaliacao["objetivo"]),
        **{c: float(avaliacao["soft_custos"].get(c, 0.0)) for c in COMPONENTES},
        "violacoes_hard": len(violacoes),
        "violacao_alem_rf1": any(not v.startswith("RF1: Aula não alocada:") for v in violacoes),
        "tempo_construcao_s": round(meio - inicio, 6),
        "tempo_avaliacao_s": round(fim - meio, 6),
        "explosoes_tentadas": int(resultado.n_explosoes_tentadas),
        "explosoes_sucesso": int(resultado.n_explosoes_sucesso),
        "_estado": estado,
    }


def _registrar_execucao(pasta: Path, ctx, instancia: str, nome: str, semente: int,
                       manifesto: dict) -> dict:
    """A coleção é a evidência; uma linha CSV perdida é reconstruída sem nova busca."""
    from timetable.experiments.colecao import conectar, gravar_item

    chave = f"{instancia}/{nome}_s{semente}.json"
    path = pasta / "resultados" / chave
    identidade = sha256_bytes(serializar_json(manifesto))
    if registro_existe(path):
        registro = ler_registro(path)
        if (registro.get("manifesto_sha256") != identidade
                or registro.get("seed_construcao") != semente
                or registro.get("construtivo") != nome):
            raise ValueError(f"Registro incompatível com o estudo: {chave}")
    else:
        medidas = _uma_execucao(ctx, nome, semente)
        estado = medidas.pop("_estado")
        # O detalhe extenso é reconstruível pelo avaliador; a grade e as parcelas persistem.
        estado["avaliacao"].pop("soft_detalhes", None)
        registro = {
            "tipo": "execucao_construtivo", "versao": 1, "problema": "ufes",
            "run_id": Path(chave).stem, "instancia": instancia,
            "seed_construcao": semente, "construtivo": nome,
            "manifesto_sha256": identidade, "medidas": medidas, "depois": estado,
        }
        with conectar(pasta / "resultados", escrita=True) as db:
            gravar_item(db, "registros", chave, registro)
    return {**registro["medidas"], "registro": f"resultados/{chave}",
            "registro_sha256": sha256_bytes(serializar_json(registro))}


def executar(pasta: Path, raiz: Path, instancias: list[str], sementes: list[int],
             referencia: int | None, codigo: dict, ambiente: dict, *, progresso=print,
             ao_iniciar_instancia=None, ao_concluir_instancia=None) -> Path:
    """Executa ou retoma o estudo em ``pasta``. Grava cada semente (quatro linhas) de uma vez."""
    from timetable.problems.ufes.contexto import montar_contexto

    if os.environ.get("PYTHONHASHSEED") != "0":
        raise RuntimeError("Defina PYTHONHASHSEED=0 antes de executar (reprodutibilidade).")
    validar_amostra(raiz, instancias, sementes, referencia,
                    permitir_toy=codigo.get("tipo") == "teste")
    pasta.mkdir(parents=True, exist_ok=True)
    manifesto = _manifesto(raiz, instancias, sementes, referencia, codigo, ambiente)
    caminho_manifesto = pasta / NOME_MANIFESTO
    if caminho_manifesto.exists():
        anterior = json.loads(caminho_manifesto.read_text(encoding="utf-8"))
        _conferir_retomada(anterior, manifesto)
        manifesto = anterior
    else:
        escrever_atomico(caminho_manifesto, serializar_json(manifesto))
    with (pasta / "execucao.log").open("a", encoding="utf-8") as log:
        log.write(f"{_agora()} início commit={codigo.get('commit')} "
                  f"maquina={ambiente.get('maquina')}\n")

    csv_path = pasta / NOME_CSV
    concluidas = _ler_concluidas(csv_path)
    if concluidas:
        _ler_csv(csv_path)  # Confere evidência e duplicatas antes de aceitar o cache.
    novo = not csv_path.exists() or csv_path.stat().st_size == 0
    todas = ([referencia] if referencia is not None else []) + list(sementes)
    parts = particoes(raiz)
    total = len(instancias) * len(todas) * len(CONSTRUTIVOS)
    feitas = len(concluidas)
    inicio_geral = time.perf_counter()
    feitas_nesta = 0

    with csv_path.open("a", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS, lineterminator="\n")
        if novo:
            escritor.writeheader()
            arquivo.flush()
        for nome in instancias:
            pendentes = [(s, c) for s in todas for c in ordem_construtivos(s)
                         if (nome, s, c) not in concluidas]
            if not pendentes:
                if ao_concluir_instancia:
                    ao_concluir_instancia(nome)
                continue
            if ao_iniciar_instancia:
                ao_iniciar_instancia(nome)
            ctx = montar_contexto(str(caminho_instancia(raiz, nome)),
                                  perfil_pesos=manifesto["perfil_pesos"])
            for semente in todas:
                linhas = []
                for posicao, construtivo in enumerate(ordem_construtivos(semente), start=1):
                    if (nome, semente, construtivo) in concluidas:
                        continue
                    resultado = _registrar_execucao(
                        pasta, ctx, nome, construtivo, semente, manifesto,
                    )
                    linhas.append({
                        "instancia": nome, "particao": parts.get(nome, "fora_do_protocolo"),
                        "semente": semente, "referencia": semente == referencia,
                        "construtivo": construtivo, "posicao": posicao, **resultado,
                    })
                if not linhas:
                    continue
                escritor.writerows(linhas)
                arquivo.flush()
                os.fsync(arquivo.fileno())
                feitas += len(linhas)
                feitas_nesta += len(linhas)
                decorrido = time.perf_counter() - inicio_geral
                restante = decorrido / feitas_nesta * (total - feitas)
                progresso(f"{nome} semente {semente}: {feitas}/{total} execuções; "
                          f"faltam cerca de {restante / 60:.0f} min")
            if ao_concluir_instancia:
                ao_concluir_instancia(nome)
    with (pasta / "execucao.log").open("a", encoding="utf-8") as log:
        log.write(f"{_agora()} fim {feitas}/{total}\n")
    return csv_path


# --------------------------------------------------------------------------- estatística


def postos(valores: list) -> list[float]:
    """Postos médios (1 = melhor = menor valor), com empates."""
    ordem = sorted(range(len(valores)), key=lambda i: valores[i])
    saida = [0.0] * len(valores)
    i = 0
    while i < len(ordem):
        j = i
        while j + 1 < len(ordem) and valores[ordem[j + 1]] == valores[ordem[i]]:
            j += 1
        medio = (i + j) / 2 + 1
        for k in range(i, j + 1):
            saida[ordem[k]] = medio
        i = j + 1
    return saida


def mann_whitney(a: list, b: list) -> dict:
    """U bilateral por aproximação normal com correção de empates; A12 = P(A melhor que B)."""
    n1, n2 = len(a), len(b)
    if not n1 or not n2:
        return {"u": None, "z": None, "p": None, "a12": None}
    r = postos(list(a) + list(b))
    u_a = sum(r[:n1]) - n1 * (n1 + 1) / 2
    n = n1 + n2
    empates = {}
    for v in list(a) + list(b):
        empates[v] = empates.get(v, 0) + 1
    correcao = sum(t ** 3 - t for t in empates.values()) / (n * (n - 1)) if n > 1 else 0.0
    variancia = n1 * n2 / 12 * ((n + 1) - correcao)
    if variancia <= 0:
        return {"u": u_a, "z": 0.0, "p": 1.0, "a12": 0.5}
    z = (u_a - n1 * n2 / 2) / math.sqrt(variancia)
    return {"u": u_a, "z": z, "p": math.erfc(abs(z) / math.sqrt(2)),
            "a12": 1 - u_a / (n1 * n2)}


def holm(pvalores: list[float]) -> list[float]:
    """Ajusta os valores-p para comparações múltiplas pelo procedimento sequencial de Holm."""
    m = len(pvalores)
    ordem = sorted(range(m), key=lambda i: pvalores[i])
    ajustados = [0.0] * m
    acumulado = 0.0
    for posicao, i in enumerate(ordem):
        acumulado = max(acumulado, min(1.0, (m - posicao) * pvalores[i]))
        ajustados[i] = acumulado
    return ajustados


def sinais_pareados(a: dict[int, tuple], b: dict[int, tuple]) -> dict:
    """Teste bilateral exato dos sinais; empate não entra no teste binomial.

    A ordem factibilidade/faltantes/FO é ordinal, sem distância numérica artificial.
    Referência: NIST Dataplot, auxillar/signtest.htm (paired two sample sign test).
    """
    if a.keys() != b.keys() or not a:
        raise ValueError("Comparação exige as mesmas sementes, sem pares ausentes")
    vitorias = sum(a[s] < b[s] for s in a)
    derrotas = sum(a[s] > b[s] for s in a)
    n = vitorias + derrotas
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(vitorias, derrotas) + 1))
            / 2 ** n) if n else 1.0
    return {"n_pares": len(a), "vitorias_a": vitorias, "vitorias_b": derrotas,
            "empates": len(a) - n, "p": p,
            "proporcao_a_melhor": (vitorias + (len(a) - n) / 2) / len(a)}


def wilcoxon_fo(a: dict[int, dict], b: dict[int, dict]) -> dict:
    """Wilcoxon bilateral exato por sinais dos postos; somente pares ambos factíveis.

    Zeros são excluídos (wilcox); postos empatados recebem a média. A distribuição
    exata é calculada por programação dinâmica, inclusive com empates. A interpretação
    de localização pressupõe diferenças simétricas. Não testa a taxa de factibilidade.
    """
    if a.keys() != b.keys():
        raise ValueError("Wilcoxon exige as mesmas sementes")
    diferencas = [b[s]["fo"] - a[s]["fo"] for s in a
                  if a[s]["factivel"] and b[s]["factivel"]]
    ds = [d for d in diferencas if d != 0]
    pesos = [round(2 * r) for r in postos([abs(d) for d in ds])]
    positivo = sum(p for p, d in zip(pesos, ds, strict=True) if d > 0)
    menor = min(positivo, sum(pesos) - positivo)
    contagens = [1]
    for p in pesos:
        novas = contagens + [0] * p
        for i, n in enumerate(contagens):
            novas[i + p] += n
        contagens = novas
    pvalor = min(1.0, 2 * sum(contagens[:menor + 1]) / 2 ** len(ds))
    return {"n_pares_factiveis": len(diferencas), "n_diferencas_nao_zero": len(ds),
            "w": menor / 2, "p": pvalor if diferencas else None,
            "ganho_fo_medio_a": sum(diferencas) / len(diferencas) if diferencas else None}


def _friedman_estatistica(blocos: list[list[float]]) -> float:
    """Calcula a estatística de Friedman a partir dos postos, incluindo empates."""
    n, k = len(blocos), len(blocos[0])
    somas = [sum(b[j] for b in blocos) for j in range(k)]
    numerador = (k - 1) * sum((s - n * (k + 1) / 2) ** 2 for s in somas)
    denominador = sum(r * r for b in blocos for r in b) - n * k * (k + 1) ** 2 / 4
    return numerador / denominador if denominador > 0 else 0.0


def friedman(valores_por_bloco: list[list[float]]) -> dict:
    """Friedman com postos dentro de cada bloco (menor = melhor). p exato se possível."""
    blocos = [postos(v) for v in valores_por_bloco]
    n, k = len(blocos), len(blocos[0])
    observado = _friedman_estatistica(blocos)
    permutacoes = [sorted(set(itertools.permutations(b))) for b in blocos]
    combinacoes = math.prod(len(p) for p in permutacoes)
    if combinacoes <= 2_000_000:
        maiores = sum(1 for combo in itertools.product(*permutacoes)
                      if _friedman_estatistica([list(c) for c in combo]) >= observado - 1e-12)
        p, metodo = maiores / combinacoes, f"exato ({combinacoes} arranjos)"
    else:
        rng = random.Random(SEMENTE_PERMUTACAO)
        maiores = 0
        for _ in range(PERMUTACOES_MONTE_CARLO):
            sorteio = [rng.sample(b, k) for b in blocos]
            if _friedman_estatistica(sorteio) >= observado - 1e-12:
                maiores += 1
        p = (maiores + 1) / (PERMUTACOES_MONTE_CARLO + 1)
        metodo = f"Monte Carlo ({PERMUTACOES_MONTE_CARLO} permutações, semente {SEMENTE_PERMUTACAO})"
    medios = [sum(b[j] for b in blocos) / n for j in range(k)]
    return {"n_blocos": n, "k": k, "estatistica": observado, "p": p, "metodo": metodo,
            "posto_medio": medios}


# --------------------------------------------------------------------------- resumo


def _chave(r: dict) -> tuple:
    """Ordem lexicográfica da etapa de construção: factível, menos não alocadas, menor FO."""
    return (0 if r["factivel"] else 1, r["nao_alocadas"], r["fo"])


def _ler_csv(csv_path: Path) -> list[dict]:
    """Confere o CSV contra os registros canônicos e converte as métricas para seus tipos."""
    with csv_path.open(encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    manifesto = json.loads((csv_path.parent / NOME_MANIFESTO).read_text(encoding="utf-8"))
    if manifesto.get("versao") == 2:
        identidade = sha256_bytes(serializar_json(manifesto))
        sementes = set(manifesto["sementes"])
        if manifesto["semente_referencia"] is not None:
            sementes.add(manifesto["semente_referencia"])
        vistas = set()
        for r in linhas:
            nome, s, c = r["instancia"], int(r["semente"]), r["construtivo"]
            chave = (nome, s, c)
            if (chave in vistas or nome not in manifesto["instancias"] or s not in sementes
                    or c not in manifesto["construtivos"]):
                raise ValueError("CSV contém execução duplicada ou fora do plano")
            vistas.add(chave)
            relativo = f"resultados/{nome}/{c}_s{s}.json"
            if r["registro"] != relativo:
                raise ValueError("Identificador de registro divergente")
            reg = ler_registro(csv_path.parent / relativo)
            if (sha256_bytes(serializar_json(reg)) != r["registro_sha256"]
                    or reg["manifesto_sha256"] != identidade):
                raise ValueError("Integridade do registro/manifesto divergente")
            esperado = {**reg["medidas"], "referencia": s == manifesto["semente_referencia"],
                        "particao": manifesto["instancias"][nome]["particao"],
                        "posicao": ordem_construtivos(s).index(c) + 1}
            if any(r[k] != str(v) for k, v in esperado.items()):
                raise ValueError("CSV diverge das medidas canônicas")
    for r in linhas:
        r["semente"] = int(r["semente"])
        r["referencia"] = r["referencia"] == "True"
        r["factivel"] = r["factivel"] == "True"
        r["nao_alocadas"] = int(r["nao_alocadas"])
        for c in ("fo", "tempo_construcao_s", "tempo_avaliacao_s"):
            r[c] = float(r[c])
    return linhas


def _media_dp(valores: list[float]) -> tuple:
    """Calcula média e desvio amostral; devolve None quando a amostra não os define."""
    if not valores:
        return None, None
    media = sum(valores) / len(valores)
    if len(valores) < 2:
        return media, None
    return media, math.sqrt(sum((v - media) ** 2 for v in valores) / (len(valores) - 1))


def _mediana(valores: list[float]):
    """Calcula a mediana, devolvendo None para uma amostra vazia."""
    if not valores:
        return None
    v = sorted(valores)
    meio = len(v) // 2
    return v[meio] if len(v) % 2 else (v[meio - 1] + v[meio]) / 2


def _fmt(valor, casas=1):
    """Formata números com vírgula decimal e representa ausências por um traço."""
    if valor is None:
        return "-"
    if isinstance(valor, float):
        return f"{valor:.{casas}f}".replace(".", ",")
    return str(valor)


def resumir(pasta: Path) -> dict:
    """Gera os resumos a partir de ``execucoes.csv`` (pode rodar com o estudo incompleto)."""
    manifesto = json.loads((pasta / NOME_MANIFESTO).read_text(encoding="utf-8"))
    linhas = _ler_csv(pasta / NOME_CSV)
    instancias = [n for n in manifesto["instancias"] if any(r["instancia"] == n for r in linhas)]
    construtivos = manifesto["construtivos"]
    referencia = manifesto["semente_referencia"]
    previstas = (len(manifesto["instancias"]) * len(construtivos)
                 * (len(manifesto["sementes"]) + int(referencia is not None)))
    completo = len(linhas) == previstas

    resumo, comparacoes, blocos = [], [], {}
    for nome in instancias:
        da_instancia = [r for r in linhas if r["instancia"] == nome and not r["referencia"]]
        particao = manifesto["instancias"][nome]["particao"]
        por_semente = {}
        for r in da_instancia:
            por_semente.setdefault(r["semente"], []).append(r)
        vitorias = {c: 0.0 for c in construtivos}
        posto = {}
        for grupo in por_semente.values():
            if len(grupo) != len(construtivos):
                continue
            posto.update(zip([id(r) for r in grupo], postos([_chave(r) for r in grupo]),
                             strict=True))
            melhor = min(_chave(r) for r in grupo)
            vencedores = [r["construtivo"] for r in grupo if _chave(r) == melhor]
            for c in vencedores:
                vitorias[c] += 1 / len(vencedores)
        tempo_aleatorio = None
        por_construtivo = {c: [r for r in da_instancia if r["construtivo"] == c]
                           for c in construtivos}
        if por_construtivo.get("aleatorio"):
            tempo_aleatorio = _media_dp([r["tempo_construcao_s"]
                                         for r in por_construtivo["aleatorio"]])[0]
        blocos[nome] = []
        for c in construtivos:
            rs = por_construtivo[c]
            if not rs:
                blocos[nome].append(float("inf"))
                continue
            factiveis = [r["fo"] for r in rs if r["factivel"]]
            media, dp = _media_dp(factiveis)
            tempo_medio, tempo_dp = _media_dp([r["tempo_construcao_s"] for r in rs])
            postos_validos = [posto[id(r)] for r in rs if id(r) in posto]
            posto_medio = sum(postos_validos) / len(postos_validos) if postos_validos else None
            blocos[nome].append(posto_medio if posto_medio is not None else float("inf"))
            ref = [r for r in linhas if r["instancia"] == nome and r["referencia"]
                   and r["construtivo"] == c]
            percentil = None
            if ref:
                chave_ref = _chave(ref[0])
                percentil = 100 * sum(1 for r in rs if _chave(r) <= chave_ref) / len(rs)
            resumo.append({
                "instancia": nome, "particao": particao, "construtivo": c,
                "execucoes": len(rs), "factiveis": len(factiveis),
                "taxa_factivel_pct": 100 * len(factiveis) / len(rs),
                "nao_alocadas_media": sum(r["nao_alocadas"] for r in rs) / len(rs),
                "fo_media": media, "fo_dp": dp, "fo_mediana": _mediana(factiveis),
                "fo_melhor": min(factiveis) if factiveis else None,
                "fo_pior": max(factiveis) if factiveis else None,
                "tempo_medio_s": tempo_medio, "tempo_dp_s": tempo_dp,
                "tempo_relativo_aleatorio": (tempo_medio / tempo_aleatorio
                                             if tempo_aleatorio else None),
                "posto_medio": posto_medio,
                "vitorias_portfolio": vitorias[c],
                "referencia_semente": referencia,
                "referencia_factivel": ref[0]["factivel"] if ref else None,
                "referencia_fo": ref[0]["fo"] if ref else None,
                "referencia_percentil_pct": percentil,
                "violacoes_alem_rf1": sum(1 for r in rs if r["violacao_alem_rf1"] == "True"),
            })
        pares = list(itertools.combinations(construtivos, 2)) if completo else []
        testes = [sinais_pareados({r["semente"]: _chave(r) for r in por_construtivo[a]},
                                  {r["semente"]: _chave(r) for r in por_construtivo[b]})
                  for a, b in pares]
        testes_fo = [wilcoxon_fo({r["semente"]: r for r in por_construtivo[a]},
                                {r["semente"]: r for r in por_construtivo[b]})
                     for a, b in pares]
        ajustados_fo = holm([t["p"] if t["p"] is not None else 1.0 for t in testes_fo])
        ajustados = holm([t["p"] if t["p"] is not None else 1.0 for t in testes])
        for (a, b), t, p_holm, fo, p_fo in zip(
                pares, testes, ajustados, testes_fo, ajustados_fo, strict=True):
            comparacoes.append({"instancia": nome, "particao": particao, "a": a, "b": b,
                                **t, "p_holm": p_holm,
                                **{f"wilcoxon_{k}": v for k, v in fo.items()},
                                "wilcoxon_p_holm": p_fo if fo["p"] is not None else None})

    friedmans = {}
    for grupo in ("treino", "teste", "todas"):
        nomes = [n for n in instancias
                 if grupo == "todas" or manifesto["instancias"][n]["particao"] == grupo]
        nomes = [n for n in nomes if all(math.isfinite(v) for v in blocos[n])]
        if completo and len(nomes) >= 2:
            f = friedman([blocos[n] for n in nomes])
            friedmans[grupo] = {"instancias": nomes, **f,
                                "posto_medio": dict(zip(construtivos, f["posto_medio"],
                                                        strict=True))}

    consistencia = []
    treino = [n for n in instancias if manifesto["instancias"][n]["particao"] == "treino"]
    for a, b in itertools.combinations(construtivos, 2) if completo else []:
        cs = [c for c in comparacoes if c["a"] == a and c["b"] == b and c["instancia"] in treino]
        consistencia.append({
            "a": a, "b": b, "instancias_treino": len(cs),
            "a_melhor_significativo": sum(c["p_holm"] < 0.05 and
                                         c["proporcao_a_melhor"] > 0.5 for c in cs),
            "b_melhor_significativo": sum(c["p_holm"] < 0.05 and
                                         c["proporcao_a_melhor"] < 0.5 for c in cs),
            "sem_evidencia": sum(c["p_holm"] >= 0.05 for c in cs),
        })

    _escrever_csv(pasta / "resumo_construtivos.csv", resumo)
    _escrever_csv(pasta / "comparacoes_por_instancia.csv", comparacoes)
    _escrever_csv(pasta / "consistencia_treino.csv", consistencia)
    (pasta / "friedman.json").write_text(json.dumps(friedmans, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")
    _escrever_markdown(pasta, manifesto, linhas, resumo, consistencia, friedmans)
    return {"resumo": resumo, "comparacoes": comparacoes, "friedman": friedmans,
            "consistencia": consistencia, "completo": completo, "previstas": previstas,
            "concluidas": len(linhas)}


def _escrever_csv(path: Path, linhas: list[dict]) -> None:
    """Exporta linhas com cabeçalho estável ou um arquivo vazio quando não há dados."""
    if not linhas:
        escrever_atomico(path, b"")
        return
    with path.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)


def _tabela(resumo: list[dict], construtivos: list[str], campo: str, casas=1, sufixo="") -> list[str]:
    """Organiza uma métrica por instância e construtivo em uma tabela Markdown."""
    instancias = list(dict.fromkeys(r["instancia"] for r in resumo))
    saida = ["| Instância | Partição | " + " | ".join(construtivos) + " |",
             "|---|---|" + "---:|" * len(construtivos)]
    for nome in instancias:
        linha = {r["construtivo"]: r for r in resumo if r["instancia"] == nome}
        particao = next(iter(linha.values()))["particao"]
        celulas = [_fmt(linha[c][campo], casas) + (sufixo if linha[c][campo] is not None else "")
                   if c in linha else "-" for c in construtivos]
        saida.append(f"| {nome} | {particao} | " + " | ".join(celulas) + " |")
    return saida


def _escrever_markdown(pasta, manifesto, linhas, resumo, consistencia, friedmans) -> None:
    """Publica a síntese de factibilidade, FO, tempo e testes com as limitações da amostra."""
    construtivos = manifesto["construtivos"]
    sementes = manifesto["sementes"]
    feitas = len(linhas)
    previstas = (len(manifesto["instancias"]) * len(construtivos)
                 * (len(sementes) + (1 if manifesto["semente_referencia"] is not None else 0)))
    fo_fmt = []
    for r in resumo:
        r = dict(r)
        r["fo_texto"] = (f"{_fmt(r['fo_media'])} ± {_fmt(r['fo_dp'])}" if r["fo_media"] is not None
                         else "-")
        fo_fmt.append(r)
    texto = [
        "# Estudo dos construtivos UFES", "",
        f"Gerado em {_agora()} a partir de `{NOME_CSV}`: {feitas} de {previstas} execuções. "
        f"Commit `{manifesto['codigo'].get('commit', '?')[:12]}`, máquina "
        f"`{manifesto['ambiente'].get('maquina')}`, Python {manifesto['ambiente'].get('python')}.",
        f"Sementes {sementes[0]} a {sementes[-1]} ({len(sementes)}), iguais nos quatro métodos.",
        (f"Semente adicional de referência: {manifesto['semente_referencia']}."
         if manifesto["semente_referencia"] is not None else "Sem semente extra de referência."),
        ("Matriz completa." if feitas == previstas else
         "**PARCIAL: testes estatísticos suspensos até completar a matriz prevista.**"),
        "Decisões de método usam só as instâncias de treino.", "",
        "## 1. Taxa de factibilidade (%)", "",
        *_tabela(resumo, construtivos, "taxa_factivel_pct", 1), "",
        "## 2. FO das execuções factíveis (média ± desvio)", "",
        *_tabela(fo_fmt, construtivos, "fo_texto"), "",
        "Mediana, melhor e pior em `resumo_construtivos.csv`.", "",
        "## 3. Tempo médio de construção (s)", "",
        *_tabela(resumo, construtivos, "tempo_medio_s", 2), "",
        "Razão para o `aleatorio`:", "",
        *_tabela(resumo, construtivos, "tempo_relativo_aleatorio", 2), "",
        "## 4. Vitórias no portfólio (sementes em que o construtivo é o melhor dos quatro)", "",
        *_tabela(resumo, construtivos, "vitorias_portfolio", 1), "",
        "## 5. Posto médio dentro da instância (1 = melhor; factível, não alocadas, FO)", "",
        *_tabela(resumo, construtivos, "posto_medio", 1), "",
        "## 6. Friedman (blocos = instâncias, valor = posto médio)", "",
        "| Conjunto | Instâncias | Estatística | p | Método | " + " | ".join(construtivos) + " |",
        "|---|---:|---:|---:|---|" + "---:|" * len(construtivos),
    ]
    for grupo, f in friedmans.items():
        texto.append(f"| {grupo} | {f['n_blocos']} | {_fmt(f['estatistica'], 2)} | "
                     f"{f['p']:.4g} | {f['metodo']} | "
                     + " | ".join(_fmt(f["posto_medio"][c], 2) for c in construtivos) + " |")
    texto += ["", "Com 4 instâncias de treino o teste tem pouco poder; a decisão deve olhar também "
              "a consistência por instância (seção 7).", "",
              "## 7. Consistência no treino (sinais pareados exatos, Holm nos 6 pares por instância)",
              "", "O teste usa vitórias/derrotas pela mesma semente; empates são excluídos do teste.",
              "Ausência de evidência não prova equivalência entre os métodos.", "",
              "O CSV também traz Wilcoxon exato da FO nos pares ambos factíveis, com Holm "
              "nos seis pares por instância. Ele pressupõe simetria das diferenças, exclui "
              "zeros e não mede confiabilidade. Ganho positivo indica FO menor de A.", "",
              "| A | B | Instâncias | A melhor | B melhor | Sem evidência |",
              "|---|---|---:|---:|---:|---:|"]
    for c in consistencia:
        texto.append(f"| {c['a']} | {c['b']} | {c['instancias_treino']} | "
                     f"{c['a_melhor_significativo']} | {c['b_melhor_significativo']} | "
                     f"{c['sem_evidencia']} |")
    texto += ["", "## 8. Semente de referência", "",
              *_tabela(resumo, construtivos, "referencia_fo", 0), "",
              "Percentil da semente de referência entre as sementes do estudo "
              "(% de execuções iguais ou melhores):", "",
              *_tabela(resumo, construtivos, "referencia_percentil_pct", 1), ""]
    alem = sum(r["violacoes_alem_rf1"] for r in resumo)
    if alem:
        texto += [f"**Atenção:** {alem} execuções violaram regras duras além de aula não alocada.", ""]
    (pasta / "resumo.md").write_text("\n".join(texto), encoding="utf-8")


# --------------------------------------------------------------------------- CLI


def _sementes(texto: list[str]) -> list[int]:
    """Expande um intervalo fechado de sementes inteiras não negativas."""
    inicio, fim = int(texto[0]), int(texto[1])
    if inicio < 0 or fim < inicio:
        raise argparse.ArgumentTypeError("Intervalo de sementes inválido")
    return list(range(inicio, fim + 1))


def main(argv: list[str] | None = None) -> None:
    """Seleciona conferência, execução ou resumo, aplicando as guardas do protocolo."""
    from timetable.experiments.catalogo import (
        encerrar_campanha,
        iniciar_campanha,
        registrar_tarefa,
        resolver_campanha,
    )
    from timetable.experiments.comparacao.protocolo import ambiente as ambiente_atual
    from timetable.experiments.revisoes import identificar, raiz_dados

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    modos = ap.add_mutually_exclusive_group(required=True)
    modos.add_argument("--executar", metavar="NOME", help="Executa ou retoma o estudo NOME")
    modos.add_argument("--resumir", metavar="NOME", help="Gera os resumos do estudo NOME")
    modos.add_argument("--conferir", action="store_true",
                       help="Mostra a matriz sem construir soluções nem criar campanha")
    ap.add_argument("--sementes", nargs=2, metavar=("INICIO", "FIM"),
                    default=[str(s) for s in SEMENTES_PADRAO],
                    help="Intervalo fechado de sementes (padrão 1001 1100: 100 sementes)")
    ref = ap.add_mutually_exclusive_group()
    ref.add_argument("--referencia", action="store_true",
                     help=f"Acrescenta a semente {SEMENTE_REFERENCIA}, fora da amostra")
    ref.add_argument("--sem-referencia", action="store_true",
                     help="Compatibilidade: ausência de referência já é o padrão")
    ap.add_argument("--instancias", nargs="+", metavar="NOME",
                    help="Somente treino; padrão: as quatro de config/ufes/protocolo.toml")
    args = ap.parse_args(argv)

    raiz = raiz_dados()
    instancias = args.instancias or [n for n, p in particoes(raiz).items() if p == "treino"]
    try:
        sementes = _sementes(args.sementes)
        referencia = SEMENTE_REFERENCIA if args.referencia else None
        validar_amostra(raiz, instancias, sementes, referencia)
    except (ValueError, argparse.ArgumentTypeError) as exc:
        ap.error(str(exc))
    if args.conferir:
        print(json.dumps({
            "instancias": instancias, "construtivos": list(CONSTRUTIVOS),
            "sementes": sementes, "mesmas_sementes_por_construtivo": True,
            "semente_referencia": referencia,
            "execucoes": len(instancias) * len(CONSTRUTIVOS)
            * (len(sementes) + int(referencia is not None)),
            "elite": ELITE, "explosao": PARAMETROS_EXPLOSAO,
            "perfil_pesos": carregar_perfil_pesos(raiz / "config/ufes/pesos_soft.toml"),
            "instancias_sha256": {n: sha256_arquivo(caminho_instancia(raiz, n))
                                  for n in instancias},
        }, ensure_ascii=False, indent=2))
        return
    nome = args.executar or args.resumir
    pasta = resolver_campanha(raiz, nome, problema="ufes", algoritmo="construtivo",
                              finalidade="diagnostico")
    if args.resumir:
        if not pasta.exists():
            ap.error(f"Estudo não encontrado: {nome}")
        resultado = resumir(pasta)
        print(f"Resumo em {pasta / 'resumo.md'} ({len(resultado['resumo'])} linhas).")
        return

    if sys.version_info[:3] != (3, 11, 9):
        ap.error("O estudo exige Python 3.11.9 da .venv do projeto")
    if os.environ.get("PYTHONHASHSEED") != "0":
        ap.error("Defina PYTHONHASHSEED=0 antes de executar")
    codigo = identificar(raiz)
    ambiente = ambiente_atual()
    if not pasta.exists():
        pasta = iniciar_campanha(
            raiz, nome, problema="ufes", algoritmo="construtivo", finalidade="diagnostico",
            tarefas=[{"id": n, "instancia": n} for n in instancias],
            metadados={"tipo": "estudo_construtivos_ufes", "sementes": [sementes[0], sementes[-1]],
                       "semente_referencia": referencia, "commit": codigo["commit"],
                       "codigo": codigo},
        )
    atual = {"nome": None}

    def iniciar(instancia):
        atual["nome"] = instancia
        registrar_tarefa(pasta, instancia, estado="em_execucao", valido=True)

    def concluir(instancia):
        registrar_tarefa(pasta, instancia, estado="concluida", valido=True)
        atual["nome"] = None

    try:
        executar(pasta, raiz, instancias, sementes, referencia, codigo, ambiente,
                 progresso=lambda m: print(m, flush=True),
                 ao_iniciar_instancia=iniciar, ao_concluir_instancia=concluir)
    except BaseException as exc:
        if atual["nome"]:
            registrar_tarefa(pasta, atual["nome"], estado="interrompida", valido=False,
                             motivo=f"{type(exc).__name__}: {exc}")
        encerrar_campanha(raiz, pasta, motivo=f"{type(exc).__name__}: {exc}", mover=False)
        print(f"Interrompido. O mesmo comando retoma de onde parou: --executar {nome}",
              file=sys.stderr)
        raise
    encerrar_campanha(raiz, pasta, mover=False)
    resumir(pasta)
    print(f"Concluído. Resumo em {pasta / 'resumo.md'}")


if __name__ == "__main__":
    main()
