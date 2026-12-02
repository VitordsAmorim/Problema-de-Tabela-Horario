"""Ordem temporal, retomada e reavaliação da coleta ALNS × BRKGA."""

import csv
from pathlib import Path

import pytest

from timetable.experiments import brkga
from timetable.experiments import execucao_vix_24h as fluxo
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao.protocolo import ambiente, identidade
from timetable.solver.brkga.compilar_api import conferir_binario
from timetable.solver.brkga.ufes import DecodificadorUFES


def _planos(nomes: list[str], sementes: list[int], entradas: dict) -> dict:
    comum = {"nome": "comparacao_toy", "problema": "ufes", "etapa": "coleta_comparativa",
             "instancias": nomes, "entradas": entradas, "sementes": sementes,
             "particoes": {"treino": nomes, "avaliacao_final": []}, "tempo_total_s": 5,
             "parallel": 1}
    return {
        "alns": {**comum, "metodo": "alns", "horizonte_resfriamento_iteracoes": 20,
                 "configuracoes": [{"id": "a", "parametros": {}}]},
        "brkga": {**comum, "metodo": "brkga", "genes_por_aula": 1,
                  "configuracoes": [{"id": "b", "parametros": {"populacao": 6}}]},
    }


@pytest.mark.rapido
def test_ordem_balanceada_tambem_dentro_de_cada_instancia():
    planos = _planos([f"I{i}" for i in range(12)], list(range(1, 21)), {})
    ordem = fluxo._ordem(planos)
    assert len(ordem) == 480
    primeiras = ordem[::2]
    for nome in planos["alns"]["instancias"]:
        assert sum(m == "alns" and t["instancia"] == nome for m, t in primeiras) == 10
    for (m, t), (n, u) in zip(primeiras, ordem[1::2], strict=True):
        assert m != n and (t["instancia"], t["seed"]) == (u["instancia"], u["seed"])
    planos["alns"]["sementes"] = [21]
    with pytest.raises(ValueError, match="sementes"):
        fluxo._ordem(planos)


@pytest.mark.rapido
def test_inferencia_por_instancia_exige_a_matriz_factivel_do_grupo():
    grupos = [{"metodo": m, "instancia": n, "media": 42, "factiveis": 20, "execucoes": 20}
              for m in ("alns", "brkga") for n in ("A", "B", "C")]
    grupos[-1]["factiveis"] = 17
    assert fluxo._comparacao(grupos, ["A", "B", "C"])["com_ausencia_de_fo"] == ["C"]
    teste = fluxo._comparacao(grupos, ["A", "B"])
    assert teste["n_instancias"] == 2 and teste["wilcoxon_pares"][0]["empates"] == 2


@pytest.mark.integracao
def test_toy_pareada_retomada_sem_repetir_e_sem_imputar_fo(repositorio, monkeypatch):
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(brkga, "RAIZ", repositorio)
    arquivo = "data/instances/ufes/toy_UFES.ctt"
    inicial = ("outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/"
               "construtivos/toy_UFES/melhor.json")
    entrada = {"arquivo": arquivo, "instancia_sha256": sha256_arquivo(repositorio / arquivo),
               "inicial": inicial, "inicial_sha256": sha256_arquivo(repositorio / inicial),
               "seed_construcao": 42}
    planos = _planos(["toy_UFES"], [81, 82], {"toy_UFES": entrada})
    planos["brkga"].update(motor_brkga="api_cpp", compilacao_api=conferir_binario()[1])
    manifesto = {"planos": planos, "ambiente": ambiente(), "codigo": {"tipo": "teste"}}
    manifesto["sha256"] = identidade(manifesto)
    pasta = fluxo._pasta_metodo(repositorio, planos["alns"])
    original = fluxo.campanha.worker
    executadas = []

    def interromper(base: Path, tid: str) -> None:
        if executadas:
            raise KeyboardInterrupt
        original(base, tid)
        executadas.append(tid)

    with monkeypatch.context() as alteracao:
        alteracao.setattr(fluxo.campanha, "worker", interromper)
        with pytest.raises(KeyboardInterrupt):
            fluxo.executar_campanha(repositorio, pasta, manifesto)
    assert fluxo.resumir_campanha(repositorio, pasta, manifesto)["concluidas"] == 1
    with pytest.raises(ValueError, match="incompleta"):
        fluxo.resumir_campanha(repositorio, pasta, manifesto, consolidar=True)
    primeira = next(pasta.glob("tentativas/*/*/conclusao.json"))
    antes = primeira.read_bytes()
    (pasta / "estado.json").unlink()
    preparar_decoder = DecodificadorUFES.__init__

    def sem_grade(self, *args, **kwargs) -> None:
        preparar_decoder(self, *args, **kwargs)
        aula = next(a for a in self.aulas if not a.eh_fixa)
        self.candidatos[aula.id_aula] = ()

    def continuar(base: Path, tid: str) -> None:
        assert tid not in executadas
        with monkeypatch.context() as alteracao:
            if tid.endswith("b__s82"):
                alteracao.setattr(DecodificadorUFES, "__init__", sem_grade)
            original(base, tid)
        executadas.append(tid)

    with monkeypatch.context() as alteracao:
        alteracao.setattr(fluxo.campanha, "worker", continuar)
        resumo = fluxo.executar_campanha(repositorio, pasta, manifesto)
    assert primeira.read_bytes() == antes
    assert len(executadas) == resumo["concluidas"] == 4
    assert resumo["por_metodo"]["brkga"]["factiveis"] == 1
    with (pasta / "execucoes.csv").open(encoding="utf-8-sig", newline="") as csvfile:
        linhas = list(csv.DictReader(csvfile))
    falhas = [r for r in linhas if r["factivel"] == "False"]
    assert len(falhas) == 1 and falhas[0]["fo"] == falhas[0]["fo_ate_5s"] == ""
    for r in linhas:
        if r["factivel"] == "True":
            assert float(r["fo"]) == sum(float(r[c]) for c in fluxo.COMPONENTES)
        assert r["motivo_parada"] == "tempo"
    outras = {**manifesto, "sha256": "outro"}
    with pytest.raises(ValueError, match="original"):
        fluxo.executar_campanha(repositorio, pasta, outras)
