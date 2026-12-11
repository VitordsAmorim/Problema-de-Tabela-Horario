"""Novos targets usam os quatro executores reais e retomam pelo registro canônico."""

import pytest

from tests.apoio.execucao import preparar_api_brkga
from tests.apoio.itc import TOY
from timetable.experiments.comparacao import adaptadores, campanha, sintonia
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.itc_iniciais import preparar_inicial
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

pytestmark = pytest.mark.integracao


def test_iniciais_temporais_comprovam_maquina_custo_e_hash(repositorio, monkeypatch):
    import copy

    from timetable.experiments.comparacao import iniciais, protocolo

    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(iniciais, "codigo_atual", lambda: {"tipo": "checkout_descartavel"})
    validar = protocolo.validar_plano
    monkeypatch.setattr(iniciais, "validar_plano", lambda p, r, **kw: validar(
        p, r, preservado=False, conferir_iniciais=kw.get("conferir_iniciais", True)))
    p = modelo("ufes", "alns")
    p.update(instancias=["toy_UFES"], tempo_total_s=10)
    p["particoes"] = {
        "treino": ["toy_UFES"], "validacao": [], "avaliacao_final": [], "descritivo": []}
    p["entradas"] = {"toy_UFES": {"arquivo": "data/instances/ufes/toy_UFES.ctt"}}
    pasta = repositorio / "outputs/ufes/solucoes_construtivas/campanhas/medicao_toy"
    novo = iniciais.preparar_iniciais(p, pasta, repositorio / "plano_medicao.json")
    iniciais.conferir_medicao(novo, "toy_UFES", repositorio)
    e = novo["entradas"]["toy_UFES"]
    prova = pasta / "medicao_construcao.json"
    original = prova.read_bytes()
    alterado = copy.deepcopy(campanha.ler(prova))
    alterado["ambiente"]["maquina"] = "outra_maquina"
    campanha.gravar(prova, alterado)
    with pytest.raises(ValueError, match="outra máquina"):
        iniciais.conferir_medicao(novo, "toy_UFES", repositorio)
    prova.write_bytes(original)
    caminho = repositorio / e["inicial"]
    caminho.write_bytes(caminho.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Entrada alterada"):
        iniciais.conferir_medicao(novo, "toy_UFES", repositorio)


@pytest.mark.parametrize("problema", ["ufes", "itc2007_cbctt"])
@pytest.mark.parametrize("metodo", ["alns", "brkga"])
def test_target_real_cache_e_recusa_teste(
    repositorio, tmp_path, monkeypatch, capsys, problema, metodo
):
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(
        adaptadores,
        "__file__",
        str(repositorio / "timetable/experiments/comparacao/adaptadores.py"),
    )
    p = modelo(problema, metodo)
    p.update(
        nome="integracao",
        etapa="sintonia",
        particoes_aprovadas=True,
        tempo_total_s=2.0,
        seeds_irace=[123],
        max_experiments=100,
    )
    p["particoes"] = {"treino": ["toy"], "validacao": [], "avaliacao_final": [], "descritivo": []}
    p["instancias"] = ["toy"]
    p["instancias_sintonia"] = ["toy"]
    if problema == "ufes":
        p["entradas"] = {
            "toy": {
                "arquivo": "data/instances/ufes/toy_UFES.ctt",
                "inicial": (
                    "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909"
                    "/construtivos/toy_UFES/melhor.json"
                ),
                "seed_construcao": 42,
            }
        }
    else:
        entrada = repositorio / "data/instances/itc2007/cb_ctt/toy.ctt"
        entrada.write_text(TOY, encoding="utf-8")
        deposito = repositorio / "outputs/itc/solucoes_construtivas/testes/atual/objetos_teste"
        ref, _ = preparar_inicial(
            entrada,
            deposito,
            seed=42,
            parametros=ParametrosConstrucao(),
            codigo={"tipo": "checkout_descartavel"},
        )
        manifesto = deposito.parent / "manifesto.json"
        campanha.gravar(
            manifesto,
            {
                "problema": problema,
                "iniciais": {
                    "toy": {**ref, "base_deposito": "manifesto", "deposito": "objetos_teste"}
                },
            },
        )
        p["entradas"] = {
            "toy": {
                "arquivo": entrada.relative_to(repositorio).as_posix(),
                "manifesto": manifesto.relative_to(repositorio).as_posix(),
                "seed_construcao": 42,
            }
        }
    pasta = tmp_path / "campanha"
    campanha.preparar(p, pasta, preservado=False)
    rodada = pasta / "rodadas/r01"
    rodada.mkdir(parents=True)
    pars, rcl = adaptadores.parametros(p, p["configuracoes"][0])
    from dataclasses import asdict, is_dataclass

    pars = asdict(pars) if is_dataclass(pars) else pars
    pars["rcl_tamanho"] = rcl
    argumentos = [str(pasta), str(rodada), "c1_i1_s9", "toy", "9"]
    for nome in sintonia.dominios(p):
        argumentos += [nome, str(pars[nome])]
    sintonia.target(argumentos)
    saida = capsys.readouterr().out.strip().splitlines()
    assert len(saida) == 2 and float(saida[0]) >= 0 and float(saida[1]) > 0
    recibo = rodada / "avaliacoes/c1_i1_s9/conclusao.json"
    antes = recibo.read_bytes()
    if problema == "ufes" and metodo == "alns":
        import json

        from timetable.experiments.registros import ler_registro

        meta = json.loads(antes)
        registro = ler_registro(recibo.parent / meta["registro"])
        assert registro["protocolo"]["seed_irace"] == 123
        assert registro["protocolo"]["rodada_irace"] == 1
        assert registro["seed_alns"] == 9
        assert "codigo" in registro["configuracao"]
        assert "trajetoria" in registro["alns"]
        assert "tempos_operadores" in registro["alns"]
    sintonia.target(argumentos)
    assert recibo.read_bytes() == antes
    assert capsys.readouterr().out.strip().splitlines() == saida
    argumentos[3] = "comp21"
    with pytest.raises(ValueError, match="validação/teste"):
        sintonia.target(argumentos)


def test_matriz_em_revisao_commitada_e_retomada_sem_duplicar(repositorio, monkeypatch, tmp_path):
    from timetable.experiments.comparacao.analise import resumir

    preparar_api_brkga(repositorio)
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    p = modelo("itc2007_cbctt", "brkga")
    p.update(nome="matriz_curta", tempo_total_s=3.0, sementes=[11, 17], parallel=2)
    p["particoes"] = {
        "treino": ["comp01"],
        "validacao": [],
        "avaliacao_final": [],
        "descritivo": [],
    }
    p["instancias"] = ["comp01"]
    p["instancias_sintonia"] = ["comp01"]
    p["configuracoes"][0]["parametros"] = {"populacao": 3}
    pasta = repositorio / "outputs/itc/brkga/campanhas/matriz_curta"
    campanha.preparar(p, pasta)
    assert campanha.executar_plano(pasta)["completa"]
    recibos = {f: f.read_bytes() for f in pasta.glob("tentativas/*/*/conclusao.json")}
    assert len(recibos) == 2
    assert campanha.executar_plano(pasta)["completa"]
    assert recibos == {f: f.read_bytes() for f in pasta.glob("tentativas/*/*/conclusao.json")}
    r = resumir(pasta)
    assert r["grupos"][0]["n_execucoes"] == 2
    prova = next(iter(recibos))
    prova.unlink()
    with pytest.raises(ValueError, match="incompleta"):
        resumir(pasta)


@pytest.mark.parametrize("problema,metodo", [("itc2007_cbctt", "brkga"), ("ufes", "alns")])
def test_funcao_target_r_chama_python_real(repositorio, tmp_path, monkeypatch, problema, metodo):
    import json
    import shutil
    import subprocess
    import sys

    rscript = shutil.which("Rscript")
    if not rscript:
        pytest.skip("Exige Rscript com irace 4.4.3")
    if metodo == "brkga":
        preparar_api_brkga(repositorio)
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    p = modelo(problema, metodo, espaco_parametros="padrao")
    p.update(
        nome="ponte_r_python",
        etapa="sintonia",
        tempo_total_s=2.0,
        particoes_aprovadas=True,
        seeds_irace=[123],
        max_experiments=100,
    )
    instancia = "comp01" if problema == "itc2007_cbctt" else "toy_UFES"
    p["particoes"] = {
        "treino": [instancia],
        "validacao": [],
        "avaliacao_final": [],
        "descritivo": [],
    }
    p["instancias"] = [instancia]
    p["instancias_sintonia"] = [instancia]
    if problema == "ufes":
        p["entradas"] = {instancia: {
            "arquivo": "data/instances/ufes/toy_UFES.ctt",
            "inicial": "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/"
                       "construtivos/toy_UFES/melhor.json", "seed_construcao": 42}}
    from timetable.experiments.comparacao import sintonia

    base, rcl = adaptadores.parametros(p, p["configuracoes"][0])
    if metodo == "brkga":
        from dataclasses import asdict

        base = asdict(base)
    base["rcl_tamanho"] = rcl
    configuracao_r = ", ".join(
        f"{k}={json.dumps(base[k])}" for k in sintonia.dominios(p)
    )
    pasta = tmp_path / "pasta com espacos" / "ponte_r_python"
    campanha.preparar(p, pasta, preservado=False)
    rodada = pasta / "rodadas/r01"
    rodada.mkdir(parents=True)
    driver = tmp_path / "ponte.R"
    driver.write_text(
        """args <- commandArgs(trailingOnly=TRUE)
for (expr in parse(file.path(args[4], "tuning/irace/comparacao/executar.R"))) {
  atrib <- is.call(expr) && identical(expr[[1]], as.name("<-"))
  if (atrib && identical(expr[[2]], as.name("args"))) next
  eval(expr, envir=.GlobalEnv)
  if (atrib && identical(expr[[2]], as.name("target"))) break
}
scenario <- list(targetRunnerData=list(pasta=pasta, rodada=rodada, python=python, raiz=raiz))
e <- list(id_configuration=1, id_instance=1, seed=7, instance=INSTANCIA_R,
          configuration=list(CONFIGURACAO_R))
a <- target(e, scenario)
b <- target(e, scenario)
stopifnot(identical(a,b), is.finite(a$cost), a$time > 0)
""".replace("INSTANCIA_R", json.dumps(instancia)).replace("CONFIGURACAO_R", configuracao_r),
        encoding="utf-8",
    )
    proc = subprocess.run(
        [rscript, "--vanilla", str(driver), str(pasta), str(rodada), sys.executable,
         str(repositorio), str(p["max_experiments"]), str(p["seeds_irace"][0]), str(p["parallel"]),
         *(str(int(p["racing"][k])) if type(p["racing"][k]) is bool
           else str(p["racing"][k]) for k in (
               "firstTest", "blockSize", "eachTest", "mu", "confidence",
               "elitist", "postselection", "testType"))],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    logs = "\n".join(
        f.read_text(encoding="utf-8", errors="replace") for f in rodada.glob("target_*.log")
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr + logs


@pytest.mark.parametrize("problema,metodos", [
    ("ufes", ["alns", "brkga"]), ("itc2007_cbctt", ["alns", "brkga"]), ("ufes", ["alns"]),
])
def test_piloto_prepara_iniciais_e_mede_metodos(repositorio, monkeypatch, problema, metodos):
    import json

    from timetable.experiments import brkga as execucao_brkga
    from timetable.experiments.comparacao import piloto

    if problema == "itc2007_cbctt":
        preparar_api_brkga(repositorio)
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.delenv("TIMETABLE_CODIGO_JSON", raising=False)
    monkeypatch.setattr(piloto, "RAIZ", repositorio)
    monkeypatch.setattr(execucao_brkga, "RAIZ", repositorio)
    monkeypatch.setattr(
        adaptadores,
        "__file__",
        str(repositorio / "timetable/experiments/comparacao/adaptadores.py"),
    )
    # Integração dos métodos: a construção real da Toy pode consumir mais de 2 s.
    # O orçamento precisa permitir busca; este teste não mede desempenho.
    p = piloto.plano_piloto(problema, 10, [101], metodos=metodos)
    if problema == "ufes":
        p["instancias"] = ["toy_UFES"]
        p["horizonte_resfriamento_iteracoes"] = 2
        p["entradas"] = {"toy_UFES": {"arquivo": "data/instances/ufes/toy_UFES.ctt"}}
    else:
        p["instancias"] = ["comp01"]
        (repositorio / p["entradas"]["comp01"]["arquivo"]).write_text(TOY, encoding="utf-8")
    p["particoes"] = {
        "treino": p["instancias"],
        "validacao": [],
        "avaliacao_final": [],
        "descritivo": [],
    }
    saida = repositorio / ".tmp/testes" / problema / "alns/desempenho/em_execucao"
    saida.mkdir(parents=True)
    resultado = piloto.executar_piloto(p, saida)
    assert {r["metodo"] for r in resultado["medicoes"]} == set(metodos)
    assert resultado["tipo"] == "diagnostico_descartavel"
    assert len(resultado["medicoes"]) == len(metodos)
    if problema == "ufes" and metodos == ["alns"]:
        from timetable.experiments.comparacao.protocolo import identidade
        from timetable.experiments.registros import ler_registro

        assert (saida / "_auxiliares").is_dir()
        # O gerenciador publica o slot por renomeação; os identificadores relativos sobrevivem.
        publicada = saida.with_name("atual")
        saida.rename(publicada)
        saida = publicada
        for medicao in resultado["medicoes"]:
            salvo = ler_registro(saida / resultado["artefatos_base"] / medicao["registro"])
            assert identidade(salvo) == medicao["registro_sha256"]
            assert salvo["depois"]["avaliacao"]["objetivo"] == medicao["fo_encerramento"]
            if medicao["metodo"] == "alns":
                assert "trajetoria" in salvo["alns"]
                assert salvo["orcamento"]["cronograma_efetivo"] == medicao["cronograma_efetivo"]
                piso = salvo["alns"]["primeiro_piso"]
                temperaturas = salvo["alns"]["trajetoria"]["temperatura"]
                minima = medicao["cronograma_efetivo"]["temperatura_minima"]
                assert piso["iteracao"] == temperaturas.index(minima) + 1
                preparacao = medicao["construcao_creditada_s"] + medicao["preparacao_s"]
                assert medicao["primeiro_piso"] == {
                    "iteracao": piso["iteracao"],
                    "tempo_total_s": pytest.approx(piso["tempo_s"] + preparacao),
                    "no_prazo": True,
                }
        for inicial in resultado["iniciais"].values():
            assert (saida / inicial["arquivo"]).is_file()
    else:
        assert not (saida / "_auxiliares").exists()
        assert sorted(f.name for f in saida.iterdir()) == ["resumo.json"]
    assert json.loads((saida / "resumo.json").read_bytes())["medicoes"] == resultado["medicoes"]
    alns = next(r for r in resultado["medicoes"] if r["metodo"] == "alns")
    assert alns["construcao_creditada_s"] > 0
    if "brkga" in metodos:
        brkga = next(r for r in resultado["medicoes"] if r["metodo"] == "brkga")
        assert brkga["construcao_creditada_s"] == 0
        assert brkga["desempenho_brkga"]["fases"]["avaliacao"]["n"] > 0
        if problema == "itc2007_cbctt":
            assert brkga["genes_por_aula"] == 1
            assert brkga["motor_brkga"] == "api_cpp"
            assert brkga["compilacao_api"] == resultado["plano"]["perfil_brkga"]["compilacao_api"]
    assert all(r["tempo_real_s"] > 0 and r["passos"] is not None for r in resultado["medicoes"])


@pytest.mark.parametrize("metodo", ["ambos", "alns", "brkga"])
def test_script_powershell_executa_e_resume_piloto(repositorio, metodo):
    import json
    import shutil
    import subprocess
    import sys

    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        pytest.skip("Exige PowerShell")
    if metodo != "alns":
        preparar_api_brkga(repositorio)
    entrada = repositorio / "data/instances/itc2007/cb_ctt/comp01.ctt"
    entrada.write_text(TOY, encoding="utf-8")
    script = repositorio / "scripts/experimentos/pilotos_comparacao.ps1"
    comando = [
        shell,
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        "-Problema",
        "itc",
        "-Python",
        sys.executable,
    ]
    if metodo != "ambos":
        comando.extend(["-Metodo", metodo])
    if metodo == "alns":
        ref = modelo("itc2007_cbctt", "alns")
        ref.update(tempo_total_s=2, horizonte_resfriamento_iteracoes=37, parallel=2)
        plano = repositorio / "referencia calibrada.json"
        plano.write_text(json.dumps(ref), encoding="utf-8")
        comando.extend(["-Plano", str(plano)])
    proc = subprocess.run(
        [*comando, "-Etapa", "Executar", "-TempoTotalS", "2", "-Instancias", "comp01"],
        cwd=repositorio,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    saida = repositorio / ".tmp/testes/itc/alns/desempenho/atual"
    resumo = json.loads((saida / "resumo.json").read_bytes())
    esperados = {"alns", "brkga"} if metodo == "ambos" else {metodo}
    assert len(resumo["medicoes"]) == len(esperados)
    assert set(resumo["metodos"]) == esperados
    assert {r["metodo"] for r in resumo["medicoes"]} == esperados
    if metodo == "alns":
        assert resumo["niveis_parallel"] == [2]
        assert resumo["plano"]["horizonte_resfriamento_iteracoes"] == 37
        assert resumo["plano"]["plano_referencia_sha256"]
    proc = subprocess.run(
        [*comando, "-Etapa", "Resumir"],
        cwd=repositorio,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )
    assert proc.returncode == 0 and "comp01" in proc.stdout, proc.stdout + proc.stderr


def test_instrumentacao_brkga_preserva_individuos_e_rng():
    from timetable.solver.brkga.motor import Decodificacao, ParametrosBRKGA, buscar

    class Decoder:
        tamanho = 2

        def __init__(self):
            self.chamadas = []

        def decodificar(self, cromossomo, *, interromper):
            self.chamadas.append(cromossomo)
            return Decodificacao(cromossomo, None, sum(cromossomo), 0, 0, True,
                                 str(cromossomo))

        def validar(self, resultado):
            assert resultado.objetivo == sum(resultado.solucao)

    p = ParametrosBRKGA(populacao=3, geracoes=3, tempo_max_s=None)
    normal, medido = Decoder(), Decoder()
    a = buscar(normal, seed=123, parametros=p)
    b = buscar(medido, seed=123, parametros=p, medir_desempenho=True)
    assert normal.chamadas == medido.chamadas
    assert a.melhor == b.melhor and a.avaliacoes == b.avaliacoes
    assert b.desempenho["fases"]["avaliacao"]["n"] == b.avaliacoes
    assert b.desempenho["fases"]["geracao"]["n"] == 3
    assert b.desempenho["populacao_inicial_completa"]


def test_racing_r_registra_os_oito_valores_efetivos(tmp_path):
    import shutil
    import subprocess
    import sys

    from tests.apoio.caminhos import RAIZ

    rscript = shutil.which("Rscript")
    if not rscript:
        pytest.skip("Exige Rscript com irace 4.4.3")
    rodada = tmp_path / "rodada"
    rodada.mkdir()
    (rodada / "parameters.txt").write_text('x "" i (1, 10)\n', encoding="utf-8")
    (rodada / "default.txt").write_text("x\n5\n", encoding="utf-8")
    (rodada / "treino.txt").write_text("a\nb\n", encoding="utf-8")
    driver = tmp_path / "racing.R"
    driver.write_text(
        """system2 <- function(...) c("1", "0.01")
source(file.path(commandArgs(trailingOnly=TRUE)[4], "tuning/irace/comparacao/executar.R"))
s <- irace::read_logfile(file.path(rodada, "irace.Rdata"))$scenario
stopifnot(s$firstTest == 5L, s$blockSize == 1L, s$eachTest == 1L, s$mu == 5L,
          s$confidence == .95, isTRUE(s$elitist), !s$postselection, s$testType == "friedman")
""", encoding="utf-8")
    proc = subprocess.run(
        [rscript, "--vanilla", str(driver), str(tmp_path), str(rodada), sys.executable,
         str(RAIZ), "200", "123", "1", "5", "1", "1", "5", "0.95", "1", "0", "friedman"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=40,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_piloto_parallel_subprocessos_mantem_resumo_unico(repositorio, monkeypatch):
    from timetable.experiments import brkga as execucao_brkga
    from timetable.experiments.comparacao import piloto

    preparar_api_brkga(repositorio)
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.delenv("TIMETABLE_CODIGO_JSON", raising=False)
    monkeypatch.setattr(piloto, "RAIZ", repositorio)
    monkeypatch.setattr(execucao_brkga, "RAIZ", repositorio)
    # O tempo total inclui o preparo em cada subprocesso, inclusive o hash das fontes.
    p = piloto.plano_piloto("itc2007_cbctt", 10, [101], ["comp01"], parallel=[1, 2])
    (repositorio / p["entradas"]["comp01"]["arquivo"]).write_text(TOY, encoding="utf-8")
    saida = repositorio / ".tmp/testes/itc/alns/desempenho/em_execucao"
    saida.mkdir(parents=True)
    resultado = piloto.executar_piloto(p, saida)
    assert len(resultado["medicoes"]) == 4 and resultado["completo"]
    assert {r["parallel"] for r in resultado["lotes_parallel"]} == {1, 2}
    assert all(r["vazao_execucoes_por_hora"] > 0 for r in resultado["lotes_parallel"])
    assert sorted(f.name for f in saida.iterdir()) == ["resumo.json"]
