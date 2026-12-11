"""Integridade dos blocos de treino, incumbentes ausentes e certificados dos pilotos."""

from pathlib import Path

import pytest

from timetable.experiments import diagnostico_pilotos_iccsa as diag
from timetable.experiments.comparacao.campanha import gravar
from timetable.experiments.comparacao.piloto import recomendacoes
from timetable.experiments.comparacao.protocolo import identidade

pytestmark = pytest.mark.rapido


def test_marcos_pareados_contam_primeira_grade_e_fo_zero() -> None:
    plano = {"instancias": ["x"], "sementes": [1, 2], "horizonte_resfriamento_iteracoes": 2,
             "configuracoes": [{"parametros": {"temperatura_minima": 1}}]}
    base = {"instancia": "x", "situacao_piso": "nao_atingido", "iteracao_piso": None}
    linhas = [
        {**base, "braco": b, "seed": s, "fo_180s": a, "fo_360s": a, "fo_480s": z}
        for b, s, a, z in [
            ("alns", 1, None, 0), ("alns", 2, 0, 0),
            ("brkga_uma_chave", 1, 2, 0), ("brkga_uma_chave", 2, None, None),
        ]
    ]
    manifesto = {"planos": {"ufes": {"alns": plano}}}
    dados = diag.analisar_ufes(linhas, manifesto)
    assert dados["comparacoes_pareadas_480s"] == {"empate": 1, "sem_par_factivel": 1}
    ganho = dados["por_instancia"]["x"]["alns"]["ganho_360_480s"]
    assert ganho["novas_factiveis"] == 1 and ganho["mediana_pct"] is None
    assert dados["tempo_piso_s"] is None
    with pytest.raises(ValueError, match="duplicados"):
        diag.analisar_ufes(linhas + linhas[:1], manifesto)


@pytest.fixture
def matriz_itc() -> tuple[dict, dict]:
    plano = {
        "problema": diag.ITC, "instancias": ["comp01"], "particoes": {"treino": ["comp01"]},
        "configuracoes": [{"id": "referencia"}], "sementes": [33, 34],
        "niveis_parallel": [1], "limites_tempo_s": [78], "configuracoes_piloto": {"alns": []},
    }
    tarefas = [{"problema": diag.ITC, "braco": "alns", "instancia": "comp01", "metodo": "alns",
                "id": f"p{s}", "seed": s, "parallel": 1, "limite_s": 78,
                "cfg": {"id": "referencia"}}
               for s in plano["sementes"]]
    medicoes = [{**t, "configuracao": "referencia", "factivel": True, "fo": 0,
                 "fo_em_100pct": 0, "passos": 900} for t in tarefas]
    manifesto = {"codigo": {"commit": "piloto"}, "ambiente": {"maquina": "teste"},
                 "planos": {diag.ITC: {"alns": plano}}, "ordem": tarefas}
    resumo = {"medicoes": medicoes, "completo": True, "plano": plano, "codigo": manifesto["codigo"],
              "ambiente": manifesto["ambiente"], "recomendacoes": recomendacoes(plano, medicoes)}
    resumo["sha256"] = identidade(resumo)
    return resumo, manifesto


def test_resumo_itc_verifica_hash_matriz_e_pareamento(matriz_itc: tuple[dict, dict]) -> None:
    resumo, manifesto = matriz_itc
    assert len(diag.conferir_braco(resumo, manifesto, "alns")) == 2
    resumo["medicoes"][0]["seed"], resumo["medicoes"][1]["seed"] = 34, 33
    with pytest.raises(ValueError, match="Resumo"):
        diag.conferir_braco(resumo, manifesto, "alns")
    del resumo["sha256"]
    resumo["sha256"] = identidade(resumo)
    with pytest.raises(ValueError, match="Identidade"):
        diag.conferir_braco(resumo, manifesto, "alns")
    resumo["medicoes"].pop()
    del resumo["sha256"]
    resumo["sha256"] = identidade(resumo)
    with pytest.raises(ValueError, match="incompleta"):
        diag.conferir_braco(resumo, manifesto, "alns")


def test_conferencia_opcional_exige_tentativa_e_registro_integros(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    tarefas = diag.pasta_braco(tmp_path, diag.ITC, "brkga_uma_chave") / "tarefas"
    tentativa = tarefas / "p074/001"
    registro = {"depois": None, "execucao_status": "concluida",
                "orcamento": {"orcamento_completo": True},
                "brkga": {"avaliacoes_factiveis": 0, "eventos_melhoria": []}}
    path = tentativa / "p074/resultado/comp05/p074.json"
    m = {"braco": "brkga_uma_chave", "instancia": "comp05", "id": "p074",
         "registro": path.relative_to(tmp_path).as_posix(), "registro_sha256": identidade(registro)}
    with pytest.raises(FileNotFoundError):
        diag.conferir_ausencia(tmp_path, m)
    gravar(tentativa / "validacao.json", {"registro": m["registro"],
          "registro_sha256": m["registro_sha256"], "status_validacao": "sem_solucao"})
    gravar(tarefas / "p074.json", {"resultado": m, "pasta": "p074/001",
                                   "arquivos": diag.inventario(tentativa)})

    def ler_logico(caminho: Path) -> dict:
        assert caminho == path
        return registro

    monkeypatch.setattr(diag, "ler_registro", ler_logico)
    assert diag.conferir_ausencia(tmp_path, m)["status_validacao"] == "sem_solucao"
    registro["brkga"]["avaliacoes_factiveis"] = 1
    with pytest.raises(ValueError, match="Ausência"):
        diag.conferir_ausencia(tmp_path, m)
    gravar(tentativa / "validacao.json", {})
    with pytest.raises(ValueError, match="inventário"):
        diag.conferir_ausencia(tmp_path, m)
