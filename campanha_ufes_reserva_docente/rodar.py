"""Entrada da campanha Ubuntu. O status também pode ser consultado de outro terminal."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from comum import (PLANO, RAIZ, SAIDA, ambiente, codigo, gravar, hash_arq,
                   identidade_host, ler, trancar, vigiar)

ETAPAS = ("iniciais", "piloto", "alns", "brkga", "confirmacao", "finais", "milp", "publicacao")


def evidencias(etapa):
    if etapa == "iniciais":
        nomes = [f"referencias/{n}.json" for n in PLANO["treino"]]
    elif etapa in ("alns", "brkga"):
        nomes = [f"selecao/{etapa}/{n}.json" for n in ("ranking", "finalistas")]
    else:
        nomes = [{"piloto": "calibracao.json", "confirmacao": "congelamento.json",
                  "finais": "finais.json", "milp": "milp.json",
                  "publicacao": "pacote.json"}[etapa]]
    return {n: hash_arq(SAIDA / n) for n in nomes}


def executar():
    from ambiente import conferir
    with trancar(SAIDA):
        conferir()
        path = SAIDA / "estado.json"
        host = identidade_host()
        estado = (ler(path) if path.exists() else
                  {"codigo": codigo(), "ambiente": host, "inicio": time.time(), "etapas": {}})
        if estado["codigo"] != codigo() or estado["ambiente"] != host:
            raise ValueError("Código ou ambiente diferente do registrado para esta campanha.")
        gravar(path, estado)
        prazo = estado["inicio"] + 3600 * PLANO["horas_totais"]
        for etapa in ETAPAS:
            fases = estado["etapas"]
            fase = fases.setdefault(etapa, {"inicio": time.time()})
            if fase.get("concluida"):
                if fase["evidencias"] != evidencias(etapa):
                    raise ValueError(f"Resultado de etapa concluída divergiu: {etapa}")
                continue
            teto = prazo
            if etapa in ("alns", "brkga"):
                teto = min(teto, fase["inicio"] + PLANO["horas_por_metodo"] * 3600)
            fase.update(prazo=teto, situacao="em execução")
            gravar(path, estado)
            logs = SAIDA / "logs"
            logs.mkdir(exist_ok=True)
            print(f"Etapa {etapa}. Acompanhe em {logs / (etapa + '.log')}", flush=True)
            with (logs / (etapa + ".log")).open("a", encoding="utf-8") as log:
                try:
                    vigiar([sys.executable, "-B", str(Path(__file__).resolve()), "_etapa", etapa],
                           prazo=teto, log=log)
                except BaseException as exc:
                    fase.update(situacao="interrompida", erro=str(exc))
                    gravar(path, estado)
                    raise
            fase.update(fim=time.time(), concluida=True, situacao="concluída",
                        evidencias=evidencias(etapa))
            fase.pop("erro", None)
            gravar(path, estado)
        resultado = ler(SAIDA / "pacote.json")
        if hash_arq(SAIDA / resultado["arquivo"]) != resultado["sha256"]:
            raise ValueError("Pacote de retorno divergente.")
        print(f"Campanha concluída. {SAIDA / resultado['arquivo']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comando", nargs="?", default="executar",
                        choices=("executar", "status", "conferir", "_etapa"))
    parser.add_argument("etapa", choices=ETAPAS, nargs="?")
    args = parser.parse_args()
    if args.comando == "status":
        path = SAIDA / "estado.json"
        if not path.is_file():
            print("A coleta oficial desta pasta ainda não foi iniciada.")
            return
        e = ler(path)
        for k, v in e["etapas"].items():
            print(f"{k}: {v['situacao']}")
        if "finais" in e["etapas"]:
            print(f"Execuções pareadas registradas: {sum(1 for _ in (SAIDA/'final').glob('*/*/*/concluido.json'))}/120")
        return
    ambiente()
    venv = RAIZ / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not venv.is_file():
        raise SystemExit("Prepare o ambiente local com bash preparar.sh antes da coleta.")
    if (Path(sys.prefix).resolve() != venv.parent.parent.resolve() or
            os.environ.get("PYTHONHASHSEED") != "0" or os.environ.get("PYTHONUTF8") != "1"):
        os.environ.update(PYTHONHASHSEED="0", PYTHONUTF8="1", PYTHONUNBUFFERED="1")
        os.execv(str(venv), [str(venv), "-B", str(Path(__file__).resolve()), *sys.argv[1:]])
    if args.comando == "conferir":
        from ambiente import conferir
        conferir()
        print("Pacote, instâncias, versões, solvers, orçamento do irace e API C++ conferidos.")
    elif args.comando == "_etapa":
        from fluxo import executar_etapa
        fase = ler(SAIDA / "estado.json")["etapas"][args.etapa]
        if fase["situacao"] != "em execução" or time.time() > fase["prazo"]:
            raise ValueError("Etapa fora do calendário da campanha.")
        with trancar(SAIDA / "processo"):
            resultado = executar_etapa(SAIDA, args.etapa)
            if args.etapa == "publicacao":
                gravar(SAIDA / "pacote.json", resultado)
    else:
        executar()


if __name__ == "__main__":
    main()
