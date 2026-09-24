"""Migração nominal de cópias históricas; não participa das campanhas atuais."""
import hashlib
from pathlib import Path

from timetable.experiments.catalogo import (
    _agora,
    _gravar,
    _ler,
    _mover,
    _sem_links,
    inventario,
    registrar_campanha,
    registrar_tarefa,
)

from .caminhos import MIGRACOES


def planejar_migracao(raiz: Path) -> dict:
    raiz = Path(raiz).resolve()
    registro = raiz / "outputs/migracao_layout_20260917.json"
    if registro.exists():
        return _ler(registro)
    movimentos = []
    for origem, destino in MIGRACOES:
        fonte, alvo = raiz / origem, raiz / destino
        _sem_links(fonte, raiz / "outputs")
        _sem_links(alvo, raiz / "outputs")
        if not fonte.exists():
            if alvo.exists():
                raise FileExistsError(f"Destino sem registro de migração: {alvo}")
            continue
        if alvo.exists():
            raise FileExistsError(f"Origem e destino presentes: {fonte} / {alvo}")
        movimentos.append({
            "origem": origem, "destino": destino, "arquivos": inventario(fonte, raiz=raiz),
            "estado": "planejado",
        })
    return {"versao": 1, "criado_em": _agora(), "movimentos": movimentos}


def executar_migracao(raiz: Path, plano: dict | None = None) -> dict:
    """Move somente as árvores nominais; verifica cada byte e permite retomada.

    Deve ser chamado após confirmar que as campanhas não possuem processos ativos.
    Não limpa árvores vazias nem altera qualquer arquivo científico original.
    """
    raiz = Path(raiz).resolve()
    plano = plano or planejar_migracao(raiz)
    registro = raiz / "outputs/migracao_layout_20260917.json"
    permitidos = set(MIGRACOES)
    for item in plano["movimentos"]:
        if (item["origem"], item["destino"]) not in permitidos:
            raise ValueError("Movimento não pertence à migração nominal autorizada.")
        origem, destino = raiz / item["origem"], raiz / item["destino"]
        _sem_links(origem, raiz / "outputs")
        _sem_links(destino, raiz / "outputs")
        if origem.exists() and destino.exists():
            raise FileExistsError(f"Destino ocupado: {destino}")
        atual = origem if origem.exists() else destino
        conferido = inventario(atual, raiz=raiz)
        if origem.exists() and conferido != item["arquivos"]:
            raise ValueError(f"Origem mudou após planejar: {origem}")
        if not origem.exists() and any(
            conferido.get(k) != v for k, v in item["arquivos"].items()
        ):
            raise ValueError(f"Destino diverge do inventário original: {destino}")
    _gravar(registro, plano)
    for item in plano["movimentos"]:
        origem, destino = raiz / item["origem"], raiz / item["destino"]
        if origem.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            _mover(origem, destino)
        atual = inventario(destino, raiz=raiz)
        if any(atual.get(k) != v for k, v in item["arquivos"].items()):
            raise ValueError(f"Verificação após mover falhou: {destino}")
        item["estado"] = "verificado"
        _gravar(registro, plano)
    plano["concluido_em"] = plano.get("concluido_em") or _agora()
    _gravar(registro, plano)
    return plano


def cadastrar_legado(pasta: Path, *, motivo: str | None = None) -> dict:
    """Deriva a matriz de rodadas irace sem reescrever o manifesto histórico."""
    pasta = Path(pasta)
    manifesto = _ler(pasta / "manifesto.json")
    rodadas = int(manifesto["protocolo"]["rodadas"])
    tarefas: list[dict] = [{"id": f"rodada_{i:02d}", "rodada": i}
                          for i in range(1, rodadas + 1)]
    dados = registrar_campanha(pasta, finalidade="sintonia", tarefas=tarefas, metadados={
        "origem": "legado", "manifesto_sha256": hashlib.sha256(
            (pasta / "manifesto.json").read_bytes()
        ).hexdigest(),
    })
    for tarefa in tarefas:
        rodada = pasta / tarefa["id"]
        resultado_path = rodada / "resultado_irace.json"
        execucao = _ler(rodada / "execucao.json") if (rodada / "execucao.json").is_file() else {}
        resultado = _ler(resultado_path) if resultado_path.is_file() else {}
        rdata = rodada / "irace.Rdata"
        autentico = rdata.is_file() and resultado.get("rdata_sha256") == hashlib.sha256(
            rdata.read_bytes()
        ).hexdigest()
        concluida = execucao.get("estado") == "concluida"
        if execucao:
            registrar_tarefa(
                pasta, tarefa["id"], estado="concluida" if concluida else "interrompida",
                valido=bool(concluida and autentico and not resultado.get("avisos_orcamento")),
                motivo=None if concluida else motivo or "Registro histórico sem encerramento.",
                avisos_orcamento=resultado.get("avisos_orcamento"),
                avaliacoes=resultado.get("avaliacoes"),
                estado_historico=execucao.get("estado"),
            )
    return dados
