"""Impede reintroduzir dependências entre módulos de testes ou importar conftest."""

import ast

import pytest

from tests.apoio.caminhos import RAIZ

pytestmark = pytest.mark.rapido


def test_auxiliares_nao_dependem_de_modulos_de_testes():
    falhas = []
    for path in (RAIZ / "tests").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                nomes = [node.module or ""]
                nomes.extend(f"{node.module or ''}.{a.name}" for a in node.names)
            elif isinstance(node, ast.Import):
                nomes = [a.name for a in node.names]
            else:
                continue
            for nome in nomes:
                partes = nome.split(".")
                if partes[0] == "tests" and any(
                    p.startswith("test_") or p == "conftest" for p in partes[1:]
                ):
                    falhas.append(f"{path.relative_to(RAIZ)}:{node.lineno}: {nome}")
    assert not falhas, "Use tests.apoio ou fixtures do conftest:\n" + "\n".join(falhas)
