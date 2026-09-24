"""As exceções de lint não podem ocultar mudanças nos arquivos científicos congelados."""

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
    assert "python -m mypy" in workflow
