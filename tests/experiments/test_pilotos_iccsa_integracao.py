"""Os três adaptadores ITC do piloto avaliam a Toy e certificam sua grade fora da busca."""

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import pilotos_iccsa as piloto
from timetable.experiments.comparacao.campanha import ler
from timetable.experiments.comparacao.protocolo import identidade
from timetable.experiments.registros import ler_registro

pytestmark = pytest.mark.integracao


def test_medicao_certifica_os_tres_bracos_na_toy(tmp_path, monkeypatch, oficial):
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(tmp_path))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(piloto.compilar_api, "DESTINO", tmp_path / "api")
    compilacao = piloto.compilar_api.compilar()
    arquivo = "data/instances/itc2007/cb_ctt/toy.ctt"
    for rel in (arquivo, piloto.REFERENCIAS_ITC):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes((RAIZ / rel).read_bytes())
    codigo = {"tipo": "teste"}
    planos = piloto.planos_pilotos(RAIZ)[piloto.ITC]
    for p in planos.values():
        p.update(instancias=["toy"], entradas={"toy": {"arquivo": arquivo}}, tempo_total_s=2)
    controle = tmp_path / "outputs/itc/alns/campanhas/teste"
    planos["alns"]["entradas"] = piloto.preparar_itc(tmp_path, controle, planos["alns"], codigo)
    for i, (braco, p) in enumerate(planos.items()):
        pasta = controle / braco
        if p["metodo"] == "brkga":
            p["compilacao_api"] = p["perfil_brkga"]["compilacao_api"] = compilacao
        t = {"id": f"p{i:03d}", "instancia": "toy", "metodo": p["metodo"], "braco": braco,
             "problema": piloto.ITC, "cfg": p["configuracoes"][0], "seed": 42,
             "limite_s": 2, "parallel": 1}
        m = piloto._medir(tmp_path, {
            "plano": p, "tarefa": t, "codigo": codigo, "validador": str(oficial),
        }, pasta)
        prova = ler(pasta / "validacao.json")
        assert m["braco"] == braco and prova["status_validacao"] == "certificada"
        assert m["factivel"] and m["fo"] == prova["validador_fo"]
        assert identidade(ler_registro(tmp_path / m["registro"])) == m["registro_sha256"]
