import json

import pytest

from timetable.experiments.reexportacao import exportar

pytestmark = pytest.mark.integracao


def test_csv_derivado_preserva_registro_e_recusa_sobrescrita(tmp_path):
    r = {
        "tipo": "execucao_alns",
        "alns": {"operadores": [{"nome": "operador", "chamadas": 4, "detalhes": {"aceitos": 2}}]},
    }
    path = tmp_path / "registro.json"
    path.write_text(json.dumps(r))
    original = path.read_bytes()
    meta = exportar(path, tmp_path / "derivados", ["csv"])
    assert path.read_bytes() == original
    assert "operadores.csv" in meta["arquivos"]
    assert "operador" in (tmp_path / "derivados/operadores.csv").read_text(encoding="utf-8-sig")
    with pytest.raises(FileExistsError):
        exportar(path, tmp_path / "derivados", ["csv"])


def test_rejeita_artefato_que_nao_e_registro_alns(tmp_path):
    path = tmp_path / "construtivo.json"
    path.write_text('{"tipo":"construcao"}')
    with pytest.raises(ValueError, match="canônico"):
        exportar(path, tmp_path / "saida", ["csv"])
    assert not (tmp_path / "saida").exists()


def test_payload_invalido_nao_cria_planilha(tmp_path):
    import scripts.analises.avaliar_referencia_ufes as modulo

    payload = tmp_path / "p.json"
    payload.write_text("JSON inválido", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        modulo._gerar_excel(payload, tmp_path / "p.xlsx")
    assert not (tmp_path / "p.xlsx").exists()
