"""Coleta descritiva da configuração BRKGA congelada nas seis instâncias pendentes."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo
from timetable.experiments.chaves_brkga import ambiente_execucao, auditar_sementes
from timetable.experiments.comparacao import campanha
from timetable.experiments.comparacao.analise import estatisticas, salvar_csv
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.protocolo import caminho, identidade, validar_plano
from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.revisoes import identificar, raiz_dados
from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.brkga.compilar_api import conferir_binario

CONFIG = "config/ufes/brkga_pos_irace.json"
ETAPAS = ("conferir", "preparar", "executar", "completo", "status", "resumir")


def carregar(raiz: Path, perfil: str = "180s") -> dict:
    if perfil not in {"180s", "10min"}:
        raise ValueError("Perfil deve ser 180s ou 10min")
    c = campanha.ler(raiz / CONFIG)
    if perfil == "10min":
        c.update(copy.deepcopy(c["perfil_10min"]))
    c["perfil_execucao"] = perfil
    sementes = [2026123201, 2026123202] if perfil == "10min" else [2026123101, 2026123102]
    tempo = 40 if perfil == "10min" else 180
    origem = campanha.ler(caminho(raiz, c["origem"]["arquivo"]))["brkga"]
    numero = c["origem"]["configuracao_irace"]
    selecionada = {"id": f"cfg{numero}", "parametros": origem["configuracoes"][str(numero)]}
    if (origem["manifesto_sha256"] != c["origem"]["manifesto_sha256"]
            or origem["elites_irace"][0] != numero or c["configuracao"] != selecionada):
        raise ValueError("Configuração diverge da primeira elite selecionada pelo irace")
    base = modelo("ufes", "brkga")
    if (c["instancias"] != base["particoes"]["avaliacao_final"]
            or set(c["entradas"]) != set(c["instancias"])
            or c["sementes"] != sementes
            or c["tempo_total_s"] != tempo or c["parallel"] != 1
            or c["maquina"] != "Brisingr"):
        raise ValueError(f"Perfil exige seis instâncias, duas sementes, {tempo} s e Brisingr")
    for n in c["instancias"]:
        e = c["entradas"][n]
        if (e["arquivo"] != base["entradas"][n]["arquivo"]
                or sha256_arquivo(caminho(raiz, e["arquivo"])) != c["instancias_sha256"][n]):
            raise ValueError(f"Instância alterada: {n}")
    if sha256_arquivo(raiz / "config/ufes/pesos_soft.toml") != c["pesos_sha256"]:
        raise ValueError("Pesos alterados")
    return c


def pastas(raiz: Path, c: dict) -> Path:
    return caminho(raiz, f"outputs/ufes/brkga/campanhas/{c['nome']}")


def plano_base(raiz: Path, c: dict) -> dict:
    p = modelo("ufes", "brkga")
    p.update(nome=c["nome"], etapa="execucao_congelada", parallel=1,
             tempo_total_s=c["tempo_total_s"], perfil_execucao=c["perfil_execucao"],
             instancias=c["instancias"], sementes=c["sementes"],
             configuracoes=[copy.deepcopy(c["configuracao"])],
             motor_brkga="api_cpp", genes_por_aula=2, espaco_parametros="brkga_api_ufes",
             configuracao_congelada=CONFIG, independencia_teste="nao_declarada",
             maquina_perfil=c["maquina"], origem_irace=copy.deepcopy(c["origem"]),
             referencias_origem=copy.deepcopy(c["referencias_origem"]),
             notas=["Descrição de cfg3 congelada; não seleciona parâmetros nas seis instâncias.",
                    "Referências fornecem apenas fixações, sem indivíduos iniciais ou busca local."])
    p["entradas"].update(copy.deepcopy(c["entradas"]))
    p["fontes_auxiliares_sha256"] = {
        rel: sha256_arquivo(caminho(raiz, rel)) for rel in (CONFIG, c["origem"]["arquivo"])
    }
    return p


def conferir_plano_congelado(p: dict, raiz: Path) -> None:
    esperado = plano_base(raiz, carregar(raiz, p.get("perfil_execucao", "180s")))
    # A compilação local é conferida separadamente pelo executor canônico.
    if {k: v for k, v in p.items() if k != "compilacao_api"} != esperado:
        raise ValueError("Plano diverge do BRKGA congelado")


def conferir(raiz: Path, c: dict) -> dict:
    ambiente_execucao(c)
    identificar(raiz)
    p = plano_base(raiz, c)
    p["compilacao_api"] = conferir_binario()[1]
    validar_plano(p, raiz, preservado=True)
    for n in c["instancias"]:
        e = c["entradas"][n]
        carregar_inicial(caminho(raiz, e["inicial"]), caminho(raiz, e["arquivo"]),
                         montar_contexto(caminho(raiz, e["arquivo"])),
                         seed_esperada=e["seed_construcao"],
                         sha256_esperado=e["inicial_sha256"], manifesto_obrigatorio=True)
    pasta = pastas(raiz, c)
    auditoria = auditar_sementes(raiz, c["sementes"], excluir=pasta)
    if auditoria["conflitos"] or auditoria["erros"]:
        raise ValueError(f"Auditoria das sementes requer resolução: {auditoria}")
    if (pasta / "manifesto.json").exists():
        m = campanha.conferir(pasta)
        if m["plano"] != p:
            raise ValueError("Campanha existente diverge do plano; não sobrescrever")
    return {"maquina": c["maquina"], "configuracao": c["configuracao"],
            "instancias": c["instancias"], "sementes": c["sementes"], "execucoes": 12,
            "perfil": c["perfil_execucao"],
            "tempo_total_por_execucao_s": c["tempo_total_s"],
            "minutos_nominais": 12 * c["tempo_total_s"] / 60,
            "saida": str(pasta), "buscas_executadas": 0}


def preparar(raiz: Path, c: dict, pasta: Path) -> dict:
    if (pasta / "manifesto.json").exists():
        m = campanha.conferir(pasta)
        conferir_plano_congelado(m["plano"], raiz)
        return m
    auditoria = auditar_sementes(raiz, c["sementes"], excluir=pasta)
    if auditoria["conflitos"] or auditoria["erros"]:
        raise ValueError(f"Auditoria das sementes requer resolução: {auditoria}")
    p = plano_base(raiz, c)
    p["compilacao_api"] = conferir_binario()[1]
    campanha.gravar(pasta / "preparacao/auditoria_sementes.json", auditoria)
    return campanha.preparar(p, pasta)


def status(pasta: Path) -> dict:
    if not (pasta / "manifesto.json").exists():
        return {"etapa": "nao_iniciada", "previstas": 12, "concluidas": 0}
    m = campanha.ler(pasta / "manifesto.json")
    if identidade({k: v for k, v in m.items() if k != "sha256"}) != m["sha256"]:
        raise ValueError("Manifesto alterado")
    completas = sum(campanha.resultado_tarefa(pasta, t, m["sha256"]) is not None
                    for t in m["tarefas"])
    return {"concluidas": completas, "previstas": len(m["tarefas"]),
            "pendentes": len(m["tarefas"]) - completas, "pasta": str(pasta)}


def resumir(pasta: Path) -> dict:
    m, linhas = campanha.resultados(pasta)
    grupos = []
    for n in m["plano"]["instancias"]:
        rs = [r for r in linhas if r["tarefa"]["instancia"] == n]
        validos = [r["observacao"]["fo"] for r in rs if r["observacao"]["factivel"]]
        grupos.append({"instancia": n, "execucoes": len(rs), "factiveis": len(validos),
                       **estatisticas(validos)})
    resumo = {"manifesto_sha256": m["sha256"], "grupos": grupos,
              "perfil": m["plano"]["perfil_execucao"],
              "tempo_total_por_execucao_s": m["plano"]["tempo_total_s"],
              "uso": "Descrição da configuração congelada, sem seleção de parâmetros",
              "independencia_teste": "nao_declarada"}
    campanha.gravar(pasta / "resumo.json", resumo)
    salvar_csv(pasta / "resumo.csv", grupos)
    return resumo


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=ETAPAS, default="conferir", nargs="?")
    ap.add_argument("--perfil", choices=["180s", "10min"], default="180s")
    ap.add_argument("--maquina-ociosa", action="store_true")
    args = ap.parse_args()
    raiz = raiz_dados().resolve()
    c = carregar(raiz, args.perfil)
    pasta = pastas(raiz, c)
    if args.etapa in {"status", "resumir"}:
        resultado = status(pasta) if args.etapa == "status" else resumir(pasta)
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return
    print(json.dumps(conferir(raiz, c), ensure_ascii=False, indent=2), flush=True)
    if args.etapa == "conferir":
        return
    if not args.maquina_ociosa:
        ap.error("Declare --maquina-ociosa após encerrar outras cargas nesta máquina")
    with travar_diretorio(pasta / "fluxo"):
        if args.etapa in {"preparar", "completo"}:
            preparar(raiz, c, pasta)
        if args.etapa in {"executar", "completo"}:
            campanha.executar_plano(pasta)
            print(json.dumps(resumir(pasta), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
