"""Seleção de rodadas, recuperação íntegra e proteção dos planos derivados."""

import json
import subprocess
from pathlib import Path

import pytest

from timetable.experiments.comparacao import cli, sintonia
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.protocolo import identidade

pytestmark = pytest.mark.rapido


def preparar_executor(tmp_path, monkeypatch):
    plano = modelo("ufes", "alns")
    plano.update(etapa="sintonia", tempo_total_s=10, seeds_irace=[101, 211, 307],
                 max_experiments=500, parallel=2)
    manifesto = {"plano": plano}
    manifesto["sha256"] = identidade(manifesto)
    sintonia.gravar(tmp_path / "manifesto.json", manifesto)
    monkeypatch.setattr(sintonia, "conferir", lambda _: manifesto)
    from timetable.experiments import catalogo

    registros = []
    monkeypatch.setattr(catalogo, "registrar_tarefa", lambda *a, **kw: registros.append(a[1]))
    comandos = []

    def executar(comando, **kwargs):
        comandos.append(comando)
        pasta = Path(comando[4])
        if comando[-1] != "--check":
            for nome in sintonia.ARQUIVOS_RODADA:
                (pasta / nome).write_text(nome, encoding="utf-8")
        return subprocess.CompletedProcess(comando, 0)

    monkeypatch.setattr(sintonia.subprocess, "run", executar)
    return manifesto, comandos, registros


def test_rodada_individual_nao_executa_outras_e_retomada_verifica_hash(tmp_path, monkeypatch):
    _, comandos, registros = preparar_executor(tmp_path, monkeypatch)
    sintonia.rodar_irace(tmp_path, "Rscript", numero_rodada=2)
    assert len(comandos) == 1 and comandos[0][8] == "211"
    assert comandos[0][1] == "--vanilla"
    assert not (tmp_path / "rodadas/r01").exists()
    assert not (tmp_path / "rodadas/r03").exists()
    sintonia.rodar_irace(tmp_path, "Rscript", numero_rodada=2)
    assert len(comandos) == 1 and registros == ["rodada02", "rodada02"]
    (tmp_path / "rodadas/r02/elites.csv").write_text("alterado", encoding="utf-8")
    with pytest.raises(ValueError, match="alterada"):
        sintonia.rodar_irace(tmp_path, "Rscript", numero_rodada=2)
    assert len(comandos) == 1


@pytest.mark.parametrize("numero", [0, -1, 4, True])
def test_indice_invalido_recusa_antes_de_abrir_rodada(tmp_path, monkeypatch, numero):
    _, comandos, _ = preparar_executor(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="entre 1 e 3"):
        sintonia.rodar_irace(tmp_path, "Rscript", numero_rodada=numero)
    assert not comandos and not (tmp_path / "rodadas").exists()


def test_check_nao_cria_estado_cientifico_nem_conclui_tarefas(tmp_path, monkeypatch):
    manifesto, comandos, registros = preparar_executor(tmp_path, monkeypatch)
    sintonia.rodar_irace(tmp_path, "Rscript", check=True)
    assert len(comandos) == 1 and comandos[0][-1] == "--check"
    assert not registros and not (tmp_path / "rodadas").exists()
    meta = sintonia.ler(tmp_path / "verificacao_irace/r01/verificada.json")
    assert meta["seed_target"] == 1234567 and meta["manifesto_sha256"] == manifesto["sha256"]
    assert not (tmp_path / "verificacao_irace/r01/concluida.json").exists()


def test_check_falho_nao_recebe_comprovante(tmp_path, monkeypatch):
    preparar_executor(tmp_path, monkeypatch)

    def falhar(*args, **kwargs):
        raise RuntimeError("Target falhou")

    monkeypatch.setattr(sintonia.subprocess, "run", falhar)
    with pytest.raises(RuntimeError, match="Target falhou"):
        sintonia.rodar_irace(tmp_path, "Rscript", check=True)
    assert not (tmp_path / "verificacao_irace/r01/verificada.json").exists()


def test_selecao_exige_todas_rodadas_e_recibo_integro(tmp_path, monkeypatch):
    preparar_executor(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="Conclua a rodada 1"):
        sintonia.coletar_elites(tmp_path)
    sintonia.rodar_irace(tmp_path, "Rscript", numero_rodada=1)
    arquivo = tmp_path / "rodadas/r01/concluida.json"
    meta = json.loads(arquivo.read_bytes())
    meta["sha256"].pop("elites.csv")
    sintonia.gravar(arquivo, meta)
    with pytest.raises(ValueError, match="incompleto"):
        sintonia.coletar_elites(tmp_path)


@pytest.mark.parametrize("comando", ["selecao", "final", "ablacao"])
def test_cli_nao_sobrescreve_plano_derivado(tmp_path, monkeypatch, comando):
    arquivo = tmp_path / "preservar.json"
    arquivo.write_text("decisões prévias", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["comparacao", comando, str(tmp_path), "--nome", "nova",
                                    "--sementes", "11", "17", "--saida", str(arquivo)])
    with pytest.raises(FileExistsError, match="não são sobrescritos"):
        cli.main()
    assert arquivo.read_text(encoding="utf-8") == "decisões prévias"


@pytest.mark.parametrize("check", [False, True])
def test_executor_encaminha_controles_explicitos_ao_r(tmp_path, monkeypatch, check):
    manifesto, comandos, _ = preparar_executor(tmp_path, monkeypatch)
    manifesto["plano"]["racing"].update(nbIterations=2, minNbSurvival=2)
    sintonia.rodar_irace(tmp_path, "Rscript", numero_rodada=1, check=check)
    assert comandos[0][18:20] == ["2", "2"]
    assert (comandos[0][-1] == "--check") == check
