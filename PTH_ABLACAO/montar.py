"""Monta a entrega portátil com o motor e os dados de uma revisão Git fixa."""
import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
MOTOR = BASE / "motor"
REVISAO = "0a29b5f4012098c882625630df7cd1fdcf8eaca8"
ITC = [f"comp{i:02}" for i in range(1, 15)]
UFES = list(json.loads((BASE / "perfil.json").read_bytes())["otimos_ufes"]["valores"])
EXPERIMENTOS = {
    "__init__", "artefatos", "catalogo", "contratos", "iniciais", "itc_iniciais",
    "itc_lote_validacao", "estudo_construtivos", "persistencia", "revisoes",
    "comparacao/__init__", "comparacao/estatistica", "construcao", "execucao_dedicada",
}


def git(repositorio: Path, *args: str, dados: bytes = b"") -> bytes:
    return subprocess.check_output(
        ["git", *args], input=dados, cwd=repositorio,
    )


def blobs(repositorio: Path) -> dict[str, bytes]:
    fontes = git(repositorio, "ls-tree", "-r", "--name-only", REVISAO, "timetable")
    nomes = [
        f for f in fontes.decode().splitlines() if f.endswith(".py") and (
            f.startswith(("timetable/core/", "timetable/problems/", "timetable/utils/",
                          "timetable/solver/alns/", "timetable/solver/construtivos/"))
            or f in ("timetable/__init__.py", "timetable/solver/__init__.py")
            or f.removeprefix("timetable/experiments/")[:-3] in EXPERIMENTOS
        )
    ]
    iniciais = "data/pacotes_instancias/ufes/referencias_irace_treino_3x3"
    nomes.extend([
        "tests/fixtures/itc2007/validator.cc", "config/ufes/pesos_soft.toml",
        "config/itc2007/cb_ctt/referencias_publicadas.json", f"{iniciais}/manifesto.json",
        *(f"{iniciais}/{n}/melhor.json" for n in UFES),
        *(f"data/instances/ufes/{n}.txt" for n in UFES),
        *(f"data/instances/itc2007/cb_ctt/{n}.ctt" for n in ITC),
    ])
    dados = git(repositorio, "cat-file", "--batch", dados="".join(
        f"{REVISAO}:{n}\n" for n in nomes).encode())
    arquivos = {}
    for n in nomes:
        cabecalho, dados = dados.split(b"\n", 1)
        _, tipo, tamanho = cabecalho.split()
        if tipo != b"blob":
            raise ValueError(n)
        arquivos[n], dados = dados[:int(tamanho)], dados[int(tamanho) + 1:]
    return arquivos


def trocar(texto: str, alvo: str, novo: str) -> str:
    if texto.count(alvo) != 1:
        raise ValueError(f"Revisar integração de {alvo}")
    return texto.replace(alvo, novo)


def integrar(nome: str, dados: bytes) -> bytes:
    # Somente nos dois laços da cópia local. Sem patches em memória ou no repositório.
    if nome in ("timetable/experiments/__init__.py", "timetable/solver/__init__.py",
                "timetable/experiments/comparacao/__init__.py"):
        return b""
    if nome.endswith("/itc_lote_validacao.py"):
        texto = dados.decode().split("def _tempos_e_alvos(")[0]
        return "".join(s for s in texto.splitlines(True)
                       if not s.startswith(("from .comparacao.", "from .itc import"))).encode()
    if nome.endswith("/estudo_construtivos.py"):
        texto = dados.decode()
        inicio = texto[:texto.index("def _uma_execucao(")].split("def ")[0]
        inicio = "".join(s for s in inicio.splitlines(True)
                         if not s.startswith(("from timetable.experiments.construcao",
                                              "from timetable.experiments.registros")))
        return (inicio.split("COLUNAS =")[0] + "\n\n" +
                texto[texto.index("def _uma_execucao("):texto.index("def _registrar_execucao(")]
                ).encode()
    if nome.endswith("referencias_publicadas.json"):
        ref = json.loads(dados)
        ref["referencias"] = [r for r in ref["referencias"] if r["instancia"] in ITC]
        ref.pop("observacoes", None)
        return json.dumps(ref, indent=2).encode()
    if nome.endswith("/ufes/algoritmo.py") and "/alns/" in nome:
        s = dados.decode()
        s = trocar(s, ") -> ResultadoALNS:", "    estudo=None,\n) -> ResultadoALNS:")
        s = trocar(s, "    execucao = ExecucaoALNS(", """    if estudo is not None:
        p = busca.portfolio
        p.seletor_destroy, p.seletor_repair = estudo.iniciar(
            p.seletor_destroy, p.seletor_repair, sol, busca.controle.temperatura)
    execucao = ExecucaoALNS(""")
        s = trocar(s, "            passo = _avaliar_e_aceitar(",
                   "            antes = busca.estado.pontuacao\n            passo = _avaliar_e_aceitar(")
        s = trocar(s, "            registrar_checkpoint(", """            if estudo is not None:
                c = busca.controle
                c.temperatura = estudo.passo(
                    iteracao, candidata.destroy.nome_operador, candidata.repair.nome_operador,
                    candidata.duracao_repair, passo.pontuacao - antes, passo.aceito,
                    passo.melhorou_global, candidata.solucao, busca.estado.best_global.objetivo,
                    c.temperatura)
            registrar_checkpoint(""")
        return s.encode()
    if nome.endswith("/alns/itc2007/algoritmo.py"):
        s = trocar(dados.decode(), "None) -> Resultado:", "None, estudo=None) -> Resultado:")
        s = trocar(s, "    traj: dict", """    if estudo is not None:
        sd, sr = estudo.iniciar(sd, sr, atual, t)
    traj: dict""")
        s = trocar(s, "            inseridas = reparar(", """            inicio_reparo = time.perf_counter() if estudo is not None else 0
            inseridas = reparar(""")
        s = trocar(s, "            if orcamento.motivo_parada(0):\n                # Não",
                   """            if estudo is not None:
                duracao_reparo = time.perf_counter() - inicio_reparo
            if orcamento.motivo_parada(0):
                # Não""")
        s = trocar(s, "            t = resfriar(t, piso, taxa)", """            t = resfriar(t, piso, taxa)
            if estudo is not None:
                t = estudo.passo(it, destroy, repair, duracao_reparo, score - score_atual,
                                 aceito, melhora, candidata, av_best.objetivo, t)""")
        return s.encode()
    return dados


def montar(repositorio: Path) -> None:
    if (BASE / "outputs").exists():
        raise RuntimeError("Pasta já usada em coleta. Não alterar a entrega.")
    fontes = blobs(repositorio)
    for nome, conteudo in fontes.items():
        arquivo = MOTOR / nome
        arquivo.parent.mkdir(exist_ok=True, parents=True)
        arquivo.write_bytes(integrar(nome, conteudo))
    arquivos = [MOTOR / n for n in fontes]
    locais = [BASE / f for f in (
        "analise.py", "buscas.py", "campanha.py", "estrategias.py", "verificar.py", "montar.py",
        "iniciar_ablacao_alns.bat", "iniciar_ablacao_alns.sh", "README.md", "perfil.json",
        "benchmark/LEIA-ME.txt", "aguardar_fila_vix.py", "teste_fila_vix.py",
        "auditar_sementes_vix.py", "teste_sementes_vix.py",
    )]
    # Os lançadores e guias podem vir de checkout ou git archive. A pasta preparada
    # e o ZIP devem passar pela mesma conferência byte a byte em ambos os casos.
    for p in locais:
        original = p.read_bytes()
        canonico = original.replace(b"\r\n", b"\n")
        if p.suffix == ".bat":
            canonico = canonico.replace(b"\n", b"\r\n")
        if original != canonico:
            p.write_bytes(canonico)
    arquivos.extend(locais)
    arquivos.sort(key=lambda p: p.relative_to(BASE).as_posix())
    manifesto = BASE / "integridade.json"
    manifesto.write_text(json.dumps({
        "revisao_base": REVISAO,
        "sha256": {p.relative_to(BASE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in arquivos},
    }, indent=2), encoding="utf8", newline="\n")
    pacote = BASE / "PTH_ABLACAO.zip"
    with zipfile.ZipFile(pacote.with_suffix(".tmpzip"), "w", zipfile.ZIP_DEFLATED) as z:
        for p in [*arquivos, manifesto]:
            info = zipfile.ZipInfo("PTH_ABLACAO/" + p.relative_to(BASE).as_posix())
            info.create_system = 0
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())
    with zipfile.ZipFile(pacote.with_suffix(".tmpzip")) as z:
        if z.testzip() is not None:
            raise ValueError("Erro de leitura do pacote montado")
    pacote.with_suffix(".tmpzip").replace(pacote)
    print(pacote, hashlib.sha256(pacote.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repositorio", type=Path, default=BASE.parent,
                        help="Raiz do repositório que contém a revisão do motor (somente leitura)")
    montar(parser.parse_args().repositorio.resolve())
