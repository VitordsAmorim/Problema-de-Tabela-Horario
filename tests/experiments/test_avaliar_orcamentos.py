import pytest

from scripts.experimentos import avaliar_orcamentos as estudo
from tests.apoio.caminhos import INSTANCIA_TOY
from timetable.experiments import armazenamento, catalogo
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.registros import ler_registro, listar_registros

pytestmark = pytest.mark.integracao


def redirecionar_outputs(monkeypatch, tmp_path):
    from timetable.experiments import revisoes
    from timetable.experiments.construcao import preparar_construtivos
    from timetable.experiments.iniciais import registrar_manifesto
    from timetable.problems.ufes.contexto import montar_contexto
    config = estudo.carregar_config_experimento(estudo.RAIZ / 'config/ufes/experimento.toml')
    iniciais = tmp_path / 'iniciais'
    preparar_construtivos(montar_contexto(INSTANCIA_TOY), INSTANCIA_TOY,
                          iniciais / 'toy_UFES/melhor.json', seed=42)
    registrar_manifesto(iniciais)
    config['execucao']['dir_construtivos'] = str(iniciais)
    monkeypatch.setattr(estudo, 'carregar_config_experimento', lambda _: config)
    monkeypatch.setattr(estudo, 'relancar', lambda *a, **kw: None)
    monkeypatch.setattr(revisoes, 'codigo_em_execucao',
                        lambda raiz: {'tipo': 'checkout_descartavel', 'raiz': str(raiz)})
    monkeypatch.setattr(revisoes, 'raiz_dados', lambda: tmp_path)
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(estudo, "area_teste", lambda _, *args, **kwargs:
                        armazenamento.area_teste(tmp_path, *args, **kwargs))
    monkeypatch.setattr(estudo, "area_preservada", lambda _, *args, **kwargs:
                        armazenamento.area_preservada(tmp_path, *args, **kwargs))
    monkeypatch.setattr(estudo, "caminho_teste", lambda _, *args, **kwargs:
                        armazenamento.caminho_teste(tmp_path, *args, **kwargs))
    monkeypatch.setattr(estudo, "resolver_campanha", lambda _, *args, **kwargs:
                        catalogo.resolver_campanha(tmp_path, *args, **kwargs))


def argumentos():
    return ["--instancias", str(INSTANCIA_TOY), "--sementes", "42",
            "--orcamentos", "2", "3", "--teto-s", "30"]


def test_orcamentos_descartaveis_reutilizam_slot_e_preservam_resultados(tmp_path, monkeypatch):
    redirecionar_outputs(monkeypatch, tmp_path)
    estudo.main(argumentos())
    estudo.main(argumentos())
    base = armazenamento.caminho_teste(tmp_path, "orcamentos", finalidade="desempenho")
    registros = listar_registros(base / "atual/resultados")
    assert len(registros) == 2
    assert sorted(ler_registro(p)["orcamento"]["iteracoes_executadas"] for p in registros) == [2, 3]
    assert not list(base.rglob("em_execucao"))


def test_orcamentos_cientificos_congelam_plano_pesos_inicial_e_concluem(tmp_path, monkeypatch):
    import json

    redirecionar_outputs(monkeypatch, tmp_path)
    estudo.main([*argumentos(), "--preservar", "orcamentos_toy"])
    pasta = catalogo.resolver_campanha(tmp_path, "orcamentos_toy")
    assert pasta.relative_to(tmp_path).as_posix().startswith("outputs/ufes/alns/campanhas/")
    assert json.loads((pasta / "estado.json").read_bytes())["estado"] == "completa"
    resumo = catalogo.resumo_campanha(pasta)
    assert resumo["previstas"] == resumo["concluidas"] == resumo["validas"] == 2
    manifesto = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["perfil_pesos"]["sha256"] == sha256_arquivo(
        estudo.RAIZ / "config/ufes/pesos_soft.toml")
    assert len(manifesto["perfil_pesos"]["pesos_soft"]) == 6
    assert (pasta / "construtivos/manifesto.json").is_file()
    registros = listar_registros(pasta / "resultados")
    assert all(ler_registro(p)["construcao"]["seed"] == 42 for p in registros)
