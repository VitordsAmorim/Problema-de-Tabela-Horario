"""Coletas descritivas da configuração BRKGA congelada, com perfis explícitos."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo
from timetable.experiments.chaves_brkga import ambiente_execucao, auditar_sementes
from timetable.experiments.comparacao import campanha
from timetable.experiments.comparacao.analise import estatisticas, salvar_csv
from timetable.experiments.comparacao.exposicao import TREINO_UFES_HISTORICO
from timetable.experiments.comparacao.protocolo import caminho, identidade, validar_plano
from timetable.experiments.persistencia import travar_diretorio
from timetable.experiments.revisoes import identificar, raiz_dados
from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.brkga.compilar_api import conferir_binario

CONFIG = "config/ufes/brkga_pos_irace.json"
PLANO_HISTORICO = "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_ufes_40s.json"
ETAPAS = ("conferir", "preparar", "executar", "completo", "status", "resumir")
PERFIS = ("180s", "10min", "ALG_20262_40s")


def plano_historico(raiz: Path) -> dict:
    """Lê o escopo preservado da coleta, sem aplicar as partições atuais."""
    fonte = campanha.ler(raiz / PLANO_HISTORICO)
    plano = fonte["plano"]
    if (fonte["tipo"] != "recorte_tabela_brkga_ufes" or fonte["versao"] != 1
            or plano["configuracao_congelada"] != CONFIG
            or plano["particoes"]["treino"] != list(TREINO_UFES_HISTORICO)
            or plano["etapa"] != "execucao_congelada"
            or plano["independencia_teste"] != "nao_declarada"):
        raise ValueError("Fonte diverge do escopo histórico BRKGA congelado")
    return copy.deepcopy(plano)


def carregar(raiz: Path, perfil: str = "180s") -> dict:
    if perfil not in PERFIS:
        raise ValueError(f"Perfil deve pertencer a {PERFIS}")
    c = campanha.ler(raiz / CONFIG)
    if perfil != "180s":
        c.update(copy.deepcopy(c[f"perfil_{perfil}"]))
    c["perfil_execucao"] = perfil
    sementes = {"180s": [2026123101, 2026123102], "10min": [2026123201, 2026123202],
                "ALG_20262_40s": [2026123301, 2026123302]}[perfil]
    tempo = 180 if perfil == "180s" else 40
    origem = campanha.ler(caminho(raiz, c["origem"]["arquivo"]))["brkga"]
    numero = c["origem"]["configuracao_irace"]
    selecionada = {"id": f"cfg{numero}", "parametros": origem["configuracoes"][str(numero)]}
    if (origem["manifesto_sha256"] != c["origem"]["manifesto_sha256"]
            or origem["elites_irace"][0] != numero or c["configuracao"] != selecionada):
        raise ValueError("Configuração diverge da primeira elite selecionada pelo irace")
    base = plano_historico(raiz)
    instancias = (["ALG_20262"] if perfil == "ALG_20262_40s"
                  else base["particoes"]["avaliacao_final"])
    if (c["origem"] != base["origem_irace"]
            or c["instancias"] != instancias
            or set(c["entradas"]) != set(base["particoes"]["avaliacao_final"])
            or c["sementes"] != sementes
            or c["tempo_total_s"] != tempo or c["parallel"] != 1
            or c["maquina"] != "Brisingr"):
        raise ValueError(f"Perfil exige {instancias}, duas sementes, {tempo} s e Brisingr")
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
    p = plano_historico(raiz)
    p.pop("compilacao_api", None)
    treino = list(TREINO_UFES_HISTORICO)
    p["particoes"]["treino"] = treino
    p["instancias_sintonia"] = treino.copy()
    p["entradas"] = {n: p["entradas"][n] for n in treino + p["particoes"]["avaliacao_final"]}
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
    if c["perfil_execucao"] == "ALG_20262_40s":
        p["coleta_complementar"] = {
            "campanha_anterior": c["campanha_anterior"], "motivo": c["motivo"],
        }
    p["fontes_auxiliares_sha256"] = {
        rel: sha256_arquivo(caminho(raiz, rel))
        for rel in (CONFIG, c["origem"]["arquivo"], PLANO_HISTORICO)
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
    quantidade = len(c["instancias"]) * len(c["sementes"])
    return {"maquina": c["maquina"], "configuracao": c["configuracao"],
            "instancias": c["instancias"], "sementes": c["sementes"], "execucoes": quantidade,
            "perfil": c["perfil_execucao"],
            "tempo_total_por_execucao_s": c["tempo_total_s"],
            "minutos_nominais": quantidade * c["tempo_total_s"] / 60,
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


def status(pasta: Path, previstas: int = 12) -> dict:
    if not (pasta / "manifesto.json").exists():
        return {"etapa": "nao_iniciada", "previstas": previstas, "concluidas": 0}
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
    if "coleta_complementar" in m["plano"]:
        resumo["coleta_complementar"] = m["plano"]["coleta_complementar"]
    campanha.gravar(pasta / "resumo.json", resumo)
    salvar_csv(pasta / "resumo.csv", grupos)
    return resumo


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=ETAPAS, default="conferir", nargs="?")
    ap.add_argument("--perfil", choices=PERFIS, default="180s")
    ap.add_argument("--maquina-ociosa", action="store_true")
    args = ap.parse_args()
    raiz = raiz_dados().resolve()
    c = carregar(raiz, args.perfil)
    pasta = pastas(raiz, c)
    if args.etapa in {"status", "resumir"}:
        previstas = len(c["instancias"]) * len(c["sementes"])
        resultado = status(pasta, previstas) if args.etapa == "status" else resumir(pasta)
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
