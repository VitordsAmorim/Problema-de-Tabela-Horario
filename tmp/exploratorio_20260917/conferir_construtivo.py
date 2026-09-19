"""Confere se o construtivo recem-executado reproduz a inicial congelada.

Uso:
    python tmp/exploratorio_20260917/conferir_construtivo.py VIX_20232
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
NOME = sys.argv[1] if len(sys.argv) > 1 else "VIX_20232"

CONGELADA = RAIZ / "outputs/campanhas/iniciais_producao_20260909/construtivos" / NOME / "melhor.json"
NOVA = RAIZ / "outputs/testes/construtivo/atual/iniciais" / NOME / "melhor.json"


def ler(p):
    if not p.exists():
        raise SystemExit(f"nao encontrei {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def chave(a):
    return (a["id_aula"], a["dia"], a["horario"], a["recurso"], a.get("professor"))


a, b = ler(CONGELADA), ler(NOVA)

print(f"instancia_sha256  congelada={a['instancia_sha256'][:12]}  nova={b['instancia_sha256'][:12]}")
print(f"modelo_sha256     congelada={a['modelo_sha256'][:12]}  nova={b['modelo_sha256'][:12]}")
print(f"seed_construcao   congelada={a['seed_construcao']}  nova={b['seed_construcao']}")
print(f"construtivo       congelada={a['construtivo_escolhido']}  nova={b['construtivo_escolhido']}")
print()

print(f"{'construtivo':26s} {'objetivo congelada':>18s} {'objetivo nova':>14s} {'igual':>6s}")
for nome in sorted(set(a["resultados_construtivos"]) | set(b["resultados_construtivos"])):
    x = a["resultados_construtivos"].get(nome, {}).get("objetivo")
    y = b["resultados_construtivos"].get(nome, {}).get("objetivo")
    print(f"{nome:26s} {str(x):>18s} {str(y):>14s} {str(x == y):>6s}")
print()

fa, fb = a["melhor"]["avaliacao"], b["melhor"]["avaliacao"]
print(f"FO do melhor      congelada={fa['objetivo']}  nova={fb['objetivo']}  igual={fa['objetivo'] == fb['objetivo']}")
print(f"soft_custos iguais: {fa['soft_custos'] == fb['soft_custos']}")
if fa["soft_custos"] != fb["soft_custos"]:
    for k in sorted(set(fa["soft_custos"]) | set(fb["soft_custos"])):
        if fa["soft_custos"].get(k) != fb["soft_custos"].get(k):
            print(f"   {k}: {fa['soft_custos'].get(k)} -> {fb['soft_custos'].get(k)}")

sa = {chave(x) for x in a["melhor"]["solucao"]["alocacoes"]}
sb = {chave(x) for x in b["melhor"]["solucao"]["alocacoes"]}
print(f"alocacoes         congelada={len(sa)}  nova={len(sb)}  identicas={sa == sb}")
if sa != sb:
    print(f"   so na congelada: {len(sa - sb)}   so na nova: {len(sb - sa)}")
    for k in sorted(sa - sb)[:10]:
        print("   -", k)
    for k in sorted(sb - sa)[:10]:
        print("   +", k)

print()
print("VEREDICTO:", "REPRODUZIU" if (fa["objetivo"] == fb["objetivo"] and sa == sb) else "DIVERGIU")
