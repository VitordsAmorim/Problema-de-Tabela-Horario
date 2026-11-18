"""Iniciais CB-CTT por conteúdo: índice único e referências verificadas, sem cópias."""

import hashlib
import json
import os
import platform
from dataclasses import asdict
from pathlib import Path

from timetable.experiments.persistencia import escrever_atomico, travar_diretorio
from timetable.problems.itc2007.cb_ctt import Alocacao, Solucao, avaliar, ler_instancia
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao, construir


def _bytes(valor: object) -> bytes:
    """Serializa a estrutura com ordenação estável e sem valores não finitos."""
    return json.dumps(valor, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode()


def _sha(dados: bytes) -> str:
    """Calcula o hash SHA-256 dos bytes usados na identidade do objeto."""
    return hashlib.sha256(dados).hexdigest()


def identidade_modelo() -> str:
    """Assina as fontes que definem leitura, grade e avaliação do modelo ITC."""
    pasta = Path(__file__).resolve().parents[1] / "problems/itc2007/cb_ctt"
    return _sha(b"".join(nome.encode() + (pasta / nome).read_bytes() for nome in (
        "modelo.py", "parser.py", "solucao.py", "avaliacao.py")))


def identidade_pedido(instancia: Path, seed: int, parametros: ParametrosConstrucao) -> dict:
    """Identifica construção por entrada, fontes, parâmetros, semente e ambiente."""
    codigo = Path(__file__).resolve().parents[1] / "solver/construtivos/itc2007/cb_ctt.py"
    return {
        "problema": "itc2007_cbctt", "variante": "UD2",
        "instancia_sha256": _sha(instancia.read_bytes()), "modelo_sha256": identidade_modelo(),
        "construtivo_sha256": _sha(codigo.read_bytes()), "seed_construcao": seed,
        "operacoes_sha256": _sha((Path(__file__).resolve().parents[1]
                                  / "problems/itc2007/cb_ctt/operacoes.py").read_bytes()),
        "parametros": asdict(parametros), "python": platform.python_version(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
    }


def ler_objeto(deposito: Path, referencia: dict) -> dict:
    """Lê bytes históricos verificados sem impor a revisão do modelo em execução."""
    sha = referencia["sha256"]
    if not isinstance(sha, str) or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("Hash da inicial ITC inválido")
    dados = (deposito / "objetos" / f"{sha}.json").read_bytes()
    if _sha(dados) != sha:
        raise ValueError("Hash da inicial ITC divergente")
    payload = json.loads(dados)
    pedido = payload["identidade"]
    if _sha(_bytes(pedido)) != referencia["id"]:
        raise ValueError("Identificador da inicial ITC divergente")
    return payload


def carregar_referencia(deposito: Path, referencia: dict, instancia: Path) -> dict:
    """Carrega a inicial ITC e exige igualdade com a avaliação completa do modelo atual."""
    payload = ler_objeto(deposito, referencia)
    pedido = payload["identidade"]
    if (pedido["instancia_sha256"] != _sha(instancia.read_bytes())
            or pedido["modelo_sha256"] != identidade_modelo()):
        raise ValueError("Instância ou modelo incompatível com a inicial ITC")
    inst = ler_instancia(instancia)
    sol = Solucao(tuple(Alocacao(*a) for a in payload["grade"]))
    av = avaliar(inst, sol)
    if not av.hard_ok or asdict(av) != payload["avaliacao"]:
        raise ValueError("Inicial ITC diverge da validação completa")
    return payload


def preparar_inicial(instancia: Path, deposito: Path, *, seed: int,
                     parametros: ParametrosConstrucao, codigo: dict) -> tuple[dict, dict]:
    """Reutiliza o pedido existente; falhas nunca são publicadas como iniciais científicas."""
    pedido = identidade_pedido(instancia, seed, parametros)
    identificador = _sha(_bytes(pedido))
    deposito.mkdir(parents=True, exist_ok=True)
    indice_path = deposito / "indice.json"
    # Serializa preparações do mesmo depósito para não executar duas vezes o mesmo pedido.
    with travar_diretorio(deposito):
        indice = json.loads(indice_path.read_bytes()) if indice_path.exists() else {}
        if identificador in indice:
            ref = {"id": identificador, "sha256": indice[identificador]}
            return ref, carregar_referencia(deposito, ref, instancia)
        resultado = construir(ler_instancia(instancia), seed=seed, parametros=parametros)
        if not resultado.avaliacao.hard_ok:
            raise ConstrucaoIncompleta(resultado)
        if identidade_pedido(instancia, seed, parametros) != pedido:
            raise ValueError("Código ou entrada mudou durante a construção")
        payload = {
            "versao": 1, "tipo": "inicial_itc2007_cbctt", "identidade": pedido,
            "codigo": codigo, "avaliacao": asdict(resultado.avaliacao),
            "grade": [[a.disciplina, a.sala, a.dia, a.periodo]
                      for a in resultado.solucao.alocacoes],
            "construcao": {"tempo_s": resultado.tempo_s, "tentativas": resultado.tentativas,
                            "motivo_parada": resultado.motivo_parada},
        }
        dados = _bytes(payload)
        sha = _sha(dados)
        objeto = deposito / "objetos" / f"{sha}.json"
        if objeto.exists() and objeto.read_bytes() != dados:
            raise ValueError("Objeto ITC existente diverge de seu hash")
        if not objeto.exists():
            escrever_atomico(objeto, dados)
        indice[identificador] = sha
        escrever_atomico(indice_path, _bytes(indice))
        ref = {"id": identificador, "sha256": sha}
        return ref, carregar_referencia(deposito, ref, instancia)


class ConstrucaoIncompleta(RuntimeError):
    """Sinaliza uma construção incompleta preservando seu resultado para diagnóstico."""
    def __init__(self, resultado):
        """Guarda o resultado e informa faltantes e motivo de parada na mensagem."""
        self.resultado = resultado
        super().__init__(f"Construção incompleta: {resultado.avaliacao.aulas_faltantes} aulas "
                         f"faltantes; motivo={resultado.motivo_parada}")
