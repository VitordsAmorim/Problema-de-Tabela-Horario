"""As exceções de lint não podem ocultar mudanças nos arquivos científicos congelados."""

import fnmatch
import re
import shlex
import tomllib

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments.artefatos import assinatura_modelo
from timetable.problems.ufes.compatibilidade import MODELO_REORGANIZADO

pytestmark = pytest.mark.rapido


def test_excecoes_ruff_limitadas_ao_modelo_congelado():
    config = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    excecoes = config["tool"]["ruff"]["lint"]["per-file-ignores"]
    assert not excecoes or assinatura_modelo() == MODELO_REORGANIZADO, (
        "Ao renovar o modelo e as iniciais, corrigir o lint dos arquivos descongelados "
        "e retirar suas exceções; não manter exceções sobre código novo."
    )
    prefixos = tuple(
        f"timetable/problems/ufes/{p}/"
        for p in (
            "models",
            "parsing",
            "expansion",
            "domain",
            "constraints",
            "evaluation",
            "solution",
        )
    )
    construtivos = {
        f"timetable/solver/construtivos/ufes/{nome}.py"
        for nome in ("construtivo", "candidatos", "explosao", "config")
    }
    for arquivo, regras in excecoes.items():
        assert "*" not in arquivo and (RAIZ / arquivo).is_file()
        assert arquivo.startswith(prefixos) or arquivo in construtivos
        assert regras and set(regras) <= {"I001", "E402", "F401", "B007", "B905"}


def test_versoes_e_checagens_de_qualidade_alinhadas():
    config = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    assert config["tool"]["ruff"]["target-version"] == "py311"
    assert config["tool"]["black"]["target-version"] == ["py311"]
    assert config["tool"]["mypy"]["python_version"] == "3.11"
    workflow = (RAIZ / ".github/workflows/windows.yml").read_text(encoding="utf-8")
    assert "python -m ruff check timetable scripts tests tuning/irace" in workflow
    assert "python -m ruff format --check --force-exclude" in workflow
    assert "python -m mypy" in workflow
    assert "--follow-imports=silent --disallow-untyped-defs" in workflow
    assert "--disallow-any-unimported timetable/problems/ufes/contexto.py" in workflow


def test_formatador_exclui_arquivos_assinados_sem_retirar_lint():
    config = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    ruff = config["tool"]["ruff"]
    pastas = [
        RAIZ / "timetable/problems/ufes" / nome
        for nome in (
            "models",
            "parsing",
            "expansion",
            "domain",
            "constraints",
            "evaluation",
            "solution",
        )
    ]
    pastas.append(RAIZ / "timetable/core")
    arquivos = {arquivo for pasta in pastas for arquivo in pasta.glob("*.py")}
    arquivos.update(
        RAIZ / "timetable/solver/construtivos/ufes" / f"{nome}.py"
        for nome in ("construtivo", "candidatos", "explosao", "config")
    )
    for arquivo in arquivos:
        caminho = arquivo.relative_to(RAIZ).as_posix()
        assert any(fnmatch.fnmatchcase(caminho, p) for p in ruff["format"]["exclude"]), caminho
        assert not any(fnmatch.fnmatchcase(caminho, p) for p in ruff["exclude"]), caminho
    contexto = "timetable/problems/ufes/contexto.py"
    assert not any(fnmatch.fnmatchcase(contexto, p) for p in ruff["format"]["exclude"])


def test_cli_toy_da_ci_para_por_iteracoes():
    workflow = (RAIZ / ".github/workflows/windows.yml").read_text(encoding="utf-8")
    comandos = re.findall(
        r"(?m)^          python -m timetable\.cli[^\n]*(?:\n          --[^\n]+)*", workflow
    )
    comando = next(c for c in comandos if "--etapa alns" in c)
    argumentos = shlex.split(comando)
    assert argumentos[argumentos.index("--criterio-parada") + 1] == "iteracoes"
    assert argumentos[argumentos.index("--iters") + 1] == "740"
    assert "--tempo-max-s" not in argumentos
