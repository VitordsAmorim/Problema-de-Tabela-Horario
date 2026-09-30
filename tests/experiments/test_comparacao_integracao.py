"""Novos targets usam os quatro executores reais e retomam pelo registro canônico."""

import pytest

from tests.apoio.itc import TOY
from timetable.experiments.comparacao import adaptadores, campanha, sintonia
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.itc_iniciais import preparar_inicial
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

pytestmark = pytest.mark.integracao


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
    sintonia.target(argumentos)
    assert recibo.read_bytes() == antes
    assert capsys.readouterr().out.strip().splitlines() == saida
    argumentos[3] = "comp21"
    with pytest.raises(ValueError, match="validação/teste"):
        sintonia.target(argumentos)


def test_matriz_em_revisao_commitada_e_retomada_sem_duplicar(repositorio, monkeypatch, tmp_path):
    from timetable.experiments.comparacao.analise import resumir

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


def test_funcao_target_r_chama_python_real(repositorio, tmp_path, monkeypatch):
    import shutil
    import subprocess
    import sys

    from tests.apoio.caminhos import RAIZ

    rscript = shutil.which("Rscript")
    if not rscript:
        pytest.skip("Exige Rscript com irace 4.4.3")
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    p = modelo("itc2007_cbctt", "brkga")
    p.update(
        nome="ponte_r_python",
        etapa="sintonia",
        tempo_total_s=2.0,
        particoes_aprovadas=True,
        seeds_irace=[123],
        max_experiments=100,
    )
    p["particoes"] = {
        "treino": ["comp01"],
        "validacao": [],
        "avaliacao_final": [],
        "descritivo": [],
    }
    p["instancias"] = ["comp01"]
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
e <- list(id.configuration=1, id.instance=1, seed=7, instance="comp01",
          configuration=list(populacao=30, fracao_elite=.2, fracao_mutantes=.1,
                             probabilidade_elite=.7, rcl_tamanho=3))
a <- target(e, scenario)
b <- target(e, scenario)
stopifnot(identical(a,b), is.finite(a$cost), a$time > 0)
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [rscript, "--vanilla", str(driver), str(pasta), str(rodada), sys.executable, str(RAIZ)],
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


@pytest.mark.parametrize("problema", ["ufes", "itc2007_cbctt"])
def test_piloto_prepara_iniciais_e_mede_dois_metodos(repositorio, monkeypatch, problema):
    import json

    from timetable.experiments.comparacao import piloto

    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.delenv("TIMETABLE_CODIGO_JSON", raising=False)
    monkeypatch.setattr(piloto, "RAIZ", repositorio)
    monkeypatch.setattr(
        adaptadores,
        "__file__",
        str(repositorio / "timetable/experiments/comparacao/adaptadores.py"),
    )
    p = piloto.plano_piloto(problema, 2, [101])
    if problema == "ufes":
        p["instancias"] = ["toy_UFES"]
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
    assert {r["metodo"] for r in resultado["medicoes"]} == {"alns", "brkga"}
    assert resultado["tipo"] == "diagnostico_descartavel"
    assert len(resultado["medicoes"]) == 2
    assert (saida / "medicoes.csv").is_file()
    assert (saida / "eventos_melhoria.csv").is_file()
    assert json.loads((saida / "resumo.json").read_bytes())["medicoes"] == resultado["medicoes"]
    alns = next(r for r in resultado["medicoes"] if r["metodo"] == "alns")
    brkga = next(r for r in resultado["medicoes"] if r["metodo"] == "brkga")
    assert alns["construcao_creditada_s"] > 0
    assert brkga["construcao_creditada_s"] == 0
    assert all(r["tempo_real_s"] > 0 and r["passos"] is not None for r in resultado["medicoes"])


def test_script_powershell_executa_e_resume_piloto(repositorio):
    import json
    import shutil
    import subprocess
    import sys

    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        pytest.skip("Exige PowerShell")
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
    assert len(json.loads((saida / "resumo.json").read_bytes())["medicoes"]) == 2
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
