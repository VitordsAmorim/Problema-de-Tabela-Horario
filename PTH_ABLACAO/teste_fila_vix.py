"""Transições do observador com uma fila sintética e nenhuma busca científica."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import aguardar_fila_vix as fila


class TesteFila(unittest.TestCase):
    def setUp(self):
        temporario = tempfile.TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        self.raiz = Path(temporario.name).resolve()
        self.controle = self.raiz / fila.ANTERIOR
        self.controle.mkdir(parents=True)
        (self.raiz / ".git").mkdir()
        config = self.raiz / "config/ufes/protocolo.toml"
        config.parent.mkdir(parents=True)
        config.touch()
        self.final = dict(etapa="avaliacao", situacao="concluida", buscas_ufes=120, buscas_itc=210)

    def gravar(self, arquivo, conteudo):
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(json.dumps(conteudo), encoding="utf8")

    def preparar_final(self):
        planos = {}
        for grupo, bracos, tarefas in (("itc", 3, 70), ("ufes", 2, 60)):
            planos[grupo] = {}
            for i in range(bracos):
                pasta = f"outputs/{grupo}/campanha_{i}"
                manifesto = dict(tarefas=list(range(tarefas)), nome=pasta)
                assinatura = fila.campanha.hash_obj(manifesto)
                planos[grupo][pasta] = assinatura
                self.gravar(self.raiz / pasta / "manifesto.json",
                            dict(manifesto, sha256=assinatura))
        self.gravar(self.controle / "protocolo.json", {"codigo": {"commit": fila.REVISAO_FILA}})
        self.gravar(self.controle / "planos_finais.json", planos)
        self.gravar(self.controle / "estado.json", self.final)

    def test_so_a_avaliacao_encerrada_libera(self):
        self.assertEqual(fila.estado_anterior(self.raiz), {})
        for estado in ({}, {"etapa": "origens_ufes", "situacao": "concluida"},
                       {"etapa": "avaliacao", "situacao": "aguardando_autor"},
                       {"etapa": "avaliacao", "situacao": "interrompida"},
                       {"etapa": "avaliacao_itc", "situacao": "em_andamento"}):
            self.assertFalse(fila.encerrada(estado))
        self.preparar_final()
        self.assertEqual(fila.conferir_conclusao(self.raiz, self.final)["estado"], self.final)
        with self.assertRaises(ValueError):
            fila.conferir_conclusao(self.raiz, dict(self.final, buscas_itc=70))
        self.gravar(self.raiz / "outputs/ufes/campanha_0/manifesto.json", {"sha256": "alterado"})
        with self.assertRaises(ValueError):
            fila.conferir_conclusao(self.raiz, self.final)

    def test_espera_em_pausa_e_preserva_conclusao_na_retomada(self):
        saida = self.raiz / "ablacao"
        pausa = dict(etapa="origens_ufes", situacao="aguardando_autor")
        self.gravar(self.controle / "estado.json", pausa)
        chamadas = []

        def proxima_consulta(segundos):
            estado = fila.ler_anterior(saida / "fila/estado.json")
            if estado["situacao"] == "aguardando_recursos":
                self.assertEqual(chamadas, ["retomar"])
            else:
                self.assertEqual(chamadas, [])
                self.assertEqual(estado["anterior"], pausa)
                self.preparar_final()

        def executar(modo):
            chamadas.append(modo)
            if modo == "retomar":
                self.assertTrue((saida / "fila/sementes_vix.json").exists())
                if len(chamadas) == 1:
                    raise fila.campanha.RecursosIndisponiveis("CPU ocupada")
                fila.campanha.salvar(saida / "conclusao.json", dict(ok=True))

        auditoria = Mock(return_value=dict(colisoes=[]))
        with (patch.object(fila.platform, "system", return_value="Windows"),
              patch.object(fila.platform, "node", return_value=fila.campanha.MAQUINA),
              patch.object(fila, "FILA", saida / "fila"),
              patch.object(fila.campanha, "CONTROLE", saida),
              patch.object(fila.time, "sleep", side_effect=proxima_consulta),
              patch.object(fila.campanha, "executar", side_effect=executar),
              patch.object(fila, "auditar", auditoria)):
            fila.aguardar(self.raiz)
            fila.aguardar(self.raiz)
            auditoria.assert_called_once_with(self.raiz)
        self.assertEqual(chamadas, ["retomar", "retomar", "relatorio"])
        self.assertEqual(fila.ler_anterior(saida / "fila/estado.json")["situacao"], "concluida")

    def test_recusa_outra_maquina_antes_de_gravar(self):
        with patch.object(fila.platform, "node", return_value="outra"):
            with self.assertRaises(RuntimeError):
                fila.aguardar(self.raiz)

    def test_conclusao_aguarda_supervisor_e_ignora_pid_reutilizado(self):
        self.preparar_final()
        saida = self.raiz / "ablacao"

        def proxima_consulta(segundos):
            estado = fila.ler_anterior(saida / "fila/estado.json")
            self.assertEqual((estado["situacao"], estado["observadores_ativos"]),
                             ("aguardando_fila", ["9300"]))
            self.assertFalse((saida / "fila/liberacao.json").exists())

        def concluir(modo):
            fila.campanha.salvar(saida / "conclusao.json", dict(ok=True))

        with (patch.object(fila.platform, "system", return_value="Windows"),
              patch.object(fila.platform, "node", return_value=fila.campanha.MAQUINA),
              patch.object(fila, "FILA", saida / "fila"),
              patch.object(fila.campanha, "CONTROLE", saida),
              patch.dict(os.environ, VIX_ABLACAO_ESPERAR_PIDS="9300"),
              patch.object(fila, "criacao_se_ativo", side_effect=[1001, 1001, 2002]),
              patch.object(fila.time, "sleep", side_effect=proxima_consulta) as espera,
              patch.object(fila.campanha, "executar", side_effect=concluir),
              patch.object(fila, "auditar", return_value={})):
            fila.aguardar(self.raiz)
            espera.assert_called_once_with(fila.INTERVALO_S)
            self.assertEqual(fila.observadores_anteriores(), {"9300": 1001})

    @unittest.skipUnless(os.name == "nt", "Identidade Win32 de processo")
    def test_identidade_do_proprio_processo(self):
        criacao = fila.criacao_se_ativo(os.getpid())
        self.assertIsInstance(criacao, int)
        self.assertEqual(fila.criacao_se_ativo(os.getpid()), criacao)


if __name__ == "__main__":
    unittest.main()
