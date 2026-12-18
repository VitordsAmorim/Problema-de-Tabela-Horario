"""Confere as grades manuais de Alegre com a função objetivo da UFES."""

from __future__ import annotations

import argparse
import platform
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.artefatos import (  # noqa: E402
    assinatura_modelo,
    escrever_json,
    sha256_arquivo,
)
from timetable.experiments.referencia_ufes import alegre, manual_txt  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos  # noqa: E402


def identificar(arquivo: Path) -> dict[str, str]:
    caminho = arquivo.resolve()
    nome = caminho.relative_to(RAIZ) if caminho.is_relative_to(RAIZ) else caminho
    return {"arquivo": nome.as_posix(), "sha256": sha256_arquivo(caminho)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--grade",
        nargs=2,
        action="append",
        type=Path,
        metavar=("INSTANCIA", "TXT"),
        help="Avalia este par de arquivos. O padrão avalia os dois TXT recebidos de Alegre.",
    )
    parser.add_argument("--saida", type=Path, help="Grava o diagnóstico em um novo arquivo JSON.")
    args = parser.parse_args()
    pacotes = RAIZ / "data/pacotes_instancias/ufes"
    pares = args.grade or [
        (
            RAIZ / "data/instances/ufes" / f"{nome}.txt",
            pacotes / nome / "fontes_originais" / f"{nome}_SolManual.txt",
        )
        for nome in ("ALG_20232", "ALG_20241")
    ]
    arquivo_pesos = Path("config/ufes/pesos_soft.toml")
    perfil = carregar_perfil_pesos(RAIZ / arquivo_pesos)
    resultados = []
    for instancia, fonte in pares:
        try:
            id_instancia, id_fonte = identificar(instancia), identificar(fonte)
            ctx = montar_contexto(instancia, perfil_pesos=perfil)
            resultado = manual_txt.avaliar_manual_txt(fonte, ctx)
            if id_instancia != identificar(instancia) or id_fonte != identificar(fonte):
                raise ValueError("O conteúdo de uma entrada mudou durante a leitura")
        except (OSError, ValueError) as exc:
            parser.error(f"{instancia.stem}: {exc}")
        resultados.append(
            {
                "instancia": id_instancia,
                "fonte": id_fonte,
                "variante_janelas": ctx.avaliador.variante_janelas,
                **resultado,
            }
        )
        cenarios = resultado["atribuicoes"]
        print(
            f"{instancia.stem}: {resultado['aulas_no_txt']} aulas, "
            f"{resultado['atribuicoes_factiveis']}/{len(cenarios)} atribuições factíveis."
        )
        if docentes := resultado["docentes_por_disciplina"]:
            escolhas = ", ".join(f"{c} = {p}" for c, p in docentes.items())
            print(f"  Docente por disciplina: {escolhas}")
        if resultado["fo_manual"] is not None:
            print(f"  FO Manual = {resultado['fo_manual']:g}")
        else:
            valores = sorted({c["fo"] for c in cenarios if c["fo"] is not None})
            if valores:
                print(
                    "  Docência a confirmar. Valores possíveis de FO: "
                    + ", ".join(f"{fo:g}" for fo in valores)
                )
            else:
                print("  Grade infactível com os recursos e horários do TXT.")
        for erro in dict.fromkeys(v for c in cenarios for v in c["violacoes_hard"]):
            print(f"  {erro}")

    if args.saida:
        if args.saida.suffix.lower() != ".json":
            parser.error("--saida deve terminar em .json")
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=RAIZ,
            text=True,
        ).strip()
        registro = {
            "tipo": "diagnostico_grade_manual_ufes",
            "commit_base": commit,
            "python": platform.python_version(),
            "maquina": platform.node(),
            "modelo_sha256": assinatura_modelo(),
            "codigo": [
                identificar(Path(p)) for p in (__file__, manual_txt.__file__, alegre.__file__)
            ],
            "pesos": {
                "arquivo": arquivo_pesos.as_posix(),
                "sha256": perfil["sha256"],
                "valores": perfil["pesos_soft"],
            },
            "resultados": resultados,
        }
        try:
            escrever_json(args.saida, registro, exclusivo=True)
        except FileExistsError:
            parser.error(f"Já existe um arquivo em {args.saida}. Informe um novo destino.")
        print(f"Diagnóstico: {args.saida}")
    return int(any(r["fo_manual"] is None for r in resultados))


if __name__ == "__main__":
    raise SystemExit(main())
