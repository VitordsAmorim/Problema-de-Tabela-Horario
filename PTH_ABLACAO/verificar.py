"""Testes locais descartáveis. Nenhum dado é publicado nas saídas da campanha."""
import json
import random
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import campanha as c
from analise import analisar, relatorio
from estrategias import Estudo, Seletor, VARIANTES, recompensa


def seletor() -> SimpleNamespace:
    return SimpleNamespace(operadores=["a", "b"], prob={"a": .5, "b": .5}, rng=random.Random(1))


class Validacoes(unittest.TestCase):
    def setUp(self) -> None:
        raiz = c.BASE / ".tmp"
        raiz.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=raiz)
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)

    def test_plano(self) -> None:
        c.integridade()
        self.assertEqual(len(c.programar(True)), 36)
        tarefas = c.programar(False)
        self.assertEqual(len(tarefas), 1200)
        self.assertEqual(Counter(t[0] for t in tarefas), {"itc": 840, "ufes": 360})
        for i in range(0, len(tarefas), 6):
            bloco = tarefas[i:i+6]
            self.assertEqual(len({t[:3] for t in bloco}), 1)
            self.assertEqual({t[3] for t in bloco}, set(VARIANTES))
        for nome in (*c.b.ITC, *c.b.UFES):
            for pos in range(6):
                freq = Counter(t[3] for t in tarefas[pos::6] if t[1] == nome)
                self.assertEqual(len(freq), 6)
                self.assertLessEqual(max(freq.values()) - min(freq.values()), 1)

    def test_uniforme_e_reativo(self) -> None:
        u = Seletor(seletor(), "U", None)
        self.assertEqual([u.escolher() for _ in range(2)], ["a", "a"])
        d, r = seletor(), seletor()
        e = Estudo("R", "itc", 68, SimpleNamespace(teto_tempo_s=100), 0)
        self.assertEqual(e.iniciar(d, r, None, 10), (d, r))

    def test_k(self) -> None:
        self.assertEqual([recompensa(*x) for x in (
            (True, True, True, -1), (True, False, True, -1), (True, False, True, 1),
            (True, False, True, 0), (False, False, True, -1), (True, False, False, 1)
        )], [30, 15, 18, 0, 0, 0])
        k = Seletor(seletor(), "K", "a")
        k.creditar("b", 15, 2)
        k.fechar_segmento()
        self.assertEqual(k.pesos["a"], 1)
        self.assertAlmostEqual(k.pesos["b"], .84 + .16 * 15)
        k.creditar("a", 15, 1)
        k.creditar("b", 15, 2)
        k.fechar_segmento()
        self.assertAlmostEqual(k.pesos["b"], .84 * (.84 + .16 * 15) + .16 * 7.5)
        self.assertAlmostEqual(sum(k.prob.values()), 1)
        e = Estudo("K", "itc", 68, SimpleNamespace(teto_tempo_s=100, inicio=0, relogio=lambda: 1), 0)
        sol = SimpleNamespace(alocacoes={})
        r = seletor()
        r.operadores[0] = "greedy_repair"
        d, _ = e.iniciar(seletor(), r, sol, 5)
        for i in range(1, 101):
            e.passo(i, "a", "b", 1, 1, True, False, sol, 20, 2)
            if i == 99:
                self.assertEqual(d.pesos["a"], 1)
        self.assertEqual(d.pesos["a"], .84)
        self.assertEqual(e.pontos[0], 100)

    def test_termico(self) -> None:
        for v in VARIANTES:
            e = Estudo(v, "itc", 60, SimpleNamespace(teto_tempo_s=110), 10)
            e.t0 = 100
            self.assertEqual(e.termico(1, 49, 4, 100, False), 4)
            self.assertEqual(e.termico(2, 50, 4, 100, False), 20 if "+" in v else 4)
            self.assertEqual(e.termico(3, 60, 4, 100, False), 4)
        for t, alvo in [(89, 4), (90, 20), (91, 4)]:
            e = Estudo("R+", "ufes", 93, SimpleNamespace(teto_tempo_s=110), 10)
            e.t0 = 100
            e.termico(1, 70, 4, 100, True)
            self.assertEqual(e.termico(2, t, 4, 100, False), alvo)

    def test_benchmark(self) -> None:
        self.assertEqual(c.segundos(
            "You are allowed to run your algorithm for 91 seconds on this machine"), 91)
        with self.assertRaises(ValueError):
            c.segundos("VIX 78 segundos")

    def test_coleta_restrita_a_vix_windows(self) -> None:
        for host, sistema in [("Brisingr", "Windows"), (c.MAQUINA, "Linux")]:
            with (self.subTest(host=host, sistema=sistema),
                  patch.object(c.platform, "node", return_value=host),
                  patch.object(c.platform, "system", return_value=sistema),
                  self.assertRaisesRegex(RuntimeError, c.MAQUINA)):
                c.ambiente()

    def test_benchmark_indicado(self) -> None:
        exe = self.pasta / "benchmark_my_windows_machine.exe"
        with patch.dict(c.os.environ, ITC_BENCHMARK=str(exe)):
            with self.assertRaises(FileNotFoundError):
                c.localizar()
            exe.touch()
            self.assertEqual(c.localizar(), exe.resolve())

    def test_estatistica(self) -> None:
        nomes = c.NOMES["ufes"]
        seeds = c.SEMENTES["ufes"]
        linhas = [dict(instancia=n, variante=v, seed=s, factivel=True, fo=10 - j)
                  for n in nomes for j, v in enumerate(VARIANTES) for s in seeds]
        relatorio(self.pasta, linhas, nomes, seeds)
        saida = json.loads((self.pasta / "analise.json").read_bytes())
        r = saida["familias"]["principais"][0]
        self.assertEqual((r["n_sem_zeros"], r["p"], r["p_holm"]), (6, .03125, .09375))
        self.assertEqual(r["mediana_pontos"], 4)
        self.assertEqual(saida["familias"]["interacoes"][0]["mediana_pontos"], 0)
        self.assertNotIn("friedman", analisar(linhas[1:], nomes, seeds))
        with self.assertRaises(ValueError):
            analisar(linhas + linhas[:1], nomes, seeds)

    def test_fluxo_completo_simulado(self) -> None:
        from contextlib import ExitStack, nullcontext, redirect_stdout
        from io import StringIO

        tarefas = {True: c.programar(True)[:6] + c.programar(True)[-6:],
                   False: c.programar(False)[:6] + c.programar(False)[-6:]}
        def busca(nome, seed, variante, limite, *args):
            return dict(instancia=nome, seed=seed, variante=variante,
                        problema="itc" if nome in c.b.ITC else "ufes",
                        factivel=True, fo=5, parcelas={"a": 5}, limite_s=limite, tempo_melhor_s=30,
                        grade=[1], reaquecimento={"depois": 8} if "+" in variante else None)

        with ExitStack() as s:
            s.enter_context(redirect_stdout(StringIO()))
            s.enter_context(patch.object(c, "impedir_suspensao", side_effect=nullcontext))
            saida = self.pasta / "outputs"
            for nome, valor in (("SAIDA", saida), ("CONTROLE", saida / "controle"),
                                ("DEPOSITO", saida / "deposito")):
                s.enter_context(patch.object(c, nome, valor))
            exe = c.BASE / "verificar.py"
            for nome, valor in (("ambiente", {}), ("conferir_carga", None),
                                ("localizar", exe), ("integridade", {"base": "teste"}),
                                ("benchmark", {"sha256": c.hash_arquivo(exe), "limite": 91})):
                s.enter_context(patch.object(c, nome, return_value=valor))
            s.enter_context(patch.object(c, "programar", side_effect=lambda p: tarefas[p]))
            s.enter_context(patch.object(c.b.oficial, "compilar_validador", return_value=exe))
            s.enter_context(patch.object(c.b, "preparar", return_value={"custo": 2}))
            rodar = s.enter_context(patch.object(c.b, "rodar", side_effect=busca))
            for nome in ("liberacao", "sementes_vix"):
                with self.assertRaisesRegex(RuntimeError, "aguardar"):
                    c.executar("piloto")
                c.salvar(c.CONTROLE / "fila" / f"{nome}.json", {"simulacao": True})
            c.executar("completo")
            c.executar("retomar")
            self.assertEqual(rodar.call_count, 24)
            self.assertEqual(c.ler(c.CONTROLE / "protocolo.json")["limites"]["itc"], 91)
            for prob in c.NOMES:
                self.assertTrue((c.pasta(prob, False) / "relatorio.md").exists())
            self.assertTrue((c.CONTROLE / "conclusao.json").exists())

    def test_retomada(self) -> None:
        def simular(nome, seed, variante, *args):
            return dict(instancia=nome, seed=seed, variante=variante, problema="itc",
                        factivel=True, fo=5, parcelas={"a": 5}, limite_s=80, tempo_melhor_s=30,
                        grade=[1], reaquecimento={"depois": 8} if "+" in variante else None)

        tarefas = c.programar(True)[:6]
        plano = dict(revisao={}, limites={"itc": 80}, iniciais={"comp05": {}})
        with (patch.object(c, "SAIDA", self.pasta), patch.object(c, "CONTROLE", self.pasta),
              patch.object(c, "programar", return_value=tarefas),
              patch.object(c, "integridade", return_value={}),
              patch.object(c.b, "rodar", side_effect=simular) as executar):
            arq = c.caminho(tarefas[0], True)
            _, nome, seed, v = tarefas[0]
            c.salvar(arq, dict(simular(nome, seed, v), protocolo=c.hash_obj(plano), piloto=True))
            hash_antes = c.hash_arquivo(arq)
            c.lote(plano, Path(), True)
            self.assertEqual(executar.call_count, 5)
            c.lote(plano, Path(), True)
            self.assertEqual(executar.call_count, 5)
            self.assertEqual(c.hash_arquivo(arq), hash_antes)
            arq.write_bytes(arq.read_bytes().replace(b'"fo":5', b'"fo":6'))
            with self.assertRaises(ValueError):
                c.lote(plano, Path(), True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
