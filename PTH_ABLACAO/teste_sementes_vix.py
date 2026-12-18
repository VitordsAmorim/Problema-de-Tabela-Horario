"""Regressões da auditoria. Executar a partir do checkout completo do projeto."""

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from auditar_sementes_vix import MODULO, TECNICAS, auditar_problema, auditar_zip, perfil


class TestAuditoria(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        repositorio = Path.cwd().resolve()
        if not (repositorio / MODULO).is_file():
            repositorio = Path(__file__).resolve().parents[1]
        if not (repositorio / MODULO).is_file():
            raise RuntimeError("Execute os testes a partir do checkout com o acervo.")
        sys.path.insert(0, str(repositorio))
        cls.addClassCleanup(sys.path.remove, str(repositorio))

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        (self.raiz / "config/ufes").mkdir(parents=True)
        self.atual = self.raiz / "outputs/ufes/alns"
        self.legado = self.raiz / "outputs/acervo/ufes/legacy/brkga"
        self.plano = perfil()
        self.gravar_busca(self.atual, 11)

    def gravar_busca(self, pasta: Path, semente: int, metodo: str = "alns") -> None:
        pasta.mkdir(parents=True, exist_ok=True)
        registro = {"tipo": f"execucao_{metodo}", "versao": 2, f"seed_{metodo}": semente}
        (pasta / "busca.json").write_text(json.dumps(registro), encoding="utf-8")

    def test_cobertura_e_retomada(self) -> None:
        self.legado.mkdir(parents=True)
        (self.legado / "sementes.csv").write_text("instanceID,seed\n1,15\n", encoding="utf-8")
        self.gravar_busca(self.atual / "campanhas" / self.plano["nome"], TECNICAS["itc"][0])
        prova = auditar_problema(self.raiz, "ufes", self.plano)
        self.assertEqual((prova["registros_busca"], prova["linhas_csv_irace"]), (1, 1))
        self.assertEqual(prova["colisoes"], 0)
        self.assertTrue(prova["bases_presentes"]["outputs/acervo/ufes/legacy/brkga"])

    def test_semente_itc_em_registro_brkga_ufes(self) -> None:
        self.gravar_busca(self.legado, TECNICAS["itc"][0], "brkga")
        with self.assertRaisesRegex(ValueError, str(TECNICAS["itc"][0])):
            auditar_problema(self.raiz, "ufes", self.plano)

    def test_sorteio_historico(self) -> None:
        self.legado.mkdir(parents=True)
        semente = self.plano["sementes"][-1]
        (self.legado / "sementes.csv").write_text(f"seed\n{semente}\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, str(semente)):
            auditar_problema(self.raiz, "ufes", self.plano)

    def test_zip_historico(self) -> None:
        arquivo = self.raiz / "historico.zip"
        for semente in (13, TECNICAS["ufes"][0]):
            with zipfile.ZipFile(arquivo, "w") as z:
                custos = f"instancia,seed,custo\ncomp01,{semente},5\n"
                z.writestr("slot/custos_reproduzidos.csv", custos)
                z.write(self.atual / "busca.json", "slot/resultados/comp01/busca.json")
            if semente == 13:
                prova = auditar_zip(arquivo, self.plano)
                self.assertEqual((prova["registros_busca"], prova["linhas_csv_irace"]), (1, 1))
            else:
                with self.assertRaisesRegex(ValueError, str(semente)):
                    auditar_zip(arquivo, self.plano)

    def test_acervo_vazio(self) -> None:
        (self.atual / "busca.json").unlink()
        with self.assertRaisesRegex(ValueError, "sem execuções"):
            auditar_problema(self.raiz, "ufes", self.plano)


if __name__ == "__main__":
    unittest.main()
