"""Estado da campanha; não interfere nas sementes nem nos algoritmos."""
import os
import socket
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from timetable.experiments.artefatos import escrever_json


@contextmanager
def execucao_campanha(destino, *, irace: bool = False):
    """Só marca conclusão depois que todos os workers e resumos terminarem."""
    path = Path(destino) / "execucao.json"
    gravar = escrever_json
    if irace:
        from .irace_colecao import gravar_metadado

        gravar = gravar_metadado
    estado = {"estado": "em_execucao", "pid": os.getpid(), "host": socket.gethostname(),
              "inicio": datetime.now(timezone.utc).isoformat()}
    gravar(path, estado, exclusivo=True)
    try:
        yield
    except BaseException:
        estado["estado"] = "falhou"
        raise
    else:
        estado["estado"] = "concluida"
    finally:
        estado["fim"] = datetime.now(timezone.utc).isoformat()
        gravar(path, estado)
