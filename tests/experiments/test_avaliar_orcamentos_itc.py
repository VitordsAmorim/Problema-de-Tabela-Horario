"""Orçamentos ITC: iniciais imutáveis, matriz pareada, vencedoras e interrupção."""

import csv
import json
from dataclasses import asdict, replace
from pathlib import Path
from zipfile import ZipFile

import openpyxl
import pytest

from scripts.experimentos import avaliar_orcamentos_itc as estudo
from scripts.experimentos.apoio_orcamentos import selecionar_melhores
from tests.apoio.itc import TOY
from timetable.experiments import itc
from timetable.experiments.itc_iniciais import preparar_inicial
from timetable.experiments.persistencia import serializar_json, sha256_bytes
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

pytestmark = pytest.mark.integracao


@pytest.fixture
def lote_itc(tmp_path, monkeypatch):
    raiz = estudo.RAIZ
    entradas = []
    refs = {}
    monkeypatch.setattr(estudo, "RAIZ", tmp_path)
    monkeypatch.setattr(itc, "raiz_dados", lambda: tmp_path)
    monkeypatch.setattr(estudo, "assinatura_codigo", lambda: "fontes_teste")
    monkeypatch.setattr(estudo.subprocess, "check_output", lambda *a, **kw: "commit_teste\n")
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.delenv("TIMETABLE_REPOSITORIO", raising=False)
    monkeypatch.delenv("TIMETABLE_CODIGO_JSON", raising=False)
    for relativo in ("config/itc2007/cb_ctt/experimento.toml",
                     "config/itc2007/cb_ctt/protocolo.toml", "requirements-lock.txt"):
        alvo = tmp_path / relativo
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes((raiz / relativo).read_bytes())
    for nome in ("comp01", "comp02"):
        entrada = tmp_path / f"data/instances/itc2007/cb_ctt/{nome}.ctt"
        entrada.parent.mkdir(parents=True, exist_ok=True)
        entrada.write_text(TOY, encoding="utf-8")
        entradas.append(entrada)
        ref, _ = preparar_inicial(
            entrada, tmp_path / "deposito", seed=42, parametros=ParametrosConstrucao(),
            codigo={"tipo": "checkout_descartavel"},
        )
        refs[nome] = {**ref, "deposito": "deposito", "base_deposito": "repositorio"}
    manifesto = tmp_path / "iniciais.json"
    manifesto.write_bytes(serializar_json({"problema": "itc2007_cbctt", "iniciais": refs}))
    originais = {p: p.read_bytes() for p in (manifesto, *entradas,
                 *list((tmp_path / "deposito/objetos").glob("*.json")))}
    args = ["--instancias", *map(str, entradas), "--manifesto-iniciais", str(manifesto),
            "--limites-tempo-s", "0.03", "0.06", "--sementes", "101", "211",
            "--excel-melhores", "--exportar-zip", str(tmp_path / "lote.zip")]
    return args, tmp_path, originais


def test_itc_matriz_mesmas_iniciais_quatro_abas_e_zip(lote_itc, monkeypatch):
    args, raiz, originais = lote_itc
    run = estudo.executar
    monkeypatch.setattr(estudo, "executar", lambda *a, **kw: pytest.fail("Busca na conferência"))
    estudo.main([*args, "--conferir"])
    assert not (raiz / ".tmp/testes/itc/alns/desempenho").exists()
    monkeypatch.setattr(estudo, "executar", run)
    estudo.main(args)
    atual = raiz / ".tmp/testes/itc/alns/desempenho/atual"
    rs = [ler_registro(p) for p in listar_registros(atual / "resultados")]
    assert len(rs) == 8
    params = estudo.carregar(raiz / "config/itc2007/cb_ctt/experimento.toml")[1]
    for r in rs:
        n = r["orcamento"]["tempo_max_s"]
        assert "iters_solicitadas" not in r["orcamento"]
        esperado = json.loads(serializar_json(asdict(replace(params, tempo_max_s=n))))
        assert r["parametros_alns"] == esperado
        assert r["problema"] == "itc2007_cbctt" and r["construcao"]["seed"] == 42
        assert r["orcamento"]["motivo_parada"] == "tempo"
        assert r["orcamento"]["horizonte_resfriamento_iteracoes"] == 740
        assert r["depois"]["avaliacao"]["hard_ok"]
        assert r["configuracao"]["pesos_soft"] == {
            "room_capacity": 1, "minimum_working_days": 5,
            "curriculum_compactness": 2, "room_stability": 1,
        }
    for nome in ("comp01", "comp02"):
        assert len({r["construcao"]["arquivo_sha256"] for r in rs
                    if Path(r["instancia"]).stem == nome}) == 1
    with (atual / "resumo.csv").open(encoding="utf-8-sig") as f:
        assert len(list(csv.DictReader(f))) == 4
    with (atual / "comparacoes_pareadas.csv").open(encoding="utf-8-sig") as f:
        assert len(list(csv.DictReader(f))) == 2
    with (atual / "melhores_por_instancia.csv").open(encoding="utf-8-sig") as f:
        melhores = list(csv.DictReader(f))
    assert len(melhores) == len(list((atual / "excel").glob("*.xlsx"))) == 2
    escolhidas = selecionar_melhores(rs, ["comp01", "comp02"])
    with ZipFile(raiz / "lote.zip") as z:
        manifesto = json.loads(z.read("manifesto.json"))
        assert "resultados/colecao.sqlite3" not in manifesto["arquivos"]
        for path in listar_registros(atual / "resultados"):
            for arquivo in (path, path.with_suffix(".txt")):
                relativo = arquivo.relative_to(atual).as_posix()
                assert relativo in manifesto["arquivos"]
                assert z.read(f"slot/{relativo}") == arquivo.read_bytes()
        for linha in melhores:
            r = escolhidas[linha["instancia"]]
            assert linha["run_id"] == r["run_id"]
            excel = atual / linha["excel"]
            assert sha256_bytes(excel.read_bytes()) == linha["excel_sha256"]
            assert linha["excel"] in manifesto["arquivos"]
            wb = openpyxl.load_workbook(excel)
            try:
                assert wb.sheetnames == ["Salas", "Curriculos", "Professores", "Análise FO"]
                assert wb["Análise FO"]["D16"].value == r["depois"]["avaliacao"]["objetivo"]
            finally:
                wb.close()
    assert all(p.read_bytes() == b for p, b in originais.items())
    anterior = (raiz / "lote.zip").read_bytes()
    with pytest.raises(SystemExit):
        estudo.main(args)
    assert (raiz / "lote.zip").read_bytes() == anterior


@pytest.mark.parametrize("falha", ["interrupcao", "fonte_alterada"])
def test_itc_falha_arquiva_parcial_e_preserva_conclusao(lote_itc, monkeypatch, falha):
    args, raiz, _ = lote_itc
    estudo.main(args)
    base = raiz / ".tmp/testes/itc/alns/desempenho"
    antigo = {p.relative_to(base / "atual").as_posix(): p.read_bytes()
              for p in (base / "atual/resultados").rglob("*") if p.is_file()}
    run = estudo.executar
    chamadas = 0

    def interromper(*a, **kw):
        nonlocal chamadas
        chamadas += 1
        if chamadas == 2:
            raise KeyboardInterrupt
        r = run(*a, **kw)
        if falha == "fonte_alterada":
            p = raiz / "config/itc2007/cb_ctt/experimento.toml"
            p.write_bytes(p.read_bytes() + b"\n# fonte alterada\n")
        return r

    monkeypatch.setattr(estudo, "executar", interromper)
    args[-1] = str(raiz / "parcial.zip")
    with pytest.raises(KeyboardInterrupt if falha == "interrupcao" else RuntimeError):
        estudo.main(args)
    assert {p.relative_to(base / "atual").as_posix(): p.read_bytes()
            for p in (base / "atual/resultados").rglob("*") if p.is_file()} == antigo
    with ZipFile(raiz / "parcial.zip") as z:
        assert not json.loads(z.read("slot/resumo.json"))["completo"]
        assert json.loads(z.read("slot/estado.json"))["estado"] == "falhou"
        assert not any(n.endswith(".xlsx") for n in z.namelist())
    with ZipFile(raiz / "parcial_anterior.zip") as z:
        for relativo, dados in antigo.items():
            assert z.read(f"slot/{relativo}") == dados


def test_itc_recusa_configuracao_ufes_antes_de_buscar(lote_itc):
    args, _, _ = lote_itc
    cfg = Path(estudo.__file__).resolve().parents[2] / "config/ufes/experimento.toml"
    with pytest.raises(ValueError, match="Configuração não é ITC"):
        estudo.main([*args, "--config", str(cfg)])
