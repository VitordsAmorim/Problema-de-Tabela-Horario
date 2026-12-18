from contextlib import nullcontext

import pytest

from timetable.experiments import continuidade_iccsa as fila
from timetable.experiments import treino_ufes_iccsa as treino
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.comparacao.protocolo import identidade
from timetable.experiments.fila_iccsa import sementes_da_fila

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize("origens,itc_elegivel,esperadas,retorno", [
    ({"alns": "professor", "brkga": "professor"}, True, ["origens", "prazo", "avaliacao"], 0),
    ({"alns": "vix", "brkga": "vix"}, False, ["origens", "prazo", "avaliacao"], 2),
    ({"alns": "vix", "brkga": "professor"}, True, ["origens"], 2),
    ({"alns": None, "brkga": None}, True, ["origens"], 2),
])
def test_concordancia_e_parada_antes_de_abrir_reservadas(
    tmp_path, monkeypatch, origens, itc_elegivel, esperadas, retorno,
):
    from timetable.experiments.comparacao.avaliacao_itc_iccsa import SelecaoITCInconclusiva

    sementes = treino.POLITICA_PADRAO["sementes_origens"] + treino.POLITICA_PADRAO["sementes_prazo"]
    gravar(tmp_path / fila.AUDITORIA, {"colisoes": 0, "sementes_sha256": identidade(sementes)})
    monkeypatch.setattr(fila.platform, "node", lambda: "VIXNBK235659")
    monkeypatch.setattr(fila, "codigo_atual", lambda: {"commit": "teste"})
    monkeypatch.setattr(fila, "conferir_ambiente", lambda *args: {})
    monkeypatch.setattr(fila, "proteger_processos", lambda: None)
    monkeypatch.setattr(fila, "impedir_suspensao", nullcontext)
    chamadas = []
    monkeypatch.setattr(fila, "_conferir_itc_encerrado", lambda raiz: chamadas.append("itc"))

    def executar(raiz, etapa, politica, escolhidas=None):
        chamadas.append(etapa)
        if etapa == "origens":
            assert escolhidas is None
            escolhidas = origens if "prazo" in esperadas else None
            return {"recomendadas": origens, "escolhidas": escolhidas}
        assert escolhidas == origens
        return {"tempo_total_s": 720}

    monkeypatch.setattr(treino, "executar", executar)
    def avaliar(*args):
        chamadas.append("avaliacao")
        if not itc_elegivel:
            raise SelecaoITCInconclusiva("Faltou uma vencedora com 70/70")

    monkeypatch.setattr(fila, "_avaliar", avaliar)
    assert fila.executar(tmp_path, "Rscript") == retorno
    assert chamadas == ["itc", *esperadas]
    if retorno == 2:
        estado = ler(tmp_path / fila.CONTROLE / "estado.json")
        assert estado["situacao"] == "aguardando_autor"
        if itc_elegivel:
            assert estado["etapa"] == "origens_ufes" and estado["recomendadas"] == origens
        else:
            assert estado["etapa"] == "selecao_itc" and "70/70" in estado["motivo"]


def test_selecao_itc_inconclusiva_mantem_reservadas_fechadas(tmp_path, monkeypatch):
    from timetable.experiments import pilotos_iccsa
    from timetable.experiments.comparacao import avaliacao_itc_iccsa

    def inconclusivo(raiz):
        raise ValueError("Seleção inconclusiva de uma chave")

    monkeypatch.setattr(avaliacao_itc_iccsa, "planos_finais_itc_iccsa", inconclusivo)
    monkeypatch.setattr(pilotos_iccsa, "preparar_itc", lambda *args: pytest.fail("Abriu o teste"))
    with pytest.raises(ValueError, match="inconclusiva"):
        fila._avaliar(tmp_path, tmp_path / "controle", {}, {})
    assert not list(tmp_path.iterdir())


def test_reserva_declarada_e_sorteio_real_antes_da_avaliacao(tmp_path):
    from tests.apoio.caminhos import RAIZ

    config_itc = "config/itc2007/cb_ctt/itc.json"
    config_ufes = "config/ufes/iccsa_avaliacao.json"
    itc, ufes = ler(RAIZ / config_itc), ler(RAIZ / config_ufes)
    gravar(tmp_path / config_itc, itc)
    gravar(tmp_path / config_ufes, ufes)
    antiga = tmp_path / "outputs/itc/alns/irace" / itc["nome"] / "fila"
    for problema, reservas in sementes_da_fila(itc, ufes).items():
        gravar(antiga / f"sementes_{problema}.json",
               {"colisoes": 0, "sementes_sha256": identidade(reservas)})
    pasta = tmp_path / "outputs/itc/brkga/irace/rodada"
    gravar(pasta / "manifesto.json", {"sementes_final": itc["sementes_final"]})
    csv = pasta / "sementes.csv"
    csv.write_text(f"instanceID,seed\n1,{itc['sementes_final'][0]}\n", encoding="utf-8")
    controle = tmp_path / fila.CONTROLE
    with pytest.raises(ValueError, match="já sorteada"):
        fila._reservas_finais(tmp_path, controle)
    assert not (controle / "auditoria_final_itc.json").exists()
    csv.write_text("instanceID,seed\n1,12345\n", encoding="utf-8")
    fila._reservas_finais(tmp_path, controle)
    recibo = controle / "auditoria_final_itc.json"
    assert ler(recibo)["linhas_csv"] == 1
    anterior = recibo.read_bytes()
    fila._reservas_finais(tmp_path, controle)
    assert anterior == recibo.read_bytes()
