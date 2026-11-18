"""Verifica pareamento de orçamentos, resumo factível e preservação das evidências."""
import copy
import csv
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts.experimentos import avaliar_orcamentos as estudo
from tests.apoio.caminhos import INSTANCIA_TOY
from timetable.experiments import armazenamento, catalogo
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.registros import ler_registro, listar_registros

pytestmark = pytest.mark.integracao


def redirecionar_outputs(monkeypatch, tmp_path, instancia=INSTANCIA_TOY):
    from timetable.experiments import revisoes
    from timetable.experiments.construcao import preparar_construtivos
    from timetable.experiments.iniciais import registrar_manifesto
    from timetable.problems.ufes.contexto import montar_contexto
    config = estudo.carregar_config_experimento(estudo.RAIZ / 'config/ufes/experimento.toml')
    iniciais = tmp_path / 'iniciais'
    preparar_construtivos(montar_contexto(instancia), instancia,
                          iniciais / instancia.stem / 'melhor.json', seed=42)
    registrar_manifesto(iniciais)
    config['execucao']['dir_construtivos'] = str(iniciais)
    monkeypatch.setattr(estudo, 'carregar_config_experimento', lambda _: config)
    monkeypatch.setattr(estudo, 'relancar', lambda *a, **kw: None)
    monkeypatch.setattr(revisoes, 'codigo_em_execucao',
                        lambda raiz: {'tipo': 'checkout_descartavel', 'raiz': str(raiz)})
    monkeypatch.setattr(revisoes, 'raiz_dados', lambda: tmp_path)
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(estudo, "area_teste", lambda _, *args, **kwargs:
                        armazenamento.area_teste(tmp_path, *args, **kwargs))
    monkeypatch.setattr(estudo, "area_preservada", lambda _, *args, **kwargs:
                        armazenamento.area_preservada(tmp_path, *args, **kwargs))
    monkeypatch.setattr(estudo, "caminho_teste", lambda _, *args, **kwargs:
                        armazenamento.caminho_teste(tmp_path, *args, **kwargs))
    monkeypatch.setattr(estudo, "resolver_campanha", lambda _, *args, **kwargs:
                        catalogo.resolver_campanha(tmp_path, *args, **kwargs))


def argumentos():
    return ["--instancias", str(INSTANCIA_TOY), "--sementes", "42",
            "--orcamentos", "2", "3", "--teto-s", "30"]


def test_orcamentos_descartaveis_reutilizam_slot_e_preservam_resultados(tmp_path, monkeypatch):
    redirecionar_outputs(monkeypatch, tmp_path)
    estudo.main(argumentos())
    estudo.main(argumentos())
    base = armazenamento.caminho_teste(tmp_path, "orcamentos", finalidade="desempenho")
    registros = listar_registros(base / "atual/resultados")
    assert len(registros) == 2
    assert sorted(ler_registro(p)["orcamento"]["iteracoes_executadas"] for p in registros) == [2, 3]
    assert not list(base.rglob("em_execucao"))


def test_orcamentos_cientificos_congelam_plano_pesos_inicial_e_concluem(tmp_path, monkeypatch):
    import json

    redirecionar_outputs(monkeypatch, tmp_path)
    estudo.main([*argumentos(), "--preservar", "orcamentos_toy"])
    pasta = catalogo.resolver_campanha(tmp_path, "orcamentos_toy")
    assert pasta.relative_to(tmp_path).as_posix().startswith("outputs/ufes/alns/campanhas/")
    assert json.loads((pasta / "estado.json").read_bytes())["estado"] == "completa"
    resumo = catalogo.resumo_campanha(pasta)
    assert resumo["previstas"] == resumo["concluidas"] == resumo["validas"] == 2
    manifesto = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["perfil_pesos"]["sha256"] == sha256_arquivo(
        estudo.RAIZ / "config/ufes/pesos_soft.toml")
    assert len(manifesto["perfil_pesos"]["pesos_soft"]) == 6
    assert (pasta / "construtivos/manifesto.json").is_file()
    registros = listar_registros(pasta / "resultados")
    assert all(ler_registro(p)["construcao"]["seed"] == 42 for p in registros)


def registro_resumo(seed, iters, fo, tempo):
    return {
        "instancia": "ALG_20232.txt", "seed_alns": seed, "execucao_status": "concluida",
        "orcamento": {"iteracoes_solicitadas": iters, "orcamento_completo": True},
        "construcao": {"arquivo_sha256": "inicial_comum"},
        "antes": {"avaliacao": {"objetivo": 40}},
        "depois": {"avaliacao": {"objetivo": fo, "hard_ok": True},
                   "solucao": {"nao_alocadas": 0}},
        "tempos_s": {"alns": tempo},
    }


def test_resumo_media_desvio_e_diferencas_por_semente():
    seeds = [101, 211, 307]
    registros = [registro_resumo(s, 360, fo, t)
                 for s, fo, t in zip(seeds, [10, 20, 30], [1, 2, 3], strict=True)]
    registros += [registro_resumo(s, 720, fo, t)
                  for s, fo, t in zip(seeds, [8, 25, 21], [2, 4, 6], strict=True)]
    resumo = estudo.resumir_registros(registros, ["ALG_20232"], seeds, [360, 720])
    assert resumo["completo"]
    a, b = resumo["por_instancia"]
    assert a["fo_media"] == 20 and a["fo_desvio_amostral"] == 10
    assert b["fo_media"] == 18 and b["fo_melhor"] == 8 and b["fo_pior"] == 25
    pareada = resumo["comparacoes_pareadas"][0]
    assert pareada["diferenca_fo_media"] == -2
    assert pareada["diferenca_fo_desvio_amostral"] == 7
    assert pareada["tempo_adicional_medio_s"] == 2
    assert (pareada["melhoras"], pareada["empates"], pareada["pioras"]) == (2, 0, 1)
    assert not estudo.resumir_registros(registros[:-1], ["ALG_20232"], seeds,
                                      [360, 720])["completo"]
    registros[-1]["orcamento"]["orcamento_completo"] = False
    assert estudo.resumir_registros(registros, ["ALG_20232"], seeds,
                                   [360, 720])["por_instancia"] == []


def test_resumo_nao_compara_fo_baixa_de_grade_com_aulas_faltantes():
    rs = [registro_resumo(101, 360, 20, 1), registro_resumo(101, 720, 0, 2)]
    rs[-1]["depois"]["solucao"]["nao_alocadas"] = 1
    resumo = estudo.resumir_registros(rs, ["ALG_20232"], [101], [360, 720])
    assert not resumo["completo"]
    assert resumo["por_instancia"] == []
    assert resumo["comparacoes_pareadas"] == []


def test_resumo_recusa_iniciais_diferentes_e_registros_duplicados():
    rs = [registro_resumo(101, 360, 20, 1), registro_resumo(101, 720, 10, 2)]
    rs[-1]["construcao"]["arquivo_sha256"] = "outra_inicial"
    with pytest.raises(ValueError, match="mesma inicial"):
        estudo.resumir_registros(rs, ["ALG_20232"], [101], [360, 720])
    with pytest.raises(ValueError, match="duplicado"):
        estudo.resumir_registros([rs[0], rs[0]], ["ALG_20232"], [101], [360, 720])


def test_perfil_selecionado_recusa_teste_reservado_e_sementes_da_selecao():
    path = estudo.RAIZ / "config/ufes/alns_selecionado.json"
    with pytest.raises(ValueError, match="treino UFES"):
        estudo.parametros_selecionados(path, [Path("ALG_20261.txt")], [101])
    cfg = json.loads(path.read_bytes())
    with pytest.raises(ValueError, match="sementes usadas"):
        estudo.parametros_selecionados(path, [Path("ALG_20232.txt")], [cfg["sementes_alns"][0]])
    assert estudo.parametros_selecionados(path, [Path("ALG_20232.txt")], [101]) == (
        cfg["parametros"])


def test_melhores_excel_busca_todo_lote_desempata_e_recusa_candidatas_invalidas():
    pior = registro_resumo(101, 360, 20, 1)
    melhor = registro_resumo(307, 2880, 10, 4)
    invalida = registro_resumo(101, 720, 0, 2)
    incompleta = registro_resumo(211, 1440, 1, 3)
    parcial = registro_resumo(307, 720, 2, 2)
    interrompida = registro_resumo(101, 2880, 3, 2)
    invalida["depois"]["avaliacao"]["hard_ok"] = False
    incompleta["orcamento"]["orcamento_completo"] = False
    parcial["depois"]["solucao"]["nao_alocadas"] = 1
    interrompida["execucao_status"] = "interrompida"
    registros = [pior, melhor, invalida, incompleta, parcial, interrompida]
    assert estudo.selecionar_melhores(registros, ["ALG_20232"])["ALG_20232"] is melhor
    empate_maior_seed = registro_resumo(211, 360, 10, 1)
    empate = registro_resumo(101, 360, 10, 5)
    empate["instancia"] = empate_maior_seed["instancia"] = "VIX_20232.txt"
    outra = copy.deepcopy(melhor)
    outra["instancia"] = "VIX_20232.txt"
    registros += [outra, empate_maior_seed, empate]
    original = copy.deepcopy(registros)
    selecionadas = estudo.selecionar_melhores(registros, ["ALG_20232", "VIX_20232"])
    assert selecionadas == {"ALG_20232": melhor, "VIX_20232": empate}
    assert registros == original
    with pytest.raises(ValueError, match="Sem resultado completo e factível"):
        estudo.selecionar_melhores([invalida, incompleta, parcial, interrompida], ["ALG_20232"])


def test_perfil_selecionado_matriz_csv_arquivo_e_conferencia_sem_busca(tmp_path, monkeypatch):
    entrada = tmp_path / "ALG_20232.txt"
    entrada.write_bytes(INSTANCIA_TOY.read_bytes())
    redirecionar_outputs(monkeypatch, tmp_path, entrada)
    monkeypatch.setattr(estudo, "raiz_dados", lambda: tmp_path)
    cfg_path = estudo.RAIZ / "config/ufes/alns_selecionado.json"
    cfg = json.loads(cfg_path.read_bytes())
    original = cfg_path.read_bytes()
    inicial = tmp_path / "iniciais/ALG_20232/melhor.json"
    inicial_original = inicial.read_bytes()
    arquivo = tmp_path / "exploratorio.zip"
    args = ["--instancias", str(entrada), "--sementes", "101", "211",
            "--orcamentos", "2", "3", "--teto-s", "30", "--parametros-selecionados",
            str(cfg_path), "--exportar-zip", str(arquivo), "--excel-melhores"]
    original_run = estudo.run_instance
    monkeypatch.setattr(estudo, "run_instance", lambda **_: pytest.fail("Executou na conferência"))
    estudo.main([*args, "--conferir"])
    assert not arquivo.exists()
    monkeypatch.setattr(estudo, "run_instance", original_run)
    estudo.main(args)
    base = armazenamento.caminho_teste(tmp_path, "orcamentos", finalidade="desempenho") / "atual"
    registros = [ler_registro(p) for p in listar_registros(base / "resultados")]
    assert len(registros) == 4
    for r in registros:
        p = copy.deepcopy(cfg["parametros"])
        iters = r["orcamento"]["iteracoes_solicitadas"]
        p.update(iters=iters, max_iters_sem_melhoria=iters + 1, tempo_max_s=30)
        assert r["parametros_alns"] == p
        assert r["construcao"]["arquivo_sha256"] == sha256_arquivo(inicial)
        assert r["orcamento"]["orcamento_completo"] and r["depois"]["avaliacao"]["hard_ok"]
    with (base / "resumo.csv").open(encoding="utf-8-sig", newline="") as f:
        assert len(list(csv.DictReader(f))) == 2
    with (base / "melhores_por_instancia.csv").open(encoding="utf-8-sig", newline="") as f:
        vencedoras = list(csv.DictReader(f))
    assert len(vencedoras) == 1
    vencedora = vencedoras[0]
    esperado = min(registros, key=lambda r: (r["depois"]["avaliacao"]["objetivo"],
                   r["orcamento"]["iteracoes_solicitadas"], r["seed_alns"]))
    assert vencedora["run_id"] == esperado["run_id"]
    assert float(vencedora["fo"]) == esperado["depois"]["avaliacao"]["objetivo"]
    assert int(vencedora["seed_alns"]) == esperado["seed_alns"]
    assert int(vencedora["iteracoes"]) == esperado["orcamento"]["iteracoes_solicitadas"]
    excel = base / vencedora["excel"]
    assert sha256_arquivo(excel) == vencedora["excel_sha256"]
    assert len(list((base / "excel").glob("*.xlsx"))) == 1
    import openpyxl

    with excel.open("rb") as arquivo_excel:
        wb = openpyxl.load_workbook(arquivo_excel)
        assert wb.sheetnames == ["Salas", "Curriculos", "Professores", "Análise FO"]
        valores = [c.value for row in wb["Análise FO"] for c in row if c.value is not None]
        assert any(f"FO = {float(vencedora['fo']):g}" in str(v) for v in valores)
        wb.close()
    with ZipFile(arquivo) as zipfile:
        manifesto = json.loads(zipfile.read("manifesto.json"))
        assert "resultados/colecao.sqlite3" in manifesto["arquivos"]
        assert "resumo.csv" in manifesto["arquivos"]
        assert json.loads(zipfile.read("slot/plano_orcamentos.json"))["exploratorio"]
        assert "melhores_por_instancia.csv" in manifesto["arquivos"]
        assert vencedora["excel"] in manifesto["arquivos"]
    assert cfg_path.read_bytes() == original and inicial.read_bytes() == inicial_original
    dados_arquivo = arquivo.read_bytes()
    with pytest.raises(SystemExit):
        estudo.main(args)
    assert arquivo.read_bytes() == dados_arquivo


def test_interrupcao_arquiva_parcial_sem_substituir_conclusao(tmp_path, monkeypatch):
    redirecionar_outputs(monkeypatch, tmp_path)
    monkeypatch.setattr(estudo, "raiz_dados", lambda: tmp_path)
    estudo.main(argumentos())
    base = armazenamento.caminho_teste(tmp_path, "orcamentos", finalidade="desempenho")
    anterior = sha256_arquivo(base / "atual/resultados/colecao.sqlite3")
    run = estudo.run_instance
    chamadas = 0

    def interromper(**kwargs):
        nonlocal chamadas
        chamadas += 1
        if chamadas == 2:
            raise KeyboardInterrupt
        return run(**kwargs)

    monkeypatch.setattr(estudo, "run_instance", interromper)
    zip_path = tmp_path / "parcial.zip"
    with pytest.raises(KeyboardInterrupt):
        estudo.main([*argumentos(), "--exportar-zip", str(zip_path), "--excel-melhores"])
    assert sha256_arquivo(base / "atual/resultados/colecao.sqlite3") == anterior
    with ZipFile(zip_path) as z:
        assert not json.loads(z.read("slot/resumo.json"))["completo"]
        assert json.loads(z.read("slot/estado.json"))["estado"] == "falhou"
        assert "slot/resultados/colecao.sqlite3" in z.namelist()
        assert not any(n.endswith(".xlsx") for n in z.namelist())
