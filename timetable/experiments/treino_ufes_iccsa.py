"""Comparação das elites UFES e decisão do prazo comum no treino da VIX."""

import os
import subprocess
import sys
from copy import deepcopy
from functools import partial
from pathlib import Path

from .analise_treino_ufes_iccsa import comparar_origens, decidir_prazo
from .artefatos import sha256_arquivo
from .comparacao.adaptadores import parametros
from .comparacao.campanha import gravar, ler
from .comparacao.protocolo import caminho, conferir_fontes, identidade
from .comparacao_vix_24h import ambiente_vix, verificar_api
from .execucao_dedicada import VARIAVEL_JOB, impedir_suspensao, proteger_processos, vincular_worker
from .irace_sequencia import congelar
from .irace_vix import etapa_preservada, inventario
from .perfil_vix_24h import PERFIL, auditar_sementes, carregar_perfil
from .persistencia import travar_diretorio
from .pilotos_iccsa import _medir, fila, pasta_braco
from .referencias_vix_24h import entradas_preparadas, preparar_referencias
from .revisoes import identificar, raiz_dados

FICHA = "config/ufes/iccsa_elites_professor.json"
POLITICA_PADRAO = {
    "sementes_origens": list(range(76384101, 76384111)),
    "sementes_prazo": list(range(76384201, 76384204)),
    "marcos_s": [480, 720, 960],
    "ganho_minimo_pct": 5,
    "minimo_instancias": 2,
    "minimo_pares": 2,
    "modo_escolha": "acordo_entre_metodos",
}


def pasta_estudo(raiz: Path, etapa: str) -> Path:
    if etapa not in ("origens", "prazo"):
        raise ValueError("Etapa UFES de treino desconhecida")
    return raiz / "outputs/ufes/alns/campanhas" / f"iccsa2027_ufes_vix_treino_{etapa}"


def carregar_elites(raiz: Path) -> dict:
    perfil = carregar_perfil(raiz)
    professor = ler(raiz / FICHA)
    elites = {}
    for metodo in ("alns", "brkga"):
        origem = perfil["origens"][metodo]
        cfg = perfil["configuracoes"][metodo]
        fonte = ler(raiz / origem["arquivo"])
        if metodo == "alns":
            campanha = Path(fonte["origem"]["manifesto"]).parents[1].name
            revisao = fonte["origem"]["commit"]
        else:
            campanha, revisao = fonte["campanha"], fonte["commit"]
        elites[f"{metodo}_vix"] = {
            **origem, "campanha": campanha, "revisao": revisao, "maquina": "VIXNBK235659",
            "procedencia": "vix", "configuracao": cfg,
            "parametros_sha256": identidade(cfg["parametros"]),
        }
        ficha = professor["elites"][metodo]
        if (ficha["configuracao"]["id"] != "r02_elite002"
                or identidade(ficha["configuracao"]["parametros"]) != ficha["parametros_sha256"]):
            raise ValueError(f"Identidade da configuração do professor divergente em {metodo}")
        elites[f"{metodo}_professor"] = {
            **ficha, "procedencia": "professor", "entrega_sha256": professor["entrega_sha256"],
        }
    return elites


def montar_planos(
    raiz: Path, etapa: str, politica: dict, piloto: dict, entradas: dict,
    escolhidas: dict | None = None,
) -> dict:
    """Usa apenas o treino e conserva as seis grades e custos locais comuns."""
    pasta = pasta_estudo(raiz, etapa)
    if politica != POLITICA_PADRAO:
        raise ValueError("Política do treino divergente da decisão prospectiva")
    if etapa == "prazo":
        if escolhidas not in [dict.fromkeys(("alns", "brkga"), o) for o in ("vix", "professor")]:
            raise ValueError("O prazo exige acordo entre métodos sobre a campanha")
    elif escolhidas is not None:
        raise ValueError("A comparação de origens exige as quatro configurações")
    elites = carregar_elites(raiz)
    treino = carregar_perfil(raiz)["particoes"]["treino"]
    if len(treino) != 6 or set(entradas) != set(treino):
        raise ValueError("Entradas divergentes das seis instâncias de treino")
    planos = {}
    for braco, origem in elites.items():
        metodo, campanha = braco.split("_")
        if escolhidas and campanha != escolhidas[metodo]:
            continue
        base = piloto["planos"]["ufes"]["brkga_uma_chave" if metodo == "brkga" else "alns"]
        if (base["instancias"] != treino or base["parallel"] != 1
                or base["horizonte_resfriamento_iteracoes"] != 4757):
            raise ValueError("Matriz, horizonte ou paralelismo do piloto UFES divergentes")
        p = deepcopy(base)
        prazo = 480 if etapa == "origens" else politica["marcos_s"][-1]
        cfg = origem["configuracao"]
        p.update(nome=pasta.name, entradas=entradas, configuracoes=[cfg], origem=origem,
                 tempo_total_s=prazo, limites_tempo_s=[prazo],
                 sementes=politica[f"sementes_{etapa}"])
        p["configuracoes_piloto"] = {metodo: [cfg]}
        parametros(p, cfg)
        planos[braco] = p
    return planos


def _auditoria(raiz: Path, etapa: str, politica: dict, *, preparar: bool) -> Path:
    # O manifesto do primeiro lote já identifica as reservas dos dois lotes.
    # Conferi-las juntas antes dele evita reinterpretar essa reserva como uso anterior.
    pasta = pasta_estudo(raiz, "origens")
    arquivo = pasta / "auditoria_vix.json"
    sementes = politica["sementes_origens"] + politica["sementes_prazo"]
    if preparar and etapa == "origens" and not arquivo.exists():
        if (pasta / "manifesto.json").exists() or (pasta / "tarefas").exists():
            raise ValueError("Restaure a auditoria original do treino já iniciado")
        congelar(arquivo, auditar_sementes(raiz, {"nome": pasta.name, "sementes": sementes},
                                         excluir_propria=False))
    prova = ler(arquivo)
    if prova["colisoes"] or prova["sementes_sha256"] != identidade(sementes):
        raise ValueError("Auditoria das treze sementes diverge do plano de treino")
    return arquivo


def _manifesto(
    raiz: Path, etapa: str, politica: dict, escolhidas: dict | None, *, preparar: bool,
) -> dict:
    codigo = identificar(raiz)
    ambiente = ambiente_vix(raiz, {"maquina": "VIXNBK235659"})
    perfil = carregar_perfil(raiz)
    anterior = pasta_braco(raiz, "ufes", "alns") / "manifesto.json"
    hash_piloto = ler(raiz / "config/ufes/iccsa_avaliacao.json")["manifesto_piloto_sha256"]
    if sha256_arquivo(anterior) != hash_piloto:
        raise ValueError("Manifesto dos pilotos da VIX divergente")
    piloto = ler(anterior)
    if (piloto["ambiente"] != ambiente or verificar_api(preparar=False, congelada=True)
            != piloto["planos"]["ufes"]["brkga_uma_chave"]["compilacao_api"]):
        raise ValueError("Ambiente ou API da VIX divergem do piloto ICCSA")
    treino = perfil["particoes"]["treino"]
    auditoria = _auditoria(raiz, etapa, politica, preparar=preparar)
    # Os dois lotes compartilham a mesma medição e as mesmas referências de fixações.
    base = pasta_estudo(raiz, "origens") / "referencias"
    medir = preparar_referencias if preparar and etapa == "origens" else entradas_preparadas
    entradas = medir(raiz, base, instancias=treino)
    custos = ler(base / "medicao_construcao.json")["custos_s"]
    if any(not 0 < custos[n] < 480 for n in treino):
        raise ValueError("Custo local da grade inicial fora do orçamento UFES")
    planos = montar_planos(raiz, etapa, politica, piloto, entradas, escolhidas)
    fontes = {FICHA, PERFIL, "config/ufes/pesos_soft.toml", anterior.relative_to(raiz).as_posix(),
              auditoria.relative_to(raiz).as_posix()}
    if etapa == "prazo":
        r = conferir_resultado(raiz, "origens", politica)
        if r["escolhidas"] is None or r["escolhidas"] != escolhidas:
            raise ValueError("O treino de 480 s não confirmou a mesma origem para ambos os métodos")
        fontes.add((base.parent / "resumo.json").relative_to(raiz).as_posix())
    fontes.update(o["arquivo"] for o in perfil["origens"].values())
    for entrada in entradas.values():
        fontes.update(entrada[k] for k in ("inicial", "manifesto", "arquivo", "medicao_construcao"))
    return {"codigo": codigo, "ambiente": ambiente, "etapa": etapa, "politica": politica,
            "escolhidas": escolhidas, "planos": planos, "ordem": fila({"ufes": planos}),
            "validador": piloto["validador"],
            "fontes_sha256": {f: sha256_arquivo(raiz / f) for f in sorted(fontes)}}


def _pedido(m: dict, tarefa: dict) -> dict:
    return {"plano": m["planos"][tarefa["braco"]], "codigo": m["codigo"], "tarefa": tarefa,
            "validador": m["validador"]}


def _worker(raiz: Path, etapa: str, tentativa: Path) -> None:
    if not os.environ.get(VARIAVEL_JOB):
        raise ValueError("Worker UFES exige o coordenador da campanha")
    vincular_worker()
    pasta = pasta_estudo(raiz, etapa)
    m = ler(pasta / "manifesto.json")
    pedido = ler(tentativa / "pedido.json")
    t = pedido["tarefa"]
    if (t not in m["ordem"] or pedido != _pedido(m, t)
            or not tentativa.name.isdigit() or tentativa.parent != pasta / "tarefas" / t["id"]
            or {p.name for p in tentativa.iterdir()} != {"pedido.json", "busca.log"}
            or (tentativa.parent.with_suffix(".json")).exists()
            or identificar(raiz) != m["codigo"]
            or ambiente_vix(raiz, {"maquina": "VIXNBK235659"}) != m["ambiente"]):
        raise ValueError("Tentativa incompatível com o manifesto da campanha de treino")
    medicao = _medir(raiz, pedido, tentativa)
    if medicao["factivel"] and medicao["componentes"] is None:
        raise ValueError("FO no prazo divergente da grade certificada")
    gravar(tentativa / "medicao.json", medicao)


def _buscar(raiz: Path, etapa: str, pedido: dict, tentativa: Path) -> dict:
    gravar(tentativa / "pedido.json", pedido)
    with (tentativa / "busca.log").open("xb") as log:
        subprocess.run([sys.executable, "-B", "-u", "-m", __spec__.name, etapa, str(tentativa)],
                       cwd=raiz, stdout=log, stderr=subprocess.STDOUT, check=True)
    return ler(tentativa / "medicao.json")


def _resumir(pasta: Path, m: dict) -> dict:
    medicoes = []
    base = pasta / "tarefas"
    for t in m["ordem"]:
        recibo = ler(base / f"{t['id']}.json")
        tentativa = caminho(base, recibo["pasta"])
        if (tentativa.parent != base / t["id"] or not tentativa.name.isdigit()
                or inventario(tentativa) != recibo["arquivos"]):
            raise ValueError(f"Artefatos da tarefa {t['id']} divergentes")
        medicao = ler(tentativa / "medicao.json")
        prova = ler(tentativa / "validacao.json")
        esperado = {k: t[k] for k in ("id", "instancia", "seed", "braco", "metodo", "limite_s")}
        if (ler(tentativa / "pedido.json") != _pedido(m, t) or medicao != recibo["resultado"]
                or any(medicao[k] != v for k, v in esperado.items())
                or medicao["configuracao"] != t["cfg"]["id"]
                or prova["registro_sha256"] != medicao["registro_sha256"]
                or prova["registro"] != medicao["registro"]
                or medicao["factivel"] != (prova["status_validacao"] == "certificada")):
            raise ValueError(f"Tarefa {t['id']} divergente da configuração ou do certificado")
        medicoes.append(medicao)
    etapa = m["etapa"]
    planos = list(m["planos"].values())
    if etapa == "origens":
        resumo = comparar_origens(medicoes)
    else:
        resumo = decidir_prazo(medicoes, m["politica"])
        resumo.update(configuracoes={p["metodo"]: p["configuracoes"][0] for p in planos},
                      origens={p["metodo"]: p["origem"] for p in planos})
    brkga = next(p for p in planos if p["metodo"] == "brkga")
    return {**resumo, "codigo": m["codigo"], "sementes": planos[0]["sementes"],
            "buscas": len(medicoes), "manifesto_sha256": sha256_arquivo(pasta / "manifesto.json"),
            "compilacao_api": brkga["compilacao_api"], "horizonte_resfriamento_iteracoes": 4757}


def conferir_resultado(
    raiz: Path, etapa: str, politica: dict, escolhidas: dict | None = None,
) -> dict:
    """Reconstrói o manifesto, os recibos e a decisão sem escrever na coleta."""
    pasta = pasta_estudo(raiz, etapa)
    m = _manifesto(raiz, etapa, politica, escolhidas, preparar=False)
    if m != ler(pasta / "manifesto.json"):
        raise ValueError("Manifesto do treino UFES divergente da revisão, das fontes ou da decisão")
    resumo = _resumir(pasta, m)
    if resumo != ler(pasta / "resumo.json"):
        raise ValueError("Resumo do treino UFES divergente das buscas")
    return resumo


def executar(raiz: Path, etapa: str, politica: dict, escolhidas: dict | None = None) -> dict:
    pasta = pasta_estudo(raiz, etapa)
    if politica != POLITICA_PADRAO:
        raise ValueError("Política do treino divergente da decisão prospectiva")
    with travar_diretorio(pasta / "coordenador"), impedir_suspensao():
        proteger_processos()
        m = _manifesto(raiz, etapa, politica, escolhidas, preparar=True)
        congelar(pasta / "manifesto.json", m)
        for t in m["ordem"]:
            acao = partial(_buscar, raiz, etapa, _pedido(m, t))
            etapa_preservada(pasta / "tarefas", t["id"], acao)
        conferir_fontes(m["fontes_sha256"], raiz)
        if identificar(raiz) != m["codigo"]:
            raise ValueError("A revisão mudou durante o treino UFES")
        resumo = _resumir(pasta, m)
        congelar(pasta / "resumo.json", resumo)
        return resumo


if __name__ == "__main__":
    _worker(raiz_dados().resolve(), sys.argv[1], Path(sys.argv[2]).resolve())
