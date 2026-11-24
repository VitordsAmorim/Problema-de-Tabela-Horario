"""Uma falha deixa a campanha parcial e permite retomar só o solver pendente."""

import csv
import json
import subprocess
from argparse import Namespace
from pathlib import Path

import pytest

from tests.apoio.milp import MICRO, exigir
from timetable.experiments import milp_campanha as campanha
from timetable.experiments.construcao import preparar_construtivos
from timetable.experiments.iniciais import registrar_manifesto
from timetable.experiments.persistencia import sha256_bytes
from timetable.experiments.registros import listar_registros
from timetable.experiments.revisoes import identificar
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.integracao


def test_resolve_micro_nos_tres_solvers_e_retoma_so_pendencia(repositorio, monkeypatch):
    for solver in campanha.SOLVERS:
        exigir(solver)
    monkeypatch.setattr(campanha, "RAIZ", repositorio)
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.delenv("TIMETABLE_CODIGO_JSON", raising=False)
    nome = "micro_milp"
    config = repositorio / "config/ufes"
    instancia = repositorio / f"data/instances/ufes/{nome}.txt"
    instancia.write_text(MICRO)
    refs = repositorio / "outputs/ufes/solucoes_construtivas/campanhas/micro/construtivos"
    inicial = refs / nome / "melhor.json"
    preparar_construtivos(montar_contexto(instancia), instancia, inicial, seed=42)
    registrar_manifesto(refs)
    entrada = {
        "arquivo": instancia.relative_to(repositorio).as_posix(), "particao": "treino",
        "instancia_sha256": sha256_bytes(instancia.read_bytes()),
        "referencia_fixas": inicial.relative_to(repositorio).as_posix(),
        "referencia_sha256": sha256_bytes(inicial.read_bytes()), "seed_construcao": 42,
    }
    (config / "protocolo.toml").write_text(
        'treino = ["micro_milp"]\navaliacao_final = []\n[instancias]\n'
    )
    (config / "milp_referencias.json").write_text(json.dumps({
        "pesos_sha256": sha256_bytes((config / "pesos_soft.toml").read_bytes()),
        "instancias": {nome: entrada, "toy_UFES": {}},
    }))
    for comando in (["add", "config/ufes", "data/instances/ufes"], [
        "-c", "user.name=Teste", "-c", "user.email=t@example.invalid", "commit", "-qm", "Micro",
    ]):
        subprocess.run(["git", *comando], cwd=repositorio, check=True, capture_output=True)
    plano = campanha.montar_plano(Namespace(instancias=[nome], tempo_max_s=2.0, seed=7))
    plano["codigo"] = identificar(repositorio)
    pasta = repositorio / "outputs/ufes/milp/campanhas/referencia_micro"
    chamadas = []

    def resolver(destino: Path, tarefa: dict, plano_sha: str) -> int:
        chamadas.append(tarefa["solver"])
        if chamadas == ["cplex", "highs"]:
            return 1
        campanha.trabalhador(destino, tarefa["id"], plano_sha)
        return 0

    assert campanha.rodar(repositorio, pasta, plano, resolver) == 1
    assert json.loads((pasta / "estado.json").read_bytes())["estado"] == "parcial"
    assert campanha.rodar(repositorio, pasta, plano, resolver) == 0
    assert chamadas == ["cplex", "highs", "glpk", "highs"]
    assert len(listar_registros(pasta / "resultados")) == 3
    assert json.loads((pasta / "estado.json").read_bytes())["estado"] == "completa"
    with (pasta / "analise/referencias.csv").open(encoding="utf-8-sig", newline="") as arquivo:
        ref, = csv.DictReader(arquivo)
    assert float(ref["fo_otima"]) == 0 and int(ref["execucoes_completas"]) == 3
    with pytest.raises(ValueError, match="protocolo"):
        campanha.rodar(repositorio, pasta, {**plano, "inicio_mip": True}, resolver)
