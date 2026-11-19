"""Reúne cópias dos gráficos conhecidos sem mover evidências ou figuras do artigo."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

RAIZ = Path(__file__).resolve().parents[2]
ANALISE = "outputs/ufes/alns/campanhas/alns_pos_irace_vix_180s_brisingr_5h/analise"
IRACE = "outputs/ufes/alns/irace/irace_ufes_4inst_10000_20260920_003026/derivadas"


def fontes() -> list[tuple[str, str]]:
    atuais = [
        (f"{ANALISE}/{nome}", f"alns_ufes_180s/{nome}")
        for nome in (
            "evolucao_fo_completa.pdf", "evolucao_fo_completa.png",
            "evolucao_fo_60_180s.pdf", "evolucao_fo_60_180s.png", "destaque_ultimo_minuto.png",
        )
    ]
    historicos = [
        (f"{IRACE}/{pasta}/{nome}", f"historicos/{pasta}/{nome}")
        for pasta, nomes in (
            ("analise", ["parametros.png"]),
            ("apresentacao_professores_20260929", [
                "itc_iteracoes.png", "itc_tempo.png", "ufes_iteracoes.png", "ufes_tempo.png",
            ]),
            ("retorno_orcamento", [
                "finalistas_retrospectiva.png", "minimos_avaliacoes.png", "minimos_tempo.png",
            ]),
        ) for nome in nomes
    ]
    operadores = [
        ("outputs/ufes/alns/irace/selecao_irace_10000_bloco01/derivadas/operadores/" + nome,
         "historicos/operadores/" + nome)
        for nome in ("melhorias_por_uso.png", "uso_operadores.png")
    ]
    rotulos_preparados = [
        (f"docs/gerados/alns_titulos_20_sementes_preparados/{nome}",
         f"historicos/rotulos_20_sementes_preparados/{nome}")
        for nome in ("evolucao_fo_completa.pdf", "evolucao_fo_60_180s.pdf")
    ]
    chaves = [("docs/figuras/brkga_chaves_ufes.png", "brkga_chaves/brkga_chaves_ufes.png")]
    return atuais + chaves + historicos + operadores + rotulos_preparados


def organizar(raizes: list[Path]) -> None:
    destino = RAIZ / "outputs/graficos/trabalho"
    destino.mkdir(parents=True, exist_ok=True)
    indice_path = destino / "indice.json"
    anterior = json.loads(indice_path.read_text("utf-8")) if indice_path.exists() else {}
    registros = {item["arquivo"]: item for item in anterior.get("arquivos", [])}
    ausentes = []
    for relativo, nome in fontes():
        origem = next((r / relativo for r in raizes if (r / relativo).is_file()), None)
        if origem is None:
            ausentes.append(relativo)
            continue
        dados = origem.read_bytes()
        sha = hashlib.sha256(dados).hexdigest()
        copia = destino / nome
        copia.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origem, copia)
        if hashlib.sha256(copia.read_bytes()).hexdigest() != sha:
            raise ValueError(f"Cópia divergente: {copia}")
        registros[nome] = {
            "arquivo": nome, "origem_relativa": relativo,
            "checkout_origem": str(origem.parent.parents[len(Path(relativo).parts) - 2]),
            "sha256": sha, "bytes": len(dados),
            "uso": "histórico" if nome.startswith("historicos/") else "consulta",
        }
    # Itens anteriores só permanecem se suas cópias ainda existem e conferem.
    for item in registros.values():
        if hashlib.sha256((destino / item["arquivo"]).read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"Gráfico sem integridade: {item['arquivo']}")
    indice = {
        "versao": 1,
        "finalidade": "Consulta. Fontes científicas e figuras usadas pelo artigo preservadas.",
        "arquivos": sorted(registros.values(), key=lambda item: item["arquivo"]),
        "fontes_nao_disponiveis_nesta_execucao": ausentes,
    }
    indice_path.write_text(json.dumps(indice, ensure_ascii=False, indent=2) + "\n", "utf-8")
    pacote = destino.parent / "graficos_trabalho.zip"
    with ZipFile(pacote, "w", ZIP_DEFLATED) as arquivo:
        arquivo.write(indice_path, "indice.json")
        for item in indice["arquivos"]:
            arquivo.write(destino / item["arquivo"], item["arquivo"])
    print(f"{len(registros)} gráficos reunidos; {len(ausentes)} fontes indisponíveis.")
    print(destino)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz-adicional", type=Path, action="append", default=[])
    args = parser.parse_args()
    organizar([RAIZ, *(p.resolve() for p in args.raiz_adicional)])
