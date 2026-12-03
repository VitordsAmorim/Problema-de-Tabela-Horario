"""Matriz de diagnóstico ITC e execução pareada dos dois métodos na Toy."""

import csv
import json
import subprocess
from pathlib import Path
from shutil import copyfile

import pytest

from tests.apoio.caminhos import RAIZ
from tests.apoio.itc import conferir_oficial
from timetable.experiments import brkga, itc_chaves, itc_lote, itc_lote_validacao
from timetable.experiments.catalogo import inventario
from timetable.experiments.itc import solucao_da_grade
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia
from timetable.solver.brkga import compilar_api, hibrido, itc2007

pytestmark = pytest.mark.integracao


@pytest.fixture
def raiz_diagnostico(repositorio: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    fonte = Path("tests/fixtures/itc2007/validator.cc")
    (repositorio / fonte).parent.mkdir(parents=True)
    copyfile(RAIZ / fonte, repositorio / fonte)
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(brkga, "RAIZ", repositorio)
    monkeypatch.setattr(compilar_api, "DESTINO", repositorio / ".tmp/brkga_api")
    return repositorio


def linhas_csv(controle: Path) -> dict[tuple[str, int], dict]:
    with (controle / "execucoes.csv").open(encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    por_par = {(linha["metodo"], int(linha["semente"])): linha for linha in linhas}
    assert len(por_par) == len(linhas)
    return por_par


def test_comparar_chaves_certifica_duas_grades_com_o_mesmo_orcamento(
    raiz_diagnostico: Path, oficial: Path,
) -> None:
    raiz = raiz_diagnostico
    instancia = raiz / "data/instances/itc2007/cb_ctt/toy.ctt"
    problema = ler_instancia(instancia)
    pasta = itc_chaves.executar(raiz, "toy", semente=7, tempo_s=2)
    with (pasta / "comparacao.csv").open(encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    assert sorted(int(linha["genes_por_aula"]) for linha in linhas) == [1, 2]

    motores = set()
    for linha in linhas:
        genes = int(linha["genes_por_aula"])
        registro = ler_registro(pasta / linha["registro"], detalhar=True)
        dec = registro["entrada"]["decodificador"]
        assert (dec["genes_por_aula"], dec["tamanho_cromossomo"]) == (
            genes, genes * problema.total_aulas,
        )
        assert registro["seed_brkga"] == 7 and registro["contabilidade"]["limite_s"] == 2
        assert registro["orcamento"]["motivo_parada"] == "tempo"
        motor = registro["configuracao"]["motor_brkga"]
        assert motor["nome"] == "api_cpp"
        motores.add(motor["compilacao"]["sha256"])
        assert linha["status_validacao"] == "certificada"
        assert 0 <= float(linha["tempo_primeira_melhor_s"]) <= 2
        av = avaliar(problema, solucao_da_grade(registro["depois"]["solucao"]))
        assert av.hard_ok and av.objetivo == int(linha["fo"]) == int(linha["validador_fo"])
        assert (pasta / linha["log_validador"]).is_file()
        conferir_oficial(oficial, instancia, pasta / linha["grade"], av)
    assert len(motores) == 1


def test_pareado_retorna_falha_se_uma_grade_for_reprovada(
    raiz_diagnostico: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    executar_original = itc_chaves.executar_metodo

    def omitir_uma_aula(*args, genes_por_aula: int):
        registro, grade = executar_original(*args, genes_por_aula=genes_por_aula)
        if genes_por_aula == 2:
            assert grade is not None
            grade.write_bytes(b"".join(grade.read_bytes().splitlines(keepends=True)[1:]))
        return registro, grade

    monkeypatch.setattr(itc_chaves, "executar_metodo", omitir_uma_aula)
    assert itc_chaves.main(["toy", "--tempo-s", "2", "--teste"]) == 1
    csv_falha = raiz_diagnostico / ".tmp/testes/itc/brkga/diagnostico/falha/comparacao.csv"
    with csv_falha.open(encoding="utf-8-sig", newline="") as arquivo:
        por_genes = {linha["genes_por_aula"]: linha for linha in csv.DictReader(
            arquivo, delimiter=";")}
    assert por_genes["1"]["status_validacao"] == "certificada"
    assert por_genes["2"]["status_validacao"] == "invalida"
    assert por_genes["2"]["fo"] == "" and int(por_genes["2"]["validador_violacoes"]) > 0


def test_conferir_planeja_as_21_instancias_sem_busca(raiz_diagnostico: Path) -> None:
    plano = itc_lote.conferir(raiz_diagnostico)
    assert plano["instancias"] == {
        f"comp{i:02}": particao
        for inicio, particao in ((1, "treino"), (8, "validacao"), (15, "avaliacao_final"))
        for i in range(inicio, inicio + 7)
    }
    assert set(plano["metodos"]) == {"alns", "brkga"}
    assert plano["tarefas_por_semente"] == 42 and plano["tempo_s"] == 180
    tarefas = itc_lote._tarefas(plano["instancias"], (7,), plano["tempo_s"])
    assert len(tarefas) == 42
    campos = ("instancia", "particao", "metodo", "semente", "limite_s")
    assert {tuple(tarefa[k] for k in campos) for tarefa in tarefas} == {
        (n, particao, metodo, 7, 180) for n, particao in plano["instancias"].items()
        for metodo in ("alns", "brkga")
    }
    assert not (raiz_diagnostico / "outputs/itc").exists()
    entradas = raiz_diagnostico / "data/instances/itc2007/cb_ctt"
    assert plano["instancias_sha256"]["comp03"] != plano["instancias_sha256"]["comp15"]
    copyfile(entradas / "comp03.ctt", entradas / "comp15.ctt")
    with pytest.raises(ValueError):
        itc_lote.conferir(raiz_diagnostico)


def test_toy_real_retoma_par_com_erro_e_confere_evidencias(
    raiz_diagnostico: Path, monkeypatch: pytest.MonkeyPatch, oficial: Path,
) -> None:
    raiz = raiz_diagnostico
    nome = "diagnostico_toy"
    entrada = raiz / "data/instances/itc2007/cb_ctt/toy.ctt"
    problema = ler_instancia(entrada)
    monkeypatch.setattr(itc_lote, "_instancias", lambda _: {"toy": "treino"})
    tempo_s = 3.0

    def indisponivel(*args, **kwargs):
        raise RuntimeError("Indisponibilidade injetada no motor nativo")

    with monkeypatch.context() as primeira:
        primeira.setattr(hibrido, "buscar", indisponivel)
        controle = itc_lote.executar(raiz, nome, tempo_s=tempo_s)
    assert controle == raiz / "outputs/itc/alns/campanhas" / nome
    primeira_execucao = linhas_csv(controle)
    assert primeira_execucao["alns", 7]["estado"] == "aprovada"
    assert primeira_execucao["brkga", 7]["estado"] == "erro"
    assert "Indisponibilidade injetada" in primeira_execucao["brkga", 7]["erro"]
    pasta_par = Path("tarefas/toy/seed7")
    recibo_alns = controle / pasta_par / "recibo.json"
    prova_alns = recibo_alns.read_bytes()

    assert itc_lote.executar(raiz, nome, tempo_s=tempo_s) == controle
    assert recibo_alns.read_bytes() == prova_alns
    resultados = linhas_csv(controle)
    assert set(resultados) == {("alns", 7), ("brkga", 7)}
    base_brkga = raiz / "outputs/itc/brkga/campanhas" / nome / pasta_par
    erro_original = json.loads((base_brkga / "t1.json").read_bytes())
    assert erro_original["dados"]["linha"]["estado"] == "erro"
    for (metodo, _), linha in resultados.items():
        assert (linha["instancia"], linha["particao"], linha["estado"]) == (
            "toy", "treino", "aprovada")
        assert float(linha["limite_s"]) == tempo_s
        assert linha["status_validacao"] == "certificada" and not linha["erro"]
        base = raiz / "outputs/itc" / metodo / "campanhas" / nome / pasta_par
        assert (base / "recibo.json").is_file()
        registro_path, = listar_registros(base)
        registro = ler_registro(registro_path, detalhar=True)
        assert registro["orcamento"]["orcamento_completo"]
        assert registro["orcamento"]["motivo_parada"] == "tempo"
        assert registro["contabilidade"]["limite_s"] == tempo_s
        if metodo == "brkga":
            assert registro["configuracao"]["motor_brkga"]["nome"] == "api_cpp"
            assert registro["entrada"]["decodificador"]["genes_por_aula"] == 1
        else:
            assert registro["construcao"]["seed"] == 42
            assert registro["alns"]["cronograma_efetivo"]["parametrizacao"] == "absoluta"
        solucao = solucao_da_grade(registro["depois"]["solucao"])
        avaliacao = avaliar(problema, solucao)
        assert avaliacao.hard_ok and float(linha["fo"]) == avaliacao.objetivo
        conferir_oficial(oficial, entrada, registro_path.with_suffix(".txt"), avaliacao)

    with pytest.raises(ValueError):
        itc_lote.executar(raiz, nome, tempo_s=tempo_s + 1)
    recibo_brkga = base_brkga / "recibo.json"
    segundo_recibo = recibo_brkga.read_bytes()
    recibo_brkga.write_bytes((base_brkga / "t1.json").read_bytes())
    assert itc_lote.executar(raiz, nome, tempo_s=tempo_s) == controle
    assert recibo_brkga.read_bytes() == segundo_recibo
    assert not (base_brkga / "t3").exists()
    log, = base_brkga.rglob("validador.log")
    log.write_bytes(log.read_bytes() + b"adulterado")
    with pytest.raises(ValueError, match="evidências"):
        itc_lote.executar(raiz, nome, tempo_s=tempo_s)


@pytest.mark.parametrize("estado_brkga", ["sem_solucao", "falha_validacao"])
def test_sem_incumbente_ou_com_grade_reprovada_se_mantem_na_retomada(
    raiz_diagnostico: Path, monkeypatch: pytest.MonkeyPatch, estado_brkga: str,
) -> None:
    raiz = raiz_diagnostico
    nome = "toy_diagnostico"
    monkeypatch.setattr(itc_lote, "_instancias", lambda _: {"toy": "treino"})
    estado_original = itc2007.Estado
    executar_original = itc_lote.executar_metodo

    def uma_disciplina_sem_candidatos(instancia):
        estado = estado_original(instancia)
        estado.dominios[next(iter(instancia.disciplinas))] = ()
        return estado

    def emitir_grade_com_aula_faltante(metodo, *args, **kwargs):
        registro, txt = executar_original(metodo, *args, **kwargs)
        if metodo == "brkga":
            linhas = txt.read_bytes().splitlines(keepends=True)
            txt.write_bytes(b"".join(linhas[1:]))
        return registro, txt

    with monkeypatch.context() as primeiro:
        if estado_brkga == "sem_solucao":
            primeiro.setattr(itc2007, "Estado", uma_disciplina_sem_candidatos)
        else:
            primeiro.setattr(itc_lote, "executar_metodo", emitir_grade_com_aula_faltante)
        controle = itc_lote.executar(raiz, nome, tempo_s=2.0)
    linhas = linhas_csv(controle)
    assert linhas["alns", 7]["estado"] == "aprovada"
    assert linhas["brkga", 7]["estado"] == estado_brkga
    base = raiz / "outputs/itc/brkga/campanhas" / nome / "tarefas/toy/seed7"
    caminho, = listar_registros(base)
    assert not linhas["brkga", 7]["fo"]
    assert not linhas["brkga", 7]["tempo_primeiro_otimo_s"]
    if estado_brkga == "sem_solucao":
        assert ler_registro(caminho)["depois"] is None
        assert not caminho.with_suffix(".txt").exists()
    else:
        assert caminho.with_suffix(".txt").is_file()
        assert linhas["brkga", 7]["erro"]
    recibo = base / "recibo.json"
    primeira_prova = recibo.read_bytes()
    recibo.unlink()  # Interrupção após a confirmação de t1.json e antes da cópia mais recente.
    assert itc_lote.executar(raiz, nome, tempo_s=2.0) == controle
    assert linhas_csv(controle) == linhas
    assert recibo.read_bytes() == primeira_prova
    assert not (base / "t2").exists()


@pytest.mark.parametrize("causa", ["timeout_validador", "queda_antes_recibo"])
def test_busca_concluida_retoma_somente_a_validacao(
    raiz_diagnostico: Path, monkeypatch: pytest.MonkeyPatch, causa: str,
) -> None:
    raiz = raiz_diagnostico
    nome = "toy_revalidacao"
    monkeypatch.setattr(itc_lote, "_instancias", lambda _: {"toy": "treino"})
    certificar = itc_lote.avaliar_execucao
    validar_grade = itc_lote_validacao._conferir_oficial
    controle = raiz / "outputs/itc/alns/campanhas" / nome
    tarefa = raiz / "outputs/itc/brkga/campanhas" / nome / "tarefas/toy/seed7"
    log = tarefa / "t1/validador.log"

    def indisponibilidade(linha, validador, instancia, grade, mensagens):
        if grade.is_relative_to(tarefa):
            raise subprocess.TimeoutExpired(str(validador), timeout=60, stderr=b"teste")
        validar_grade(linha, validador, instancia, grade, mensagens)

    def queda_apos_gravar_busca(registro, *args, **kwargs):
        if registro["tipo"] == "execucao_brkga":
            raise KeyboardInterrupt
        return certificar(registro, *args, **kwargs)

    with monkeypatch.context() as primeiro:
        if causa == "timeout_validador":
            primeiro.setattr(itc_lote_validacao, "_conferir_oficial", indisponibilidade)
            assert itc_lote.executar(raiz, nome, tempo_s=2.0) == controle
            assert linhas_csv(controle)["brkga", 7]["estado"] == "erro"
            assert "TimeoutExpired" in log.read_text(encoding="utf-8")
        else:
            primeiro.setattr(itc_lote, "avaliar_execucao", queda_apos_gravar_busca)
            with pytest.raises(KeyboardInterrupt):
                itc_lote.executar(raiz, nome, tempo_s=2.0)
            assert not (tarefa / "recibo.json").exists() and not (tarefa / "t1.json").exists()

    resultados = tarefa / "t1/resultados"
    caminho, = listar_registros(resultados)
    assert caminho.with_suffix(".txt").is_file()
    provas_busca = inventario(resultados)
    log_anterior = log.read_bytes() if log.exists() else None

    def nao_reexecutar(*args, **kwargs):
        pytest.fail("A busca concluída deve ser preservada na nova tentativa de certificação")

    monkeypatch.setattr(hibrido, "buscar", nao_reexecutar)
    assert itc_lote.executar(raiz, nome, tempo_s=2.0) == controle
    assert linhas_csv(controle)["brkga", 7]["estado"] == "aprovada"
    assert inventario(resultados) == provas_busca
    assert (log.read_bytes() if log.exists() else None) == log_anterior
    assert not listar_registros(tarefa / "t2")
    assert "certificada" in (tarefa / "t2/validador.log").read_text(encoding="utf-8")
    dados = json.loads((tarefa / "recibo.json").read_bytes())["dados"]
    assert (dados["tentativa"], dados["tentativa_busca"]) == ("t2", "t1")
