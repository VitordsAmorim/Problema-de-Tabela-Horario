"""Excel/CSV derivados de JSON salvo: nenhuma construção ou busca é executada."""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def _caminho(path: Path) -> Path:
    try:
        from timetable.experiments.catalogo import caminho_output
    except ImportError:  # Código executado com o pacote histórico isolado.
        return path
    return caminho_output(path)


def _ler(path: Path) -> dict:
    try:
        from timetable.experiments.registros import ler_registro
    except ImportError:
        return json.loads(path.read_bytes())
    return ler_registro(path)


def exportar(registro: Path, destino: Path, formatos: list[str],
             instancia: Path | None = None) -> dict:
    try:
        from timetable.experiments.derivados import gravar_origem, identificar_campanha
        from timetable.experiments.persistencia import serializar_json, sha256_bytes
    except ImportError:  # O modelo congelado pode preceder os módulos de procedência.
        import runpy

        apoio = runpy.run_path(str(Path(__file__).with_name("derivados.py")))
        gravar_origem = apoio["gravar_origem"]
        identificar_campanha = apoio["identificar_campanha"]
        serializar_json = apoio["serializar_json"]
        sha256_bytes = apoio["sha256_bytes"]
    from timetable.visualization.resultado_excel import exportar_resultado_excel

    if not formatos or set(formatos) - {"excel", "csv"}:
        raise ValueError("Informe formatos excel e/ou csv")
    registro = _caminho(registro)
    r = _ler(registro)
    campanha = identificar_campanha(registro)
    hash_conteudo = sha256_bytes(serializar_json(r))
    def bytes_registro():
        if registro.is_file():
            return registro.read_bytes()
        return json.dumps(_ler(registro), ensure_ascii=False, sort_keys=True).encode("utf-8")
    dados = bytes_registro()
    if r.get("tipo") not in {"execucao_alns", "execucao_brkga", "execucao_milp",
                             "execucao_cplex"}:
        raise ValueError("Informe um registro canônico de execução ALNS/BRKGA/MILP.")
    # Adaptação somente em memória para transferência entre máquinas.
    adaptado = copy.deepcopy(r)
    if instancia:
        if hashlib.sha256(instancia.read_bytes()).hexdigest() != r["instancia_sha256"]:
            raise ValueError("A instância informada difere do SHA-256 do registro.")
        adaptado["instancia"] = str(instancia.resolve())
    destino.mkdir(parents=True, exist_ok=False)
    if "excel" in formatos:
        exportar_resultado_excel(adaptado, destino)
    if "csv" in formatos:
        brkga = r['tipo'] in {'execucao_brkga', 'execucao_milp', 'execucao_cplex'}
        if brkga:
            from timetable.experiments.brkga_registros import linha_csv
            if r['tipo'] in {'execucao_milp', 'execucao_cplex'}:
                from timetable.experiments.cplex import linha_csv, normalizar_legado
                r = normalizar_legado(r)
            linhas = [linha_csv(r)]
        else:
            linhas = r["alns"]["operadores"]
        nome_csv = 'resultados.csv' if brkga else 'operadores.csv'
        with (destino / nome_csv).open("x", encoding="utf-8-sig", newline="") as f:
            if linhas:
                w = csv.DictWriter(f, fieldnames=list(linhas[0]))
                w.writeheader()
                w.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list))
                             else v for k, v in row.items()} for row in linhas)
    if bytes_registro() != dados:
        raise ValueError("Registro mudou durante a exportação.")
    if identificar_campanha(registro) != campanha:
        raise ValueError("Identidade da campanha mudou durante a exportação.")
    return gravar_origem(
        destino, campanha=campanha,
        fontes={"registro": {"run_id": r.get("run_id"), "caminho": str(registro.resolve()),
                             "conteudo_sha256": hash_conteudo,
                             "instancia_sha256": r.get("instancia_sha256")}},
        parametros={"formatos": formatos, "instancia": str(instancia) if instancia else None,
                    "exportador_sha256": sha256_bytes(Path(__file__).read_bytes())},
        arquivos=[p for p in destino.iterdir() if p.is_file()],
        extras={"registro": str(registro.resolve()),
                "registro_sha256": hashlib.sha256(dados).hexdigest(), "formatos": formatos},
    )


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("registro", type=Path)
    p.add_argument("--saida", type=Path, help="Pasta nova; omitir usa teste substituível.")
    p.add_argument("--formatos", nargs="+", choices=["excel", "csv"], default=["excel"])
    p.add_argument("--instancia", type=Path, help="Mesma instância, validada pelo hash do JSON.")
    p.add_argument("--fontes", type=Path, help="Fontes congelados para registros históricos.")
    args = p.parse_args()
    args.registro = _caminho(args.registro)

    def gerar(destino: Path) -> None:
        if args.fontes:
            fonte = args.fontes.resolve()
            inst = args.instancia or fonte / "data/instances" / Path(
                _ler(args.registro)["instancia"]).name
            if not inst.exists():
                inst = fonte / "data/instances/ufes" / inst.name
            boot = ("import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); "
                    "runpy.run_path(sys.argv.pop(1),run_name='__main__')")
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c", boot,
                            str(fonte), str(Path(__file__).resolve()),
                            str(args.registro.resolve()), "--saida", str(destino),
                            "--instancia", str(inst.resolve()), "--formatos", *args.formatos],
                           check=True)
        else:
            exportar(args.registro.resolve(), destino, args.formatos, args.instancia)

    try:
        if args.saida:
            gerar(args.saida.resolve())
            print(f"Derivados: {args.saida.resolve()}")
        else:
            from timetable.experiments.armazenamento import area_teste, caminho_teste
            r = _ler(args.registro)
            grupo = {'problema': r.get('problema', 'ufes'),
                     'algoritmo': r.get('metodo', 'alns')}
            with area_teste(RAIZ, "exportacao", **grupo) as destino:
                gerar(destino / "derivados")
            print(f"Derivados: {caminho_teste(RAIZ, 'exportacao', **grupo) / 'atual/derivados'}")
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"Reexportação recusada: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
