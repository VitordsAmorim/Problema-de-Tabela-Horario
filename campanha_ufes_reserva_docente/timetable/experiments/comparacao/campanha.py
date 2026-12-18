"""Planos congelados, tarefas isoladas e retomada sem sobrescrever tentativas."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Event

from timetable.experiments.catalogo import (
    registrar_campanha,
    registrar_tarefa,
    resumo_campanha,
)
from timetable.experiments.persistencia import (
    escrever_atomico,
    serializar_json,
    travar_diretorio,
)
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.experiments.revisoes import codigo_em_execucao, raiz_dados

from .adaptadores import observacao, parametros
from .protocolo import (
    ambiente,
    conferir_fontes,
    conferir_protocolo_ativo,
    identidade,
    tarefas,
    validar_plano,
)


def codigo_atual() -> dict:
    fontes = (
        Path(__file__).resolve().parents[3]
        if os.environ.get("TIMETABLE_CODIGO_JSON")
        else raiz_dados()
    )
    return codigo_em_execucao(fontes)


def gravar(path: Path, valor: object) -> None:
    escrever_atomico(path, serializar_json(valor))


def ler(path: Path) -> dict:
    return json.loads(path.read_bytes())


def preparar(plano: dict, pasta: Path, *, preservado: bool = True) -> dict:
    raiz = raiz_dados()
    if (plano["problema"] == "itc2007_cbctt" and plano["metodo"] == "brkga"
            and plano.get("motor_brkga") == "api_cpp" and "compilacao_api" not in plano
            and (plano["etapa"] == "piloto" or not preservado)):
        from timetable.solver.brkga.compilar_api import conferir_binario

        plano = {**plano, "compilacao_api": conferir_binario()[1]}
    fontes = validar_plano(plano, raiz, preservado=preservado)
    for cfg in plano["configuracoes"]:
        parametros(plano, cfg)
    codigo = codigo_atual() if preservado else {"tipo": "checkout_descartavel"}
    from .protocolo import conferir_origem

    conferir_origem(plano, codigo)
    if preservado:
        from timetable.experiments.revisoes import materializar

        congelada = materializar(raiz, codigo)
        from timetable.experiments.persistencia import sha256_bytes

        for relativo, sha in fontes.items():
            if relativo.startswith(("data/", "config/", "tuning/")):
                if sha256_bytes((congelada / relativo).read_bytes()) != sha:
                    raise ValueError(f"Entrada diverge da revisão commitada: {relativo}")
    m = {
        "versao": 1,
        "plano": plano,
        "codigo": codigo,
        "entradas_sha256": fontes,
        "ambiente": ambiente(),
        "preservado": preservado,
        "tarefas": tarefas(plano),
    }
    m["sha256"] = identidade(m)
    with travar_diretorio(pasta / "controle"):
        arquivo = pasta / "manifesto.json"
        if arquivo.exists():
            antigo = ler(arquivo)
            if antigo != m:
                raise ValueError("Plano já congelado; crie outra campanha para alterar fatores")
            return antigo
        finalidade = {"selecao": "sintonia",
                      "execucao_congelada": "diagnostico",
                      "controle_referencia": "avaliacao_final"}.get(
            plano["etapa"], plano["etapa"]
        )
        registrar_campanha(
            pasta,
            problema=plano["problema"],
            algoritmo=plano["metodo"],
            finalidade=finalidade,
            tarefas=m["tarefas"],
            metadados={"manifesto_sha256": m["sha256"]},
        )
        gravar(arquivo, m)
    return m


def conferir(pasta: Path) -> dict:
    m = ler(pasta / "manifesto.json")
    if identidade({k: v for k, v in m.items() if k != "sha256"}) != m["sha256"]:
        raise ValueError("Manifesto adulterado")
    conferir_protocolo_ativo(m["plano"])
    from .motor_brkga import conferir_motor

    conferir_motor(m["plano"], binario=True)
    conferir_fontes(m["entradas_sha256"], raiz_dados())
    atual = ambiente()
    for campo in (
        "python",
        "pythonhashseed",
        "maquina",
        "processador",
        "cpu_logicas",
        "lock_sha256",
    ):
        if atual[campo] != m["ambiente"][campo]:
            raise ValueError(f"Ambiente difere da campanha: {campo}")
    if m["preservado"] and codigo_atual() != m["codigo"]:
        raise ValueError("Retomada exige a revisão Git original")
    return m


def resultado_tarefa(pasta: Path, tarefa: dict, manifesto_sha: str) -> dict | None:
    base = pasta / "tentativas" / tarefa["id"]
    completos = []
    for prova in sorted(base.glob("*/conclusao.json")):
        meta = ler(prova)
        if meta["manifesto_sha256"] != manifesto_sha or meta["tarefa"] != tarefa:
            raise ValueError("Resultado pertence a outro plano")
        paths = listar_registros(prova.parent / "resultados")
        if len(paths) != 1:
            raise ValueError("Tentativa concluída exige um registro canônico")
        registro = ler_registro(paths[0])
        if identidade(registro) != meta["registro_sha256"]:
            raise ValueError("Resultado alterado depois da conclusão")
        completos.append(
            {
                "registro": registro,
                "path": str(paths[0]),
                "observacao": observacao(registro),
                "tarefa": tarefa,
            }
        )
    if len(completos) > 1:
        raise ValueError("Mais de uma tentativa concluída para a mesma tarefa")
    return completos[0] if completos else None


def worker(pasta: Path, tarefa_id: str) -> None:
    from timetable.experiments.execucao_dedicada import vincular_worker

    vincular_worker()
    from .adaptadores import executar

    m = conferir(pasta)
    tarefa = next(t for t in m["tarefas"] if t["id"] == tarefa_id)
    cfg = next(c for c in m["plano"]["configuracoes"] if c["id"] == tarefa["configuracao"])
    base = pasta / "tentativas" / tarefa_id
    with travar_diretorio(base):
        if resultado_tarefa(pasta, tarefa, m["sha256"]):
            return
        indices = [int(p.name) for p in base.iterdir() if p.is_dir() and p.name.isdigit()]
        tentativa = base / f"{max(indices, default=0) + 1:04d}"
        tentativa.mkdir()
        r = executar(m["plano"], tarefa, cfg, codigo=m["codigo"], destino=tentativa / "resultados")
        obs = observacao(r)
        # Hashear a leitura canônica, pois o escritor compacta e normaliza o envelope.
        paths = listar_registros(tentativa / "resultados")
        if len(paths) != 1:
            raise ValueError("Worker não produziu exatamente um registro")
        conferido = ler_registro(paths[0])
        conferir_fontes(m["entradas_sha256"], raiz_dados())
        gravar(
            tentativa / "conclusao.json",
            {
                "manifesto_sha256": m["sha256"],
                "tarefa": tarefa,
                "registro_sha256": identidade(conferido),
                "observacao": obs,
            },
        )


def executar_plano(pasta: Path) -> dict:
    m = conferir(pasta)
    if m["plano"]["etapa"] == "sintonia":
        raise ValueError("Sintonia usa o comando irace; executar é para matrizes de sementes")
    # Uma trava separada impede dois coordenadores; os workers têm travas próprias.
    with travar_diretorio(pasta / "coordenador"):
        pendentes = [t for t in m["tarefas"] if not resultado_tarefa(pasta, t, m["sha256"])]
        print(f'{len(pendentes)} pendentes; {len(m["tarefas"]) - len(pendentes)} concluídas.')
        cancelar = Event()

        def iniciar(t: dict) -> tuple[dict, int]:
            if cancelar.is_set():
                return t, 130
            if m["plano"].get("perfil_direto"):
                from .prazo import conferir_prazo

                conferir_prazo(m["plano"]["perfil_direto"]["janela"])
            log = pasta / "logs" / (t["id"] + ".log")
            log.parent.mkdir(exist_ok=True)
            from timetable.experiments.revisoes import materializar

            fontes = materializar(raiz_dados(), m["codigo"])
            env = dict(
                os.environ,
                PYTHONDONTWRITEBYTECODE="1",
                TIMETABLE_REPOSITORIO=str(raiz_dados()),
                TIMETABLE_CODIGO_JSON=json.dumps(m["codigo"]),
                PYTHONPATH=str(fontes),
            )
            bootstrap = (
                "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); "
                "runpy.run_module('timetable.experiments.comparacao.cli',"
                "run_name='__main__')"
            )
            with log.open("ab") as saida:
                with subprocess.Popen(
                    [
                        sys.executable,
                        "-s",
                        "-B",
                        "-c",
                        bootstrap,
                        str(fontes),
                        "worker",
                        str(pasta),
                        "--tarefa",
                        t["id"],
                    ],
                    stdout=saida,
                    stderr=saida,
                    env=env,
                ) as processo:
                    while True:
                        try:
                            return t, processo.wait(timeout=0.2)
                        except subprocess.TimeoutExpired:
                            if cancelar.is_set():
                                processo.terminate()
                                return t, processo.wait()

        falhas = []
        with ThreadPoolExecutor(max_workers=m["plano"]["parallel"]) as pool:
            futures = [pool.submit(iniciar, t) for t in pendentes]
            try:
                for fut in as_completed(futures):
                    t, rc = fut.result()
                    res = resultado_tarefa(pasta, t, m["sha256"]) if rc == 0 else None
                    obs = res["observacao"] if res else {}
                    registrar_tarefa(
                        pasta,
                        t["id"],
                        estado="concluida" if res else "falhou",
                        valido=bool(res),
                        factivel=obs.get("factivel"),
                        fo=obs.get("fo"),
                        motivo=None if res else f"worker rc={rc}",
                    )
                    print(f'{t["id"]}: rc={rc}', flush=True)
                    if not res:
                        falhas.append(t["id"])
            finally:
                cancelar.set()
                for fut in futures:
                    fut.cancel()
        # Reconstituir estado de tarefas completas após queda entre conclusão e catálogo.
        for t in m["tarefas"]:
            res = resultado_tarefa(pasta, t, m["sha256"])
            if res:
                obs = res["observacao"]
                registrar_tarefa(
                    pasta, t["id"], valido=True, factivel=obs["factivel"], fo=obs["fo"]
                )
        resumo = resumo_campanha(pasta)
        if falhas:
            trecho = (pasta / "logs" / (falhas[0] + ".log")).read_text(
                encoding="utf-8", errors="replace"
            )[-3000:]
            raise RuntimeError(
                f"{len(falhas)} tarefas falharam; retome o mesmo plano. Primeira falha:\n{trecho}"
            )
        return resumo


def resultados(pasta: Path) -> tuple[dict, list[dict]]:
    # Resumir é leitura; não exige voltar à máquina nem à revisão de execução.
    m = ler(pasta / "manifesto.json")
    if identidade({k: v for k, v in m.items() if k != "sha256"}) != m["sha256"]:
        raise ValueError("Manifesto adulterado")
    linhas = [resultado_tarefa(pasta, t, m["sha256"]) for t in m["tarefas"]]
    if any(r is None for r in linhas):
        raise ValueError("Matriz incompleta: ranking e inferência recusados")
    return m, linhas
