"""Seleção conjunta de elites com executor atual e solver histórico separados."""

from __future__ import annotations

import copy
import json
import os
import platform
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from timetable.experiments.armazenamento import nome_seguro
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.catalogo import (
    caminho_output,
    encerrar_campanha,
    reabrir_campanha,
    registrar_campanha,
    registrar_tarefa,
    resolver_campanha,
)
from timetable.experiments.fechamento import ler
from timetable.experiments.fechamento_adicional import validar_irace
from timetable.experiments.iniciais import resolver_inicial
from timetable.experiments.persistencia import (
    escrever_atomico,
    serializar_json,
)
from timetable.experiments.protocolo_irace import conferir_ambiente
from timetable.experiments.registros import ler_registro, listar_registros, registro_existe
from timetable.experiments.revisoes import codigo_em_execucao, fontes_campanha, raiz_dados
from timetable.experiments.selecao_resumo import resumir_linhas

RAIZ = Path(__file__).resolve().parents[2]
WORKER = RAIZ / "tuning/irace/bin/worker_selecao.py"
CRITERIO = {
    "principal": "rank médio por par instância-semente, com peso igual por instância",
    "empates": "rank médio; não declarar superioridade pelo desempate alfabético da tabela",
    "matriz": "não ranquear antes de todas as execuções válidas",
    "bootstrap": "1000 reamostragens de blocos de semente, seed 20260925; descritivo",
    "segundo_bloco": "somente para pergunta de estabilidade predeclarada no mesmo protocolo",
    "finalidade": "seleção no treino; não é avaliação final",
}


def gravar(path: Path, dados: dict) -> None:
    """Publica os metadados da seleção com serialização canônica e escrita atômica."""
    escrever_atomico(path, serializar_json(dados))


def conferir_dependencias(ambiente: dict) -> None:
    """Exige o mesmo ambiente e as versões de dependências usadas no racing."""
    conferir_ambiente(ambiente)
    divergentes = []
    for requisito in ambiente["dependencias"]:
        nome, esperado = requisito.split("==", 1)
        try:
            atual = version(nome)
        except PackageNotFoundError:
            atual = "ausente"
        if atual != esperado:
            divergentes.append(f"{nome}: esperado {esperado}, instalado {atual}")
    if divergentes:
        raise ValueError("Ambiente diferente do racing:\n" + "\n".join(divergentes))


def iniciais_fisicas(plano: dict) -> dict[str, str]:
    """Resolve os arquivos efetivos das iniciais históricas e confere seus hashes."""
    caminhos = {}
    for nome, ref in plano["iniciais"].items():
        origem = caminho_output(ref["origem"], raiz=raiz_dados())
        fisico = resolver_inicial(origem)
        if sha256_arquivo(fisico) != ref["sha256"]:
            raise ValueError(f"Inicial histórica alterada: {nome}")
        caminhos[nome] = str(fisico.resolve())
    return caminhos


def ambiente_worker(plano: dict) -> dict:
    """Configura o processo filho com a revisão declarada e a semente de hash do protocolo."""
    return {**os.environ, "PYTHONHASHSEED": plano["ambiente"]["pythonhashseed"],
            "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1",
            "TIMETABLE_REPOSITORIO": str(raiz_dados()),
            "TIMETABLE_CODIGO_JSON": json.dumps(plano["codigo"])}


def conferir_worker(plano: dict, fontes: Path) -> dict:
    """Verifica o solver histórico em processo isolado antes das avaliações da seleção."""
    tarefa = {"modo": "conferir", "plano": plano, "fontes": str(fontes),
              "iniciais_fisicas": iniciais_fisicas(plano)}
    proc = subprocess.run(
        [sys.executable, "-s", "-B", str(WORKER)], input=json.dumps(tarefa),
        capture_output=True, text=True, encoding="utf-8", env=ambiente_worker(plano),
        cwd=raiz_dados(), timeout=180)
    if proc.returncode:
        raise ValueError("Verificação do solver histórico falhou:\n" + proc.stderr[-5000:])
    return json.loads(proc.stdout)


def coletar(campanha: Path, rscript: str, *, semente_base: int = 20261001,
            sementes: int = 15, excluir: tuple[Path, ...] = ()) -> dict:
    """Prévia completa, sem exigir commit do executor nem criar uma campanha."""
    from tuning.irace.bin.reavaliar_elites import conferir_sementes, interpretar_elites
    from tuning.irace.bin.smoke_test import ler_parametros

    campanha = caminho_output(campanha, raiz=raiz_dados())
    if not campanha.is_dir():
        campanha = resolver_campanha(raiz_dados(), campanha.name, finalidade="sintonia")
    m = ler(campanha / "manifesto.json")
    if m.get("codigo", {}).get("tipo") != "revisao_git":
        raise ValueError("A seleção exige racing executado em revisão Git preservada.")
    if m["cenario"] != "alns_reativo_740_4inst":
        raise ValueError("Seleção conjunta exige o cenário UFES de quatro instâncias e 740.")
    if (m["protocolo"]["iters"], m["protocolo"]["solver"], m["protocolo"]["selecao"],
            m["protocolo"]["temperatura"]) != (740, "alns_proposto", "selecao_reativa", "auto"):
        raise ValueError("Protocolo do racing incompatível com a seleção.")
    if sementes < 1:
        raise ValueError("Número de sementes deve ser positivo.")
    conferir_dependencias(m["ambiente"])
    validar_irace(campanha, None, rscript)
    fontes = fontes_campanha(campanha, m)
    pasta = fontes / "tuning/irace/scenarios" / m["cenario"]
    parametros = ler_parametros(pasta / "parameters.txt")
    linhas = [s.split() for s in (pasta / "default.txt").read_text().splitlines()
              if s.strip() and not s.lstrip().startswith("#")]
    if len(linhas) != 2 or linhas[0] != [p["nome"] for p in parametros]:
        raise ValueError("Referência histórica incompatível com o domínio.")
    referencia = {p["nome"]: int(v) if p["tipo"] == "i" else float(v)
                  for p, v in zip(parametros, linhas[1], strict=True)}
    configs, origens = {"referencia": referencia}, {"referencia": []}
    identidades = {serializar_json(referencia): "referencia"}
    usadas, instancias, rodadas = set(), None, []
    for base in sorted(campanha.glob("rodada_*")):
        ultima = [base, *sorted(base.glob("tentativa_*"))][-1]
        proc = subprocess.run(
            [rscript, "--vanilla", str(RAIZ / "tuning/irace/bin/ler_elites_reavaliacao.R"),
             str(ultima / "irace.Rdata")], capture_output=True, text=True,
            encoding="utf-8", check=True, timeout=120)
        elites, seeds, treino = interpretar_elites(proc.stdout, parametros)
        if instancias is not None and treino != instancias:
            raise ValueError("Rodadas usaram conjuntos de treino diferentes.")
        instancias = treino
        usadas.update(seeds)
        numero = ler(ultima / "rodada.json")["rodada"]
        rodadas.append({"rodada": numero, "rdata_sha256": sha256_arquivo(ultima / "irace.Rdata"),
                        "elites": len(elites)})
        for nome, valores in elites.items():
            ident = serializar_json(valores)
            cid = int(nome.removeprefix("elite_"))
            if ident not in identidades:
                chave = f"r{numero:02}_c{cid}"
                configs[chave], origens[chave], identidades[ident] = valores, [], chave
            origens[identidades[ident]].append({"rodada": numero, "config_id": cid})
    esperado = {"ALG_20232.txt", "ALG_20241.txt", "VIX_20232.txt", "VIX_20241.txt"}
    if set(instancias or []) != esperado:
        raise ValueError("As quatro instâncias de treino esperadas não conferem.")
    exclusoes = []
    for path in excluir:
        path = caminho_output(path, raiz=raiz_dados())
        path = path / "plano.json" if path.is_dir() else path
        dados = ler(path)
        usadas.update(dados["sementes_alns"])
        usadas.update(dados.get("sementes_reserva", []))
        exclusoes.append({"arquivo": str(path), "sha256": sha256_arquivo(path)})
    seeds = list(range(semente_base, semente_base + sementes))
    reserva = list(range(semente_base + sementes, semente_base + sementes * 2))
    conferir_sementes(seeds + reserva, usadas)
    iniciais = {}
    refs = ler(campanha / "construtivos/manifesto.json")["iniciais"]
    for instancia in instancias:
        nome = Path(instancia).stem
        ref = refs[nome]
        fisico = resolver_inicial(campanha / "construtivos" / nome / "melhor.json")
        entrada = f"data/instances/ufes/{instancia}"
        if ref["instancia_sha256"] != m["hashes"][entrada] or ref["seed_construcao"] != 42:
            raise ValueError("Identidade da inicial diverge do racing.")
        iniciais[nome] = {**ref, "origem": fisico.relative_to(raiz_dados()).as_posix(),
                         "instancia": entrada}
    plano = {
        "versao": 1, "tipo": "selecao_elites_irace", "codigo": m["codigo"],
        "cenario": m["cenario"], "protocolo": m["protocolo"], "ambiente": m["ambiente"],
        "hashes": m["hashes"], "iniciais": iniciais, "configuracoes": configs,
        "origens_configuracoes": origens, "instancias": instancias, "sementes_alns": seeds,
        "sementes_reserva": reserva, "criterio": CRITERIO, "bloco": 1,
        "racing": {"nome": campanha.name, "manifesto_sha256": sha256_arquivo(
            campanha / "manifesto.json"), "rodadas": rodadas, "exclusoes_sementes": exclusoes},
    }
    plano["parametros_efetivos"] = conferir_worker(plano, fontes)
    return plano


def tarefas(plano: dict) -> list[dict]:
    # Intercala configurações em cada bloco pareado, evitando grupos longos por configuração.
    """Intercala as configurações dentro de cada bloco pareado de instância e semente."""
    return [{"config": c, "instancia": i, "seed": s}
            for s in plano["sementes_alns"] for i in plano["instancias"]
            for c in plano["configuracoes"]]


def tarefa_id(tarefa: dict) -> str:
    """Identifica univocamente uma combinação de instância, configuração e semente."""
    return f"{Path(tarefa['instancia']).stem}:{tarefa['config']}:{tarefa['seed']}"


def preparar(plano: dict, nome: str, parallel: int = 4) -> Path:
    """Congela um plano novo de seleção, com revisão do executor e matriz explícita."""
    if parallel < 1:
        raise ValueError("Número de processos deve ser positivo.")
    plano = copy.deepcopy(plano)
    plano["codigo_executor"] = codigo_em_execucao(RAIZ)
    plano["parallel"] = parallel
    destino = resolver_campanha(raiz_dados(), nome_seguro(nome), finalidade="sintonia")
    if destino.exists():
        raise FileExistsError(f"Campanha já existe: {destino}")
    destino.mkdir(parents=True, exist_ok=False)
    gravar(destino / "plano.json", plano)
    escrever_atomico(destino / "plano.sha256", sha256_arquivo(destino / "plano.json").encode())
    registrar_campanha(destino, finalidade="sintonia", tarefas=[
        {"id": tarefa_id(t), "grupo": t["config"], **t} for t in tarefas(plano)],
        metadados={"tipo": plano["tipo"], "alcance": "validacao_no_treino",
                   "bloco": plano["bloco"], "plano_sha256": sha256_arquivo(destino / "plano.json")})
    return destino


def ler_plano(destino: Path) -> dict:
    """Confere hash, tipo e versão do plano congelado antes de usá-lo."""
    if sha256_arquivo(destino / "plano.json") != (destino / "plano.sha256").read_text():
        raise ValueError("Plano congelado alterado.")
    plano = ler(destino / "plano.json")
    if plano.get("tipo") != "selecao_elites_irace" or plano.get("versao") != 1:
        raise ValueError("Formato de plano de seleção inválido.")
    return plano


def validar_plano(destino: Path) -> tuple[dict, Path]:
    """Confere dependências, fontes históricas e iniciais antes de executar a seleção."""
    plano = ler_plano(destino)
    conferir_dependencias(plano["ambiente"])
    fontes = fontes_campanha(destino, plano)
    for nome, esperado in plano["hashes"].items():
        if sha256_arquivo(fontes / nome) != esperado:
            raise ValueError(f"Fonte histórica alterada: {nome}")
    iniciais_fisicas(plano)
    return plano, fontes


def registro(destino: Path, tarefa: dict) -> Path:
    """Resolve o identificador lógico do resultado previsto para uma tarefa."""
    return (destino / "outputs/execucoes" / Path(tarefa["instancia"]).stem
            / f"{tarefa['config']}_seed{tarefa['seed']}.json")


def ler_linhas(destino: Path, plano: dict) -> list[dict]:
    """Confere os registros contra o plano e distingue avaliações válidas das incompletas."""
    esperados = {registro(destino, t).absolute() for t in tarefas(plano)}
    if set(listar_registros(destino / "outputs/execucoes")) - esperados:
        raise ValueError("Registros não previstos no plano de seleção.")
    linhas = []
    for item in tarefas(plano):
        path = registro(destino, item)
        if not registro_existe(path):
            continue
        r = ler_registro(path)
        ini = plano["iniciais"][Path(item["instancia"]).stem]
        if (r["seed_alns"] != item["seed"] or r["instancia_sha256"] != ini["instancia_sha256"]
                or r["construcao"]["arquivo_sha256"] != ini["sha256"]
                or r["construcao"]["seed"] != 42
                or r["parametros_alns"] != plano["parametros_efetivos"][item["config"]]):
            raise ValueError(f"Registro diverge do plano: {path}")
        valido = (r["execucao_status"] == "concluida" and r["orcamento"]["orcamento_completo"]
                  and r["orcamento"]["iteracoes_executadas"] == plano["protocolo"]["iters"]
                  and r["depois"]["avaliacao"]["hard_ok"]
                  and r["depois"]["solucao"]["nao_alocadas"] == 0)
        linhas.append({**item, "valido": bool(valido),
                       "hard_ok": r["depois"]["avaliacao"]["hard_ok"],
                       "fo": r["depois"]["avaliacao"]["objetivo"],
                       "componentes": r["depois"]["avaliacao"]["soft_custos"],
                       "tempo_s": r["tempos_s"]["alns"],
                       "aulas_alteradas": r["comparacao"]["aulas_alteradas"]})
    return linhas


def resumir(destino: Path) -> dict:
    """Atualiza os resumos da seleção e, quando previsto, agrega o bloco anterior validado."""
    plano = ler_plano(destino)
    linhas = ler_linhas(destino, plano)
    resumo = resumir_linhas(linhas, list(plano["configuracoes"]), plano["instancias"],
                           plano["sementes_alns"])
    if "anterior" in plano:
        anterior = caminho_output(plano["anterior"]["pasta"], raiz=raiz_dados())
        if sha256_arquivo(anterior / "plano.json") != plano["anterior"]["plano_sha256"]:
            raise ValueError("Plano do primeiro bloco alterado.")
        p1 = ler_plano(anterior)
        resumo["acumulado"] = resumir_linhas(
            ler_linhas(anterior, p1) + linhas, list(plano["configuracoes"]), plano["instancias"],
            p1["sementes_alns"] + plano["sementes_alns"])
    resumo["plano_sha256"] = sha256_arquivo(destino / "plano.json")
    gravar(destino / "resumo.json", resumo)
    return resumo


def segundo_bloco(anterior: Path, nome: str, *, pergunta_estabilidade: str = "") -> Path:
    """Prepara sementes de reserva somente para uma pergunta explícita de estabilidade."""
    if len(pergunta_estabilidade.strip()) < 20:
        raise ValueError("Segundo bloco exige pergunta concreta de estabilidade predeclarada.")
    plano, _ = validar_plano(anterior)
    if plano["bloco"] != 1 or not resumir(anterior)["completo"]:
        raise ValueError("Segundo bloco exige primeiro bloco completo e válido.")
    novo = copy.deepcopy(plano)
    novo.update(bloco=2, pergunta_estabilidade=pergunta_estabilidade.strip(),
                sementes_alns=plano["sementes_reserva"], sementes_reserva=[],
                anterior={"pasta": anterior.relative_to(raiz_dados()).as_posix(),
                          "plano_sha256": sha256_arquivo(anterior / "plano.json")})
    return preparar(novo, nome, plano["parallel"])


def congelar(destino: Path, saida: Path) -> dict:
    """Escolhe pelo posto médio declarado; não interpreta bootstrap como superioridade."""
    plano, fontes = validar_plano(destino)
    if conferir_worker(plano, fontes) != plano["parametros_efetivos"]:
        raise ValueError("Parâmetros efetivos divergem do solver histórico")
    linhas = ler_linhas(destino, plano)
    sementes = list(plano["sementes_alns"])
    if "anterior" in plano:
        anterior = caminho_output(plano["anterior"]["pasta"], raiz=raiz_dados())
        if sha256_arquivo(anterior / "plano.json") != plano["anterior"]["plano_sha256"]:
            raise ValueError("Plano do primeiro bloco alterado")
        p1 = ler_plano(anterior)
        if p1["configuracoes"] != plano["configuracoes"]:
            raise ValueError("Configurações diferem entre blocos")
        linhas = ler_linhas(anterior, p1) + linhas
        sementes = p1["sementes_alns"] + sementes
    if len(sementes) < 2:
        raise ValueError("Escolha estocástica exige várias sementes")
    resumo = resumir_linhas(
        linhas, list(plano["configuracoes"]), plano["instancias"], sementes,
    )
    if not resumo["completo"]:
        raise ValueError("Seleção incompleta ou com execução inválida")
    ranking = resumo["ranking"]
    if len(ranking) > 1 and ranking[0]["rank_medio"] == ranking[1]["rank_medio"]:
        raise ValueError("Empate no critério principal: nenhuma escolha automática")
    escolhido = ranking[0]["config"]
    objeto = {
        "versao": 1, "tipo": "configuracao_selecionada_ufes",
        "configuracao": escolhido, "criterio": plano["criterio"]["principal"],
        "posto_medio": ranking[0]["rank_medio"],
        "plano": destino.relative_to(raiz_dados()).as_posix(),
        "plano_sha256": sha256_arquivo(destino / "plano.json"),
        "codigo_solver": plano["codigo"], "sementes_alns": sementes,
        "instancias": plano["instancias"], "protocolo": plano["protocolo"],
        "parametros": plano["parametros_efetivos"][escolhido],
        "alcance": "Escolha no treino para 740 iterações; não valida o regime por tempo.",
        "superioridade_estatistica_demonstrada": False,
    }
    if saida.exists():
        if ler(saida) != objeto:
            raise FileExistsError("Configuração congelada diferente; não sobrescrever")
    else:
        gravar(saida, objeto)
    return objeto


def executar(destino: Path) -> int:
    """Executa tarefas pendentes sem descartar ou sobrescrever registros incompletos ou
    infactíveis.
    """
    plano, fontes = validar_plano(destino)
    if plano["bloco"] > 1 and len(plano.get("pergunta_estabilidade", "").strip()) < 20:
        raise ValueError("Bloco adicional exige pergunta concreta de estabilidade no plano.")
    existentes = ler_linhas(destino, plano)
    if any(not r["valido"] for r in existentes):
        raise ValueError("Há registros incompletos/infactíveis preservados. Investigue antes "
                         "de continuar; eles não serão sobrescritos nem excluídos da seleção.")
    prontas = {tarefa_id(t) for t in existentes}
    pendentes = [t for t in tarefas(plano) if tarefa_id(t) not in prontas]
    if not pendentes:
        resumir(destino)
        print("Todas as avaliações já estão concluídas; nenhuma foi repetida.")
        return 0
    fisicas = iniciais_fisicas(plano)
    lock = destino / "em_uso.lock"
    with lock.open("x", encoding="utf-8") as arquivo:
        json.dump({"pid": os.getpid(), "host": platform.node()}, arquivo)
    parar = threading.Event()

    def chamar(item: dict) -> tuple[dict, int, str]:
        """Lança o worker histórico e coleta seu diagnóstico, propagando interrupções."""
        if parar.is_set():
            return item, -1, "Cancelada antes de iniciar."
        carga = {"modo": "executar", "plano": plano, "fontes": str(fontes),
                 "iniciais_fisicas": fisicas, "destino": str(destino), "item": item}
        with subprocess.Popen(
            [sys.executable, "-s", "-B", str(WORKER)], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
            cwd=raiz_dados(), env=ambiente_worker(plano)) as proc:
            entrada = json.dumps(carga)
            while True:
                try:
                    saida, _ = proc.communicate(input=entrada, timeout=1)
                    return item, proc.returncode, saida[-16000:]
                except subprocess.TimeoutExpired:
                    entrada = None
                    if parar.is_set():
                        proc.terminate()
                        try:
                            saida, _ = proc.communicate(timeout=10)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            saida, _ = proc.communicate()
                        return item, -1, saida[-16000:]

    try:
        if ler(destino / "estado.json")["estado"] == "parcial":
            reabrir_campanha(raiz_dados(), destino)
        print(f"Executando {len(pendentes)} pendentes; {len(prontas)} já concluídas.", flush=True)
        pool = ThreadPoolExecutor(max_workers=plano["parallel"])
        futuros = []
        try:
            futuros = [pool.submit(chamar, t) for t in pendentes]
            for n, futuro in enumerate(as_completed(futuros), 1):
                item, rc, log = futuro.result()
                if rc:
                    with (destino / "falhas.log").open("a", encoding="utf-8") as arquivo:
                        arquivo.write(f"\n{tarefa_id(item)} rc={rc}\n{log}\n")
                print(f"{n}/{len(pendentes)} {tarefa_id(item)} rc={rc}", flush=True)
        finally:
            parar.set()
            for futuro in futuros:
                futuro.cancel()
            pool.shutdown(wait=True, cancel_futures=True)
    finally:
        try:
            resumo = resumir(destino)
            for r in resumo["execucoes"]:
                registrar_tarefa(destino, tarefa_id(r), valido=r["valido"],
                                 factivel=r["hard_ok"], fo=r["fo"], tempo_s=r["tempo_s"])
            # Encerramento exige ausência de execução ativa; todos os workers já terminaram.
            lock.unlink()
            encerrar_campanha(raiz_dados(), destino)
        finally:
            lock.unlink(missing_ok=True)
    print(f"Válidas: {resumo['validas']}/{resumo['previstas']}; completo={resumo['completo']}")
    return 0 if resumo["completo"] else 1
