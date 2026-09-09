"""Reavalia integralmente as grades novas e preserva a evidência da migração."""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from timetable.experiments.pipeline import montar_contexto
from timetable.experiments.artefatos import restaurar_solucao
from timetable.evaluation.pesos import carregar_perfil_pesos

OUT = Path(__file__).parent
files = sorted((OUT / "estudo_seed42/outputs/execucoes").glob("*/*.json"))
assert len(files) == 4
toy = ROOT / "outputs/execucoes/toy_UFES/20260908_162404_327686_seed42.json"
files.append(toy)
perfil = carregar_perfil_pesos()
resumos = []
for path in files:
    r = json.loads(path.read_text(encoding="utf-8"))
    name = path.parent.name
    inst = ROOT / "data/instances" / (name + (".ctt" if name == "toy_UFES" else ".txt"))
    ctx = montar_contexto(inst)
    for etapa in ("antes", "depois"):
        sol = restaurar_solucao(r[etapa]["solucao"], ctx)
        aval = ctx.avaliador.avaliar(sol)
        assert aval.hard_ok
        assert aval.objetivo == r[etapa]["avaliacao"]["objetivo"]
        assert aval.soft_custos == r[etapa]["avaliacao"]["soft_custos"]
        assert aval.soft_penalidades == r[etapa]["avaliacao"]["soft_penalidades"]
    assert r["configuracao"]["extra"]["perfil_pesos"]["sha256"] == perfil["sha256"]
    assert r["orcamento"]["iteracoes_executadas"] == 740
    assert r["execucao_status"] == "concluida"
    resumos.append({
        "instancia": name, "seed": r["seed_alns"], "iteracoes": 740,
        "fo_inicial": r["antes"]["avaliacao"]["objetivo"],
        "fo_final": r["depois"]["avaliacao"]["objetivo"],
        "hard_violacoes": len(r["depois"]["avaliacao"]["violacoes_hard"]),
        "custos_antes": r["antes"]["avaliacao"]["soft_custos"],
        "custos_depois": r["depois"]["avaliacao"]["soft_custos"],
        "aulas_alteradas": r["comparacao"]["aulas_alteradas"],
        "tempo_alns_s": r["tempos_s"]["alns"], "arquivo": str(path),
    })
shutil.copy2(toy, OUT / "toy_seed42_iters740.json")
result = {"perfil": perfil, "rodadas_revalidadas": resumos,
          "limite": "Uma semente; validação da migração, não experimento definitivo."}
(OUT / "resultados_conferidos.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(resumos, ensure_ascii=False, indent=2))
