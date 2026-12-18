"""Configurações de treino congeladas e sementes da comparação temporal na VIX."""

from __future__ import annotations

import csv
import json
import tomllib
from pathlib import Path

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao.adaptadores import parametros
from timetable.experiments.comparacao.exposicao import protocolo_ufes
from timetable.experiments.comparacao.protocolo import assinatura_lock, caminho, identidade
from timetable.experiments.registros import ler_semente_busca, listar_registros

PERFIL = "config/ufes/comparacao_vix_24h.json"
PERFIL_HORIZONTES = "config/ufes/iccsa_horizontes.json"


def carregar_perfil(raiz: Path) -> dict:
    """Carrega fontes versionadas e confere os bytes das entradas antes de qualquer busca."""
    p = json.loads((raiz / PERFIL).read_bytes())
    sementes = p["sementes"]
    if (p["versao"] != 1 or p["nome"] != "comparacao_alns_brkga_vix_24h"
            or p["maquina"] != "VIXNBK235659" or p["tempo_total_s"] != 180
            or p["parallel"] != 1 or len(sementes) != 20 or len(set(sementes)) != 20
            or any(type(s) is not int or not 0 < s < 2**32 for s in sementes)):
        raise ValueError("O perfil VIX exige 20 sementes uint32 distintas e 180 s sequenciais")
    if assinatura_lock(raiz / "requirements-lock.txt") != p["lock_sha256_lf"]:
        raise ValueError("Lock das dependências diverge do perfil VIX")
    if (p["auditoria_previa"]["sementes_sha256"] != identidade(sementes)
            or p["auditoria_previa"]["colisoes"] != 0):
        raise ValueError("As sementes do perfil divergem da auditoria prévia dos acervos")

    fontes = {}
    for metodo, origem in p["origens"].items():
        arquivo = caminho(raiz, origem["arquivo"])
        if assinatura_lock(arquivo) != origem["sha256_lf"]:
            raise ValueError(f"Ficha versionada da configuração {metodo} diverge: {arquivo}")
        fontes[metodo] = json.loads(arquivo.read_bytes())
        if fontes[metodo]["configuracao"]["id"] != origem["id"]:
            raise ValueError(f"Configuração selecionada divergente: {metodo}")
    alns, brkga = fontes["alns"], fontes["brkga"]
    if (brkga["motor_brkga"] != "api_cpp" or brkga["genes_por_aula"] != 1
            or brkga["maquina"] != p["maquina"]
            or brkga["tempo_total_s"] != p["origens"]["brkga"]["orcamento_sintonia_s"]):
        raise ValueError("A seleção BRKGA deve identificar a API de uma chave sintonizada na VIX")

    protocolo = protocolo_ufes(raiz)
    treino, reservadas = protocolo["treino"], protocolo["avaliacao_final"]
    if (len(treino) != 6 or len(reservadas) != 6 or len(set(treino + reservadas)) != 12
            or set(treino + reservadas) != set(alns["instancias_sha256"])):
        raise ValueError("A comparação exige as 12 instâncias congeladas nas duas partições")
    for nome, esperado in alns["instancias_sha256"].items():
        entrada = raiz / f"data/instances/ufes/{nome}.txt"
        if sha256_arquivo(entrada) != esperado:
            raise ValueError(f"Entrada diferente da coleta de referência: {nome}")
    for nome in reservadas:
        if protocolo["aprovacoes_ufes"][nome]["sha256"] != alns["instancias_sha256"][nome]:
            raise ValueError(f"Hash da aprovação da instância reservada divergente: {nome}")
    if sha256_arquivo(raiz / "config/ufes/pesos_soft.toml") != alns["pesos_sha256"]:
        raise ValueError("Pesos UFES diferentes da coleta de referência")
    p.update(configuracoes={metodo: fonte["configuracao"] for metodo, fonte in fontes.items()},
             horizonte_resfriamento_iteracoes=alns["horizonte_resfriamento_iteracoes"],
             particoes={"treino": treino, "validacao": [], "avaliacao_final": reservadas,
                        "descritivo": []},
             instancias_sha256=alns["instancias_sha256"], pesos_sha256=alns["pesos_sha256"])
    return p


def _sementes_declaradas(valor: object) -> set[int]:
    """Extrai apenas campos de semente de manifestos, recibos e configurações."""
    usadas: set[int] = set()
    if isinstance(valor, dict):
        for chave, campo in valor.items():
            if {"seed", "seeds", "semente", "sementes"}.intersection(chave.lower().split("_")):
                candidatas = campo if isinstance(campo, list) else [campo]
                usadas.update(s for s in candidatas if type(s) is int)
            if isinstance(campo, (dict, list)):
                usadas.update(_sementes_declaradas(campo))
    elif isinstance(valor, list):
        for item in valor:
            if isinstance(item, (dict, list)):
                usadas.update(_sementes_declaradas(item))
    return usadas


def _auditar_csv_irace(arquivo: Path, reservadas: set[int]) -> int:
    with arquivo.open(encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f, strict=True)
        try:
            campos = leitor.fieldnames or []
            if campos != ["seed"] and sorted(campos) != ["instanceID", "seed"]:
                raise ValueError("Cabeçalho de sementes do irace inválido")
            linhas = 0
            for row in leitor:
                seed = int(row["seed"])
                if (None in row or not 0 <= seed < 2**32
                        or ("instanceID" in campos and int(row["instanceID"]) < 1)):
                    raise ValueError("Linha inválida")
                if seed in reservadas:
                    raise ValueError(f"Semente já sorteada pelo irace: {seed}")
                linhas += 1
        except (TypeError, ValueError, csv.Error) as erro:
            raise ValueError(f"{arquivo}, linha {leitor.line_num}: {erro}") from erro
        if not linhas:
            raise ValueError(f"CSV de sementes do irace sem linhas de dados: {arquivo}")
        return linhas


def auditar_sementes(
    raiz: Path, perfil: dict, *, problema: str = "ufes", excluir_propria: bool = True,
) -> dict:
    """Audita as duas buscas no acervo disponível, inclusive tarefas irace e planos."""
    raiz = raiz.resolve()
    reservadas = set(perfil["sementes"])
    if problema not in {"ufes", "itc"}:
        raise ValueError("A auditoria exige o acervo UFES ou ITC")
    configs = "config/ufes" if problema == "ufes" else "config/itc2007/cb_ctt"
    arquivos = {p for p in (raiz / configs).rglob("*") if p.suffix in {".json", ".toml"}}
    if problema == "itc" and perfil["nome"] == "iccsa2027_itc_vix_78s_brkga_uma_chave_rcl3":
        reserva = raiz / configs / "iccsa_comp05.json"
        decisao = json.loads(reserva.read_bytes())
        if (decisao["nome"] == perfil["nome"]
                and perfil["sementes"] == decisao["seeds_irace"] + decisao["sementes_selecao"]):
            arquivos.discard(reserva)
    if excluir_propria and perfil["nome"] == "comparacao_alns_brkga_vix_24h":
        arquivos.discard(raiz / PERFIL)
    if excluir_propria and perfil["nome"] == "horizontes_iccsa_vix":
        proprio = raiz / PERFIL_HORIZONTES
        if json.loads(proprio.read_bytes()) == perfil:
            arquivos.discard(proprio)
    if perfil["nome"] == "iccsa2027_itc_vix_78s":
        propria_reserva = raiz / configs / ("itc.json" if problema == "itc" else
                                            "iccsa_avaliacao.json")
        decisao = json.loads(propria_reserva.read_bytes())
        previstas = (decisao["sementes_selecao"] + decisao["sementes_final"] +
                     [s for rodada in decisao["seeds_irace"].values() for s in rodada]
                     if problema == "itc" else decisao["sementes"])
        if set(previstas) == reservadas:
            arquivos.discard(propria_reserva)
    csv_irace: set[Path] = set()
    registros: list[Path] = []
    for metodo in ("alns", "brkga"):
        atual = raiz / "outputs" / problema / metodo
        propria = atual / "campanhas" / perfil["nome"]
        for base in (atual, raiz / "outputs/acervo" / problema / "legacy" / metodo):
            if not base.is_dir():
                continue
            for nome in ("manifesto.json", "plano.json", "pedido.json", "conclusao.json",
                         "sementes.csv"):
                destino = csv_irace if nome == "sementes.csv" else arquivos
                destino.update(arq for arq in base.rglob(nome)
                               if not excluir_propria or not arq.is_relative_to(propria))
            registros.extend(r for r in listar_registros(base, estrito=True)
                             if not excluir_propria or not r.is_relative_to(propria))
    for arquivo in sorted(arquivos):
        if arquivo.suffix == ".toml":
            meta = tomllib.loads(arquivo.read_text(encoding="utf-8"))
        else:
            meta = json.loads(arquivo.read_bytes())
        conflito = reservadas & _sementes_declaradas(meta)
        if conflito:
            raise ValueError(f"Sementes já usadas ou reservadas em {arquivo}: {sorted(conflito)}")
    buscas = 0
    sorteios = sum(_auditar_csv_irace(arq, reservadas) for arq in sorted(csv_irace))
    for registro in registros:
        semente = ler_semente_busca(registro)
        if semente is None:
            continue
        buscas += 1
        if semente in reservadas:
            raise ValueError(f"Semente já usada em {registro}: {semente}")
    return {"arquivos": len(arquivos), "registros": len(registros), "registros_busca": buscas,
            "csv_irace": len(csv_irace), "linhas_csv_irace": sorteios,
            "sementes_sha256": identidade(perfil["sementes"]), "colisoes": 0,
            "escopo": f"Planos {problema.upper()} versionados e acervos ALNS/BRKGA presentes nesta raiz."}


def planos_metodos(raiz: Path, perfil: dict, entradas: dict, compilacao: dict) -> dict:
    """Dois métodos, as mesmas referências com custo local e a mesma matriz."""
    particoes = perfil["particoes"]
    instancias = particoes["treino"] + particoes["avaliacao_final"]
    if set(entradas) != set(instancias):
        raise ValueError("As 12 referências comuns devem estar preparadas")
    if (compilacao["api"]["commit"] != perfil["origens"]["brkga"]["api_commit"]
            or compilacao["threads"] != 1 or compilacao["populacoes"] != 1):
        raise ValueError("API BRKGA incompatível com o perfil VIX de uma população e uma thread")
    planos = {}
    for metodo, cfg in perfil["configuracoes"].items():
        origem = perfil["origens"][metodo]
        fontes = {n: sha256_arquivo(caminho(raiz, n)) for n in (PERFIL, origem["arquivo"])}
        plano = {
            "nome": perfil["nome"], "problema": "ufes", "etapa": "coleta_comparativa",
            "metodo": metodo, "tempo_total_s": perfil["tempo_total_s"],
            "parallel": perfil["parallel"], "maquina_perfil": perfil["maquina"],
            "sementes": perfil["sementes"], "particoes": particoes, "instancias": instancias,
            "entradas": entradas, "configuracoes": [cfg], "origem": origem,
            "fontes_auxiliares_sha256": fontes,
            "pesos_sha256": perfil["pesos_sha256"],
            "instancias_sha256": perfil["instancias_sha256"],
            "independencia_teste": "nao_declarada", "exposicao_sintonia_alns": ["ALG_20252"],
        }
        if metodo == "alns":
            plano["espaco_parametros"] = "alns_ufes_11"
            plano["horizonte_resfriamento_iteracoes"] = perfil["horizonte_resfriamento_iteracoes"]
        else:
            plano.update(motor_brkga="api_cpp", genes_por_aula=1, compilacao_api=compilacao,
                         espaco_parametros="brkga_api_ufes_uma_chave")
        parametros(plano, cfg)
        planos[metodo] = plano
    return planos
