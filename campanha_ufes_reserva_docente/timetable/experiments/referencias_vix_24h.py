"""Reproduz na VIX as 12 grades ALNS conhecidas e mede os construtivos creditados."""

from __future__ import annotations

import math
from functools import partial
from pathlib import Path

from timetable.experiments.artefatos import carregar_inicial, sha256_arquivo
from timetable.experiments.comparacao import campanha, protocolo
from timetable.experiments.construcao import preparar_construtivos
from timetable.experiments.iniciais import registrar_manifesto
from timetable.experiments.irace_vix import etapa_preservada
from timetable.experiments.persistencia import travar_diretorio
from timetable.problems.ufes.contexto import ContextoPipeline, montar_contexto

RECEITAS = "config/ufes/referencias_vix_24h.json"
PERFIL_ALNS = "config/ufes/alns_r02_brisingr.json"
PESOS = "config/ufes/pesos_soft.toml"


def _pedido(raiz: Path, destino: Path, instancias: list[str] | None) -> tuple[dict, dict]:
    if not destino.resolve().is_relative_to(raiz.resolve() / "outputs"):
        raise ValueError("A medição das referências deve ficar em outputs da campanha")
    ambiente = protocolo.ambiente()
    if (ambiente["maquina"].casefold() != "vixnbk235659" or ambiente["python"] != "3.11.9"
            or ambiente["pythonhashseed"] != "0"):
        raise ValueError("A preparação exige VIXNBK235659, Python 3.11.9 e PYTHONHASHSEED=0")
    receitas = campanha.ler(raiz / RECEITAS)["instancias"]
    perfil = campanha.ler(raiz / PERFIL_ALNS)
    hashes = perfil["instancias_sha256"]
    if receitas.keys() != hashes.keys():
        raise ValueError("As receitas devem abranger a matriz de instâncias do ALNS")
    if instancias is not None:
        if (not instancias or len(set(instancias)) != len(instancias)
                or set(instancias) - receitas.keys()):
            raise ValueError("Subconjunto de receitas UFES inválido")
        receitas = {nome: receitas[nome] for nome in instancias}
        hashes = {nome: hashes[nome] for nome in instancias}
    fontes = {f"data/instances/ufes/{n}.txt": sha for n, sha in hashes.items()}
    fontes[PESOS] = perfil["pesos_sha256"]
    fontes[RECEITAS] = sha256_arquivo(raiz / RECEITAS)
    fontes[PERFIL_ALNS] = sha256_arquivo(raiz / PERFIL_ALNS)
    protocolo.conferir_fontes(fontes, raiz)
    return receitas, {
        "codigo": campanha.codigo_atual(), "ambiente": ambiente, "entradas_sha256": fontes,
    }


def _conferir_grade(
    arquivo: Path, receita: dict, ctx: ContextoPipeline, instancia: Path,
) -> float:
    _, inicial = carregar_inicial(
        arquivo, instancia, ctx, seed_esperada=receita["seed_construcao"],
        manifesto_obrigatorio=True,
    )
    melhor = inicial["melhor"]
    alocacoes = sorted(melhor["solucao"]["alocacoes"], key=lambda aula: aula["id_aula"])
    if (not melhor["avaliacao"]["hard_ok"]
            or protocolo.identidade(alocacoes) != receita["alocacoes_sha256"]):
        raise ValueError(f"A grade reproduzida para {instancia.stem} diverge da inicial ALNS")
    resultados = inicial["resultados_construtivos"]
    tempos = [r["tempo_s"] for r in resultados.values()]
    if (resultados.keys() != set(receita["construtivos"])
            or not all(math.isfinite(t) and t > 0 for t in tempos)):
        raise ValueError(f"Medição dos construtivos inválida para {instancia.stem}")
    return sum(tempos)


def _medir(raiz: Path, nome: str, receita: dict, pasta: Path) -> dict:
    instancia = raiz / f"data/instances/ufes/{nome}.txt"
    arquivo = pasta / nome / "melhor.json"
    ctx = montar_contexto(instancia)
    preparar_construtivos(
        ctx, instancia, arquivo, seed=receita["seed_construcao"],
        construtivos=receita["construtivos"], exclusivo=True,
    )
    registrar_manifesto(pasta)
    _conferir_grade(arquivo, receita, ctx, instancia)
    return {"inicial_sha256": sha256_arquivo(arquivo)}


def _consolidar(raiz: Path, destino: Path, receitas: dict, pedido: dict) -> tuple[dict, dict]:
    if campanha.ler(destino / "pedido.json") != pedido:
        raise ValueError("A revisão, o ambiente ou as fontes diferem da preparação iniciada")
    entradas, custos, hashes, sementes = {}, {}, {}, {}
    medicao = (destino / "medicao_construcao.json").relative_to(raiz).as_posix()
    for nome, receita in receitas.items():
        recibo = campanha.ler(destino / f"{nome}.json")
        pasta = protocolo.caminho(destino, recibo["pasta"])
        arquivo = pasta / nome / "melhor.json"
        manifesto = pasta / "manifesto.json"
        if (recibo["resultado"]["inicial_sha256"] != sha256_arquivo(arquivo)
                or recibo["arquivos"]["manifesto.json"] != sha256_arquivo(manifesto)):
            raise ValueError(f"Referência alterada após a medição: {nome}")
        entrada = f"data/instances/ufes/{nome}.txt"
        instancia = raiz / entrada
        custos[nome] = _conferir_grade(arquivo, receita, montar_contexto(instancia), instancia)
        inicial = arquivo.relative_to(raiz).as_posix()
        hashes[inicial] = recibo["resultado"]["inicial_sha256"]
        sementes[nome] = receita["seed_construcao"]
        entradas[nome] = {
            "arquivo": entrada, "instancia_sha256": pedido["entradas_sha256"][entrada],
            "inicial": inicial, "inicial_sha256": hashes[inicial],
            "manifesto": manifesto.relative_to(raiz).as_posix(), "medicao_construcao": medicao,
            "seed_construcao": sementes[nome], "maquina_construcao": pedido["ambiente"]["maquina"],
        }
    prova = {
        **pedido, "operacao": "remedicao_mesma_grade_e_construtivos",
        "iniciais_sha256": hashes, "custos_s": custos, "seeds_construcao": sementes,
    }
    return entradas, prova


def entradas_preparadas(raiz: Path, destino: Path, *, instancias: list[str] | None = None) -> dict:
    """Reconfere a medição, cada grade e os manifestos sem executar construções."""
    raiz, destino = raiz.resolve(), destino.resolve()
    receitas, pedido = _pedido(raiz, destino, instancias)
    entradas, prova = _consolidar(raiz, destino, receitas, pedido)
    if campanha.ler(destino / "medicao_construcao.json") != prova:
        raise ValueError("Comprovante da medição local diverge das grades e custos")
    return entradas


def preparar_referencias(raiz: Path, destino: Path, *, instancias: list[str] | None = None) -> dict:
    """Mede as receitas já escolhidas; uma interrupção se retoma por instância."""
    raiz, destino = raiz.resolve(), destino.resolve()
    receitas, pedido = _pedido(raiz, destino, instancias)
    with travar_diretorio(destino / "controle"):
        if (destino / "medicao_construcao.json").exists():
            return entradas_preparadas(raiz, destino, instancias=instancias)
        registro = destino / "pedido.json"
        if registro.exists():
            if campanha.ler(registro) != pedido:
                raise ValueError("Revisão ou ambiente divergente da preparação anterior")
        else:
            campanha.gravar(registro, pedido)
        for nome, receita in receitas.items():
            etapa_preservada(destino, nome, partial(_medir, raiz, nome, receita))
        entradas, prova = _consolidar(raiz, destino, receitas, pedido)
        campanha.gravar(destino / "medicao_construcao.json", prova)
        return entradas
