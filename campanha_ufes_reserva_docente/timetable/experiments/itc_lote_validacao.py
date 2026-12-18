"""Certificação das grades UD2 e tempos até os alvos nas execuções do lote."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from pathlib import Path

from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia, ler_solucao

from .comparacao.analise import eventos
from .itc import envelope_avaliacao, solucao_da_grade
from .persistencia import escrever_atomico, sha256_bytes

SHA256_FONTE_VALIDADOR = "994234100519ace008926c55e08ede9c638dbb5fb054b7b2cda02de468cd345a"
_HARD = {
    "lectures": "Lectures",
    "conflicts": "Conflicts",
    "availability": "Availability",
    "room_occupation": "RoomOccupation",
}
_SOFT = {
    "room_capacity": "RoomCapacity",
    "minimum_working_days": "MinWorkingDays",
    "curriculum_compactness": "CurriculumCompactness",
    "room_stability": "RoomStability",
}
_ALVOS = (
    "atingiu_otimo",
    "atingiu_melhor_conhecido",
    "igualou_melhor_conhecido",
    "superou_melhor_conhecido",
    "tempo_primeira_melhor_s",
    "tempo_primeiro_melhor_conhecido_s",
    "tempo_primeiro_otimo_s",
    "prova_otimo",
)


def compilar_validador(raiz: Path, pasta: Path) -> Path:
    """Compila para uma pasta de trabalho exclusiva, fora do orçamento das buscas."""
    fonte = raiz / "tests/fixtures/itc2007/validator.cc"
    if sha256_bytes(fonte.read_bytes()) != SHA256_FONTE_VALIDADOR:
        raise ValueError("SHA-256 divergente na fonte do validador oficial")
    compilador = shutil.which("g++")
    if compilador is None:
        raise FileNotFoundError("g++ ausente para compilar o validador oficial")
    pasta.mkdir(parents=True, exist_ok=True)
    executavel = (pasta / "itc2007-validator.exe").resolve()
    processo = subprocess.run(
        [compilador, "-include", "cstdlib", "-O2", str(fonte.resolve()), "-o", str(executavel)],
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    if processo.returncode or not executavel.is_file():
        raise RuntimeError(f"Falha ao compilar o validador: {processo.stdout}\n{processo.stderr}")
    return executavel


def ler_referencias(arquivo: Path, instancias: dict[str, Path]) -> dict:
    """Agrega referências UD2 da mesma instância; somente provas participam dos dois limites."""
    catalogo = json.loads(arquivo.read_text(encoding="utf-8-sig"))
    if catalogo["problema"] != "itc2007_cbctt" or not isinstance(catalogo["referencias"], list):
        raise ValueError("Catálogo de referências ITC incompatível")
    resultado: dict = {}
    for caminho in instancias.values():
        nome = caminho.stem
        sha = sha256_bytes(caminho.read_bytes())
        if nome in resultado:
            if sha != resultado[nome]["instancia_sha256"]:
                raise ValueError(f"Entradas distintas com o mesmo nome {nome}")
            continue
        inferiores, superiores, provas = [], [], set()
        alertas = []
        for ref in catalogo["referencias"]:
            if ref["instancia"] != nome:
                continue
            if ref["variante"] != "UD2" or ref.get("instancia_sha256") != sha:
                alertas.append("Referência desconsiderada por variante ou SHA-256 divergente")
                continue
            tipo, valor = ref["tipo"], ref["valor"]
            if type(valor) is not int or valor < 0:
                raise ValueError(f"Valor de referência UD2 inválido para {nome}: {valor!r}")
            if tipo == "limite_inferior":
                inferiores.append(valor)
            elif tipo == "melhor_conhecido":
                superiores.append(valor)
            elif tipo == "otimo_provado":
                inferiores.append(valor)
                superiores.append(valor)
                provas.add(valor)
            else:
                raise ValueError(f"Tipo de referência desconhecido para {nome}: {tipo}")
        lb, ub = max(inferiores, default=None), min(superiores, default=None)
        coerentes = not (lb is not None and ub is not None and lb > ub)
        if not coerentes:
            alertas.append("Limite inferior excede o melhor conhecido ou provas divergem")
        otimo = ub if coerentes and ub is not None and (provas or lb == ub or ub == 0) else None
        resultado[nome] = {
            "instancia_sha256": sha,
            "limite_inferior": lb,
            "melhor_conhecido": ub,
            "otimo_referencia": otimo,
            "referencias_coerentes": coerentes,
            "otimo_publicado": otimo if provas else None,
            "alertas_referencia": " | ".join(dict.fromkeys(alertas)),
        }
    return resultado


def _unico(padrao: str, texto: str, nome: str) -> re.Match[str]:
    encontrados = list(re.finditer(padrao, texto, re.MULTILINE))
    if len(encontrados) != 1:
        raise RuntimeError(f"Saída oficial sem campo único: {nome}")
    return encontrados[0]


def _conferir_oficial(
    linha: dict, validador: Path, instancia: Path, grade: Path, mensagens: list[str]
) -> None:
    """Roda o validador oficial na grade e copia para ``linha`` as 8 parcelas e o total.

    Reprova a grade se o validador encerrar com erro ou emitir avisos. A comparação com o
    avaliador Python é feita depois, em ``avaliar_execucao``.
    """
    processo = subprocess.run(
        [str(validador.resolve()), str(instancia.resolve()), str(grade.resolve())],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=60,
        check=False,
    )
    mensagens.extend(
        [
            f"returncode={processo.returncode}",
            "stdout:",
            processo.stdout,
            "stderr:",
            processo.stderr,
        ]
    )
    linha["validador_codigo"] = processo.returncode
    texto = processo.stdout
    contagens = re.findall(r"^There are (\d+) warnings!\s*$", texto, re.MULTILINE)
    linha["validador_warnings"] = max(
        [len(re.findall(r"^WARNING:", processo.stderr, re.MULTILINE)), *(int(n) for n in contagens)]
    )
    if processo.returncode:
        raise RuntimeError(f"Validador oficial encerrou com código {processo.returncode}")
    for prefixo, etiqueta, grupo, nomes in (
        ("Violations of", "hard", "hard", _HARD),
        ("Cost of", "soft", "soft", _SOFT),
    ):
        for chave, nome in nomes.items():
            campo = f"validador_{grupo}_{chave}"
            padrao = rf"^{prefixo} {nome} \({etiqueta}\) : (\d+)\s*$"
            linha[campo] = int(_unico(padrao, texto, nome)[1])
    resumo = _unico(r"^Summary: (?:Violations = (\d+), )?Total Cost = (\d+)\s*$", texto, "total")
    linha["validador_violacoes"] = int(resumo[1] or 0)
    linha["validador_fo"] = int(resumo[2])
    if linha["validador_warnings"]:
        raise ValueError("Validador oficial emitiu warnings")


def _tempos_e_alvos(linha: dict, registro: dict, fo: int) -> dict:
    conta = registro["contabilidade"]
    deslocamento = conta["deslocamento_curva_s"]
    limite = linha["limite_s"]
    medidas = (
        linha["tempo_total_s"],
        linha["tempo_busca_s"],
        linha["preparacao_s"],
        linha["construcao_creditada_s"],
        deslocamento,
        limite,
    )
    if (
        any(isinstance(v, bool) or not math.isfinite(v) or v < 0 for v in medidas)
        or limite <= 0
        or not math.isclose(deslocamento, linha["preparacao_s"] + linha["construcao_creditada_s"])
    ):
        raise ValueError("Contabilidade de tempo inválida")
    pontos = eventos(registro)
    if any(
        not math.isfinite(t) or t < deslocamento or not math.isfinite(f) or f < 0
        for t, f, _ in pontos
    ):
        raise ValueError("Evento de melhoria com tempo ou FO inválida")
    publicados = [(t, f) for t, f, _ in pontos if t <= min(limite, linha["tempo_total_s"])]
    if min((f for _, f in publicados), default=None) != fo:
        raise ValueError("Melhor FO do histórico dentro do prazo diverge da grade")
    primeira = min(t for t, f in publicados if f == fo)
    lb, ub = linha["limite_inferior"], linha["melhor_conhecido"]
    coerentes = linha["referencias_coerentes"]
    alerta = linha["alertas_referencia"]
    if lb is not None and fo < lb:
        coerentes = False
        alerta = " | ".join(filter(None, [alerta, "Grade factível abaixo do limite inferior"]))
    prova = None
    if fo == 0:
        prova = "fo_zero"
    elif coerentes and linha["otimo_publicado"] == fo:
        prova = "otimo_publicado"
    elif coerentes and lb == fo:
        prova = "limite_inferior"
    alvo = ub if coerentes else None
    return {
        "tempo_primeira_melhor_s": primeira,
        "tempo_primeiro_otimo_s": primeira if prova else None,
        "tempo_primeiro_melhor_conhecido_s": None
        if alvo is None
        else min((t for t, f in publicados if f <= alvo), default=None),
        "atingiu_melhor_conhecido": None if alvo is None else fo <= alvo,
        "igualou_melhor_conhecido": None if alvo is None else fo == alvo,
        "superou_melhor_conhecido": None if alvo is None else fo < alvo,
        "atingiu_otimo": True if prova else (False if alvo is not None and fo > alvo else None),
        "prova_otimo": prova,
        "alertas_referencia": alerta,
        "referencias_coerentes": coerentes,
    }


def avaliar_execucao(
    registro: dict,
    instancia: Path,
    grade: Path | None,
    validador: Path,
    referencias: dict,
    log: Path,
) -> dict:
    """Certifica a grade exportada e associa a FO ao primeiro evento factível dentro do prazo."""
    tipo = registro.get("tipo", "")
    orcamento = registro.get("orcamento", {})
    conta = registro.get("contabilidade", {})
    tempos = registro.get("tempos_s", {})
    metodo = {"execucao_alns": "alns", "execucao_brkga": "brkga"}.get(tipo)
    linha = {
        "status_validacao": "invalida",
        "erro_validacao": None,
        "grade_certificada": False,
        "instancia_sha256": None,
        "grade_sha256": None,
        "fo": None,
        "hard_ok": None,
        "faltantes": None,
        "excedentes": None,
        "fo_recalculada": None,
        "validador_codigo": None,
        "validador_warnings": None,
        "validador_fo": None,
        "validador_violacoes": None,
        "validador_sha256": None,
        "tempo_total_s": tempos.get("total_contabilizado"),
        "tempo_busca_s": tempos.get(metodo) if metodo else None,
        "iteracoes": orcamento.get("iters_executadas"),
        "geracoes": orcamento.get("geracoes_completas"),
        "avaliacoes": orcamento.get("avaliacoes"),
        "avaliacoes_iniciadas": orcamento.get("avaliacoes_iniciadas"),
        "avaliacoes_factiveis": registro.get("brkga", {}).get("avaliacoes_factiveis"),
        "orcamento_completo": orcamento.get("orcamento_completo"),
        "motivo_parada": orcamento.get("motivo_parada"),
        **{k: conta.get(k) for k in ("limite_s", "preparacao_s", "construcao_creditada_s")},
        **dict.fromkeys(_ALVOS),
        **dict.fromkeys(
            (
                "limite_inferior",
                "melhor_conhecido",
                "otimo_referencia",
                "otimo_publicado",
                "alertas_referencia",
                "referencias_coerentes",
            )
        ),
    }
    for grupo, nomes in (("hard", _HARD), ("soft", _SOFT)):
        for chave in nomes:
            linha[f"{grupo}_{chave}"] = linha[f"validador_{grupo}_{chave}"] = None
    mensagens = [f"instancia={instancia}", f"grade={grade}", f"validador={validador}"]
    try:
        sha = sha256_bytes(instancia.read_bytes())
        linha["instancia_sha256"] = sha
        ref = referencias[instancia.stem]
        if (
            not metodo
            or registro["problema"] != "itc2007_cbctt"
            or registro.get("variante", "UD2") != "UD2"
            or registro["instancia_sha256"] != sha
            or ref["instancia_sha256"] != sha
        ):
            raise ValueError("Método, modelo UD2 ou hash de instância incompatível")
        linha.update(ref)
        if grade is None:
            if (
                tipo != "execucao_brkga"
                or registro["depois"] is not None
                or registro["execucao_status"] != "concluida"
                or not linha["orcamento_completo"]
                or eventos(registro)
                or linha["avaliacoes_factiveis"]
            ):
                raise ValueError("Grade ausente em execução com incumbente ou incompleta")
            linha["status_validacao"] = "sem_solucao"
        else:
            modelo = ler_instancia(instancia)
            linha["grade_sha256"] = sha256_bytes(grade.read_bytes())
            linha["validador_sha256"] = sha256_bytes(validador.read_bytes())
            # 1. Validador oficial: lê o .ctt e o TXT e informa as 8 parcelas e o total.
            _conferir_oficial(linha, validador, instancia, grade, mensagens)
            # 2. Avaliador Python: lê o mesmo TXT e recalcula as 8 parcelas do zero.
            solucao = ler_solucao(grade, modelo)
            av = avaliar(modelo, solucao)
            linha.update(
                fo_recalculada=av.objetivo,
                faltantes=av.aulas_faltantes,
                excedentes=av.aulas_excedentes,
                hard_ok=av.hard_ok,
            )
            # 3. Cada parcela e o total precisam ser iguais nos dois avaliadores.
            for grupo, componentes in (("hard", av.violacoes_hard), ("soft", av.custos)):
                for chave, valor in componentes.items():
                    linha[f"{grupo}_{chave}"] = valor
                    if linha[f"validador_{grupo}_{chave}"] != valor:
                        raise ValueError(f"Parcela oficial divergente: {grupo}.{chave}")
            if linha["validador_fo"] != av.objetivo or linha["validador_violacoes"] != sum(
                av.violacoes_hard.values()
            ):
                raise ValueError("Total divergente no validador oficial")
            # 4. O TXT precisa conter a mesma grade guardada no registro da execução.
            final = registro["depois"]
            gravada = solucao_da_grade(final["solucao"])
            if (
                not av.hard_ok
                or final["solucao"]["nao_alocadas"]
                or sorted(solucao.alocacoes) != sorted(gravada.alocacoes)
            ):
                raise ValueError("Grade inviável ou diferente da solução canônica do registro")
            esperada = envelope_avaliacao(av)
            for k in (
                "objetivo",
                "hard_ok",
                "soft_custos",
                "soft_penalidades",
                "violacoes_hard",
                "stats",
            ):
                if final["avaliacao"][k] != dict(esperada)[k]:
                    raise ValueError(f"Reavaliação da grade difere do registro: {k}")
            # 5. Instância, grade e validador não podem ter mudado durante a conferência.
            if (
                sha256_bytes(grade.read_bytes()) != linha["grade_sha256"]
                or sha256_bytes(instancia.read_bytes()) != sha
            ):
                raise ValueError("Entrada ou grade alterada durante a certificação")
            if sha256_bytes(validador.read_bytes()) != linha["validador_sha256"]:
                raise RuntimeError("Executável do validador alterado durante a certificação")
            linha.update(_tempos_e_alvos(linha, registro, av.objetivo))
            linha.update(grade_certificada=True, status_validacao="certificada", fo=av.objetivo)
    except (ValueError, TypeError, KeyError) as exc:
        linha["erro_validacao"] = f"{type(exc).__name__}: {exc}"
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        linha.update(status_validacao="erro_tecnico", erro_validacao=f"{type(exc).__name__}: {exc}")
        if isinstance(exc, subprocess.TimeoutExpired):
            mensagens.extend([f"stdout parcial: {exc.stdout!r}", f"stderr parcial: {exc.stderr!r}"])
        raise
    finally:
        mensagens.extend(
            [
                f"status={linha['status_validacao']}",
                f"erro={linha['erro_validacao']}",
                json.dumps(linha, ensure_ascii=False, sort_keys=True),
            ]
        )
        escrever_atomico(log, ("\n".join(mensagens) + "\n").encode("utf-8"))
    return linha
