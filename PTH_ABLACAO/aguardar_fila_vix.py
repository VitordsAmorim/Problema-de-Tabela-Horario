"""Aguarda o encerramento certificado da fila ICCSA antes da ablação na VIX."""

import argparse
import ctypes
import json
import os
import platform
import time
from ctypes import wintypes
from pathlib import Path

import campanha
from auditar_sementes_vix import auditar
from timetable.experiments.execucao_dedicada import _criacao_processo

ANTERIOR = Path("outputs/ufes/alns/campanhas/iccsa2027_continuidade_vix")
REVISAO_FILA = "2ec3394b716b91d6d58d9e32af5fef7a55c2d69f"
FILA = campanha.CONTROLE / "fila"
INTERVALO_S = 120


def criacao_se_ativo(pid: int) -> int | None:
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    processo = kernel.OpenProcess(0x100000 | 0x1000, False, pid)
    if not processo:
        erro = ctypes.get_last_error()
        if erro == 87:  # ERROR_INVALID_PARAMETER para um PID que já saiu.
            return None
        raise ctypes.WinError(erro)
    try:
        espera = kernel.WaitForSingleObject(processo, 0)
        if espera == 258:  # WAIT_TIMEOUT: processo ainda em execução.
            return _criacao_processo(kernel, processo)
        if espera != 0:
            raise ctypes.WinError(ctypes.get_last_error())
        return None
    finally:
        kernel.CloseHandle(processo)


def observadores_anteriores() -> dict[str, int]:
    arquivo = FILA / "observadores.json"
    if arquivo.is_file():
        return campanha.ler(arquivo)
    pids = os.environ.get("VIX_ABLACAO_ESPERAR_PIDS", "").split()
    processos = {}
    for pid in pids:
        criacao = criacao_se_ativo(int(pid))
        if criacao is not None:
            processos[pid] = criacao
    campanha.salvar(arquivo, processos)
    return processos


def ler_anterior(arquivo: Path) -> dict:
    return json.loads(arquivo.read_bytes())


def estado_anterior(raiz: Path) -> dict:
    try:
        return ler_anterior(raiz / ANTERIOR / "estado.json")
    except FileNotFoundError:
        return {}


def encerrada(estado: dict) -> bool:
    return (estado.get("etapa"), estado.get("situacao")) == ("avaliacao", "concluida")


def conferir_conclusao(raiz: Path, estado: dict) -> dict:
    """Confere o marcador emitido depois das certificações e os cinco manifestos associados."""
    controle = raiz / ANTERIOR
    if (not encerrada(estado) or estado.get("buscas_ufes") != 120
            or estado.get("buscas_itc") != 210):
        raise ValueError("Contagens de encerramento da fila ICCSA divergentes")
    revisao = ler_anterior(controle / "protocolo.json")["codigo"]["commit"]
    planos = ler_anterior(controle / "planos_finais.json")
    if revisao != REVISAO_FILA or set(planos) != {"itc", "ufes"}:
        raise ValueError("Revisão ou composição da fila ICCSA divergente")
    for grupo, quantidade, tarefas in (("itc", 3, 70), ("ufes", 2, 60)):
        if len(planos[grupo]) != quantidade:
            raise ValueError(f"Matriz {grupo} incompleta")
        for nome, assinatura in planos[grupo].items():
            pasta = (raiz / nome).resolve()
            if not pasta.is_relative_to((raiz / "outputs" / grupo).resolve()):
                raise ValueError(f"Manifesto fora das saídas de {grupo}: {pasta}")
            manifesto = ler_anterior(pasta / "manifesto.json")
            if (manifesto.pop("sha256") != assinatura or campanha.hash_obj(manifesto) != assinatura
                    or len(manifesto["tarefas"]) != tarefas):
                raise ValueError(f"Manifesto da fila divergente: {pasta}")
    return dict(raiz=str(raiz), revisao=revisao, estado=estado, planos=planos)


def registrar(situacao: str, **campos: object) -> None:
    estado = dict(situacao=situacao, pid=os.getpid(), atualizado_em=campanha.agora(), **campos)
    campanha.escrever_atomico(FILA / "estado.json", campanha.serializar_json(estado))
    print(json.dumps(estado, ensure_ascii=False), flush=True)


def aguardar(raiz: Path) -> None:
    if platform.system() != "Windows" or platform.node().split(".")[0].upper() != campanha.MAQUINA:
        raise RuntimeError(f"Esta fila exige a máquina {campanha.MAQUINA}")
    raiz = raiz.resolve()
    if not (raiz / ".git").exists() or not (raiz / "config/ufes/protocolo.toml").is_file():
        raise ValueError(f"Indique a raiz do checkout da fila VIX: {raiz}")
    ultima = None
    with campanha.travar_diretorio(FILA):
        if (campanha.CONTROLE / "conclusao.json").is_file():
            campanha.executar("relatorio")
            registrar("concluida")
            return
        try:
            processos = observadores_anteriores()
            while True:
                anterior = estado_anterior(raiz)
                ativos = [pid for pid, criacao in processos.items()
                          if criacao_se_ativo(int(pid)) == criacao]
                if encerrada(anterior) and not ativos:
                    # O coordenador escreve seu estado final ainda de posse desta trava.
                    # Conferir de novo sob a trava evita uma leitura durante sua retomada.
                    try:
                        with campanha.travar_diretorio(raiz / ANTERIOR / "coordenador"):
                            anterior = estado_anterior(raiz)
                            if encerrada(anterior):
                                prova = conferir_conclusao(raiz, anterior)
                                break
                    except TimeoutError:
                        pass
                if (anterior, ativos) != ultima:
                    registrar("aguardando_fila", raiz=str(raiz), anterior=anterior,
                              observadores_ativos=ativos)
                    ultima = anterior, ativos
                time.sleep(INTERVALO_S)
            campanha.salvar(FILA / "liberacao.json", prova)
            registrar("conferindo_sementes")
            auditoria = FILA / "sementes_vix.json"
            if auditoria.exists():
                campanha.ler(auditoria)
            else:
                campanha.salvar(auditoria, auditar(raiz))
            while True:
                try:
                    registrar("executando_ablacao")
                    campanha.executar("retomar")
                    break
                except campanha.RecursosIndisponiveis as erro:
                    registrar("aguardando_recursos", motivo=str(erro))
                    time.sleep(INTERVALO_S)
            campanha.ler(campanha.CONTROLE / "conclusao.json")
            registrar("concluida")
        except (Exception, KeyboardInterrupt) as erro:
            registrar("interrompida", motivo=str(erro) or type(erro).__name__)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raiz", type=Path, help="Raiz do checkout com os resultados da fila VIX")
    aguardar(parser.parse_args().raiz)
