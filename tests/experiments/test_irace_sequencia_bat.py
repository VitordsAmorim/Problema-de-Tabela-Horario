"""Contrato do BAT em cmd real, com coordenador inerte e sem buscas científicas."""

import json
import os
import shutil
import subprocess
import venv
from pathlib import Path

import pytest

from tests.apoio.caminhos import RAIZ

pytestmark = [pytest.mark.integracao, pytest.mark.skipif(os.name != "nt", reason="Windows")]

BAT = Path("scripts/experimentos/iniciar_irace_ufes_5dias.bat")
BAT_UMA_CHAVE = BAT.with_name("iniciar_irace_brkga_uma_chave.bat")
THREADS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")
VARIAVEIS = (*THREADS, "PYTHONHASHSEED", "PYTHONUTF8", "PYTHONPATH",
             "PYTHONDONTWRITEBYTECODE", "TIMETABLE_REPOSITORIO", "TIMETABLE_CODIGO_JSON",
             "TIMETABLE_JOB_SEQUENCIA")


@pytest.fixture(scope="module")
def lancador(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("repositorio VIX com espacos")
    (raiz / BAT).parent.mkdir(parents=True)
    shutil.copy2(RAIZ / BAT, raiz / BAT)
    shutil.copy2(RAIZ / BAT_UMA_CHAVE, raiz / BAT_UMA_CHAVE)
    venv.EnvBuilder(with_pip=False).create(raiz / ".venv")
    pacote = raiz / "timetable/experiments"
    pacote.mkdir(parents=True)
    (pacote.parent / "__init__.py").touch()
    (pacote / "__init__.py").touch()
    (pacote / "irace_sequencia.py").write_text(
        "import json, os, sys\n"
        "print(json.dumps({'args': sys.argv[1:], 'cwd': os.getcwd(), 'prefix': sys.prefix,\n"
        "    'hash_randomization': sys.flags.hash_randomization,\n"
        "    'utf8_mode': sys.flags.utf8_mode, 'sem_bytecode': sys.dont_write_bytecode,\n"
        f"    'env': {{k: os.environ.get(k) for k in {VARIAVEIS!r}}}}}))\n"
        "sys.exit(int(os.environ.get('TESTE_SAIDA_COORDENADOR', '0')))\n",
        encoding="utf-8",
    )
    return raiz


def chamar_bat(
    raiz: Path, cwd: Path, args: tuple[str, ...], *, bat: Path = BAT, **env
) -> subprocess.CompletedProcess:
    ambiente = {**os.environ, **dict.fromkeys(VARIAVEIS, "herdado_invalido"), **env}
    return subprocess.run(
        [os.environ["COMSPEC"], "/d", "/c", "call", str(raiz / bat), *args],
        cwd=cwd, env=ambiente, stdin=subprocess.DEVNULL, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=30,
    )


@pytest.mark.parametrize("args", [(), ("status",), ("Conferir", "C:\\R customizado\\Rscript.exe")])
def test_bat_prepara_ambiente_antes_do_python_e_resolve_raiz(lancador, tmp_path, args):
    p = chamar_bat(lancador, tmp_path, args)
    assert p.returncode == 0, p.stdout + p.stderr
    valor = json.loads(next(linha for linha in p.stdout.splitlines() if linha.startswith("{")))
    rscript = args[1] if len(args) == 2 else os.path.join(
        os.environ["ProgramFiles"], "R", "R-4.6.1", "bin", "Rscript.exe")
    assert valor["args"] == [args[0].lower() if args else "executar", "--rscript", rscript]
    assert Path(valor["cwd"]).resolve() == lancador.resolve()
    assert Path(valor["prefix"]).resolve() == (lancador / ".venv").resolve()
    assert valor["hash_randomization"] == 0
    assert valor["utf8_mode"] == 1 and valor["sem_bytecode"]
    for nome in (*THREADS, "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE"):
        assert valor["env"][nome] == "1"
    assert valor["env"]["PYTHONHASHSEED"] == "0"
    for nome in ("PYTHONPATH", "TIMETABLE_REPOSITORIO"):
        assert Path(valor["env"][nome]).resolve() == lancador.resolve()
    assert valor["env"]["TIMETABLE_CODIGO_JSON"] is None
    assert valor["env"]["TIMETABLE_JOB_SEQUENCIA"] is None
    assert not list(lancador.rglob("*.pyc"))


def test_bat_preserva_codigo_de_falha_do_coordenador(lancador, tmp_path):
    p = chamar_bat(lancador, tmp_path, ("executar",), TESTE_SAIDA_COORDENADOR="7")
    assert p.returncode == 7
    assert "Sequencia interrompida" in p.stdout
    assert "Sequencia concluida" not in p.stdout


@pytest.mark.parametrize("etapa", ["conferir", "executar", "status"])
def test_bat_uma_chave_seleciona_o_perfil(lancador, tmp_path, etapa):
    p = chamar_bat(lancador, tmp_path, (etapa,), bat=BAT_UMA_CHAVE)
    assert p.returncode == 0, p.stdout + p.stderr
    args = json.loads(next(s for s in p.stdout.splitlines() if s.startswith("{")))["args"]
    assert args[0] == etapa
    assert args[-2:] == ["--config", "config/ufes/irace_brkga_uma_chave_vix.json"]


def test_bat_sem_venv_recusa_com_orientacao(tmp_path):
    raiz = tmp_path / "repositorio sem ambiente"
    (raiz / BAT).parent.mkdir(parents=True)
    shutil.copy2(RAIZ / BAT, raiz / BAT)
    p = chamar_bat(raiz, tmp_path, ("conferir",))
    assert p.returncode == 1
    assert "Prepare a .venv Python 3.11.9" in p.stdout


def test_bat_etapa_invalida_nao_inicia_coordenador(lancador, tmp_path):
    p = chamar_bat(lancador, tmp_path, ("desconhecida",))
    assert p.returncode == 2
    assert "Uso:" in p.stdout
    assert not any(linha.startswith("{") for linha in p.stdout.splitlines())
