"""Persistência compacta preserva resultados, identidades e reavaliação canônica."""

import copy
import csv
import gzip
import importlib.util
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest

from tests.apoio.caminhos import RAIZ
from tests.apoio.registros_v2 import (
    _salvar_v2 as salvar_registro,
)
from tests.apoio.registros_v2 import (
    consolidar_registros,
)
from timetable.experiments.artefatos import assinatura_modelo
from timetable.experiments.registros import (
    ler_registro,
    listar_registros,
    metricas_trajetoria,
)

pytestmark = pytest.mark.integracao


@pytest.fixture
def payload():
    path = RAIZ / "tests/fixtures/regressao_toy_740/referencia.json"
    registro = json.loads(path.read_bytes())
    registro["instancia"] = str(
        RAIZ / "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
    )
    registro["construcao"]["modelo_sha256"] = assinatura_modelo()
    return registro


@pytest.fixture
def revisao_historica(tmp_path):
    repo = tmp_path / 'repositorio'
    fonte = repo / 'timetable/__init__.py'
    fonte.parent.mkdir(parents=True)
    fonte.write_bytes(b'VERSAO = 1\n')
    comandos = (['init', '-q'], ['add', '.'],
                ['-c', 'user.name=Teste', '-c', 'user.email=teste@example.invalid',
                 'commit', '-qm', 'revisao original'])
    for comando in comandos:
        subprocess.run(['git', *comando], cwd=repo, check=True, capture_output=True)
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo,
                                     text=True).strip()
    fonte.write_bytes(b'VERSAO = 2\n')
    for comando in (['add', '.'],
                    ['-c', 'user.name=Teste', '-c', 'user.email=teste@example.invalid',
                     'commit', '-qm', 'revisao posterior']):
        subprocess.run(['git', *comando], cwd=repo, check=True, capture_output=True)
    return repo, {'tipo': 'revisao_git', 'commit': commit}


def _salvar(base, payload, nome="seed001", **kwargs):
    registro = copy.deepcopy(payload)
    registro["run_id"] = nome
    registro["configuracao"]["run_id"] = nome
    path = base / "toy_UFES" / f"{nome}.json"
    salvar_registro(path, registro, **kwargs)
    return path, registro


def test_leitura_historica_preserva_campos():
    path = RAIZ / "tests/fixtures/regressao_toy_740/referencia.json"
    assert ler_registro(path) == json.loads(path.read_bytes())


def test_detalhamento_sem_campanha_resolve_entrada_preservada(tmp_path, payload):
    payload["instancia"] = "Z:/campanha_ausente/fontes/toy_UFES.ctt"
    _salvar(tmp_path, payload)
    path, original = _salvar(tmp_path, payload, "seed002")
    # O não campeão exige reavaliação, sem aproveitar detalhes armazenados.
    completo = ler_registro(path, detalhar=True)
    assert completo["depois"] == original["depois"]
    assert completo["comparacao"] == original["comparacao"]
    assert completo["instancia"] == payload["instancia"]


def test_detalhamento_local_nao_exige_checkout_historico(
    tmp_path, payload, monkeypatch, revisao_historica,
):
    from timetable.experiments import revisoes

    repo, codigo = revisao_historica
    (tmp_path / 'manifesto.json').write_text(json.dumps({'codigo': codigo}), encoding='utf-8')
    monkeypatch.delenv('TIMETABLE_CHECKOUT_REVISAO', raising=False)
    monkeypatch.setattr(revisoes, 'raiz_dados', lambda: repo)
    _salvar(tmp_path, payload)
    path, original = _salvar(tmp_path, payload, 'seed002')
    completo = ler_registro(path, detalhar=True)
    assert completo['depois'] == original['depois']
    assert completo['comparacao'] == original['comparacao']


@pytest.mark.parametrize('preparado', [False, True])
def test_detalhamento_sem_bytes_locais_consulta_checkout_historico(
    tmp_path, payload, monkeypatch, preparado, revisao_historica,
):
    from timetable.experiments import revisoes
    from timetable.experiments.persistencia import sha256_bytes

    historica = tmp_path / 'checkout/data/instances/ufes/historica.ctt'
    historica.parent.mkdir(parents=True)
    historica.write_bytes((RAIZ / 'tests/fixtures/regressao_toy_740/toy_UFES.ctt').read_bytes()
                         + b'\n')
    payload['instancia'] = str(tmp_path / 'ausente/historica.ctt')
    payload['instancia_sha256'] = sha256_bytes(historica.read_bytes())
    campanha = tmp_path / 'campanha'
    campanha.mkdir()
    repo, codigo = revisao_historica
    (campanha / 'manifesto.json').write_text(json.dumps({'codigo': codigo}), encoding='utf-8')
    monkeypatch.delenv('TIMETABLE_CHECKOUT_REVISAO', raising=False)
    monkeypatch.setattr(revisoes, 'raiz_dados', lambda: repo)
    _salvar(campanha, payload)
    path, original = _salvar(campanha, payload, 'seed002')
    if preparado:
        monkeypatch.setattr(revisoes, 'fontes_campanha', lambda *a: tmp_path / 'checkout')
        completo = ler_registro(path, detalhar=True)
        assert completo['depois'] == original['depois']
        assert completo['comparacao'] == original['comparacao']
    else:
        with pytest.raises(ValueError, match='checkout preparado'):
            ler_registro(path, detalhar=True)


def test_compacto_preserva_grade_e_resumos_sem_mutar_entrada(tmp_path, payload):
    original = copy.deepcopy(payload)
    path = tmp_path / "toy_UFES" / "antes.json"
    salvar_registro(path, payload)
    assert payload == original
    lido = ler_registro(path)
    for nome in ("antes", "construcao", "configuracao", "parametros_alns", "orcamento"):
        assert lido[nome] == original[nome]
    assert lido["depois"]["solucao"] == original["depois"]["solucao"]
    assert lido["depois"]["avaliacao"]["soft_custos"] == original["depois"]["avaliacao"][
        "soft_custos"]
    assert "soft_detalhes" not in lido["depois"]["avaliacao"]
    assert "trajetoria" not in lido["alns"]
    assert lido["alns"]["metricas_trajetoria"]["checkpoints"] == 740
    assert lido["alns"]["eventos_melhoria"][-1]["objetivo"] == 35
    completo = ler_registro(path, detalhar=True)
    assert completo["depois"] == original["depois"]
    assert completo["comparacao"] == original["comparacao"]


def test_diagnostico_conserva_trajetoria_completa(tmp_path, payload):
    path, original = _salvar(tmp_path, payload, perfil="diagnostico")
    lido = ler_registro(path)
    assert lido["alns"]["trajetoria"] == original["alns"]["trajetoria"]
    assert lido["depois"] == original["depois"]
    assert lido["comparacao"] == original["comparacao"]


@pytest.mark.parametrize("perfil", ["compacto", "diagnostico"])
def test_historico_fo_sobrevive_a_consolidacao(tmp_path, payload, perfil):
    historico = [
        {"tipo": "inicial", "iteracao": 0, "tempo_s": 0.0, "objetivo": 40.0,
         "hard_ok": True, "nao_alocadas": 0},
        {"tipo": "melhoria", "iteracao": 12, "tempo_s": 0.3, "objetivo": 35.0,
         "hard_ok": True, "nao_alocadas": 0},
        {"tipo": "final", "iteracao": 740, "tempo_s": 5.0, "objetivo": 35.0,
         "hard_ok": True, "nao_alocadas": 0},
    ]
    payload["alns"]["historico_fo"] = historico
    path, _ = _salvar(tmp_path, payload, perfil=perfil)
    consolidar_registros(tmp_path)
    assert ler_registro(path)["alns"]["historico_fo"] == historico


def test_objetos_e_detalhes_compartilhados_por_grupo(tmp_path, payload):
    _, a = _salvar(tmp_path, payload)
    objetos = set((tmp_path / "_compartilhados").iterdir())
    path, b = _salvar(tmp_path, payload, "seed002")
    assert set((tmp_path / "_compartilhados").iterdir()) == objetos
    assert len(list((tmp_path / "_melhores").iterdir())) == 1
    assert len(listar_registros(tmp_path)) == 2
    lido = ler_registro(path, detalhar=True)
    assert lido["depois"] == b["depois"]
    assert lido["comparacao"] == a["comparacao"]
    diferente = copy.deepcopy(payload)
    diferente["parametros_alns"]["iters"] += 1
    _salvar(tmp_path, diferente, "outro_protocolo")
    assert len(list((tmp_path / "_melhores").iterdir())) == 2


def test_melhor_custo_infactivel_nao_substitui_factivel(tmp_path, payload):
    _salvar(tmp_path, payload)
    invalido = copy.deepcopy(payload)
    invalido["depois"]["avaliacao"].update(objetivo=0, hard_ok=False)
    invalido["depois"]["solucao"]["nao_alocadas"] = 1
    _salvar(tmp_path, invalido, "incompleta")
    campeao = next((tmp_path / "_melhores").glob("*.gz"))
    assert json.loads(gzip.decompress(campeao.read_bytes()))["run_id"] == "seed001"


@pytest.mark.parametrize("campo", ["orcamento", "interrupcao"])
def test_corte_nao_substitui_campeao_com_orcamento_completo(tmp_path, payload, campo):
    _salvar(tmp_path, payload)
    parcial = copy.deepcopy(payload)
    parcial["depois"]["avaliacao"]["objetivo"] = 0
    if campo == "orcamento":
        parcial["orcamento"]["orcamento_completo"] = False
    else:
        parcial["execucao_status"] = "interrompida"
    _salvar(tmp_path, parcial, "cortada")
    campeao = next((tmp_path / "_melhores").glob("*.gz"))
    assert json.loads(gzip.decompress(campeao.read_bytes()))["run_id"] == "seed001"


def test_nao_campeao_exige_modelo_compativel_para_detalhar(tmp_path, payload):
    payload["construcao"]["modelo_sha256"] = "modelo_incompativel"
    _salvar(tmp_path, payload)
    path, _ = _salvar(tmp_path, payload, "seed002")
    assert ler_registro(path)["depois"]["avaliacao"]["objetivo"] == 35
    with pytest.raises(ValueError, match="fontes compatíveis"):
        ler_registro(path, detalhar=True)


def test_detalhamento_localiza_instancia_de_campanha_movida(tmp_path, payload):
    campanha = tmp_path / "em_andamento" / "campanha"
    instancia = campanha / "fontes/data/instances/ufes/toy_UFES.ctt"
    instancia.parent.mkdir(parents=True)
    shutil.copy2(payload["instancia"], instancia)
    (campanha / "manifesto.json").write_text("{}", encoding="utf-8")
    payload["instancia"] = str(instancia)
    base = campanha / "outputs/execucoes"
    _salvar(base, payload)
    path, _ = _salvar(base, payload, "seed002")
    destino = tmp_path / "completas" / "campanha"
    destino.parent.mkdir()
    campanha.rename(destino)
    lido = ler_registro(destino / path.relative_to(campanha), detalhar=True)
    assert lido["instancia"] == str(instancia)
    assert lido["depois"] == payload["depois"]


def test_consolidacao_preserva_linhas_ponteiros_e_retomada(tmp_path, payload):
    salvos = [_salvar(tmp_path, payload, f"seed{i:03}") for i in range(4)]
    expandidos = [ler_registro(path) for path, _ in salvos]
    arquivo = consolidar_registros(tmp_path)
    assert len(gzip.decompress(arquivo.read_bytes()).splitlines()) == 4
    assert [ler_registro(path) for path, _ in salvos] == expandidos
    assert len(listar_registros(tmp_path)) == 4
    for path, _ in salvos:
        assert json.loads(path.read_bytes())["tipo"] == "referencia_execucao"
    with (tmp_path / "resultados.csv").open(encoding="utf-8-sig", newline="") as arquivo_csv:
        linhas = list(csv.DictReader(arquivo_csv))
    assert len(linhas) == 4
    assert all(linha["fo"] == "35.0" for linha in linhas)
    assert "soft_custos_janelas_professor" in linhas[0]
    assert "soft_penalidades_janelas_professor" in linhas[0]
    antes = arquivo.read_bytes()
    consolidar_registros(tmp_path)
    assert arquivo.read_bytes() == antes
    novo, _ = _salvar(tmp_path, payload, "seed005")
    consolidar_registros(tmp_path)
    assert len(gzip.decompress(arquivo.read_bytes()).splitlines()) == 5
    assert ler_registro(novo)["run_id"] == "seed005"
    with pytest.raises(FileExistsError):
        _salvar(tmp_path, payload, "seed005")


def test_consolidacao_nao_reescreve_registro_historico(tmp_path, payload):
    legado = tmp_path / "toy_UFES" / "legado.json"
    legado.parent.mkdir()
    dados = json.dumps(payload, indent=2).encode()
    legado.write_bytes(dados)
    _salvar(tmp_path, payload)
    consolidar_registros(tmp_path)
    assert legado.read_bytes() == dados


def test_rejeita_objeto_adulterado_e_referencia_insegura(tmp_path, payload):
    path, _ = _salvar(tmp_path, payload)
    bruto = json.loads(path.read_bytes())
    sha = bruto["_armazenamento"]["compartilhados"]["antes"]
    objeto = tmp_path / "_compartilhados" / f"{sha}.json.gz"
    original = objeto.read_bytes()
    objeto.write_bytes(gzip.compress(b"{}"))
    with pytest.raises(ValueError, match="Hash divergente"):
        ler_registro(path)
    objeto.write_bytes(original)
    consolidar_registros(tmp_path)
    ponteiro = json.loads(path.read_bytes())
    ponteiro["arquivo"] = "../../arquivo.jsonl.gz"
    path.write_text(json.dumps(ponteiro), encoding="utf-8")
    with pytest.raises(ValueError, match="consolidado inválido"):
        ler_registro(path)


def test_concorrencia_nao_perde_execucoes_nem_campeao(tmp_path, payload):
    nomes = [f"seed{i:03}" for i in range(8)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        resultados = list(pool.map(lambda nome: _salvar(tmp_path, payload, nome), nomes))
    assert len(listar_registros(tmp_path)) == len(nomes)
    campeao = next((tmp_path / "_melhores").glob("*.gz"))
    assert json.loads(gzip.decompress(campeao.read_bytes()))["run_id"] == "seed000"
    assert all(ler_registro(path)["run_id"] == r["run_id"] for path, r in resultados)


def test_compactacao_tem_reducao_material_no_controle_real(tmp_path, payload):
    salvos = [_salvar(tmp_path, payload, f"seed{i:03}") for i in range(10)]
    tamanho_historico = sum(len(json.dumps(r, indent=2).encode()) for _, r in salvos)
    consolidar_registros(tmp_path)
    tamanho_compacto = sum(p.stat().st_size for p in tmp_path.rglob("*") if p.is_file())
    assert tamanho_compacto < tamanho_historico * 0.2


def test_recusa_trajetoria_truncada_sem_descartar_dados(tmp_path, payload):
    payload["alns"]["trajetoria"]["n_removidas"].pop()
    with pytest.raises(ValueError, match="Trajetória incompleta"):
        _salvar(tmp_path, payload)
    assert not list(tmp_path.rglob("*.json"))


def test_metricas_consideram_faltantes_iniciais(payload):
    payload["antes"]["avaliacao"]["objetivo"] = 0
    payload["antes"]["solucao"]["nao_alocadas"] = 1
    payload["parametros_alns"]["penalidade_nao_alocada"] = 100
    payload["alns"]["trajetoria"] = {
        "iteracoes": [1], "fo_corrente": [50], "n_aulas_inviaveis": [1],
        "pontuacao_candidata": [50], "aceito": [True], "destroy_limit": [0],
        "n_removidas": [0], "n_inseridas": [0],
    }
    metricas = metricas_trajetoria(payload)
    assert metricas["candidatas_incompletas"] == 1
    assert metricas["pioras_cauda"] == 0


@pytest.mark.parametrize("faltante", [False, True])
def test_estudo_classifica_registros_realmente_salvos(tmp_path, payload, monkeypatch, faltante):
    from timetable.experiments.catalogo import iniciar_campanha

    spec = importlib.util.spec_from_file_location(
        "estudo_outputs", RAIZ / "scripts/experimentos/estudo_reprodutivel.py")
    estudo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(estudo)
    monkeypatch.setattr(estudo, "RAIZ", tmp_path)
    monkeypatch.setattr(estudo, "raiz_dados", lambda: tmp_path)
    tarefas = [{"id": "toy_UFES/seed001", "instancia": "toy_UFES"}]
    if faltante:
        tarefas.append({"id": "toy_UFES/seed002", "instancia": "toy_UFES"})
    pasta = iniciar_campanha(tmp_path, "controle", tarefas=tarefas)
    _salvar(pasta / "outputs/execucoes", payload)
    final = estudo.finalizar_estudo(pasta, motivo="interrupção" if faltante else None)
    assert final == pasta == tmp_path / "outputs/ufes/alns/campanhas/controle"
    assert not (final / "outputs/execucoes/registros.jsonl.gz").exists()
    estado = json.loads((final / "estado.json").read_bytes())
    assert estado["estado"] == ("parcial" if faltante else "completa")
    assert estado["resumo"]["completa"] is not faltante
    assert estado["resumo"]["concluidas"] == 1
    assert ler_registro(final / "outputs/execucoes/toy_UFES/seed001.json")[
        "depois"]["avaliacao"]["objetivo"] == 35
