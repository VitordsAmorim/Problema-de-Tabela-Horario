"""Proteção do acervo contra perda, sobrescrita e referências adulteradas."""
import json
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from timetable.experiments.acervo import copiar, planejar_limpeza, publicar, restaurar
from timetable.experiments.fechamento import conferir_pacote, digest
from timetable.experiments.irace_campanha import preparar

pytestmark = pytest.mark.integracao


@pytest.fixture
def pacote(tmp_path):
    path = tmp_path / "outputs/acervo/ufes/campanha.zip"
    path.parent.mkdir(parents=True)
    dados = {"dados/rodada.json": b'{"seed":42}', "tabela.csv": b"fo\n35\n"}
    hashes = {n: digest(b) for n, b in dados.items()}
    meta = {"versao": 2, "tipo": "piloto", "estado": "concluida", "rodadas": 1,
            "arquivos": hashes, "originais": hashes, "resumo_sha256": digest(b"fo\n35\n")}
    with ZipFile(path, "x", compression=ZIP_DEFLATED) as z:
        for n, b in dados.items():
            z.writestr(n, b)
        z.writestr("fechamento.json", json.dumps(meta))
    return path


def test_transferencia_restauracao_publicacao_e_plano_nao_apagam(tmp_path, pacote):
    backup = copiar(pacote, tmp_path / "outro_disco")
    assert backup.read_bytes() == pacote.read_bytes()
    assert copiar(pacote, backup.parent) == backup
    destino = tmp_path / "to_delete/campanhas/campanha"
    restaurar(pacote, destino)
    # Fechamento não faz parte dos arquivos originais na quarentena real.
    (destino / "fechamento.json").unlink()
    plano = planejar_limpeza(pacote, backup, raiz=tmp_path)
    assert plano["acao"] == "somente_plano"
    assert destino.exists()
    pub = publicar(pacote, ["tabela.csv"], raiz=tmp_path)
    assert (pub / "selecionados/tabela.csv").read_bytes() == b"fo\n35\n"
    assert ler_json(pub / "origem.json")["pacote_sha256"] == digest(pacote.read_bytes())
    (pub / "selecionados/tabela.csv").write_text("alterado")
    with pytest.raises(FileExistsError):
        publicar(pacote, ["tabela.csv"], raiz=tmp_path)


def ler_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_recusa_backup_divergente_e_restauracao_sobre_existente(tmp_path, pacote):
    backup = copiar(pacote, tmp_path / "backup")
    backup.write_bytes(b"outro pacote")
    with pytest.raises(FileExistsError):
        copiar(pacote, backup.parent)
    destino = tmp_path / "restaurado"
    restaurar(pacote, destino)
    with pytest.raises(FileExistsError):
        restaurar(pacote, destino)


def test_rejeita_travessia_de_diretorios_mesmo_com_hash_correto(tmp_path):
    pacote = tmp_path / "inseguro.zip"
    with ZipFile(pacote, "w") as z:
        z.writestr("../fora.txt", b"x")
        z.writestr("fechamento.json", json.dumps({"arquivos": {"../fora.txt": digest(b"x")}}))
    with pytest.raises(ValueError, match="inseguro"):
        conferir_pacote(pacote)


def test_snapshot_irace_recusa_mudanca_de_codigo_e_protocolo(tmp_path, monkeypatch):
    import timetable.experiments.irace_campanha as modulo

    raiz = tmp_path / "repo"
    arquivos = ["timetable/__init__.py", "tuning/irace/scenarios/toy/scenario.txt",
                "config/ufes/experimento.toml", "config/ufes/pesos_soft.toml",
                "requirements-lock.txt", "pyproject.toml"]
    for nome in arquivos:
        path = raiz / nome
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# original\n")

    def iniciais(destino):
        destino.mkdir(exist_ok=True)
        p = destino / "manifesto.json"
        if not p.exists():
            p.write_text("{}")
    monkeypatch.setattr(modulo, "preparar_conjunto", iniciais)
    env = {"python": "3.11.9", "pythonhashseed": "0", "dependencias": []}
    destino = raiz / "outputs/campanhas/toy"
    primeiro = preparar(destino, "toy", {"iters": 2}, env, raiz=raiz, preservar=False)
    assert preparar(destino, "toy", {"iters": 2}, env, raiz=raiz, preservar=False) == primeiro
    with pytest.raises(ValueError, match="incompatível"):
        preparar(destino, "toy", {"iters": 3}, env, raiz=raiz, preservar=False)
    (raiz / "timetable/__init__.py").write_text("# mudado")
    with pytest.raises(ValueError, match="incompatível"):
        preparar(destino, "toy", {"iters": 2}, env, raiz=raiz, preservar=False)
    assert not (destino / "fontes").exists()
    assert not (destino / "fontes.zip").exists()


def test_irace_retomada_e_uma_rodada_e_cadeia_e_conferida(tmp_path, monkeypatch):
    import timetable.experiments.fechamento_adicional as modulo
    import timetable.experiments.irace_campanha as irace

    pasta = tmp_path / "campanha"
    (pasta / "construtivos").mkdir(parents=True)
    m = {"protocolo": {"rodadas": 1}, "iniciais_hashes": {}}
    (pasta / "manifesto.json").write_text(json.dumps(m))
    sha = digest((pasta / "manifesto.json").read_bytes())
    base = pasta / "rodada_01"
    tentativa = base / "tentativa_02"
    tentativa.mkdir(parents=True)
    for destino, estado in ((base, "falhou"), (tentativa, "concluida")):
        meta = {"rodada": 1, "seed_irace": 42, "manifesto_sha256": sha,
                "retomada_de": None, "recuperacao_sha256": None}
        if destino == tentativa:
            meta.update(retomada_de="rodada_01/irace.Rdata", recuperacao_sha256=digest(b"rdata"))
            (destino / "recuperacao.Rdata").write_bytes(b"rdata")
        (destino / "rodada.json").write_text(json.dumps(meta))
        (destino / "execucao.json").write_text(json.dumps({"estado": estado}))
        (destino / "irace.Rdata").write_bytes(b"rdata")
    resultado = {"seed": "42", "avaliacoes": "10", "elites": "2"}
    (tentativa / "resultado_irace.json").write_text(json.dumps({
        **resultado, "rdata_sha256": digest(b"rdata")}))
    monkeypatch.setattr(modulo, "_fontes", lambda *a: None)
    monkeypatch.setattr(irace, "inspecionar_rdata", lambda *a: resultado)
    linhas, estado = modulo.validar_irace(pasta, None, "Rscript")
    assert len(linhas) == 1 and linhas[0]["tentativas"] == 2 and estado == "concluida"
    (base / "irace.Rdata").write_bytes(b"alterado")
    with pytest.raises(ValueError, match="Cadeia"):
        modulo.validar_irace(pasta, None, "Rscript")
