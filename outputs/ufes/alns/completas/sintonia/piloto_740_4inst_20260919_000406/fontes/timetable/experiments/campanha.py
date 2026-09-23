"""Estado da campanha; não interfere nas sementes nem nos algoritmos."""
from contextlib import contextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
import socket

from timetable.experiments.artefatos import escrever_json


@contextmanager
def execucao_campanha(destino):
    """Só marca conclusão depois que todos os workers e resumos terminarem."""
    path = Path(destino) / "execucao.json"
    estado = {"estado": "em_execucao", "pid": os.getpid(), "host": socket.gethostname(),
              "inicio": datetime.now(timezone.utc).isoformat()}
    escrever_json(path, estado, exclusivo=True)
    try:
        yield
    except BaseException:
        estado["estado"] = "falhou"
        raise
    else:
        estado["estado"] = "concluida"
    finally:
        estado["fim"] = datetime.now(timezone.utc).isoformat()
        escrever_json(path, estado)
