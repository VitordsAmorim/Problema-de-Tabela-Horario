"""Configurações de treino congeladas e sementes da comparação temporal na VIX."""

from __future__ import annotations

import json
from pathlib import Path

from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao.adaptadores import parametros
from timetable.experiments.comparacao.exposicao import protocolo_ufes
from timetable.experiments.comparacao.protocolo import assinatura_lock, caminho, identidade
from timetable.experiments.registros import ler_registro, listar_registros

PERFIL = "config/ufes/comparacao_vix_24h.json"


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


def auditar_sementes(raiz: Path, perfil: dict, *, problema: str = "ufes") -> dict:
    """Audita as duas buscas no acervo disponível, inclusive tarefas irace e planos."""
    raiz = raiz.resolve()
    reservadas = set(perfil["sementes"])
    if problema not in {"ufes", "itc"}:
        raise ValueError("A auditoria exige o acervo UFES ou ITC")
    configs = "config/ufes" if problema == "ufes" else "config/itc2007/cb_ctt"
    arquivos = set((raiz / configs).glob("*.json")) - {raiz / PERFIL}
    registros: list[Path] = []
    for metodo in ("alns", "brkga"):
        atual = raiz / "outputs" / problema / metodo
        propria = atual / "campanhas" / perfil["nome"]
        for base in (atual, raiz / "outputs/acervo" / problema / "legacy" / metodo):
            if not base.is_dir():
                continue
            for nome in ("manifesto.json", "plano.json", "conclusao.json"):
                arquivos.update(arq for arq in base.rglob(nome) if not arq.is_relative_to(propria))
            registros.extend(r for r in listar_registros(base) if not r.is_relative_to(propria))
    registros_com_recibo: set[Path] = set()
    for arquivo in sorted(arquivos):
        meta = json.loads(arquivo.read_bytes())
        conflito = reservadas & _sementes_declaradas(meta)
        if conflito:
            raise ValueError(f"Sementes já usadas ou reservadas em {arquivo}: {sorted(conflito)}")
        if arquivo.name == "conclusao.json":
            tarefa = meta.get("pedido", meta).get("tarefa", {})
            if type(tarefa.get("seed")) is int:
                relativo = meta.get("registro") or (
                    f"resultados/{tarefa['instancia']}/{tarefa['id']}.json"
                )
                path = caminho(arquivo.parent, relativo.replace("\\", "/"))
                if path.stem == tarefa["id"]:
                    registros_com_recibo.add(path)
    for registro in registros:
        # O recibo da tentativa contém a semente da execução e o hash do registro.
        # Sua leitura evita carregar milhares de grades para consultar um inteiro.
        if registro in registros_com_recibo:
            continue
        r = ler_registro(registro)
        conflito = reservadas.intersection((r.get("seed_alns"), r.get("seed_brkga")))
        if conflito:
            raise ValueError(f"Semente já usada em {registro}: {sorted(conflito)}")
    return {"arquivos": len(arquivos), "registros": len(registros),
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
