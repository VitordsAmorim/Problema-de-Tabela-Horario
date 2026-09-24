"""Proteções da migração: compatibilidade restrita e caminhos congelados."""

import pytest

from timetable.core.caminhos import caminho_projeto
from timetable.experiments import artefatos
from timetable.problems.ufes.compatibilidade import MODELO_ANTES, MODELO_REORGANIZADO

pytestmark = pytest.mark.rapido


def test_equivalencia_exige_modelo_certificado(monkeypatch):
    assert artefatos.assinatura_modelo() == MODELO_REORGANIZADO
    assert artefatos.assinatura_modelo_compativel(MODELO_ANTES)
    assert artefatos.assinatura_modelo_compativel(MODELO_REORGANIZADO)
    assert not artefatos.assinatura_modelo_compativel("assinatura_desconhecida")
    monkeypatch.setattr(artefatos, "assinatura_modelo", lambda: "modelo_modificado")
    assert not artefatos.assinatura_modelo_compativel(MODELO_ANTES)
    assert not artefatos.assinatura_modelo_compativel(MODELO_REORGANIZADO)


def test_caminho_preserva_fonte_congelada_e_traduz_apenas_ausente(tmp_path):
    antiga = tmp_path / "data/instances/toy_UFES.ctt"
    nova = tmp_path / "data/instances/ufes/toy_UFES.ctt"
    nova.parent.mkdir(parents=True)
    nova.write_bytes(b"nova")
    assert caminho_projeto("data/instances/toy_UFES.ctt", raiz=tmp_path) == nova
    antiga.write_bytes(b"congelada")
    assert caminho_projeto("data/instances/toy_UFES.ctt", raiz=tmp_path) == antiga
    externa = tmp_path.parent / "outra/data/instances/toy_UFES.ctt"
    assert caminho_projeto(externa, raiz=tmp_path) == externa


def test_pipeline_antigo_encaminha_ao_contexto_ufes():
    from timetable.experiments.pipeline import montar_contexto as antiga
    from timetable.problems.ufes.contexto import montar_contexto

    assert antiga is montar_contexto
