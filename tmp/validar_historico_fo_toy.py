"""Controle congelado Toy e persistência do histórico; saída gerenciada pelo executor."""
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.registros import consolidar_registros, ler_registro
from timetable.experiments.runner import ExperimentConfig, run_instance

saida = Path(sys.argv[1])
ref = json.loads((RAIZ / "tests/fixtures/regressao_toy_740/referencia.json").read_bytes())
original = (RAIZ / "tmp/backup_instancias_20260918/toy_UFES.ctt").read_bytes()
assert hashlib.sha256(original).hexdigest() == ref["instancia_sha256"]
instancia = saida / "toy_UFES.ctt"
instancia.write_bytes(original)
inicial = (RAIZ / "outputs/ufes/iniciais/iniciais_producao_20260909/construtivos"
           / "toy_UFES/melhor.json")
assert hashlib.sha256(inicial.read_bytes()).hexdigest() == ref["construcao"]["arquivo_sha256"]
res = run_instance(
    caminho_instancia=instancia, run_id="historico", args=SimpleNamespace(), raiz=RAIZ,
    seed_utilizada=42, construtivos_a_executar=[],
    config=ExperimentConfig(
        solucao_inicial=str(inicial), parametros_alns=ref["parametros_alns"],
        diretorio_resultados=str(saida / "resultados"), seed_construcao_esperada=42,
    ),
)
# A referência foi lida de JSON: normalizar tuplas Python para listas JSON.
serializado = json.loads(json.dumps(res))
assert serializado["depois"] == ref["depois"]
assert serializado["alns"]["trajetoria"] == ref["alns"]["trajetoria"]
assert res["orcamento"]["iteracoes_executadas"] == 740
pontos = res["alns"]["historico_fo"]
assert pontos[0]["objetivo"] == 40 and pontos[-1]["objetivo"] == 35
assert pontos[1:-1] and all(p["tipo"] == "melhoria" for p in pontos[1:-1])
consolidar_registros(saida / "resultados")
lido = ler_registro(saida / "resultados/toy_UFES/historico.json")
assert lido["alns"]["historico_fo"] == pontos
validacao = {
    "python": sys.version, "fo_inicial": 40, "fo_final": 35,
    "hard_ok": res["depois"]["avaliacao"]["hard_ok"],
    "soft_custos": res["depois"]["avaliacao"]["soft_custos"],
    "comparacao": res["comparacao"], "tempos_s": res["tempos_s"],
    "orcamento": res["orcamento"], "solucao_identica": True, "trajetoria_identica": True,
    "historico_fo": pontos, "consolidacao_preservou_historico": True,
}
(saida / "validacao.json").write_text(
    json.dumps(validacao, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(validacao, ensure_ascii=False, indent=2))
