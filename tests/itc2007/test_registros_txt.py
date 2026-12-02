"""Melhor de cada execução em TXT oficial, integridade e leitura de coleções históricas."""

import copy
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

import pytest

from tests.apoio.itc import TOY, conferir_oficial, simular_segundo_por_iteracao
from timetable.experiments import alns_registros, itc_registros
from timetable.experiments.itc import (
    envelope_avaliacao,
    executar,
    exportar_oficial,
    solucao_da_grade,
)
from timetable.experiments.itc_iniciais import preparar_inicial
from timetable.experiments.persistencia import serializar_json
from timetable.experiments.registros import (
    consolidar_registros,
    exportar_tabela,
    ler_registro,
    listar_registros,
    registro_existe,
    salvar_registro,
)
from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia, ler_solucao
from timetable.solver.alns.itc2007.algoritmo import buscar
from timetable.solver.alns.itc2007.config import ParametrosALNS
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

pytestmark = pytest.mark.integracao


@pytest.fixture
def execucao(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple:
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(tmp_path))
    entrada = tmp_path / "toy.ctt"
    entrada.write_text(TOY, encoding="utf-8")
    codigo = {"tipo": "checkout_descartavel"}
    ref, _ = preparar_inicial(
        entrada, tmp_path / "iniciais", seed=42,
        parametros=ParametrosConstrucao(), codigo=codigo,
    )
    manifesto = tmp_path / "manifesto.json"
    manifesto.write_bytes(serializar_json({
        "problema": "itc2007_cbctt", "iniciais": {"toy": {
            **ref, "deposito": "iniciais", "base_deposito": "repositorio",
        }},
    }))
    simular_segundo_por_iteracao(monkeypatch)
    parametros = ParametrosALNS(tempo_max_s=12)
    registro = executar(
        entrada, manifesto, seed=7, seed_construcao=42, parametros=parametros,
        codigo=codigo, destino=tmp_path / "resultados", run_id="seed7", perfil="diagnostico",
    )
    return entrada, manifesto, parametros, registro, tmp_path / "resultados/toy/seed7.json"


def test_txt_preserva_busca_componentes_grade_e_orcamento(execucao: tuple, oficial: Path) -> None:
    entrada, _, parametros, registro, path = execucao
    inst = ler_instancia(entrada)
    controle = buscar(inst, solucao_da_grade(registro["antes"]["solucao"]),
                      seed=7, parametros=parametros)
    lido = ler_registro(path, detalhar=True)
    assert lido["depois"]["avaliacao"] == envelope_avaliacao(controle.avaliacao)
    assert solucao_da_grade(lido["depois"]["solucao"]) == controle.solucao
    assert lido["alns"]["trajetoria"] == controle.trajetoria
    assert lido["orcamento"]["iters_executadas"] == controle.iteracoes == 12
    assert lido["orcamento"]["orcamento_completo"]
    assert lido["tempos_s"] == registro["tempos_s"]
    assert lido["parametros_alns"] == json.loads(serializar_json(registro["parametros_alns"]))
    assert lido["seed_alns"] == 7 and lido["construcao"]["seed"] == 42
    assert lido["alns"]["historico_fo"] == registro["alns"]["historico_fo"]
    conferir_oficial(oficial, entrada, path.with_suffix(".txt"), controle.avaliacao)


def test_target_temporal_pontua_fo_factivel_no_prazo(execucao, tmp_path, monkeypatch, capsys):
    from timetable.experiments.comparacao.adaptadores import custo_irace
    from tuning.irace.itc2007 import target

    entrada, manifesto, params, _, _ = execucao
    pasta = tmp_path / "piloto"
    pasta.mkdir()
    (pasta / "iniciais.json").write_bytes(manifesto.read_bytes())
    (pasta / "manifesto.json").write_bytes(serializar_json({
        "protocolo": {"treino": [entrada.stem], "seed_construcao": 42, "criterio_parada": "tempo"},
        "protocolo_sha256": "controle", "codigo": {"tipo": "checkout_descartavel"},
        "parametros_base": asdict(params),
    }))
    args = ["target", "--instancia", str(entrada), "--pasta", str(pasta),
            "--seed", "211", "--run-id", "teste"]
    for nome in ("destroy_fracao_max", "destroy_kappa", "regret_k", "ruido",
                 "selecao_reativa_delta", "temperatura_inicial", "temperatura_minima",
                 "penalidade_nao_alocada"):
        args.extend(["--" + nome.replace("_", "-"), str(getattr(params, nome))])
    monkeypatch.setattr(sys, "argv", args)
    target.main()
    custo = float(capsys.readouterr().out.strip())
    r = ler_registro(pasta / "resultados" / entrada.stem / "teste.json")
    assert r["orcamento"]["motivo_parada"] == "tempo"
    assert r["contabilidade"]["limite_s"] == params.tempo_max_s
    assert r["alns"]["cronograma_efetivo"]["parametrizacao"] == "absoluta"
    assert r["depois"]["avaliacao"]["hard_ok"] and custo_irace(r) == custo


@pytest.mark.parametrize("perfil", ["compacto", "diagnostico"])
def test_perfis_guardam_grade_apenas_no_txt(execucao: tuple, tmp_path: Path, perfil: str) -> None:
    _, _, _, registro, _ = execucao
    original = copy.deepcopy(registro)
    path = tmp_path / perfil / "toy/seed7.json"
    salvar_registro(path, registro, perfil=perfil)
    bruto = json.loads(path.read_bytes())
    assert bruto["_armazenamento"]["formato"] == "itc_txt_v1"
    assert "solucao" not in bruto["antes"] and "solucao" not in bruto["depois"]
    assert ("trajetoria" in bruto["alns"]) == (perfil == "diagnostico")
    assert ler_registro(path)["depois"] == original["depois"]
    assert registro == original
    assert not list(tmp_path.rglob("*.sqlite3"))


def test_duas_sementes_guardam_cada_best_e_csv(execucao: tuple, oficial: Path) -> None:
    entrada, manifesto, parametros, primeiro, path = execucao
    segundo = executar(
        entrada, manifesto, seed=8, seed_construcao=42, parametros=parametros,
        codigo={"tipo": "checkout_descartavel"}, destino=path.parent.parent, run_id="seed8",
    )
    paths = listar_registros(path.parent.parent)
    assert paths == [path, path.with_name("seed8.json")]
    for arquivo, esperado in zip(paths, (primeiro, segundo), strict=True):
        assert registro_existe(arquivo)
        lido = ler_registro(arquivo, detalhar=True)
        assert lido["depois"] == esperado["depois"]
        assert lido["depois"]["avaliacao"]["objetivo"] == min(
            ponto["objetivo"] for ponto in esperado["alns"]["historico_fo"]
        )
        avaliacao = avaliar(ler_instancia(entrada), solucao_da_grade(lido["depois"]["solucao"]))
        conferir_oficial(oficial, entrada, arquivo.with_suffix(".txt"), avaliacao)
    csv_path = exportar_tabela([ler_registro(p) for p in paths], path.parent / "execucoes.csv")
    with csv_path.open(encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    assert [linha["seed_alns"] for linha in linhas] == ["7", "8"]
    assert [float(linha["fo"]) for linha in linhas] == [
        r["depois"]["avaliacao"]["objetivo"] for r in (primeiro, segundo)
    ]
    assert len(list(path.parent.glob("*.txt"))) == 2
    assert consolidar_registros(path.parent.parent) == path.parent.parent


@pytest.mark.parametrize("falha", ["hash", "ausente", "referencia", "fo"])
def test_recusa_dados_adulterados(execucao: tuple, falha: str) -> None:
    _, _, _, _, path = execucao
    txt = path.with_suffix(".txt")
    if falha == "hash":
        txt.write_bytes(txt.read_bytes() + b"\n")
    elif falha == "ausente":
        txt.unlink()
    else:
        bruto = json.loads(path.read_bytes())
        if falha == "referencia":
            bruto["_armazenamento"]["solucao"]["arquivo"] = "../outra.txt"
        else:
            bruto["depois"]["avaliacao"]["objetivo"] += 1
        path.write_bytes(serializar_json(bruto))
    with pytest.raises((ValueError, FileNotFoundError)):
        ler_registro(path, detalhar=True)


def test_nao_sobrescreve_nem_perde_txt_isolado(execucao: tuple) -> None:
    _, _, _, registro, path = execucao
    txt = path.with_suffix(".txt")
    antes = path.read_bytes(), txt.read_bytes()
    with pytest.raises(FileExistsError):
        salvar_registro(path, registro)
    assert antes == (path.read_bytes(), txt.read_bytes())
    path.unlink()  # Simula interrupção entre a gravação do TXT e a publicação do JSON.
    with pytest.raises(FileExistsError):
        salvar_registro(path, registro)
    assert txt.read_bytes() == antes[1] and not path.exists()


def test_falha_na_publicacao_nao_deixa_execucao_parcial(
        execucao: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _, _, _, registro, _ = execucao
    path = tmp_path / "falha/toy/seed7.json"

    def falhar(*args: object) -> None:
        raise OSError("Falha simulada na escrita do JSON")

    monkeypatch.setattr(itc_registros, "escrever_atomico", falhar)
    with pytest.raises(OSError, match="Falha simulada"):
        salvar_registro(path, registro)
    assert not path.exists() and not path.with_suffix(".txt").exists()
    assert listar_registros(path.parent.parent) == []


def test_recusa_grade_parcial_antes_de_publicar(execucao: tuple, tmp_path: Path) -> None:
    entrada, _, _, registro, _ = execucao
    registro["depois"]["solucao"]["alocacoes"].pop()
    registro["depois"]["avaliacao"] = envelope_avaliacao(avaliar(
        ler_instancia(entrada), solucao_da_grade(registro["depois"]["solucao"])
    ))
    path = tmp_path / "recusado/toy/seed7.json"
    with pytest.raises(ValueError, match="factível"):
        salvar_registro(path, registro)
    assert not path.parent.exists()


def test_sqlite_historico_continua_legivel_sem_conversao(execucao: tuple, tmp_path: Path) -> None:
    entrada, _, _, registro, novo = execucao
    path = tmp_path / "historico/toy/seed7.json"
    alns_registros.salvar(path, registro, "compacto")
    colecao = path.parent.parent / "colecao.sqlite3"
    antes = colecao.read_bytes()
    assert not path.exists() and registro_existe(path)
    assert listar_registros(tmp_path) == [path, novo]
    historico = ler_registro(path, detalhar=True)
    assert historico["depois"] == ler_registro(novo, detalhar=True)["depois"]
    exportado = tmp_path / "historico.txt"
    exportar_oficial(historico, exportado)
    assert exportado.read_bytes() == novo.with_suffix(".txt").read_bytes()
    assert ler_solucao(exportado, ler_instancia(entrada)).alocacoes
    assert colecao.read_bytes() == antes
    with pytest.raises(FileExistsError):
        salvar_registro(path, registro)
    assert not path.with_suffix(".txt").exists()


def test_interrupcao_salva_best_sem_declarar_orcamento_completo(
        execucao: tuple, monkeypatch: pytest.MonkeyPatch, oficial: Path) -> None:
    from timetable.solver.alns.itc2007 import algoritmo

    entrada, manifesto, parametros, _, path = execucao

    def interromper(*args: object, **kwargs: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(algoritmo, "reparar", interromper)
    registro = executar(
        entrada, manifesto, seed=9, seed_construcao=42, parametros=parametros,
        codigo={"tipo": "checkout_descartavel"}, destino=path.parent.parent, run_id="seed9",
    )
    lido = ler_registro(path.with_name("seed9.json"), detalhar=True)
    assert lido["execucao_status"] == "interrompida"
    assert not lido["orcamento"]["orcamento_completo"]
    assert lido["depois"] == registro["depois"]
    assert lido["depois"]["avaliacao"] == registro["antes"]["avaliacao"]
    conferir_oficial(oficial, entrada, path.with_name("seed9.txt"), avaliar(
        ler_instancia(entrada), solucao_da_grade(lido["depois"]["solucao"])
    ))
