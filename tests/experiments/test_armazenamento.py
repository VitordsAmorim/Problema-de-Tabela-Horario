"""Verifica substituição segura dos slots, preservação de falhas e proteção das campanhas."""
import json
from pathlib import Path

import pytest

from timetable.experiments.armazenamento import area_preservada, area_teste, caminho_teste
from timetable.experiments.catalogo import resolver_campanha

pytestmark = pytest.mark.integracao


def test_repeticoes_substituem_sem_acumular(tmp_path):
    for i in range(4):
        with area_teste(tmp_path, "alns") as pasta:
            (pasta / f"resultado_{i}.txt").write_text(str(i))
    base = caminho_teste(tmp_path, "alns")
    assert sorted(p.name for p in base.iterdir()) == ["atual", "politica.json"]
    assert sorted(p.name for p in (base / "atual").iterdir()) == [
        "estado.json", "resultado_3.txt"
    ]


def test_falha_preserva_sucesso_e_so_ultima_falha(tmp_path):
    with area_teste(tmp_path, "alns") as pasta:
        (pasta / "grade.json").write_bytes(b"original")
    for i in range(2):
        with pytest.raises(RuntimeError):
            with area_teste(tmp_path, "alns") as pasta:
                (pasta / f"falha_{i}").touch()
                raise RuntimeError("falha simulada")
    base = caminho_teste(tmp_path, "alns")
    assert (base / "atual/grade.json").read_bytes() == b"original"
    assert not (base / "falha/falha_0").exists()
    assert (base / "falha/falha_1").exists()
    assert not (base / "em_uso.lock").exists()


def test_concorrencia_na_mesma_area_e_recusada(tmp_path):
    with area_teste(tmp_path, "alns"):
        with pytest.raises(FileExistsError):
            with area_teste(tmp_path, "alns"):
                pytest.fail("Duas execuções na mesma área")


def test_pasta_sem_marcador_nao_e_alterada(tmp_path):
    pasta = caminho_teste(tmp_path, "alns")
    pasta.mkdir(parents=True)
    (pasta / "importante").write_text("preservar")
    with pytest.raises(ValueError, match="sem identificação"):
        with area_teste(tmp_path, "alns"):
            pass
    assert (pasta / "importante").read_text() == "preservar"


def test_campanha_nunca_e_sobrescrita(tmp_path):
    with area_preservada(tmp_path, "irace_01") as pasta:
        (pasta / "resultado.json").write_bytes(b"preservado")
    with pytest.raises(FileExistsError):
        with area_preservada(tmp_path, "irace_01"):
            pass
    final = resolver_campanha(tmp_path, "irace_01")
    assert final.parent.name == "campanhas"
    assert json.loads((final / "estado.json").read_text())["estado"] == "parcial"
    assert (final / "resultado.json").read_bytes() == b"preservado"


def test_bloqueio_transitorio_windows_e_retentado(tmp_path, monkeypatch):
    from timetable.experiments import armazenamento

    original = Path.rename
    chamadas = []

    def bloquear_uma_vez(self, destino):
        if self.name == "em_execucao" and not chamadas:
            chamadas.append(self)
            erro = PermissionError("arquivo temporariamente ocupado")
            erro.winerror = 5
            raise erro
        return original(self, destino)

    monkeypatch.setattr(Path, "rename", bloquear_uma_vez)
    monkeypatch.setattr(armazenamento.time, "sleep", lambda _: None)
    with area_teste(tmp_path, "alns") as pasta:
        (pasta / "resultado").touch()
    assert chamadas
    assert (caminho_teste(tmp_path, "alns") / "atual/resultado").exists()


def test_falha_na_promocao_restaura_ultima_saida(tmp_path, monkeypatch):
    with area_teste(tmp_path, "alns") as pasta:
        (pasta / "resultado").write_text("original")
    original = Path.rename

    def falhar(self, destino):
        if self.name == "em_execucao":
            raise OSError("falha de publicação")
        return original(self, destino)

    monkeypatch.setattr(Path, "rename", falhar)
    with pytest.raises(OSError, match="publicação"):
        with area_teste(tmp_path, "alns") as pasta:
            (pasta / "resultado").write_text("novo")
    base = caminho_teste(tmp_path, "alns")
    assert (base / "atual/resultado").read_text() == "original"
    assert not (base / "em_uso.lock").exists()


@pytest.mark.parametrize("nome", ["../iniciais", "a/b", "C:\\dados", ".."])
def test_recusa_nomes_fora_da_area(tmp_path, nome):
    with pytest.raises(ValueError):
        with area_teste(tmp_path, nome):
            pass


def test_cli_reutiliza_resultado_e_preserva_registro_nomeado(tmp_path, monkeypatch):
    from tests.apoio.caminhos import INSTANCIA_TOY
    from timetable import cli
    from timetable.experiments import revisoes
    from timetable.experiments.registros import listar_registros, registro_existe

    monkeypatch.setattr(cli, "RAIZ_SAIDAS", tmp_path)
    monkeypatch.setattr(cli, 'relancar', lambda *a, **kw: None)
    monkeypatch.setattr(revisoes, 'codigo_em_execucao',
                        lambda raiz: {'tipo': 'checkout_descartavel', 'raiz': str(raiz)})
    monkeypatch.setattr(revisoes, 'raiz_dados', lambda: tmp_path)
    base = [str(INSTANCIA_TOY), "--seed", "42", "--criterio-parada", "iteracoes"]
    cli.main([*base, "--etapa", "construir"])
    cli.main([*base, "--etapa", "alns", "--iters", "3"])
    destino = caminho_teste(tmp_path, "alns") / "atual/resultados/toy_UFES/ultimo.json"
    assert registro_existe(destino)
    cli.main([*base, "--etapa", "alns", "--iters", "3"])
    assert len(listar_registros(caminho_teste(tmp_path, "alns"))) == 1
    inicial = caminho_teste(tmp_path, "construtivo") / "atual/iniciais/toy_UFES/melhor.json"
    cli.main([*base, "--etapa", "alns", "--iters", "3", "--preservar", "avaliacao",
              "--solucao-inicial", str(inicial)])
    with pytest.raises(FileExistsError):
        cli.main([*base, "--etapa", "alns", "--iters", "3", "--preservar", "avaliacao"])
