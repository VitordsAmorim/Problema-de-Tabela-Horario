"""Iniciais da aplicação de r02_elite004 na Brisingr."""

from __future__ import annotations

import json
import platform
from pathlib import Path

from timetable.experiments import estudo_construtivos, selecao_iniciais
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao.protocolo import ambiente
from timetable.experiments.irace_vix import etapa_preservada
from timetable.experiments.persistencia import sha256_bytes

CONFIG = "config/ufes/alns_r02_brisingr.json"
NOME = "VIX_20251"


def remedir_selecao(plano: dict, destino: Path, *, raiz: Path, codigo: dict) -> dict:
    """Reproduz exclusivamente as grades do treino original certificadas pela seleção."""
    origem = json.loads((raiz / CONFIG).read_bytes())["origem"]
    manifesto = (raiz / origem["manifesto"]).read_bytes()
    if sha256_bytes(manifesto) != origem["manifesto_arquivo_sha256"]:
        raise ValueError("Manifesto de seleção do r02 alterado")
    certificado = json.loads(manifesto)["plano"]
    historicas = certificado["particoes"]["treino"]
    if (not plano.get("iniciais_fixas")
            or sorted(plano["instancias"]) != sorted(historicas)):
        raise ValueError("A remedição exige as seis iniciais do treino original do ALNS")
    for nome in historicas:
        for campo in ("arquivo", "inicial", "inicial_sha256", "seed_construcao"):
            if plano["entradas"][nome][campo] != certificado["entradas"][nome][campo]:
                raise ValueError(f"Referência histórica divergente para {nome}: {campo}")
    return selecao_iniciais._remedir_grades(plano, destino, raiz=raiz, codigo=codigo)


def preparar_vix_20251(entrada: dict, pasta: Path, *, raiz: Path, codigo: dict) -> dict:
    """Executa ou retoma o estudo de 400 construções e publica a grade selecionada."""
    if entrada["arquivo"] != f"data/instances/ufes/{NOME}.txt":
        raise ValueError(f"O estudo de construção requer a entrada {NOME}")
    estudo = pasta / "estudo_vix_20251"
    if not (pasta / "selecao_vix_20251.json").exists():
        estudo_construtivos.executar(
            estudo, raiz, [NOME], list(range(1001, 1101)), None, codigo, ambiente(),
        )

    def exportar(destino: Path) -> dict:
        conjunto = destino / "construtivos"
        selecao = selecao_iniciais.exportar(estudo, conjunto, raiz=raiz)["selecao"][NOME]
        arquivo = conjunto / selecao["arquivo"]
        return {
            "entrada": {**entrada, "inicial": arquivo.relative_to(raiz).as_posix(),
                        "inicial_sha256": sha256_arquivo(arquivo),
                        "seed_construcao": selecao["seed_construcao"],
                        "maquina_construcao": platform.node()},
            "estudo_sha256": sha256_arquivo(estudo / "manifesto_estudo.json"),
            "execucoes_sha256": sha256_arquivo(estudo / "execucoes.csv"),
        }

    resultado = etapa_preservada(pasta, "selecao_vix_20251", exportar)
    conferir_vix_20251(resultado["entrada"], pasta, raiz=raiz)
    return resultado["entrada"]


def conferir_vix_20251(entrada: dict, pasta: Path, *, raiz: Path) -> None:
    """Confere se a semente e a grade preparadas correspondem à seleção registrada."""
    recibo = json.loads((pasta / "selecao_vix_20251.json").read_bytes())
    resultado = recibo["resultado"]
    estudo = pasta / "estudo_vix_20251"
    manifesto = (estudo / "manifesto_estudo.json").read_bytes()
    if (sha256_bytes(manifesto) != resultado["estudo_sha256"]
            or sha256_arquivo(estudo / "execucoes.csv") != resultado["execucoes_sha256"]):
        raise ValueError(f"Fontes do estudo de construtivos de {NOME} alteradas")
    m = json.loads(manifesto)
    if (list(m["instancias"]) != [NOME] or m["instancias"][NOME]["particao"] != "treino"
            or m["sementes"] != list(range(1001, 1101)) or m["semente_referencia"] is not None
            or m["construtivos"] != list(estudo_construtivos.CONSTRUTIVOS)):
        raise ValueError(f"Estudo de {NOME} difere da matriz de 100 sementes e quatro métodos")
    for campo in ("arquivo", "inicial", "inicial_sha256", "seed_construcao", "maquina_construcao"):
        if entrada[campo] != resultado["entrada"][campo]:
            raise ValueError(f"Inicial de {NOME} diverge do estudo: {campo}")
    if sha256_arquivo(raiz / entrada["inicial"]) != entrada["inicial_sha256"]:
        raise ValueError(f"Grade selecionada de {NOME} alterada")
