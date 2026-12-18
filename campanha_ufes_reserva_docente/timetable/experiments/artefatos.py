"""Persistência canônica da construção e comparação antes/depois do ALNS."""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path

from timetable.problems.ufes.contexto import ContextoPipeline
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.solution.fixacoes import vincular_professores_fixos
from timetable.problems.ufes.solution.operacoes import alocar
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.utils.solution_serializer import serializar_solucao

from .contratos import AvaliacaoRegistrada, EstadoRegistrado

VERSAO_FORMATO = 1


def sha256_arquivo(path):
    from timetable.experiments.iniciais import resolver_inicial
    path = Path(path)
    if not path.is_file() and path.name == "melhor.json":
        path = resolver_inicial(path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assinatura_modelo():
    """Assina fontes que governam construção/validade/FO, não parâmetros ALNS."""
    raiz = Path(__file__).resolve().parents[1]
    paths = []
    for pasta in (
        "models",
        "parsing",
        "expansion",
        "domain",
        "constraints",
        "evaluation",
        "solution",
    ):
        paths.extend((raiz / "problems/ufes" / pasta).glob("*.py"))
    paths.extend(
        raiz / "solver/construtivos/ufes" / nome for nome in ("construtivo.py", "candidatos.py", "explosao.py")
    )
    paths.extend((raiz / "core").glob("*.py"))
    paths.append(raiz / "solver/construtivos/ufes/config.py")
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.relative_to(raiz).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def assinatura_modelo_compativel(assinatura: str | None) -> bool:
    """Aceita somente a versão atual ou a equivalência exata validada na migração."""
    from timetable.problems.ufes.compatibilidade import MODELO_ANTES, MODELO_REORGANIZADO

    atual = assinatura_modelo()
    return assinatura == atual or (atual == MODELO_REORGANIZADO and assinatura == MODELO_ANTES)


def estado_solucao(sol: Solucao, ctx: ContextoPipeline) -> EstadoRegistrado:
    aval = ctx.avaliador.avaliar(sol)
    avaliacao: AvaliacaoRegistrada = {
        "hard_ok": aval.hard_ok,
        "violacoes_hard": aval.violacoes_hard,
        "objetivo": aval.objetivo,
        "soft_custos": aval.soft_custos,
        "soft_penalidades": aval.soft_penalidades,
        "soft_detalhes": aval.soft_detalhes,
        "stats": aval.stats,
    }
    return {"solucao": serializar_solucao(sol, aulas=ctx.aulas), "avaliacao": deepcopy(avaliacao)}


def escrever_json(path, payload, *, exclusivo=False, compacto=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(payload, ensure_ascii=False, indent=None if compacto else 2,
                       separators=(",", ":") if compacto else None, allow_nan=False)
    with path.open("x" if exclusivo else "w", encoding="utf-8") as arquivo:
        arquivo.write(texto + "\n")
    return path


def restaurar_solucao(payload, ctx):
    """Reconstrói índices e revalida; nunca confia no hard_ok gravado."""
    sol = Solucao()
    aulas = {a.id_aula: a for a in ctx.aulas}
    referencias = payload.get("professores_fixos", {})
    if not isinstance(referencias, dict) or any(
        id_a not in aulas or not aulas[id_a].eh_fixa or prof not in aulas[id_a].professores
        for id_a, prof in referencias.items()
    ):
        raise ValueError("Referências de professores fixos inválidas no arquivo")
    sol.professores_fixos = dict(referencias)
    for item in payload["alocacoes"]:
        id_aula = item["id_aula"]
        if id_aula not in aulas or id_aula in sol.alocacoes:
            raise ValueError(f"Aula desconhecida ou duplicada no arquivo: {id_aula}")
        aula = aulas[id_aula]
        if item.get("curso") != aula.codigo_curso:
            raise ValueError(f"Disciplina divergente para {id_aula}")
        tipo = item["tipo_recurso"]
        cadastro = (
            ctx.problema.salas
            if tipo == "SALA"
            else ctx.problema.laboratorios
            if tipo == "LAB"
            else {}
        )
        recurso = cadastro.get(item["recurso"])
        if recurso is None:
            raise ValueError(f"Recurso desconhecido: {item['recurso']}")
        alocar(
            sol,
            ctx.problema,
            aula,
            Periodo(item["dia"], item["horario"]),
            Recurso(tipo, recurso.codigo, recurso.capacidade),
            item["professor"],
        )
    _, erros = ctx.avaliador.checar_hard(sol)
    graves = [v for v in erros if not v.startswith("RF1: Aula não alocada:")]
    if graves:
        raise ValueError("Solução salva viola regras duras: " + "; ".join(graves))
    faltantes = sorted(set(aulas) - sol.alocacoes.keys())
    if (
        payload.get("total_aulas") != len(aulas)
        or payload.get("alocadas") != len(sol.alocacoes)
        or payload.get("nao_alocadas") != len(faltantes)
        or sorted(payload.get("nao_alocadas_ids", [])) != faltantes
    ):
        raise ValueError("Contagens de aulas divergentes no arquivo")
    return sol


def carregar_inicial(path, caminho_instancia, ctx, *, seed_esperada=None, sha256_esperado=None,
                     manifesto_obrigatorio=False):
    from timetable.experiments.catalogo import caminho_output

    path = caminho_output(path)
    from timetable.experiments.iniciais import resolver_inicial
    fisico = resolver_inicial(path)
    if not fisico.is_file():
        raise FileNotFoundError(
            f"Solução inicial ausente: {path}. Copie uma inicial compatível ou prepare "
            f"uma nova com --etapa construir --dir-construtivos \"{path.parent.parent}\"."
        )
    from timetable.experiments.iniciais import conferir_identidade

    dados = fisico.read_bytes()
    conferir_identidade(path, dados, seed_esperada=seed_esperada,
                       sha256_esperado=sha256_esperado,
                       manifesto_obrigatorio=manifesto_obrigatorio)
    payload = json.loads(dados)
    if payload.get("tipo") != "melhor_construtivo" or payload.get("versao") not in (1, 2):
        raise ValueError("Formato de solução inicial incompatível; gere novamente os construtivos.")
    if payload.get("instancia_sha256") != sha256_arquivo(caminho_instancia):
        raise ValueError("A instância mudou; gere novamente os construtivos.")
    if not assinatura_modelo_compativel(payload.get("modelo_sha256")):
        raise ValueError(
            "O código de construção/validação/FO mudou; gere novamente os construtivos."
        )
    if (
        payload.get("perfil_pesos", {}).get("sha256") != ctx.perfil_pesos.get("sha256")
        or payload.get("pesos_soft") != ctx.pesos_soft
        or payload.get("variante_janelas") != ctx.avaliador.variante_janelas
    ):
        raise ValueError("Pesos ou variante diferentes da construção salva.")
    sol = restaurar_solucao(payload["melhor"]["solucao"], ctx)
    vincular_professores_fixos(sol, ctx.aulas)
    atual = ctx.avaliador.avaliar(sol)
    gravada = payload["melhor"]["avaliacao"]
    if atual.hard_ok != gravada["hard_ok"] or atual.soft_custos != gravada["soft_custos"]:
        raise ValueError("A avaliação reconstituída difere da avaliação salva.")
    return sol, payload


def diretorio_iniciais_padrao():
    """Diretório compartilhado pela CLI, irace e ferramentas experimentais."""
    from timetable.experiments.catalogo import caminho_output
    from timetable.experiments.config_io import carregar_config_experimento

    raiz = Path(__file__).resolve().parents[2]
    config = carregar_config_experimento(raiz / "config" / "ufes" / "experimento.toml")
    path = Path(config["execucao"]["dir_construtivos"])
    return caminho_output(path if path.is_absolute() else raiz / path)


def carregar_inicial_padrao(caminho_instancia, ctx):
    """Mesmo arquivo inicial para perfilamento, ablação, confronto e produção."""
    from timetable.experiments.config_io import carregar_config_experimento
    from timetable.experiments.construcao import caminho_inicial

    raiz = Path(__file__).resolve().parents[2]
    config = carregar_config_experimento(raiz / "config/ufes/experimento.toml")["execucao"]
    instancia = Path(caminho_instancia)
    if not instancia.is_absolute():
        instancia = raiz / instancia
    return carregar_inicial(
        caminho_inicial(raiz, instancia, diretorio_iniciais_padrao()), instancia, ctx,
        seed_esperada=config["seed_construcao"],
        manifesto_obrigatorio=config["manifesto_iniciais_obrigatorio"],
    )


def ocorrencias_soft(avaliacao):
    """Eventos comparáveis: isolamento, turnos e padrões de sobrecarga.

    Estabilidades são eventos agregados por disciplina, com penalidade e detalhes.
    Uma alteração do conjunto participante aparece como evento resolvido + novo.
    """
    saida = []
    det = avaliacao["soft_detalhes"]
    for nome in ("estabilidade_sala", "estabilidade_horario"):
        for curso, info in det[nome]["por_curso"].items():
            if info["penalidade"] > 0:
                saida.append({"componente": nome, "curso": curso, "detalhes": info})
    for nome, grupo, dias in (
        ("compactacao_curriculo", "por_curriculo", "por_dia"),
        ("janelas_professor", "por_professor", "dias"),
    ):
        for entidade, info in det[nome][grupo].items():
            for dia, item in info[dias].items():
                # Permite ler ocorrências históricas sem reinterpretar a métrica.
                campo = "periodos_vagos" if "periodos_vagos" in item else "isoladas"
                for h in item[campo]:
                    saida.append(
                        {"componente": nome, "entidade": entidade, "dia": int(dia),
                         "horario": h, "tipo": campo}
                    )
    for item in det["optativas_turno"]["violacoes"]:
        saida.append({"componente": "optativas_turno", **item})
    for prof, info in det["sobrecarga_professor"]["por_professor"].items():
        for regra in ("dupla_jornada", "transicao_noturno_matutino"):
            for item in info[regra]:
                saida.append(
                    {
                        "componente": "sobrecarga_professor",
                        "professor": prof,
                        "regra": regra,
                        **item,
                    }
                )
    return saida


def comparar_estados(antes, depois):
    a, d = antes["avaliacao"], depois["avaliacao"]
    custos = {
        nome: {
            "antes": valor,
            "depois": d["soft_custos"][nome],
            "reducao": valor - d["soft_custos"][nome],
            "penalidade_antes": a["soft_penalidades"][nome],
            "penalidade_depois": d["soft_penalidades"][nome],
        }
        for nome, valor in a["soft_custos"].items()
    }
    mapa_a = {x["id_aula"]: x for x in antes["solucao"]["alocacoes"]}
    mapa_d = {x["id_aula"]: x for x in depois["solucao"]["alocacoes"]}
    mudancas = [
        {"id_aula": i, "antes": mapa_a.get(i), "depois": mapa_d.get(i)}
        for i in sorted(mapa_a.keys() | mapa_d.keys())
        if mapa_a.get(i) != mapa_d.get(i)
    ]

    def indexar(estado):
        return {
            json.dumps(x, sort_keys=True, ensure_ascii=False): x
            for x in ocorrencias_soft(estado["avaliacao"])
        }

    eventos_a, eventos_d = indexar(antes), indexar(depois)
    reducao = a["objetivo"] - d["objetivo"]
    return {
        "fo_antes": a["objetivo"],
        "fo_depois": d["objetivo"],
        "reducao_fo": reducao,
        "reducao_percentual": 100 * reducao / a["objetivo"] if a["objetivo"] else None,
        "comparacao_entre_admissiveis": a["hard_ok"] and d["hard_ok"],
        "por_componente": custos,
        "aulas_alteradas": len(mudancas),
        "mudancas": mudancas,
        "ocorrencias_resolvidas": [
            eventos_a[k] for k in sorted(eventos_a.keys() - eventos_d.keys())
        ],
        "ocorrencias_novas": [eventos_d[k] for k in sorted(eventos_d.keys() - eventos_a.keys())],
    }
