"""Compilação explícita da API fixada; nunca compila durante uma busca."""

import difflib
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

NATIVO = Path(__file__).with_name("native")
RAIZ = Path(__file__).resolve().parents[3]
DESTINO = RAIZ / ".tmp" / "brkga_api"


def sha256(path: Path) -> str:
    """Identifica os bytes do arquivo para detectar fontes ou binários alterados."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fontes() -> dict[str, str]:
    """Confere a API original e reúne os hashes das fontes usadas para construir a ponte."""
    origem = json.loads((NATIVO / "origem.json").read_bytes())
    for nome, esperado in origem["arquivos"].items():
        if sha256(NATIVO / "upstream" / nome) != esperado:
            raise ValueError(f"Fonte upstream divergente: {nome}")
    arquivos = [*sorted(NATIVO.rglob("*")), Path(__file__)]
    return {p.relative_to(RAIZ).as_posix(): sha256(p) for p in arquivos if p.is_file()}


def adaptar(nome: str, texto: str) -> str:
    """Alterações de interface/segurança; evolução e RNG permanecem upstream."""
    texto = texto.replace("throw(std::range_error)", "")
    if nome == "MTRand.h":
        texto = texto.replace('register ', '')
    if nome.startswith("Population"):
        texto = texto.replace('double getBestFitness', 'Fitness getBestFitness')
        texto = texto.replace('double getFitness', 'Fitness getFitness')
        texto = texto.replace('double Population::get', 'Fitness Population::get')
        texto = texto.replace('std::pair< double, unsigned >', 'std::pair< Fitness, unsigned >')
        texto = texto.replace('unsigned i, double f', 'unsigned i, Fitness f')
        if nome.endswith('.h'):
            texto = '#include "fitness.h"\n' + texto
    if nome == "BRKGA.h":
        texto = texto.replace('#include <omp.h>', '')
        texto = texto.replace('double getBestFitness', 'Fitness getBestFitness')
        texto = texto.replace('double BRKGA< Decoder, RNG >::getBestFitness',
                              'Fitness BRKGA< Decoder, RNG >::getBestFitness')
        texto = texto.replace('double best = current[0]', 'Fitness best = current[0]')
        # Python garante pelo menos um elite, mesmo se floor(p * pe) == 0.
        texto = texto.replace('pe(unsigned(_pe * p))', 'pe(std::max(1u, unsigned(_pe * p)))')
        inicio = texto.index('\tfor(unsigned i = 0; i < K; ++i) {',
                             texto.index('// Initialize and decode'))
        fim = texto.index('\n}\n', inicio)
        bloco = texto[inicio:fim]
        texto = (texto[:inicio] + '\ttry {\n' + bloco + '\n\t} catch (...) {\n'
                 '\t\tfor(unsigned i = 0; i < K; ++i) {\n'
                 '\t\t\tdelete current[i]; delete previous[i];\n'
                 '\t\t}\n\t\tthrow;\n\t}' + texto[fim:])
    return texto


def compilar() -> dict:
    """Gera a biblioteca nativa e seu manifesto de compilação fora das execuções de busca."""
    hashes = fontes()
    compilador = shutil.which("g++")
    if compilador is None:
        raise RuntimeError("Instale g++ e inclua-o no PATH antes da compilação explícita")
    DESTINO.mkdir(parents=True, exist_ok=True)
    alteracoes = []
    for path in (NATIVO / "upstream").iterdir():
        original = path.read_text(encoding="utf-8")
        novo = adaptar(path.name, original)
        (DESTINO / path.name).write_text(novo, encoding="utf-8", newline="\n")
        alteracoes.extend(difflib.unified_diff(
            original.splitlines(True), novo.splitlines(True),
            fromfile=f"upstream/{path.name}", tofile=f"adaptado/{path.name}"))
    (DESTINO / "adaptacoes.patch").write_text(''.join(alteracoes), encoding="utf-8")
    for nome in ("fitness.h", "ponte.cpp"):
        shutil.copyfile(NATIVO / nome, DESTINO / nome)
    binario = DESTINO / ("brkga_api.dll" if os.name == "nt" else "libbrkga_api.so")
    flags = ["-std=c++17", "-O2", "-shared", "-DRANGECHECK", "-Wall", "-Wextra"]
    flags += ["-static", "-static-libgcc", "-static-libstdc++"] if os.name == "nt" else ["-fPIC"]
    comando = [compilador, *flags, "ponte.cpp", "Population.cpp", "-o", binario.name]
    subprocess.run(comando, cwd=DESTINO, check=True, timeout=120)
    manifesto = {"api": json.loads((NATIVO / "origem.json").read_bytes()),
                 "fontes": hashes, "binario": binario.name, "sha256": sha256(binario),
                 "compilador": subprocess.check_output(
                     [compilador, "--version"], text=True).splitlines()[0],
                 "comando": comando, "threads": 1, "populacoes": 1,
                 "patch_sha256": sha256(DESTINO / "adaptacoes.patch")}
    (DESTINO / "compilacao.json").write_text(json.dumps(manifesto, indent=2), encoding="utf-8")
    return manifesto


def conferir_binario() -> tuple[Path, dict]:
    """Devolve biblioteca e manifesto somente se seus hashes ainda corresponderem às fontes."""
    path = DESTINO / "compilacao.json"
    if not path.exists():
        raise RuntimeError("Execute python -m timetable.solver.brkga.compilar_api primeiro")
    manifesto = json.loads(path.read_bytes())
    binario = DESTINO / manifesto["binario"]
    if manifesto["fontes"] != fontes() or manifesto["sha256"] != sha256(binario):
        raise ValueError("Binário BRKGA alterado ou desatualizado; recompile explicitamente")
    return binario, manifesto


if __name__ == "__main__":
    print(json.dumps(compilar(), indent=2))
