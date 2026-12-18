"""Confere as sementes do estudo contra o histórico de um checkout completo."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

SEMENTES = {"itc": list(range(197423001, 197423011)), "ufes": list(range(197423101, 197423111))}
TECNICAS = {"itc": [197423021, 197423022, 197423023], "ufes": [197423121, 197423122, 197423123]}
ZIP_ITC = Path(
    "outputs/acervo/itc/legacy/alns/irace/orcamentos_360_720_1440_2880_s101_211_307_anterior.zip"
)
MODULO = Path("timetable/experiments/perfil_vix_24h.py")


def perfil() -> dict:
    sementes = sorted(
        s for grupo in (SEMENTES, TECNICAS) for lista in grupo.values() for s in lista
    )
    if len(sementes) != 26 or len(set(sementes)) != 26:
        raise ValueError("A ablação exige 26 sementes distintas entre piloto e estudo.")
    return {"nome": "ablacao_vix_01", "sementes": sementes}


def auditar_zip(arquivo: Path, plano: dict) -> dict:
    from timetable.experiments.perfil_vix_24h import auditar_sementes

    # A coleção SQLite compactada exige um arquivo local para o leitor canônico.
    with tempfile.TemporaryDirectory() as temporario, zipfile.ZipFile(arquivo) as pacote:
        raiz = Path(temporario).resolve()
        base = raiz / "outputs/itc/alns"
        for membro in pacote.infolist():
            nome = Path(membro.filename)
            if membro.is_dir() or nome.suffix not in {".json", ".sqlite3", ".csv"}:
                continue
            destino = (base / nome).resolve()
            if not destino.is_relative_to(base):
                raise ValueError(f"Caminho inválido no ZIP histórico: {nome}")
            destino.parent.mkdir(parents=True, exist_ok=True)
            with pacote.open(membro) as origem, destino.open("xb") as saida:
                shutil.copyfileobj(origem, saida)
        # O racing antigo preservou os sorteios com custo e parâmetros no mesmo CSV.
        custos = base / "slot/custos_reproduzidos.csv"
        with custos.open(encoding="utf-8-sig", newline="") as f:
            with (base / "sementes.csv").open("x", encoding="utf-8", newline="") as out:
                escritor = csv.writer(out)
                escritor.writerow(["seed"])
                for linha in csv.DictReader(f, strict=True):
                    escritor.writerow([linha["seed"]])
        prova = auditar_sementes(raiz, plano, problema="itc", excluir_propria=False)
        if not prova["registros_busca"] or not prova["linhas_csv_irace"]:
            raise ValueError(f"ZIP histórico sem registros ou sorteios verificáveis: {arquivo}")
    with arquivo.open("rb") as f:
        prova["sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    return prova


def auditar_problema(raiz: Path, problema: str, plano: dict) -> dict:
    from timetable.experiments.perfil_vix_24h import auditar_sementes

    config = {"itc": "config/itc2007/cb_ctt", "ufes": "config/ufes"}[problema]
    bases = [f"outputs/{problema}/{m}" for m in ("alns", "brkga")]
    bases += [f"outputs/acervo/{problema}/legacy/{m}" for m in ("alns", "brkga")]
    if not (raiz / config).is_dir() or not any((raiz / b).is_dir() for b in bases):
        raise ValueError(f"Configuração ou histórico local de {problema.upper()} ausente: {raiz}")
    prova = auditar_sementes(raiz, plano, problema=problema)
    if not (prova["registros_busca"] or prova["linhas_csv_irace"]):
        raise ValueError(f"Histórico de {problema.upper()} sem execuções ou sorteios: {raiz}")
    return dict(prova, bases_presentes={b: (raiz / b).is_dir() for b in bases})


def conferir_checkout(raiz: Path) -> dict:
    # Só no processo isolado. O motor portátil do estudo usa o mesmo nome de pacote.
    os.environ["TIMETABLE_REPOSITORIO"] = str(raiz)
    sys.path.insert(0, str(raiz))
    from timetable.experiments import perfil_vix_24h

    if Path(perfil_vix_24h.__file__).resolve() != raiz / MODULO:
        raise ValueError(f"Auditoria carregada de outro checkout: {perfil_vix_24h.__file__}")
    plano = perfil()
    fontes = {p: auditar_problema(raiz, p, plano) for p in ("itc", "ufes")}
    zip_itc = raiz / ZIP_ITC
    pacote = auditar_zip(zip_itc, plano) if zip_itc.exists() else None
    revisao = subprocess.check_output(["git", "-C", str(raiz), "rev-parse", "HEAD"], text=True)
    return {
        "versao": 1, "maquina": platform.node(), "raiz": str(raiz), "revisao": revisao.strip(),
        "rotina_sha256": hashlib.sha256((raiz / MODULO).read_bytes()).hexdigest(),
        "data_utc": datetime.now(timezone.utc).isoformat(), "sementes": plano["sementes"],
        "colisoes": 0, "problemas": fontes, "zips_historicos": {ZIP_ITC.as_posix(): pacote},
    }


def auditar(raiz: Path) -> dict:
    """Usa a venv e as rotinas canônicas da máquina consultada, sem iniciar buscas."""
    raiz = raiz.resolve(strict=True)
    python = raiz / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file() or not (raiz / MODULO).is_file():
        raise ValueError(f"Indique o checkout completo das campanhas com sua .venv: {raiz}")
    processo = subprocess.run(
        [str(python), "-I", "-B", "-X", "utf8", str(Path(__file__).resolve()),
         "--raiz", str(raiz), "--interno"],
        cwd=raiz, capture_output=True, encoding="utf-8", errors="replace",
    )
    if processo.returncode:
        raise RuntimeError(processo.stderr.strip() or "Falha na auditoria das sementes.")
    return json.loads(processo.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", required=True, type=Path, help="Checkout com o acervo local")
    parser.add_argument("--saida", type=Path, help="Grava o comprovante JSON da conferência")
    parser.add_argument("--interno", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        raiz = args.raiz.resolve(strict=True)
        prova = conferir_checkout(raiz) if args.interno else auditar(raiz)
    except (ImportError, OSError, ValueError, RuntimeError, subprocess.SubprocessError,
            csv.Error, zipfile.BadZipFile) as erro:
        parser.exit(1, f"{erro}\n")
    resultado = json.dumps(prova, indent=2, ensure_ascii=True) + "\n"
    if args.saida:
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        with args.saida.open("x", encoding="utf-8", newline="\n") as f:
            f.write(resultado)
    else:
        print(resultado, end="")


if __name__ == "__main__":
    main()
