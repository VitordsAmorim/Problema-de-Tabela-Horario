"""Iniciais locais e execuções temporais do diagnóstico ITC-2007 CB-CTT."""

import json
import math
import platform
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from timetable.problems.itc2007.cb_ctt import ler_instancia, ler_solucao
from timetable.problems.itc2007.cb_ctt.avaliacao import Avaliacao
from timetable.solver.alns.itc2007.config import carregar as carregar_alns
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

from . import brkga, itc
from .brkga_cli import carregar as carregar_brkga
from .comparacao.adaptadores import observacao
from .comparacao.orcamento import contabilidade
from .itc_iniciais import carregar_referencia, identidade_pedido, ler_objeto, preparar_inicial
from .persistencia import escrever_atomico, serializar_json, sha256_bytes, travar_diretorio
from .registros import ler_registro, registro_existe
from .revisoes import raiz_dados

PROBLEMA = "itc2007_cbctt"
CONFIG = Path(__file__).resolve().parents[2] / "config/itc2007/cb_ctt"


def _cabecalho(seed: int, codigo: dict) -> dict:
    return {"tipo": "iniciais_diagnostico_itc", "versao": 1, "problema": PROBLEMA,
            "seed_construcao": seed, "codigo": codigo, "maquina": platform.node()}


def _ler_manifesto(path: Path, seed: int, codigo: dict) -> dict:
    manifesto = json.loads(path.read_bytes())
    if ({k: v for k, v in manifesto.items() if k != "iniciais"} != _cabecalho(seed, codigo)
            or not isinstance(manifesto.get("iniciais"), dict)):
        raise ValueError("Procedência do manifesto de iniciais ITC divergente")
    return manifesto["iniciais"]


def _entrada(instancia: Path, seed: int, codigo: dict, ref: dict, inicial: dict) -> dict:
    construcao = inicial["construcao"]
    tempo = construcao["tempo_s"]
    if (inicial["identidade"] != identidade_pedido(instancia, seed, ParametrosConstrucao())
            or inicial["codigo"] != codigo or construcao["maquina"] != platform.node()
            or not math.isfinite(tempo) or tempo < 0):
        raise ValueError("Inicial ITC incompatível com a entrada, código ou medição local")
    return {
        "id": ref["id"], "sha256": ref["sha256"], "base_deposito": "manifesto",
        "deposito": "deposito", "instancia_sha256": inicial["identidade"]["instancia_sha256"],
        "fo": Avaliacao(**inicial["avaliacao"]).objetivo, "tempo_construcao_s": tempo,
    }


def preparar_iniciais(
    raiz: Path, pasta: Path, instancias: dict[str, Path], seed: int, codigo: dict,
) -> Path:
    """Congela a construção explícita da semente; ConstrucaoIncompleta preserva o diagnóstico."""
    raiz = raiz.resolve()
    pasta = (raiz / pasta).resolve()
    if not pasta.is_relative_to(raiz) or not instancias:
        raise ValueError("Informe instâncias e uma pasta de iniciais no repositório de dados")
    path = pasta / "manifesto.json"
    deposito = pasta / "deposito"
    with travar_diretorio(pasta):
        salvas = _ler_manifesto(path, seed, codigo) if path.exists() else None
        if salvas is not None and salvas.keys() != instancias.keys():
            raise ValueError("Conjunto de instâncias diferente do manifesto congelado")
        referencias = {}
        for nome, instancia in sorted(instancias.items()):
            instancia = (raiz / instancia).resolve()
            if nome != instancia.stem:
                raise ValueError(f"Nome da instância incompatível com a entrada: {nome}")
            if salvas is None:
                ref, inicial = preparar_inicial(instancia, deposito, seed=seed, codigo=codigo,
                                                parametros=ParametrosConstrucao())
            else:
                ref = salvas[nome]
                inicial = carregar_referencia(deposito, ref, instancia)
            referencias[nome] = _entrada(instancia, seed, codigo, ref, inicial)
        if salvas is None:
            escrever_atomico(path, serializar_json({**_cabecalho(seed, codigo),
                                                    "iniciais": referencias}))
        elif referencias != salvas:
            raise ValueError("Referências ou custos do manifesto de iniciais divergentes")
    return path


def _grade_no_prazo(registro: dict, instancia: Path, txt: Path) -> Path | None:
    if (registro["execucao_status"] != "concluida"
            or not registro["orcamento"]["orcamento_completo"]):
        return None
    obs = observacao(registro)
    if not obs["factivel"]:
        return None
    if obs["fo"] != obs["fo_encerramento"]:
        raise ValueError("A grade final difere da melhor FO disponível no prazo")
    if not txt.exists():
        txt.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=txt.parent) as pasta:
            temporario = Path(pasta) / "grade.txt"
            itc.exportar_oficial(registro, temporario)
            temporario.replace(txt)
    grade = ler_solucao(txt, ler_instancia(instancia))
    esperada = itc.solucao_da_grade(registro["depois"]["solucao"])
    if sorted(grade.alocacoes) != sorted(esperada.alocacoes):
        raise ValueError("Grade TXT divergente do registro canônico")
    return txt


def conferir_perfil_brkga(registro: dict, plano: dict, instancia_sha256: str,
                         genes_por_aula: int) -> None:
    """Confere o perfil efetivo e o saldo de busca antes de certificar um braço do par."""
    limite = plano["tempo_s"] if "tempo_s" in plano else plano["tempo_s_por_versao"]
    tempos = registro["tempos_s"]
    conta = contabilidade(limite, tempos["preparacao"] + tempos["pre_validacao_cli"], 0.0)
    esperados = dict(plano["parametros_brkga"], tempo_max_s=conta["limite_busca_s"])
    entrada = registro["entrada"]
    dec = entrada["decodificador"]
    motor = registro["configuracao"]["motor_brkga"]
    if (registro["contabilidade"] != conta
            or registro["orcamento"]["tempo_max_s"] != conta["limite_busca_s"]
            or motor["nome"] != "api_cpp" or motor["compilacao"] != plano["compilacao_api"]
            or registro["instancia_sha256"] != instancia_sha256
            or registro["protocolo"]["configuracao_base_sha256"] != plano["configuracao_sha256"]
            or ("modelo_sha256" in plano and entrada["modelo_sha256"] != plano["modelo_sha256"])
            or dec["rcl_tamanho"] != plano["rcl_tamanho"] or dec["genes_por_aula"] != genes_por_aula
            or dec["versao"] != plano["versoes"][str(genes_por_aula)]
            or registro["parametros_brkga"] != esperados):
        raise ValueError("A execução diverge da entrada, configuração ou API do par")


def executar_metodo(
    metodo: str, instancia: Path, manifesto: Path | None, seed: int, seed_construcao: int,
    tempo_s: float, codigo: dict, destino: Path, *, genes_por_aula: int | None = None,
    destino_txt: Path | None = None,
) -> tuple[dict, Path | None]:
    """Executa ou recupera uma tarefa canônica. Sem incumbente no prazo, devolve TXT nulo."""
    if metodo not in {"alns", "brkga"} or not math.isfinite(tempo_s) or tempo_s <= 0:
        raise ValueError("O diagnóstico exige ALNS ou BRKGA e orçamento positivo finito")
    instancia = instancia.resolve()
    resultados = destino.resolve() / "resultados"
    run_id = f"seed{seed}"
    path = resultados / instancia.stem / f"{run_id}.json"
    config = CONFIG / ("experimento.toml" if metodo == "alns" else "brkga.toml")
    protocolo = {
        "etapa": "diagnostico", "escopo_orcamento": "total_contabilizado", "tempo_total_s": tempo_s,
        "configuracao_base_sha256": sha256_bytes(config.read_bytes()), "maquina": platform.node(),
    }
    if genes_por_aula is not None:
        if metodo != "brkga":
            raise ValueError("A representação por chaves pertence ao BRKGA")
        from timetable.solver.brkga.itc2007 import decodificador_itc

        protocolo.update(genes_por_aula=genes_por_aula,
                         decodificador_brkga=decodificador_itc(genes_por_aula).versao)
    manifesto_alns = None
    if metodo == "alns":
        if manifesto is None:
            raise ValueError("O ALNS exige manifesto com a inicial congelada")
        manifesto_alns = (raiz_dados() / manifesto).resolve()
        ref = _ler_manifesto(manifesto_alns, seed_construcao, codigo)[instancia.stem]
        # A avaliação completa da grade já integra o preparo cronometrado do executor.
        inicial = ler_objeto(manifesto_alns.parent / "deposito", ref)
        if _entrada(instancia, seed_construcao, codigo, ref, inicial) != ref:
            raise ValueError("A inicial declarada no manifesto diverge do objeto")
        protocolo["inicial_sha256"] = ref["sha256"]
    with travar_diretorio(resultados.parent):
        if not registro_existe(path):
            if manifesto_alns is not None:
                _, params = carregar_alns(config)
                itc.executar(
                    instancia, manifesto_alns, seed=seed, seed_construcao=seed_construcao,
                    parametros=replace(params, tempo_max_s=tempo_s), tempo_total_s=tempo_s,
                    codigo=codigo, destino=resultados, run_id=run_id, protocolo=protocolo,
                )
            else:
                base, rcl = carregar_brkga(config, PROBLEMA)
                brkga.executar(
                    PROBLEMA, instancia, seed=seed, tempo_total_s=tempo_s, rcl_tamanho=rcl,
                    parametros=replace(base, populacao=30, criterio_parada="tempo",
                                       tempo_max_s=tempo_s),
                    codigo=codigo, destino=resultados, run_id=run_id, protocolo=protocolo,
                    chave_compartilhada=genes_por_aula != 2, motor="api_cpp",
                )
        registro = ler_registro(path, detalhar=True)
        if (registro["tipo"] != f"execucao_{metodo}" or registro["problema"] != PROBLEMA
                or registro["configuracao"]["codigo"] != codigo
                or registro["protocolo"] != protocolo
                or registro[f"seed_{metodo}"] != seed or registro["run_id"] != run_id
                or registro["instancia_sha256"] != sha256_bytes(instancia.read_bytes())
                or registro["contabilidade"]["limite_s"] != tempo_s):
            raise ValueError("Resultado canônico incompatível com a tarefa solicitada")
        if genes_por_aula is not None:
            decoder = registro["entrada"]["decodificador"]
            if (decoder["genes_por_aula"] != genes_por_aula
                    or decoder["versao"] != protocolo["decodificador_brkga"]
                    or registro["configuracao"]["motor_brkga"]["nome"] != "api_cpp"):
                raise ValueError("Representação ou motor do registro BRKGA diverge do pedido")
        txt = path.with_suffix(".txt")
        if destino_txt is not None and not txt.exists():
            txt = destino_txt
        return registro, _grade_no_prazo(registro, instancia, txt)
