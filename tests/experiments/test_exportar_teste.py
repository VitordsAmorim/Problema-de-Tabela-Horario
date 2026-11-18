"""Verifica que a exportação explícita preserva logs fora dos slots substituíveis."""
import hashlib
import json
from zipfile import ZipFile

import pytest

from scripts.manutencao.exportar_teste import exportar
from timetable.experiments.armazenamento import area_teste, caminho_teste

pytestmark = pytest.mark.rapido


def test_exportacao_explicita_preserva_log_apos_substituir_slot(tmp_path):
    base = caminho_teste(tmp_path, "diagnostico")
    with area_teste(tmp_path, "diagnostico") as pasta:
        (pasta / "execucao.log").write_bytes(b"evidencia\r\n")
        with pytest.raises(ValueError, match="uso"):
            exportar(base, tmp_path / "ativo.zip")
    assert not (tmp_path / "outputs").exists()
    pacote = exportar(base, tmp_path / "evidencia.zip")
    with area_teste(tmp_path, "diagnostico") as pasta:
        (pasta / "execucao.log").write_bytes(b"novo")
    with ZipFile(pacote) as zipado:
        manifesto = json.loads(zipado.read("manifesto.json"))
        assert zipado.read("slot/execucao.log") == b"evidencia\r\n"
        for nome, sha in manifesto["arquivos"].items():
            assert hashlib.sha256(zipado.read("slot/" + nome)).hexdigest() == sha
    with pytest.raises(FileExistsError):
        exportar(base, pacote)
    with pytest.raises(ValueError, match="dentro"):
        exportar(base, base / "atual/interno.zip")


def test_exporta_falha_sem_substituir_conclusao(tmp_path):
    with area_teste(tmp_path, "diagnostico") as pasta:
        (pasta / "ok").touch()
    with pytest.raises(RuntimeError), area_teste(tmp_path, "diagnostico") as pasta:
        (pasta / "execucao.log").write_text("falha")
        raise RuntimeError("controle")
    base = caminho_teste(tmp_path, "diagnostico")
    pacote = exportar(base, tmp_path / "falha.zip", estado="falha")
    with ZipFile(pacote) as zipado:
        assert json.loads(zipado.read("slot/estado.json"))["estado"] == "falhou"
    assert (base / "atual/ok").exists()
