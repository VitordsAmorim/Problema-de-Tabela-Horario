"""Partições atuais e grades factíveis preservadas das duas instâncias de Alegre de 2025."""

import json
from pathlib import PureWindowsPath

import pytest

from scripts.analises.gerar_tabela_instancias_ufes import DESTINO, gerar_tabela
from tests.apoio.caminhos import RAIZ
from timetable.experiments.artefatos import assinatura_modelo, restaurar_solucao, sha256_arquivo
from timetable.experiments.comparacao.exposicao import protocolo_ufes
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize("nome,aulas,particao", [
    ("ALG_20251", 91, "treino"), ("ALG_20252", 99, "avaliacao_final"),
])
def test_testemunhas_preservadas_conferem_entrada_modelo_e_factibilidade(nome, aulas, particao):
    arquivo = RAIZ / f"data/instances/ufes/{nome}.txt"
    evidencia = RAIZ / f"data/pacotes_instancias/ufes/{nome}/dados_derivados/factibilidade.json"
    dados = json.loads(evidencia.read_bytes())
    registro, = dados["entradas"]
    protocolo = protocolo_ufes(RAIZ)
    assert [p for p in ("treino", "avaliacao_final") if nome in protocolo[p]] == [particao]
    assert registro["sha256"] == sha256_arquivo(arquivo) == protocolo["instancias"][nome]["sha256"]
    assert dados["modelo_sha256"] == assinatura_modelo()
    assert dados["avaliacao_final"] is False and dados["usar_para_selecao"] is False
    ctx = montar_contexto(arquivo)
    perfil_preservado = registro["perfil_pesos"]
    caminho_preservado = PureWindowsPath(perfil_preservado["arquivo"])
    caminho_relativo = ("config", "ufes", "pesos_soft.toml")
    assert caminho_preservado.is_absolute() and caminho_preservado.parts[-3:] == caminho_relativo
    # O prefixo absoluto identifica a máquina que produziu a testemunha.
    assert {**perfil_preservado, "arquivo": str(RAIZ.joinpath(*caminho_relativo))} == ctx.perfil_pesos
    sol = restaurar_solucao(registro["testemunha"]["solucao"], ctx)
    assert sol.total_alocadas() == len(ctx.aulas) == aulas
    assert ctx.avaliador.checar_hard(sol) == (True, [])
    assert ctx.avaliador.avaliar(sol).soft_custos == (
        registro["testemunha"]["avaliacao"]["soft_custos"]
    )


def test_caracterizacao_compartilhada_esta_sincronizada_com_as_entradas():
    assert DESTINO.read_text(encoding="utf-8") == gerar_tabela()
