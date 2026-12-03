"""Matriz de diagnóstico ITC e execução pareada dos dois métodos na Toy."""

import csv
import json
import subprocess
from itertools import pairwise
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


def test_lote_chaves_planeja_252_buscas_pareadas_e_alterna_a_ordem(
    raiz_diagnostico: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    def sem_busca(*args, **kwargs):
        pytest.fail("A conferência do plano deve dispensar o motor")

    monkeypatch.setattr(hibrido, "buscar", sem_busca)
    plano = itc_lote.conferir_chaves(raiz_diagnostico)
    sementes = tuple(range(1001, 1007))
    assert itc_lote.NOME_CHAVES == "chaves_21_6sementes_180s"
    assert tuple(plano["sementes"]) == sementes and plano["tempo_s"] == 180
    assert plano["tarefas_por_semente"] == 42 and plano["total_tarefas"] == 252
    assert tuple(plano["genes_por_aula"]) == (1, 2)
    assert plano["motor_brkga"] == "api_cpp" and plano["rcl_tamanho"] == 3
    assert plano["parametros_brkga"]["populacao"] == 30
    particoes = plano["instancias"]
    nomes = [f"comp{n:02}" for n in range(1, 22)]
    assert [particoes[n] for n in nomes] == (
        ["treino"] * 7 + ["validacao"] * 7 + ["avaliacao_final"] * 7)
    tarefas = itc_lote._tarefas(particoes, sementes, 180, chaves=True)
    assert len(tarefas) == plano["total_tarefas"]
    ordens = {}
    for i in range(0, len(tarefas), 2):
        a, b = tarefas[i:i + 2]
        chave = (a["instancia"], a["semente"])
        assert chave == (b["instancia"], b["semente"]) and chave not in ordens
        assert a["particao"] == b["particao"] == particoes[a["instancia"]]
        assert a["metodo"] == b["metodo"] == "brkga"
        assert a["limite_s"] == b["limite_s"] == 180
        assert (a["ordem_no_par"], b["ordem_no_par"]) == (1, 2)
        assert {a["genes_por_aula"], b["genes_por_aula"]} == {1, 2}
        ordens[chave] = a["genes_por_aula"]
    assert len(ordens) == 126
    assert set(ordens) == {(n, s) for n in nomes for s in sementes}
    for n in nomes:
        assert all(ordens[n, a] != ordens[n, b] for a, b in pairwise(sementes))
    for s in sementes:
        assert all(ordens[a, s] != ordens[b, s] for a, b in pairwise(nomes))
    assert not (raiz_diagnostico / "outputs/itc").exists()


def test_lote_chaves_toy_certifica_quatro_grades_e_retoma_so_o_erro(
    raiz_diagnostico: Path, monkeypatch: pytest.MonkeyPatch, oficial: Path,
) -> None:
    raiz = raiz_diagnostico
    sementes = (1001, 1002)
    tempo_s = 2.0
    nome = "lote_chaves_toy"
    instancia = raiz / "data/instances/itc2007/cb_ctt/toy.ctt"
    problema = ler_instancia(instancia)
    monkeypatch.setattr(itc_lote, "_instancias", lambda _: {"toy": "treino"})
    buscar = hibrido.buscar
    chamadas = []
    falha = (1001, 2)

    def motor(decodificador, *, seed, **kwargs):
        tarefa = (seed, decodificador.genes_por_aula)
        chamadas.append(tarefa)
        if tarefa == falha and chamadas.count(falha) == 1:
            raise RuntimeError("Falha transitória no BRKGA de duas chaves")
        return buscar(decodificador, seed=seed, **kwargs)

    monkeypatch.setattr(hibrido, "buscar", motor)

    def executar() -> Path:
        return itc_lote.executar_chaves(raiz, nome=nome, sementes=sementes, tempo_s=tempo_s)

    def ler_linhas(controle: Path) -> dict[tuple[int, int], dict]:
        with (controle / "comparacao.csv").open(encoding="utf-8-sig", newline="") as arquivo:
            linhas = list(csv.DictReader(arquivo, delimiter=";"))
        por_par = {(int(r["semente"]), int(r["genes_por_aula"])): r for r in linhas}
        assert len(por_par) == len(linhas) == 4
        return por_par

    controle = executar()
    assert controle == raiz / "outputs/itc/brkga/campanhas" / nome
    primeira = ler_linhas(controle)
    assert set(primeira) == {(s, g) for s in sementes for g in (1, 2)}
    assert chamadas == list(primeira)
    assert [g for _, g in chamadas] in ([1, 2, 2, 1], [2, 1, 1, 2])
    assert primeira[falha]["estado"] == "erro"
    assert "Falha transitória" in primeira[falha]["erro"] and not primeira[falha]["fo"]
    recibos = {}
    for (s, g), linha in primeira.items():
        if (s, g) != falha:
            assert linha["estado"] == "aprovada"
            recibo = controle / "tarefas/toy" / f"seed{s}" / f"g{g}" / "recibo.json"
            recibos[recibo] = recibo.read_bytes()

    assert executar() == controle
    assert chamadas[4:] == [falha]
    assert all(p.read_bytes() == dados for p, dados in recibos.items())
    segunda = ler_linhas(controle)
    versoes = {1: "itc_chave_compartilhada_mrv_rcl_v2", 2: "itc_duas_chaves_mrv_posicoes_rcl_v2"}
    compilacoes = set()
    for (s, g), linha in segunda.items():
        assert (linha["instancia"], linha["metodo"], linha["estado"]) == (
            "toy", "brkga", "aprovada")
        assert linha["status_validacao"] == "certificada" and not linha["erro"]
        assert 0 <= float(linha["tempo_primeira_melhor_s"]) <= tempo_s
        assert float(linha["limite_s"]) == tempo_s
        pasta = controle / "tarefas/toy" / f"seed{s}" / f"g{g}"
        caminho = raiz / linha["registro"]
        assert caminho.is_relative_to(pasta) and listar_registros(pasta) == [caminho]
        registro = ler_registro(caminho, detalhar=True)
        decoder = registro["entrada"]["decodificador"]
        assert (decoder["genes_por_aula"], decoder["tamanho_cromossomo"]) == (
            g, g * problema.total_aulas)
        assert decoder["versao"] == linha["decodificador_brkga"] == versoes[g]
        assert decoder["rcl_tamanho"] == 3 and registro["parametros_brkga"]["populacao"] == 30
        motor_nativo = registro["configuracao"]["motor_brkga"]
        assert motor_nativo["nome"] == "api_cpp"
        compilacoes.add(motor_nativo["compilacao"]["sha256"])
        assert registro["seed_brkga"] == s and registro["contabilidade"]["limite_s"] == tempo_s
        orcamento = registro["orcamento"]
        assert orcamento["orcamento_completo"] and orcamento["motivo_parada"] == "tempo"
        grade = raiz / linha["grade"]
        assert grade == caminho.with_suffix(".txt") and (raiz / linha["log_validador"]).is_file()
        av = avaliar(problema, solucao_da_grade(registro["depois"]["solucao"]))
        assert av.hard_ok and av.objetivo == int(linha["fo"]) == int(linha["validador_fo"])
        conferir_oficial(oficial, instancia, grade, av)
        preparo = registro["contabilidade"]["deslocamento_curva_s"]
        eventos = registro["brkga"]["eventos_melhoria"]
        primeira_fo = min(preparo + e["tempo_s"] for e in eventos if e["objetivo"] == av.objetivo)
        assert float(linha["tempo_primeira_melhor_s"]) == pytest.approx(primeira_fo)
    assert len(compilacoes) == 1

    assert executar() == controle and ler_linhas(controle) == segunda
    assert chamadas[4:] == [falha]
    with pytest.raises(ValueError):
        itc_lote.executar_chaves(raiz, nome=nome, sementes=sementes, tempo_s=tempo_s + 1)
    par = controle / "tarefas/toy/seed1001"
    um, dois, reserva = par / "g1", par / "g2", par / "reserva"
    um.rename(reserva)
    dois.rename(um)
    try:
        with pytest.raises(ValueError, match="Recibo"):
            executar()
        assert ler_linhas(controle) == segunda
    finally:
        um.rename(dois)
        reserva.rename(um)
    log = raiz / segunda[falha]["log_validador"]
    log.write_bytes(log.read_bytes() + b"alterado")
    with pytest.raises(ValueError, match="evidências"):
        executar()
    assert chamadas[4:] == [falha]


def test_lote_chaves_retoma_exportacao_interrompida_sem_alterar_busca_selada(
    raiz_diagnostico: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from timetable.experiments import itc

    raiz = raiz_diagnostico
    nome = "toy_queda_exportacao"
    monkeypatch.setattr(itc_lote, "_instancias", lambda _: {"toy": "treino"})
    exportar = itc.exportar_oficial

    def falhar_exportacao(registro: dict, destino: Path) -> None:
        if registro["entrada"]["decodificador"]["genes_por_aula"] == 2:
            raise OSError("Falha de exportação após a busca")
        exportar(registro, destino)

    def executar() -> Path:
        return itc_lote.executar_chaves(raiz, nome=nome, sementes=(1001,), tempo_s=2.0)

    with monkeypatch.context() as primeira:
        primeira.setattr(itc, "exportar_oficial", falhar_exportacao)
        controle = executar()
    tarefa = controle / "tarefas/toy/seed1001/g2"
    t1, t2, t3 = (tarefa / f"t{i}" for i in (1, 2, 3))
    anterior = (tarefa / "t1.json").read_bytes()
    dados = json.loads(anterior)["dados"]
    assert dados["tentativa_busca"] == "t1"
    assert dados["linha"]["estado"] == "erro" and "Falha de exportação" in dados["linha"]["erro"]
    registro_path, = listar_registros(t1)
    assert not registro_path.with_suffix(".txt").exists()
    registro = ler_registro(registro_path, detalhar=True)
    assert registro["orcamento"]["orcamento_completo"]
    selado = inventario(t1)

    def nao_reexecutar(*args, **kwargs):
        pytest.fail("Busca já selada em t1")

    monkeypatch.setattr(hibrido, "buscar", nao_reexecutar)
    publicar = itc_lote.escrever_atomico

    def cair_antes_do_recibo(path: Path, dados: bytes) -> None:
        if path == tarefa / "t2.json":
            raise KeyboardInterrupt
        publicar(path, dados)

    with monkeypatch.context() as segunda:
        segunda.setattr(itc_lote, "escrever_atomico", cair_antes_do_recibo)
        with pytest.raises(KeyboardInterrupt):
            executar()
    grade_t2 = (t2 / "grade.txt").read_bytes()
    assert not (tarefa / "t2.json").exists() and (tarefa / "recibo.json").read_bytes() == anterior
    assert inventario(t1) == selado
    assert executar() == controle
    recibo = json.loads((tarefa / "recibo.json").read_bytes())["dados"]
    assert (recibo["tentativa"], recibo["tentativa_busca"]) == ("t3", "t1")
    linha = recibo["linha"]
    assert linha["estado"] == "aprovada"
    assert linha["fo"] == registro["depois"]["avaliacao"]["objetivo"]
    assert raiz / linha["registro"] == registro_path and raiz / linha["grade"] == t3 / "grade.txt"
    assert (t3 / "grade.txt").read_bytes() == grade_t2 == (t2 / "grade.txt").read_bytes()
    assert inventario(t1) == selado and (tarefa / "t1.json").read_bytes() == anterior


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
