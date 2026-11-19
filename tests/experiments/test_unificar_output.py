"""Migração dos documentos locais sem perda de bytes nem sobrescrita divergente."""

import shutil
import subprocess

import pytest

from tests.apoio.caminhos import RAIZ

pytestmark = pytest.mark.rapido
SCRIPT = RAIZ / "scripts/manutencao/unificar_pasta_output.ps1"


def executar(raiz, *argumentos):
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if shell is None:
        pytest.skip("Migração Windows exige PowerShell")
    return subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-File", str(SCRIPT), "-Raiz", str(raiz), *argumentos],
        capture_output=True, timeout=30,
    )


def gravar(arquivo, conteudo):
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_bytes(conteudo)


def test_migra_bytes_e_remove_apenas_duplicatas_identicas(tmp_path):
    origem = tmp_path / "output/pdf"
    destino = tmp_path / "outputs/documentacao/brkga"
    gravar(origem / "guia.pdf", b"%PDF\x00\xff\r\n")
    gravar(origem / "fontes_brkga/manifesto.json", b'{"prova":1}\r\n')
    gravar(destino / "guia.pdf", b"%PDF\x00\xff\r\n")
    r = executar(tmp_path)
    assert r.returncode == 0, r.stderr
    assert not (tmp_path / "output").exists()
    assert (destino / "guia.pdf").read_bytes() == b"%PDF\x00\xff\r\n"
    assert (destino / "fontes_brkga/manifesto.json").read_bytes() == b'{"prova":1}\r\n'
    assert executar(tmp_path).returncode == 0


def test_colisao_divergente_impede_qualquer_movimento(tmp_path):
    origem = tmp_path / "output/pdf"
    destino = tmp_path / "outputs/documentacao/brkga"
    gravar(origem / "a.pdf", b"unico")
    gravar(origem / "z.pdf", b"antigo")
    gravar(destino / "z.pdf", b"novo")
    assert executar(tmp_path).returncode != 0
    assert (origem / "a.pdf").read_bytes() == b"unico"
    assert (origem / "z.pdf").read_bytes() == b"antigo"
    assert (destino / "z.pdf").read_bytes() == b"novo"
    assert not (destino / "a.pdf").exists()


def test_conferir_nao_move_e_material_desconhecido_e_preservado(tmp_path):
    origem = tmp_path / "output/pdf/guia.pdf"
    gravar(origem, b"guia")
    assert executar(tmp_path, "-Conferir").returncode == 0
    assert origem.read_bytes() == b"guia"
    assert not (tmp_path / "outputs").exists()
    gravar(tmp_path / "output/evidencia.json", b"evidencia")
    assert executar(tmp_path).returncode != 0
    assert origem.read_bytes() == b"guia"
    assert (tmp_path / "output/evidencia.json").read_bytes() == b"evidencia"
