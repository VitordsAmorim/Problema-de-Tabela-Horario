"""Matriz, separação de representações e recibos dos pilotos ICCSA."""

import subprocess
from collections import Counter, defaultdict
from functools import partial
from pathlib import Path

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import pilotos_iccsa as pilotos
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.irace_vix import etapa_preservada

pytestmark = pytest.mark.rapido


def test_matriz_comum_de_treino_e_representacoes(tmp_path):
    planos = pilotos.planos_pilotos(RAIZ)
    tarefas = pilotos.fila(planos)
    ufes = planos["ufes"]
    itc = planos[pilotos.ITC]
    assert ufes["alns"]["configuracoes"][0]["id"] == "r02_elite004"
    assert ufes["alns"]["horizonte_resfriamento_iteracoes"] == 4757
    assert ufes["brkga_uma_chave"]["configuracoes"][0]["id"] == "r02_elite002"
    assert set(ufes) == {"alns", "brkga_uma_chave"}
    assert set(itc) == {"alns", "brkga_uma_chave", "brkga_duas_chaves"}
    assert len({t["id"] for t in tarefas}) == len(tarefas) == 288
    assert {t["parallel"] for t in tarefas} == {1}
    assert set(itc["alns"]["instancias"]) == {f"comp{n:02d}" for n in range(1, 15)}
    assert set(ufes["alns"]["instancias"]) == {
        f"{campus}_{semestre}"
        for campus in ("ALG", "VIX") for semestre in ("20232", "20241", "20251")
    }
    for problema, grupo in planos.items():
        sementes = [76381011, 76381012, 76381013] if problema == "ufes" else [862601, 862602]
        repeticoes = 1 if problema == "ufes" else 3
        base = grupo["alns"]
        blocos = defaultdict(list)
        for tarefa in (t for t in tarefas if t["problema"] == problema):
            assert tarefa["limite_s"] == (480 if problema == "ufes" else 78)
            blocos[tarefa["instancia"], tarefa["seed"]].append(tarefa)
        assert set(blocos) == {(n, s) for n in base["instancias"] for s in sementes}
        primeiros = Counter()
        for bloco in blocos.values():
            primeiros[bloco[0]["braco"]] += 1
            for braco, plano in grupo.items():
                configs = [t["cfg"]["id"] for t in bloco if t["braco"] == braco]
                assert len(configs) == len(set(configs)) == repeticoes
                assert set(configs) == {cfg["id"] for cfg in plano["configuracoes"]}
        assert set(primeiros) == set(grupo)
        assert max(primeiros.values()) - min(primeiros.values()) <= 1

    caminhos = {pilotos.pasta_braco(tmp_path, p, b) for p, grupo in planos.items() for b in grupo}
    assert len(caminhos) == 5
    brkga = [itc["brkga_uma_chave"], itc["brkga_duas_chaves"]]
    assert [p["genes_por_aula"] for p in brkga] == [1, 2]
    assert {p["motor_brkga"] for p in brkga} == {"api_cpp"}
    assert len({p["decodificador_brkga"] for p in brkga}) == 2


@pytest.mark.parametrize("etapa", ["conferir", "status", "auditar-sementes"])
def test_consulta_do_piloto_na_brisingr_nao_cria_campanha(etapa, tmp_path, monkeypatch):
    planos = pilotos.planos_pilotos(RAIZ)
    entradas = planos[pilotos.ITC]["alns"]["entradas"].values()
    for relativo in [pilotos.VALIDADOR, pilotos.REFERENCIAS_ITC, *(e["arquivo"] for e in entradas)]:
        fonte = tmp_path / relativo
        fonte.parent.mkdir(parents=True, exist_ok=True)
        fonte.write_bytes((RAIZ / relativo).read_bytes())
    monkeypatch.setattr(pilotos, "RAIZ", tmp_path)
    monkeypatch.setattr(pilotos, "planos_pilotos", lambda _: planos)
    monkeypatch.setattr(pilotos.platform, "node", lambda: "Brisingr")
    monkeypatch.setattr(pilotos, "executar", lambda *args: pytest.fail("Iniciou a coleta"))
    assert pilotos.main([etapa]) == 0
    assert not (tmp_path / "outputs").exists()


def test_worker_retomado_preserva_tentativa_e_confere_artefatos(tmp_path, monkeypatch):
    tarefa = {"id": "p001", "braco": "brkga_duas_chaves", "seed": 862601}
    pedido = {"tarefa": tarefa}
    chamadas = []

    def simular_processo(args, **kwargs):
        pasta = Path(args[-1])
        assert kwargs["check"]
        assert args[-2] == "worker"
        assert ler(pasta / "pedido.json") == pedido
        chamadas.append(pasta.name)
        if len(chamadas) == 1:
            raise subprocess.CalledProcessError(1, args)
        gravar(pasta / "medicao.json", tarefa)

    monkeypatch.setattr(pilotos.subprocess, "run", simular_processo)
    medir = partial(pilotos._worker, pedido)
    with pytest.raises(subprocess.CalledProcessError):
        etapa_preservada(tmp_path, "p001", medir)
    assert not (tmp_path / "p001.json").exists()
    assert etapa_preservada(tmp_path, "p001", medir) == tarefa
    assert etapa_preservada(tmp_path, "p001", medir) == tarefa
    assert chamadas == ["001", "002"]
    assert (tmp_path / "p001/001/pedido.json").is_file()
    recibo = ler(tmp_path / "p001.json")
    gravar(tmp_path / recibo["pasta"] / "medicao.json", {"seed": 0})
    with pytest.raises(ValueError, match="Artefatos alterados"):
        etapa_preservada(tmp_path, "p001", medir)
    assert chamadas == ["001", "002"]


def test_worker_avulso_recusado_antes_de_abrir_pedido(tmp_path, monkeypatch):
    monkeypatch.delenv(pilotos.VARIAVEL_JOB, raising=False)
    with pytest.raises(ValueError, match="coordenador ativo"):
        pilotos.main(["worker", str(tmp_path)])
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("estado,completo", [("interrompida", True), ("concluida", False)])
def test_certificacao_recusa_registro_incompleto_com_grade(tmp_path, monkeypatch, estado, completo):
    registro = {"execucao_status": estado, "orcamento": {"orcamento_completo": completo},
                "depois": {"avaliacao": {"hard_ok": True}}}
    monkeypatch.setattr(pilotos, "listar_registros", lambda _: [tmp_path / "p001.json"])
    monkeypatch.setattr(pilotos, "ler_registro", lambda _: registro)
    with pytest.raises(ValueError, match="interrompida ou incompleta"):
        pilotos._certificar(tmp_path, {}, {"id": "p001"}, tmp_path, tmp_path / "validador")
