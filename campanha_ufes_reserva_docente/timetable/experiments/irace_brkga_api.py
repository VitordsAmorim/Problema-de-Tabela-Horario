"""Preparação e execução explícita do irace UFES com brkgaAPI a 180 segundos."""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import platform
import shutil
import subprocess
from pathlib import Path

from timetable.experiments.brkga import assinatura_execucao
from timetable.experiments.chaves_brkga import ambiente_execucao, auditar_sementes
from timetable.experiments.comparacao import campanha, sintonia
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.piloto import conferir_calibracao
from timetable.experiments.comparacao.protocolo import caminho, identidade
from timetable.experiments.persistencia import sha256_bytes, travar_diretorio
from timetable.experiments.revisoes import identificar, raiz_dados
from timetable.solver.brkga.compilar_api import conferir_binario

CONFIG = "config/ufes/irace_brkga_api.json"
CONFIG_UM_GENE = "config/ufes/irace_brkga_api_1gene.json"
ETAPAS = ("conferir", "calibrar", "preparar", "verificar", "executar", "completo",
          "status", "selecionar", "resumir")


def carregar(raiz: Path, perfil: str, maquina: str = "VIX",
             genes_por_aula: int = 1) -> tuple[dict, dict]:
    if type(genes_por_aula) is not int or genes_por_aula not in {1, 2}:
        raise ValueError("BRKGA exige um ou dois genes por aula")
    config = campanha.ler(raiz / CONFIG)
    if (config["versao"] != 1 or config["tempo_total_s"] != 180
            or config["parallel"] != 1 or perfil not in config["perfis"]):
        raise ValueError("Perfil exige 180 segundos totais e execução sequencial")
    config["genes_por_aula"] = genes_por_aula
    config["espaco_parametros"] = "brkga_api_ufes"
    if genes_por_aula == 1:
        representacao = campanha.ler(raiz / CONFIG_UM_GENE)
        if (representacao["versao"] != 1 or representacao["genes_por_aula"] != 1
                or representacao["config_base"] != CONFIG
                or representacao["espaco_parametros"] != "brkga_api_ufes_uma_chave"):
            raise ValueError("Configuração de uma chave incompatível")
        config["espaco_parametros"] = representacao["espaco_parametros"]
        sufixo = representacao["sufixo"]
        deslocamento = representacao["deslocamento_sementes"]
        config["nome_calibracao"] += sufixo
        config["sementes_calibracao"] = [
            s + deslocamento for s in config["sementes_calibracao"]]
        for p in config["perfis"].values():
            p["nome"] += sufixo
            if "nome_calibracao" in p:
                p["nome_calibracao"] += sufixo
            for campo in ("seeds_irace", "sementes_selecao", "sementes_calibracao"):
                if campo in p:
                    p[campo] = [s + deslocamento for s in p[campo]]
    escolhido = config["perfis"][perfil]
    for campo in ("nome_calibracao", "sementes_calibracao"):
        if campo in escolhido:
            config[campo] = copy.deepcopy(escolhido[campo])
    config["racing"].update(escolhido.get("racing", {}))
    entradas = campanha.ler(caminho(raiz, config["config_entradas"]))
    for ref in entradas["instancias"].values():
        if sha256_bytes(caminho(raiz, ref["arquivo"]).read_bytes()) != ref["instancia_sha256"]:
            raise ValueError("Instância mudou desde o piloto dos motores")
    if sha256_bytes((raiz / "config/ufes/pesos_soft.toml").read_bytes()) != entradas["pesos_sha256"]:
        raise ValueError("Pesos mudaram desde o piloto dos motores")
    config["instancias"] = entradas["instancias"]
    escolhida = platform.node() if maquina.casefold() == "auto" else maquina
    if escolhida.casefold() in {"vix", "vixnbk235659"}:
        config["maquina"] = "VIXNBK235659"
    elif escolhida.casefold() == "brisingr":
        config["maquina"] = "Brisingr"
        config["nome_calibracao"] += "_brisingr"
        # Sementes distintas evitam conflito ao reunir os acervos das duas máquinas.
        config["sementes_calibracao"] = [s + 10000 for s in config["sementes_calibracao"]]
        for p in config["perfis"].values():
            p["nome"] += "_brisingr"
            for campo in ("seeds_irace", "sementes_selecao"):
                p[campo] = [s + 10000 for s in p[campo]]
    else:
        raise ValueError(f"Máquina desconhecida: {escolhida}; use Brisingr ou VIXNBK235659")
    if config["maquina"] not in escolhido.get("maquinas", [config["maquina"]]):
        raise ValueError(f"Perfil {perfil} autorizado somente em {escolhido['maquinas']}")
    return config, config["perfis"][perfil]


def pastas(raiz: Path, config: dict, perfil: dict) -> tuple[Path, Path]:
    base = raiz / "outputs/ufes/brkga"
    from timetable.experiments.comparacao.protocolo import nome_seguro

    return (base / "campanhas" / nome_seguro(config["nome_calibracao"]),
            base / "irace" / nome_seguro(perfil["nome"]))


def referencias(config: dict, raiz: Path) -> tuple[dict, dict, list[str]]:
    """Mesmas fixações das iniciais selecionadas para o ALNS, sem construir população."""
    from timetable.experiments.brkga import preparar as preparar_decoder
    from timetable.experiments.iniciais import resolver_inicial

    plano = campanha.ler(caminho(raiz, config["config_referencias"]))
    entradas, hashes, pendencias = {}, {}, []
    for nome in config["instancias"]:
        ref = plano["entradas"][nome]
        try:
            logico = caminho(raiz, ref["inicial"])
            fisico = resolver_inicial(logico)
            if sha256_bytes(fisico.read_bytes()) != ref["inicial_sha256"]:
                raise ValueError("Inicial selecionada alterada")
            preparar_decoder("ufes", caminho(raiz, ref["arquivo"]), referencia=logico,
                             seed_referencia=ref["seed_construcao"],
                             chave_compartilhada=config["genes_por_aula"] == 1)
            for path in (fisico, logico.parent.parent / "manifesto.json"):
                hashes[path.resolve().relative_to(raiz.resolve()).as_posix()] = sha256_bytes(
                    path.read_bytes())
            entradas[nome] = ref
        except (OSError, ValueError, KeyError) as exc:
            pendencias.append(f"Referência {nome}: {exc}")
    return entradas, hashes, pendencias


def conferir_r(rscript: str) -> None:
    codigo = ('stopifnot(getRversion() == "4.6.1", '
              'as.character(packageVersion("irace")) == "4.4.3"); cat("R/irace OK")')
    subprocess.run([rscript, "--vanilla", "-e", codigo], check=True, capture_output=True,
                   text=True, timeout=30)


def conferir(raiz: Path, config: dict, perfil: dict, rscript: str) -> dict:
    """Somente leitura: relata dependências e custos sem executar o algoritmo."""
    _, _, pendencias = referencias(config, raiz)
    for verificar in (lambda: ambiente_execucao(config), lambda: identificar(raiz),
                      conferir_binario, lambda: conferir_r(rscript)):
        try:
            verificar()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            pendencias.append(str(exc))
    total = perfil["max_experiments"] * len(perfil["seeds_irace"])
    piloto, pasta = pastas(raiz, config, perfil)
    n_calibracao = len(config["calibracao"]) * len(config["instancias"]) * len(
        config["sementes_calibracao"])
    return {"buscas_executadas": 0, "perfil": perfil["nome"], "motor": "api_cpp",
            "maquina": config["maquina"], "calibracao": str(piloto), "resultados": str(pasta),
            "genes_por_aula": config["genes_por_aula"],
            "espaco_parametros": config["espaco_parametros"],
            "tempo_total_s": 180, "parallel": 1,
            "avaliacoes_solicitadas_irace": total, "horas_nominais_irace": total * 180 / 3600,
            "avaliacoes_calibracao": n_calibracao, "avaliacoes_check": 3,
            "horas_nominais_com_preparacao": (total + n_calibracao + 3) * 180 / 3600,
            "horas_planejadas": perfil.get("horas_planejadas"),
            "finalidade": perfil.get("finalidade", "sintonia"), "racing": config["racing"],
            "pendencias": pendencias,
            "aviso": "Duração estimada, sem corte rígido; irace pode exceder chamadas ao completar "
            "blocos. Seleção é separada."}


def plano_base(raiz: Path, config: dict) -> dict:
    refs, hashes, pendencias = referencias(config, raiz)
    if pendencias:
        raise ValueError("\n".join(pendencias))
    p = modelo("ufes", "brkga")
    nomes = list(config["instancias"])
    if (not nomes or len(set(nomes)) != len(nomes)
            or not set(nomes) <= set(p["particoes"]["treino"])):
        raise ValueError("Perfil BRKGA exige uma amostra explícita do treino UFES vigente")
    # O perfil preserva sua amostra e orçamento mesmo quando o treino geral é ampliado.
    p["particoes"]["treino"] = nomes
    p["instancias"] = nomes
    p["instancias_sintonia"] = nomes.copy()
    genes = config["genes_por_aula"]
    p.update(tempo_total_s=180, parallel=1, motor_brkga="api_cpp", genes_por_aula=genes,
             maquina_perfil=config["maquina"],
             compilacao_api=conferir_binario()[1],
             espaco_parametros=config["espaco_parametros"],
             racing=config["racing"], sementes=config["sementes_calibracao"],
             configuracoes=[{"id": "referencia", "referencia": True,
                             "parametros": config["referencia"]}],
             notas=[f"API C++ e decoder Python; {genes} gene(s); 180 s totais; "
                    "sem busca local."])
    for nome, ref in refs.items():
        p["entradas"][nome].update(inicial=ref["inicial"],
                                  seed_construcao=ref["seed_construcao"])
    # Congelar também a coleção que resolve referências lógicas e os perfis de entrada.
    for relativo in (CONFIG, config["config_entradas"], config["config_referencias"]):
        hashes[relativo] = sha256_bytes((raiz / relativo).read_bytes())
    if genes == 1:
        hashes[CONFIG_UM_GENE] = sha256_bytes((raiz / CONFIG_UM_GENE).read_bytes())
    p["fontes_auxiliares_sha256"] = hashes
    return p


def plano_calibracao(raiz: Path, config: dict) -> dict:
    p = plano_base(raiz, config)
    p.update(nome=config["nome_calibracao"], etapa="piloto", medir_desempenho=True,
             configuracoes=[{"id": f"p{c['populacao']}_rcl{c['rcl_tamanho']}",
                             "parametros": {**config["referencia"], **c}}
                            for c in config["calibracao"]])
    return p


def dominio_populacao(linhas: list[dict]) -> tuple[list[int], list[dict]]:
    """Limite conservador: população inicial + cinco gerações, com margem de 10%."""
    medicoes = []
    for linha in linhas:
        r = linha["registro"]
        if not linha["observacao"]["factivel"]:
            raise ValueError("Calibração sem solução factível; examine os registros antes do irace")
        fases = r["desempenho"]["fases"]
        custo = sum(fases[n]["max_s"] for n in ("decodificacao", "validacao"))
        if (not math.isfinite(custo) or custo <= 0
                or any(fases[n]["n"] < 1 for n in ("decodificacao", "validacao"))):
            raise ValueError("Calibração sem avaliações completas mensuráveis")
        medicoes.append({"tarefa": linha["tarefa"], "max_avaliacao_s": custo,
                         "limite_busca_s": r["contabilidade"]["limite_busca_s"],
                         "geracoes": r["orcamento"]["geracoes_completas"],
                         "populacao_inicial_s": r["desempenho"]["populacao_inicial_s"]})
    if not medicoes:
        raise ValueError("Calibração vazia")
    maximo = min(100, math.floor(min(m["limite_busca_s"] for m in medicoes) * .9
                                / (6 * max(m["max_avaliacao_s"] for m in medicoes))))
    if maximo <= 20:
        raise ValueError(f"180 s não sustentam a faixa 20–100 (teto estimado {maximo}); "
                         "nenhuma sintonia iniciada. Rever domínio no treino.")
    return [20, maximo], medicoes


def obter_calibracao(pasta: Path) -> dict:
    m = campanha.conferir(pasta)
    _, linhas = campanha.resultados(pasta)
    dominio, medicoes = dominio_populacao(linhas)
    p = m["plano"]
    prova = {"problema": p["problema"], "metodo": p["metodo"],
             "limite_s": p["tempo_total_s"], "parallel": p["parallel"],
             "espaco_parametros": p["espaco_parametros"],
             "dominio": dominio, "ambiente": m["ambiente"],
             "codigo": {"fontes_sha256": assinatura_execucao(), "revisao": m["codigo"]},
             "entradas_sha256": m["entradas_sha256"], "instancias": p["instancias"],
             "sementes": p["sementes"], "sem_carga_externa": True,
             "representativas": True, "medicoes_base": medicoes,
             "criterio": "População inicial + cinco gerações; máximo por fase; margem 10%",
             "piloto_manifesto_sha256": m["sha256"],
             **{k: p[k] for k in ("motor_brkga", "genes_por_aula", "compilacao_api")}}
    prova["sha256"] = identidade(prova)
    return prova


def calibrar(raiz: Path, config: dict, pasta: Path) -> None:
    if (pasta / "manifesto.json").exists():
        conferir_representacao(campanha.conferir(pasta), config)
    else:
        auditoria = auditar_sementes(raiz, config["sementes_calibracao"])
        if auditoria["conflitos"] or auditoria["erros"]:
            raise ValueError("Sementes de calibração já usadas ou acervo local ilegível")
        campanha.preparar(plano_calibracao(raiz, config), pasta)
    campanha.executar_plano(pasta)
    prova = obter_calibracao(pasta)
    arquivo = pasta / "calibracao.json"
    if arquivo.exists() and campanha.ler(arquivo) != prova:
        raise ValueError("Comprovante de calibração alterado")
    if not arquivo.exists():
        campanha.gravar(arquivo, prova)
    print(f"Calibração concluída: população {prova['dominio']}", flush=True)


def preparar(raiz: Path, config: dict, perfil: dict, piloto: Path, pasta: Path) -> dict:
    if (pasta / "manifesto.json").exists():
        manifesto = campanha.conferir(pasta)
        conferir_representacao(manifesto, config)
        return manifesto
    p = plano_base(raiz, config)
    prova = obter_calibracao(piloto)
    p.update(nome=perfil["nome"], etapa="sintonia", calibracao_temporal=prova,
             seeds_irace=perfil["seeds_irace"], max_experiments=perfil["max_experiments"],
             perfil_irace_brkga=perfil)
    p["configuracoes"] = copy.deepcopy(p["configuracoes"])
    p["configuracoes"][0]["parametros"]["populacao"] = min(30, prova["dominio"][1])
    conferir_calibracao(p)
    return campanha.preparar(p, pasta)


def conferir_representacao(manifesto: dict, config: dict) -> None:
    """Nunca retomar uma coleção de outra representação pelo mesmo destino."""
    plano = manifesto["plano"]
    if (plano.get("genes_por_aula") != config["genes_por_aula"]
            or plano.get("espaco_parametros") != config["espaco_parametros"]):
        raise ValueError("Representação do manifesto diverge da configuração solicitada")


def executar(pasta: Path, rscript: str) -> None:
    m = campanha.conferir(pasta)
    prova = pasta / "verificacao_irace/r01/verificada.json"
    if not prova.exists() or campanha.ler(prova)["manifesto_sha256"] != m["sha256"]:
        raise ValueError("Execute Verificar antes de Executar; o target real precisa ser conferido")
    sintonia.rodar_irace(pasta, rscript)


def selecionar(raiz: Path, perfil: dict, pasta: Path) -> None:
    nome = perfil["nome"] + "_selecao"
    destino = pasta.parent / nome
    if not (destino / "manifesto.json").exists():
        sementes = perfil["sementes_selecao"]
        auditoria = auditar_sementes(raiz, sementes)
        if auditoria["conflitos"] or auditoria["erros"]:
            raise ValueError("Sementes de seleção já usadas ou acervo local ilegível")
        p = sintonia.plano_selecao(pasta, nome=nome, sementes=sementes)
        campanha.preparar(p, destino)
    p = campanha.conferir(destino)["plano"]
    n = len(p["configuracoes"]) * len(p["instancias"]) * len(p["sementes"])
    print(f"Seleção: {len(p['configuracoes'])} candidatas, {n} avaliações, "
          f"{n * 180 / 3600:g} horas nominais; retomada preserva concluídas.", flush=True)
    campanha.executar_plano(destino)
    from timetable.experiments.comparacao.analise import resumir

    resumo = resumir(destino)
    campanha.gravar(destino / "resumo.json", resumo)
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


def status(pasta: Path) -> dict:
    m = campanha.ler(pasta / "manifesto.json")
    if identidade({k: v for k, v in m.items() if k != "sha256"}) != m["sha256"]:
        raise ValueError("Manifesto adulterado")
    rodadas = []
    for n, seed in enumerate(m["plano"]["seeds_irace"], 1):
        rodada = pasta / "rodadas" / f"r{n:02d}"
        rodadas.append({"rodada": n, "seed_irace": seed,
                        "concluida": (rodada / "concluida.json").exists(),
                        "avaliacoes_em_cache": len(list(rodada.glob(
                            "avaliacoes/*/conclusao.json"))),
                        "limite_avaliacoes": m["plano"]["max_experiments"],
                        "orcamento_realizado": campanha.ler(rodada / "orcamento_irace.json")
                        if (rodada / "orcamento_irace.json").exists() else None,
                        "log": str(rodada / "execucao.log")})
    return {"campanha": str(pasta), "rodadas": rodadas,
            "nota": "Cache pode incluir chamadas de verificação; orçamento efetivo no Rdata."}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("etapa", choices=ETAPAS)
    ap.add_argument("--perfil", choices=["6h", "24h", "semana"], default="24h")
    ap.add_argument("--genes-por-aula", type=int, choices=[1, 2], default=1,
                    help="Uma chave por padrão; duas preservam os perfis explícitos legados")
    ap.add_argument("--maquina", type=str.casefold, choices=["auto", "brisingr", "vix"],
                    default="auto")
    ap.add_argument("--rscript", default=os.environ.get("TT_RSCRIPT") or shutil.which("Rscript")
                    or "Rscript")
    ap.add_argument("--maquina-ociosa", action="store_true")
    args = ap.parse_args()
    raiz = raiz_dados().resolve()
    config, perfil = carregar(raiz, args.perfil, args.maquina, args.genes_por_aula)
    piloto, pasta = pastas(raiz, config, perfil)
    if args.etapa == "conferir":
        resultado = conferir(raiz, config, perfil, args.rscript)
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return int(bool(resultado["pendencias"]))
    if args.etapa in {"status", "resumir"}:
        print(json.dumps(status(pasta), ensure_ascii=False, indent=2))
        if args.etapa == "resumir":
            cfgs, _ = sintonia.coletar_elites(pasta)
            print(json.dumps({"candidatas_com_referencia": cfgs}, ensure_ascii=False, indent=2))
        return 0
    if args.etapa != "preparar" and not args.maquina_ociosa:
        ap.error("Informe --maquina-ociosa somente após encerrar outras campanhas nesta máquina")
    pendencias = conferir(raiz, config, perfil, args.rscript)["pendencias"]
    if pendencias:
        raise ValueError("\n".join(pendencias))
    # Perfis da mesma máquina nunca podem rodar simultaneamente.
    with travar_diretorio(raiz / "outputs/ufes/brkga/irace/controle_api"):
        if args.etapa in {"calibrar", "completo"}:
            calibrar(raiz, config, piloto)
        if args.etapa in {"preparar", "completo"}:
            preparar(raiz, config, perfil, piloto, pasta)
        if args.etapa in {"verificar", "completo"}:
            sintonia.rodar_irace(pasta, args.rscript, check=True)
        if args.etapa in {"executar", "completo"}:
            executar(pasta, args.rscript)
        if args.etapa == "selecionar":
            selecionar(raiz, perfil, pasta)
    print(f"Etapa {args.etapa} concluída. Resultados: {pasta}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
