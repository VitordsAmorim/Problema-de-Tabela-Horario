"""Certificação das grades da comparação ICCSA, fora do tempo contabilizado da busca."""

from functools import partial
from pathlib import Path

from timetable.problems.ufes.contexto import montar_contexto

from .artefatos import carregar_inicial, sha256_arquivo
from .comparacao.campanha import conferir, gravar, ler, resultado_tarefa
from .comparacao.protocolo import identidade
from .execucao_vix_24h import _reavaliar
from .irace_vix import etapa_preservada
from .itc import exportar_oficial
from .itc_lote_validacao import avaliar_execucao, compilar_validador, ler_referencias
from .persistencia import travar_diretorio

REFERENCIAS_ITC = "config/itc2007/cb_ctt/referencias_publicadas.json"


def preparar_validador(raiz: Path, tentativa: Path) -> dict:
    arquivo = compilar_validador(raiz, tentativa)
    return {"arquivo": arquivo.relative_to(raiz).as_posix()}


def certificar_registro(
    raiz: Path, plano: dict, tarefa: dict, pasta: Path, validador: Path | None,
    path: Path, r: dict,
) -> dict:
    if r["execucao_status"] != "concluida" or not r["orcamento"]["orcamento_completo"]:
        raise ValueError("Execução interrompida ou incompleta não pode receber certificado")
    nome, metodo = tarefa["instancia"], plano["metodo"]
    entrada = plano["entradas"][nome]
    instancia = raiz / entrada["arquivo"]
    if (tarefa.get("metodo", metodo) != metodo
            or tarefa.get("limite_s", plano["tempo_total_s"]) != plano["tempo_total_s"]
            or r["tipo"] != f"execucao_{metodo}" or r["run_id"] != tarefa["id"]
            or r[f"seed_{metodo}"] != tarefa["seed"]
            or r["contabilidade"]["limite_s"] != plano["tempo_total_s"]
            or r["instancia_sha256"] != sha256_arquivo(instancia)):
        raise ValueError("Identidade, semente, instância ou prazo divergentes da tarefa")
    registro_sha = identidade(r)
    if plano["problema"] == "itc2007_cbctt":
        if validador is None:
            raise ValueError("Certificação ITC exige o validador oficial")
        grade = None
        if r["depois"] is not None:
            grade = pasta / "grade.txt"
            exportar_oficial(r, grade)
        refs = ler_referencias(raiz / REFERENCIAS_ITC, {nome: instancia})
        prova = avaliar_execucao(r, instancia, grade, validador, refs, pasta / "validador.log")
        if prova["status_validacao"] not in {"certificada", "sem_solucao"}:
            raise ValueError(prova["erro_validacao"])
    elif plano["problema"] == "ufes":
        ctx = montar_contexto(instancia)
        origem = raiz / entrada["inicial"]
        esperado = entrada.get("inicial_sha256") or sha256_arquivo(origem)
        inicial, _ = carregar_inicial(
            origem, instancia, ctx, seed_esperada=entrada["seed_construcao"],
            sha256_esperado=esperado, manifesto_obrigatorio=True,
        )
        ref_sha = (r["construcao"]["arquivo_sha256"] if metodo == "alns"
                   else r["entrada"]["referencia_fixas"]["sha256"])
        if ref_sha != esperado:
            raise ValueError("A busca UFES usou uma grade diferente da inicial congelada")
        _reavaliar(r, ctx, inicial.professores_fixos)
        prova = {"status_validacao": "certificada" if r["depois"] else "sem_solucao"}
    else:
        raise ValueError(f"Problema incompatível com a certificação ICCSA: {plano['problema']}")
    return {**prova, "registro": path.relative_to(raiz).as_posix(), "registro_sha256": registro_sha}


def _certificar_tentativa(
    raiz: Path, manifesto: dict, tarefa: dict, linha: dict, validador: Path | None, pasta: Path,
) -> dict:
    registro, obs = linha["registro"], linha["observacao"]
    final = registro["depois"]
    if final is not None and obs["fo"] != final["avaliacao"]["objetivo"]:
        raise ValueError("A grade final diverge da melhor FO factível dentro do prazo")
    if final is None and registro["tipo"] == "execucao_brkga" and (
        registro["brkga"]["eventos_melhoria"] or registro["brkga"]["avaliacoes_factiveis"]
    ):
        raise ValueError("Há evidência de uma incumbente BRKGA, mas a grade final está ausente")
    prova = certificar_registro(
        raiz, manifesto["plano"], tarefa, pasta, validador, Path(linha["path"]), registro,
    )
    if manifesto["plano"]["problema"] == "ufes":
        prova.update(grade_certificada=final is not None, fo=obs["fo"],
                     soft_custos=obs["componentes"])
    prova["manifesto_sha256"] = manifesto["sha256"]
    gravar(pasta / "validacao.json", prova)
    return prova


def certificar_avaliacao(raiz: Path, pastas: list[Path]) -> None:
    """Certifica cada conclusão da matriz e verifica os recibos existentes ao retomar."""
    for pasta in pastas:
        with travar_diretorio(pasta / "coordenador"):
            m = conferir(pasta)
            base = pasta / "certificacao"
            validador = None
            if m["plano"]["problema"] == "itc2007_cbctt":
                binario = etapa_preservada(base, "validador", partial(preparar_validador, raiz))
                validador = raiz / binario["arquivo"]
            for tarefa in m["tarefas"]:
                linha = resultado_tarefa(pasta, tarefa, m["sha256"])
                if linha is None:
                    raise ValueError(f"Tarefa sem tentativa concluída: {tarefa['id']}")
                registro_sha = identidade(linha["registro"])
                acao = partial(_certificar_tentativa, raiz, m, tarefa, linha, validador)
                prova = etapa_preservada(base, tarefa["id"], acao)
                recibo = ler(base / f"{tarefa['id']}.json")
                if (ler(base / recibo["pasta"] / "validacao.json") != prova
                        or prova["manifesto_sha256"] != m["sha256"]
                        or prova["registro"] != Path(linha["path"]).relative_to(raiz).as_posix()
                        or prova["registro_sha256"] != registro_sha):
                    raise ValueError(f"Certificado divergente para a tarefa {tarefa['id']}")
