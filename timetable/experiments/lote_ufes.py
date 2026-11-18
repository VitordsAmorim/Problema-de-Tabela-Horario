"""Lote UFES: 20 sementes, 180 segundos por execução e horizonte térmico de 740."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
from pathlib import Path

from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo
from timetable.experiments.catalogo import (
    encerrar_campanha,
    registrar_campanha,
    registrar_tarefa,
)
from timetable.experiments.comparacao.exposicao import protocolo_ufes
from timetable.experiments.comparacao.protocolo import ambiente, nome_seguro
from timetable.experiments.diagnostico_alns import parametros_controle
from timetable.experiments.iniciais import resolver_inicial
from timetable.experiments.persistencia import (
    escrever_atomico,
    serializar_json,
    sha256_bytes,
    travar_diretorio,
)
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.experiments.revisoes import codigo_em_execucao, raiz_dados, relancar
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.experiments.selecao_resumo import estatisticas
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos
from timetable.utils.config_snapshot import _ambiente as snapshot_ambiente

RAIZ = Path(__file__).resolve().parents[2]
SEMENTES = list(range(20261201, 20261221))
CONFIGURACAO = "config/ufes/alns_selecionado.json"
TEMPO_BUSCA_S = 180.0
PRODUCAO = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos"
COMPLEMENTARES = (
    "outputs/ufes/solucoes_construtivas/campanhas/iniciais_brkga_20260922/construtivos"
)
LIMITES = [
    "Treino e teste permanecem separados; não há nova seleção de parâmetros neste lote.",
    "180 s de busca, sem limite de iterações ou estagnação, com resfriamento de 740.",
    "A configuração foi selecionada por iterações; este lote não é sintonia temporal.",
    "Tempo do histórico é busca ALNS; exclui carga, construção e persistência.",
    "Sementes distintas da seleção; ineditismo em outras máquinas exige auditoria externa.",
]


def gravar(path: Path, valor: object) -> None:
    """Publica metadados JSON por escrita atômica."""
    escrever_atomico(path, serializar_json(valor))


def ler(path: Path) -> dict:
    """Carrega os metadados persistidos do lote."""
    return json.loads(path.read_bytes())


def preparar_parametros(base: dict, fo: float) -> tuple[dict, dict]:
    """Congela taxa e piso originais, sem mudar o motor nem seus sorteios."""
    if (base.get("iters") != 740 or base.get("resfriamento_modo") != "geometrico"
            or base.get("reheat_ativo") or base.get("destroy_limit_decrescente")):
        raise ValueError("O lote exige o perfil selecionado geométrico de 740 iterações")
    p, cronograma = parametros_controle(
        base, {"alteracoes": {}, "iters": 740, "horizonte_termico": 740}, fo,
    )
    # iters preserva apenas a referência térmica; o modo tempo não o usa como limite.
    p.update(tempo_max_s=TEMPO_BUSCA_S, max_iters_sem_melhoria=None)
    return p, cronograma


def conferir_sementes(sementes: list[int], selecionada: dict) -> None:
    """Exige vinte sementes positivas distintas e inéditas em relação à seleção."""
    if (len(sementes) != 20 or len(set(sementes)) != 20
            or any(type(s) is not int or s <= 0 for s in sementes)):
        raise ValueError("Informe exatamente 20 sementes inteiras, positivas e distintas")
    if set(sementes) & set(selecionada["sementes_alns"]):
        raise ValueError("Não reutilizar sementes da seleção")


def conferir_ambiente() -> dict:
    """Exige Python e .venv do projeto e registra as dependências efetivas."""
    atual = ambiente()
    venvs = {(RAIZ / ".venv").resolve(), (raiz_dados() / ".venv").resolve()}
    if (atual["python"] != "3.11.9" or atual["pythonhashseed"] != "0"
            or Path(sys.prefix).resolve() not in venvs):
        raise ValueError("Use a .venv Python 3.11.9 com PYTHONHASHSEED=0")
    atual["dependencias"] = snapshot_ambiente(RAIZ)["dependencias"]
    return atual


def plano_lote(raiz: Path, sementes: list[int], dir_iniciais: Path | None = None) -> dict:
    """Conferência somente leitura; não cria iniciais, campanha ou derivados."""
    cfg = ler(raiz / CONFIGURACAO)
    if cfg.get("tipo") != "configuracao_selecionada_ufes":
        raise ValueError("Configuração selecionada UFES não identificada")
    conferir_sementes(sementes, cfg)
    protocolo = protocolo_ufes(raiz)
    hashes = {}

    def identificar(path: Path) -> str:
        """Registra o hash da entrada e devolve seu caminho relativo ao repositório."""
        relativo = path.resolve().relative_to(raiz.resolve()).as_posix()
        hashes[relativo] = sha256_arquivo(path)
        return relativo

    for relativo in (CONFIGURACAO, "config/ufes/protocolo.toml", "config/ufes/pesos_soft.toml"):
        identificar(raiz / relativo)
    perfil = carregar_perfil_pesos(raiz / "config/ufes/pesos_soft.toml")
    instancias = {}
    for particao in ("treino", "avaliacao_final"):
        for nome in protocolo[particao]:
            arquivo = raiz / f"data/instances/ufes/{nome}.txt"
            identificar(arquivo)
            if particao == "avaliacao_final" and sha256_arquivo(arquivo) != (
                    protocolo["instancias"][nome]["sha256"]):
                raise ValueError(f"Entrada difere da aprovação por hash: {nome}")
            diretorio = dir_iniciais or Path(
                PRODUCAO if particao == "treino" else COMPLEMENTARES)
            inicial = raiz / diretorio / nome / "melhor.json"
            contexto = montar_contexto(arquivo, perfil_pesos=perfil)
            solucao, _ = carregar_inicial(
                inicial, arquivo, contexto, seed_esperada=42, manifesto_obrigatorio=True,
            )
            av = contexto.avaliador.avaliar(solucao)
            if not av.hard_ok or solucao.total_alocadas() != len(contexto.aulas):
                raise ValueError(f"Inicial deve ser completa e factível: {nome}")
            objeto = resolver_inicial(inicial)
            identificar(objeto)
            identificar(inicial.parent.parent / "manifesto.json")
            parametros, termico = preparar_parametros(cfg["parametros"], av.objetivo)
            instancias[nome] = {
                "particao": particao, "arquivo": arquivo.relative_to(raiz).as_posix(),
                "instancia_sha256": sha256_arquivo(arquivo),
                "inicial": inicial.resolve().relative_to(raiz.resolve()).as_posix(),
                "inicial_sha256": sha256_arquivo(objeto), "seed_construcao": 42,
                "fo_inicial": av.objetivo, "parametros": parametros,
                "cronograma_original": termico,
            }
    return {
        "versao": 2, "tipo": "lote_alns_ufes", "configuracao": cfg,
        "sementes": sementes, "criterio_parada": "tempo", "tempo_busca_s": TEMPO_BUSCA_S,
        "iteracoes": None, "horizonte_termico": 740,
        "instancias": instancias, "entradas_sha256": hashes,
        "ambiente": conferir_ambiente(), "limites": LIMITES,
    }


def tarefas(plano: dict) -> list[dict]:
    """Expande a matriz de instâncias e sementes, preservando a partição de cada entrada."""
    return [
        {"id": f"{nome}:s{seed}", "instancia": nome, "seed_alns": seed,
         "particao": ref["particao"]}
        for seed in plano["sementes"] for nome, ref in plano["instancias"].items()
    ]


def conferir_fontes(plano: dict, raiz: Path) -> None:
    """Confere se os arquivos ainda correspondem aos hashes congelados no plano."""
    for relativo, esperado in plano["entradas_sha256"].items():
        if sha256_arquivo(raiz / relativo) != esperado:
            raise ValueError(f"Entrada alterada: {relativo}")


def preparar(pasta: Path, plano: dict) -> None:
    """Cria o lote e seu catálogo em um destino novo, sem iniciar buscas."""
    if pasta.exists():
        raise FileExistsError("Campanha existente; use --executar para retomar")
    dados = serializar_json(plano)
    pasta.mkdir(parents=True, exist_ok=False)
    escrever_atomico(pasta / "plano.json", dados)
    escrever_atomico(pasta / "plano.sha256", sha256_bytes(dados).encode("ascii"))
    registrar_campanha(
        pasta, finalidade="desempenho", tarefas=tarefas(plano),
        metadados={"tipo": plano["tipo"], "limites": plano.get("limites", LIMITES)},
    )


def ler_plano(pasta: Path) -> dict:
    """Confere integridade, versão e orçamento do plano e recusa campanhas invalidadas."""
    if (pasta / "invalidacao.json").exists():
        raise ValueError("Campanha invalidada por alteração de fontes/ambiente durante execução")
    dados = (pasta / "plano.json").read_bytes()
    if sha256_bytes(dados) != (pasta / "plano.sha256").read_text().strip():
        raise ValueError("Plano congelado alterado")
    plano = json.loads(dados)
    if plano.get("tipo") != "lote_alns_ufes" or plano.get("versao") not in {1, 2}:
        raise ValueError("Plano de lote UFES incompatível")
    if plano["versao"] == 2:
        if (plano.get("criterio_parada") != "tempo"
                or plano.get("tempo_busca_s") != TEMPO_BUSCA_S
                or plano.get("iteracoes") is not None):
            raise ValueError("Plano temporal exige somente 180 s por execução")
        for ref in plano["instancias"].values():
            if (ref["parametros"]["tempo_max_s"] != TEMPO_BUSCA_S
                    or ref["parametros"]["max_iters_sem_melhoria"] is not None):
                raise ValueError("Parâmetros divergem do orçamento temporal do plano")
    return plano


def observacao(registro: dict, plano: dict) -> dict:
    """Valida identidade e histórico do resultado antes de extrair suas métricas."""
    nome = Path(registro["instancia"]).stem
    ref = plano["instancias"][nome]
    seed = registro["seed_alns"]
    if (seed not in plano["sementes"] or registro["instancia_sha256"] != ref["instancia_sha256"]
            or registro["construcao"]["arquivo_sha256"] != ref["inicial_sha256"]
            or registro["construcao"]["seed"] != ref["seed_construcao"]
            or registro["parametros_alns"] != ref["parametros"]):
        raise ValueError("Registro diverge da identidade congelada do lote")
    termico = registro["orcamento"]["cronograma_efetivo"]
    for campo in ("temperatura_inicial", "taxa_resfriamento", "temperatura_minima"):
        if termico[campo] != ref["cronograma_original"][campo]:
            raise ValueError(f"Resfriamento diverge do horizonte original: {campo}")
    historico = registro["alns"]["historico_fo"]
    if (len(historico) < 2 or historico[0]["tipo"] != "inicial"
            or historico[-1]["tipo"] != "final" or historico[0]["tempo_s"] != 0
            or historico[0]["objetivo"] != ref["fo_inicial"]):
        raise ValueError("Histórico sem início/fim compatíveis")
    for anterior, atual in zip(historico, historico[1:], strict=False):
        if (not math.isfinite(atual["tempo_s"]) or atual["tempo_s"] < anterior["tempo_s"]
                or atual["iteracao"] < anterior["iteracao"]
                or not math.isfinite(atual["objetivo"])
                or atual["objetivo"] > anterior["objetivo"]):
            raise ValueError("Histórico de FO/tempo inconsistente")
    if any(not e["hard_ok"] or e["nao_alocadas"] != 0 for e in historico):
        raise ValueError("Histórico contém solução incompleta ou não factível")
    avaliacao = registro["depois"]["avaliacao"]
    if historico[-1]["objetivo"] != avaliacao["objetivo"]:
        raise ValueError("FO final diverge do histórico")
    orcamento = registro["orcamento"]
    if plano.get("criterio_parada", "iteracoes") == "tempo":
        if (orcamento.get("criterio") != "tempo"
                or orcamento["teto_tempo_s"] != plano["tempo_busca_s"]):
            raise ValueError("Registro diverge do orçamento temporal do lote")
        terminou = orcamento["motivo_parada"] == "tempo"
    else:
        if orcamento.get("criterio", "iteracoes") != "iteracoes":
            raise ValueError("Registro temporal não pertence ao lote por iterações")
        terminou = orcamento["iteracoes_executadas"] == plano["iteracoes"]
    completa = (registro["execucao_status"] == "concluida"
                and orcamento["orcamento_completo"] and terminou)
    factivel = avaliacao["hard_ok"] and registro["depois"]["solucao"]["nao_alocadas"] == 0
    ultima = next((e for e in reversed(historico) if e["tipo"] == "melhoria"), historico[0])
    return {
        "instancia": nome, "particao": ref["particao"], "seed_alns": seed,
        "run_id": registro["run_id"], "completa": completa, "factivel": factivel,
        "fo_inicial": ref["fo_inicial"], "fo_final": avaliacao["objetivo"],
        "iteracoes": registro["orcamento"]["iteracoes_executadas"],
        "criterio_parada": plano.get("criterio_parada", "iteracoes"),
        "motivo_parada": orcamento["motivo_parada"],
        "tempo_historico_s": historico[-1]["tempo_s"],
        "tempo_alns_s": registro["tempos_s"]["alns"],
        "ultima_melhoria_s": ultima["tempo_s"], "ultima_melhoria_iteracao": ultima["iteracao"],
        "componentes": avaliacao["soft_custos"], "historico": historico,
    }


def carregar_observacoes(pasta: Path, plano: dict) -> list[dict]:
    """Lê os registros canônicos do lote e associa suas localizações às métricas validadas."""
    linhas = []
    for path in listar_registros(pasta / "resultados"):
        linha = observacao(ler_registro(path), plano)
        linha["registro"] = path.relative_to(pasta).as_posix()
        linhas.append(linha)
    return linhas


def concluidas(linhas: list[dict]) -> dict[tuple[str, int], dict]:
    """Indexa execuções completas e recusa duplicatas, sem escolher a melhor tentativa."""
    saida = {}
    for linha in linhas:
        chave = (linha["instancia"], linha["seed_alns"])
        if linha["completa"]:
            if chave in saida:
                raise ValueError("Execução concluída duplicada; não selecionar a melhor tentativa")
            saida[chave] = linha
    return saida


def csv_atomico(path: Path, linhas: list[dict]) -> None:
    """Publica uma tabela não vazia com BOM, evitando uma gravação parcial do CSV."""
    if not linhas:
        return
    texto = io.StringIO(newline="")
    escritor = csv.DictWriter(texto, fieldnames=list(linhas[0]))
    escritor.writeheader()
    escritor.writerows(linhas)
    escrever_atomico(path, texto.getvalue().encode("utf-8-sig"))


def exportar(pasta: Path, plano: dict, linhas: list[dict]) -> dict:
    """Resume cobertura, FO condicional à factibilidade, tempos e eventos das execuções."""
    completas = concluidas(linhas)
    grupos = []
    for nome, ref in plano["instancias"].items():
        rs = [r for (n, _), r in completas.items() if n == nome]
        validas = [r for r in rs if r["factivel"]]
        grupos.append({
            "instancia": nome, "particao": ref["particao"], "previstas": len(plano["sementes"]),
            "concluidas": len(rs), "factiveis": len(validas),
            "fo_condicional_factivel": estatisticas([r["fo_final"] for r in validas]),
            "tempo_alns_s": estatisticas([r["tempo_alns_s"] for r in rs]),
            "ultima_melhoria_s": estatisticas([r["ultima_melhoria_s"] for r in validas]),
        })
    resumo = {
        "plano_sha256": sha256_bytes(serializar_json(plano)), "limites": plano["limites"],
        "previstas": len(tarefas(plano)), "concluidas": len(completas),
        "completo": len(completas) == len(tarefas(plano)), "grupos": grupos,
    }
    gravar(pasta / "resumo.json", resumo)
    csv_atomico(pasta / "resumo.csv", [
        {**{k: v for k, v in g.items() if not isinstance(v, dict)},
         **{f"{campo}_{k}": v for campo in (
             "fo_condicional_factivel", "tempo_alns_s", "ultima_melhoria_s")
            for k, v in g[campo].items()}}
        for g in grupos
    ])
    execucoes, eventos = [], []
    for r in linhas:
        execucoes.append({
            **{k: v for k, v in r.items() if k not in {"componentes", "historico"}},
            **{f"fo_{k}": v for k, v in r["componentes"].items()},
        })
        for e in r["historico"]:
            eventos.append({
                **{k: r[k] for k in ("instancia", "particao", "seed_alns", "run_id", "completa")},
                **e,
            })
    csv_atomico(pasta / "execucoes.csv", execucoes)
    csv_atomico(pasta / "eventos_fo.csv", eventos)
    return resumo


def conferir_execucao(plano: dict, raiz: Path) -> None:
    """Exige a máquina, ambiente, revisão e entradas originais antes de retomar o lote."""
    if conferir_ambiente() != plano["ambiente"]:
        raise ValueError("Retomada exige a mesma máquina e ambiente do plano")
    if codigo_em_execucao(RAIZ) != plano["codigo"]:
        raise ValueError("Retomada exige a revisão original")
    conferir_fontes(plano, raiz)


def executar(pasta: Path, plano: dict, raiz: Path) -> dict:
    """Serializa a campanha e conserva tentativas parciais; retoma apenas tarefas pendentes."""
    with travar_diretorio(pasta):
        conferir_execucao(plano, raiz)
        linhas = carregar_observacoes(pasta, plano)
        prontas = concluidas(linhas)
        for tarefa in tarefas(plano):
            nome, seed = tarefa["instancia"], tarefa["seed_alns"]
            chave = (nome, seed)
            if chave in prontas:
                r = prontas[chave]
                anterior = ler(pasta / "estado.json")["tarefas"].get(tarefa["id"], {})
                registrar_tarefa(pasta, tarefa["id"], valido=True,
                                  factivel=r["factivel"], fo=r["fo_final"], run_id=r["run_id"],
                                  tentativas=anterior.get("tentativas", []))
                continue
            conferir_execucao(plano, raiz)
            ref = plano["instancias"][nome]
            estado = ler(pasta / "estado.json")["tarefas"].get(tarefa["id"], {})
            tentativas = list(estado.get("tentativas", []))
            for anterior in tentativas:
                if anterior["estado"] == "em_execucao":
                    anterior["estado"] = "interrompida_sem_conclusao"
            existentes = {r["run_id"] for r in linhas if r["instancia"] == nome}
            numero = len(tentativas) + 1
            while f"s{seed}_t{numero:03d}" in existentes:
                numero += 1
            run_id = f"s{seed}_t{numero:03d}"
            tentativa = {"run_id": run_id, "estado": "em_execucao"}
            tentativas.append(tentativa)
            registrar_tarefa(pasta, tarefa["id"], estado="em_execucao", valido=False,
                              tentativas=tentativas)
            try:
                r = run_instance(
                    caminho_instancia=raiz / ref["arquivo"], run_id=run_id,
                    args=argparse.Namespace(), raiz=RAIZ, seed_utilizada=seed,
                    construtivos_a_executar=[], config=ExperimentConfig(
                        criterio_parada=plano.get("criterio_parada", "iteracoes"),
                        parametros_alns=ref["parametros"],
                        solucao_inicial=str(raiz / ref["inicial"]),
                        inicial_sha256_esperado=ref["inicial_sha256"],
                        seed_construcao_esperada=ref["seed_construcao"],
                        manifesto_iniciais_obrigatorio=True,
                        diretorio_resultados=str(pasta / "resultados"),
                    ),
                )
                linha = observacao(r, plano)
                linha["registro"] = f"resultados/{nome}/{run_id}.json"
                linhas.append(linha)
                try:
                    conferir_execucao(plano, raiz)
                except Exception as exc:
                    gravar(pasta / "invalidacao.json", {"run_id": run_id, "motivo": str(exc)})
                    raise
                tentativa["estado"] = r["execucao_status"]
                registrar_tarefa(
                    pasta, tarefa["id"], estado=r["execucao_status"], valido=linha["completa"],
                    factivel=linha["factivel"], fo=linha["fo_final"], tentativas=tentativas,
                )
                exportar(pasta, plano, linhas)
            except BaseException as exc:
                tentativa.update(estado="falhou", erro=f"{type(exc).__name__}: {exc}")
                registrar_tarefa(pasta, tarefa["id"], estado="falhou", valido=False,
                                  motivo=str(exc), tentativas=tentativas)
                encerrar_campanha(raiz, pasta, mover=False, motivo=str(exc))
                raise
            if not linha["completa"]:
                motivo = "Execução parcial preservada; retome com --executar"
                encerrar_campanha(raiz, pasta, mover=False, motivo=motivo)
                raise InterruptedError(motivo)
            prontas[chave] = linha
        resumo = exportar(pasta, plano, linhas)
        encerrar_campanha(raiz, pasta, mover=False)
        return resumo


def main(argv: list[str] | None = None) -> None:
    """Coordena conferência, preparação, execução ou resumo sem misturar essas etapas."""
    ap = argparse.ArgumentParser(description=__doc__)
    modos = ap.add_mutually_exclusive_group(required=True)
    modos.add_argument("--conferir", action="store_true", help="Somente leitura, sem buscas")
    modos.add_argument("--preparar", metavar="NOME", help="Congela uma campanha nova, sem buscas")
    modos.add_argument("--executar", metavar="NOME", help="Executa ou retoma o plano congelado")
    modos.add_argument("--resumir", metavar="NOME", help="Reexporta CSV/JSON sem executar ALNS")
    ap.add_argument("--sementes", type=int, nargs="+", help="20 sementes; padrão 20261201–20261220")
    ap.add_argument("--dir-iniciais", type=Path, help="Conjunto explícito para todas as instâncias")
    args = ap.parse_args(argv)
    if (args.executar or args.resumir) and (args.sementes is not None or args.dir_iniciais):
        ap.error("Retomada e resumo usam as sementes e iniciais congeladas no plano")
    raiz = raiz_dados()
    nome = args.preparar or args.executar or args.resumir
    pasta = raiz / "outputs/ufes/alns/campanhas" / nome_seguro(nome) if nome else None
    if args.executar:
        plano = ler_plano(pasta)
    if args.preparar or args.executar:
        retorno = relancar(
            RAIZ, ["scripts/experimentos/executar_alns_ufes.py",
                   *(argv if argv is not None else sys.argv[1:])],
            preservar=True, codigo=plano["codigo"] if args.executar else None,
        )
        if retorno is not None:
            raise SystemExit(retorno)
    if args.conferir or args.preparar:
        plano = plano_lote(raiz, args.sementes if args.sementes is not None else SEMENTES,
                          args.dir_iniciais)
        print(f"{len(plano['instancias'])} instâncias × 20 sementes = {len(tarefas(plano))} "
              "execuções; 180 s por execução, sem limite de iterações; térmico de 740.")
        for n, ref in plano["instancias"].items():
            print(f"{n}: {ref['particao']}; inicial factível, FO {ref['fo_inicial']}")
        if args.conferir:
            try:
                codigo_em_execucao(RAIZ)
            except ValueError:
                print("Dados conferidos. Preparar campanha exige revisão Git limpa e commitada.")
            print("Nenhuma busca executada; nenhuma saída criada.")
        else:
            plano["codigo"] = codigo_em_execucao(RAIZ)
            preparar(pasta, plano)
            print(f"Plano congelado em {pasta}. Nenhuma busca executada.")
    elif args.executar:
        resumo = executar(pasta, plano, raiz)
        print(f"Concluídas: {resumo['concluidas']}/{resumo['previstas']}. Saída: {pasta}")
    else:
        with travar_diretorio(pasta):
            plano = ler_plano(pasta)
            conferir_fontes(plano, raiz)
            exportar(pasta, plano, carregar_observacoes(pasta, plano))
        print(f"Resumo e eventos exportados em {pasta}; nenhuma busca executada.")
