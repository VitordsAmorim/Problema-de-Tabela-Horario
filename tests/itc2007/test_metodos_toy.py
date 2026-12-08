"""Teste integrado da CLI na Toy ITC com motor nativo e validador oficial."""

import os
from pathlib import Path

import pytest

from tests.apoio.itc import DADOS, conferir_oficial
from timetable.cli import main
from timetable.experiments.itc import exportar_oficial, solucao_da_grade
from timetable.experiments.registros import ler_registro
from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia
from timetable.solver.brkga import compilar_api
from timetable.solver.brkga.itc2007 import DecodificadorITC

pytestmark = pytest.mark.integracao


def test_metodos_itc_na_toy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, oficial: Path) -> None:
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(tmp_path))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(compilar_api, "DESTINO", tmp_path / "api")
    compilacao = compilar_api.compilar()
    instancia = DADOS / "toy.ctt"
    problema = ler_instancia(instancia)
    cli = ["--problema", "itc", str(instancia)]
    saida = tmp_path / "outputs/itc"
    # 1. Gera e salva a grade inicial da Toy com o construtivo (semente 42).
    main([*cli, "--etapa", "construir", "--seed", "42"])
    manifesto = saida / "solucoes_construtivas/testes/atual/manifesto.json"
    tempo_alns_s = int(os.environ.get("ITC_TOY_TEMPO_ALNS_S", "2"))
    # 2. Roda o ALNS a partir dessa inicial (semente 7), com limite de tempo.
    main([*cli, "--etapa", "alns", "--seed", "7", "--seed-construcao", "42",
          "--manifesto-iniciais", str(manifesto), "--tempo-max-s", str(tempo_alns_s),
          "--horizonte-resfriamento-iteracoes", "2"])
    # 3. Roda o BRKGA com população própria por 5 gerações.
    main([*cli, "--metodo", "brkga", "--seed", "7", "--populacao", "12", "--geracoes", "5",
          "--criterio-parada", "geracoes"])
    for metodo in ("alns", "brkga"):
        caminho = saida / metodo / "testes/atual/resultados/toy/seed7.json"
        registro = ler_registro(caminho, detalhar=True)
        orcamento = registro["orcamento"]
        assert orcamento["orcamento_completo"]
        if metodo == "alns":
            assert orcamento["motivo_parada"] == "tempo"
            assert orcamento["tempo_max_s"] == tempo_alns_s
            tempo_medido = registro["tempos_s"]["alns"]
            assert tempo_medido >= tempo_alns_s
            print(f"ALNS | tempo de busca {tempo_medido:.3f} s | limite {tempo_alns_s} s")
            assert orcamento["iters_executadas"] > 2
            termico = registro["alns"]["cronograma_efetivo"]
            assert termico["parametrizacao"] == "absoluta"
            assert termico["horizonte_iteracoes"] == 2
            assert (termico["temperatura_inicial"], termico["temperatura_minima"]) == (50, 0.05)
            txt = caminho.with_suffix(".txt")
        else:
            motor = registro["configuracao"]["motor_brkga"]
            assert motor["nome"] == "api_cpp"
            assert motor["compilacao"]["sha256"] == compilacao["sha256"]
            decoder = registro["entrada"]["decodificador"]
            assert decoder["genes_por_aula"] == 1
            assert decoder["versao"] == DecodificadorITC.versao
            assert decoder["tamanho_cromossomo"] == problema.total_aulas
            assert orcamento["geracoes_completas"] == 5
            txt = tmp_path / "brkga_toy.txt"
            exportar_oficial(registro, txt)
        # 4. Reavalia a melhor grade em Python e confere as 8 parcelas no validador oficial.
        grade = solucao_da_grade(registro["depois"]["solucao"])
        resultado = avaliar(problema, grade)
        assert resultado.hard_ok
        conferir_oficial(oficial, instancia, txt, resultado)
        print(f"{metodo.upper()} | FO {resultado.objetivo} | "
              f"quatro restrições e quatro custos conferidos no validador oficial")
