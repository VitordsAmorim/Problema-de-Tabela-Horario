"""Confere o lock e prepara iniciais sem sobrescrever arquivos existentes.

True apenas verifica. False cria as ausentes no destino do TOML.
--origem-iniciais reaproveita arquivos compatíveis, sem reconstruir.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.artefatos import carregar_inicial  # noqa: E402
from timetable.experiments.catalogo import caminho_output  # noqa: E402
from timetable.experiments.construcao import CONSTRUTIVOS  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402


def conferir_dependencias() -> None:
    """Exige versões instaladas iguais às fixadas no lock principal."""
    for linha in (RAIZ / 'requirements-lock.txt').read_text(encoding='utf-8').splitlines():
        linha = linha.strip()
        if not linha or linha.startswith('#'):
            continue
        pacote, esperado = linha.split('==')
        atual = version(pacote)
        if atual != esperado:
            raise ValueError(f'{pacote}: instalado {atual}, exigido {esperado}')


def caminho_absoluto(path: str | Path) -> Path:
    """Resolve caminhos locais e aliases conhecidos da hierarquia de resultados."""
    path = Path(path)
    return caminho_output(path if path.is_absolute() else RAIZ / path)


def validar_inicial(inicial: Path, instancia: Path) -> float:
    """Confere uma inicial do protocolo de semente 42 e comparação dos quatro construtivos."""
    ctx = montar_contexto(instancia)
    sol, registro = carregar_inicial(inicial, instancia, ctx)
    if registro.get('seed_construcao') != 42:
        raise ValueError(f'Inicial com semente diferente de 42: {inicial}')
    if set(registro.get('resultados_construtivos', {})) != set(CONSTRUTIVOS):
        raise ValueError(f'Inicial sem comparacao dos quatro construtivos: {inicial}')
    aval = ctx.avaliador.avaliar(sol)
    if not aval.hard_ok:
        raise ValueError(f'Inicial nao factivel: {inicial}')
    return aval.objetivo


def preparar_iniciais(config_path: Path, *, somente: bool,
                      origem: Path | None = None) -> None:
    """Valida o conjunto antes de copiar ou construir apenas as iniciais ausentes."""
    config_path = caminho_absoluto(config_path)
    config = tomllib.loads(config_path.read_text(encoding='utf-8'))
    diretorio = caminho_absoluto(config['execucao']['dir_construtivos'])
    origem = caminho_absoluto(origem) if origem is not None else None
    if (somente and config['execucao'].get('manifesto_iniciais_obrigatorio', False)
            and not (diretorio / 'manifesto.json').is_file() and diretorio.exists()):
        raise FileNotFoundError(f'Manifesto citavel ausente: {diretorio / "manifesto.json"}')
    if somente and origem is not None:
        raise ValueError('True apenas verifica; use False com --origem-iniciais para copiar.')
    tarefas = []
    # Validar tudo que já existe e todas as fontes antes de criar qualquer inicial.
    for nome in config['execucao']['instancias']:
        instancia = caminho_absoluto(nome)
        inicial = diretorio / instancia.stem / 'melhor.json'
        dados = None
        if inicial.exists():
            fo = validar_inicial(inicial, instancia)
            print(f'Inicial validada: {inicial} | FO={fo}', flush=True)
            continue
        alternativas = []
        if diretorio.parent == RAIZ / 'outputs/construtivos':
            alternativas.append(RAIZ / 'outputs' / ('construtivos_' + diretorio.name))
        if diretorio == RAIZ / 'outputs/campanhas/iniciais_producao_20260909/construtivos':
            alternativas += [RAIZ / 'outputs/construtivos/periodos_vagos_20260909',
                             RAIZ / 'outputs/construtivos_periodos_vagos_20260909']
        antiga = next((p for p in alternativas
                       if (p / instancia.stem / 'melhor.json').is_file()), None)
        if antiga is not None and origem is None:
            raise FileNotFoundError(
                f'Inicial ausente no destino: {inicial}. Existe no caminho antigo: {antiga}. '
                'Nao reconstruir: use False --origem-iniciais com esse diretorio '
                'para validar e copiar os arquivos existentes.'
            )
        if somente:
            raise FileNotFoundError(f'Inicial ausente: {inicial}')
        if origem is not None:
            fonte = origem / instancia.stem / 'melhor.json'
            dados = fonte.read_bytes()
            validar_inicial(fonte, instancia)
            if fonte.read_bytes() != dados:
                raise RuntimeError(f'Inicial mudou durante a validacao: {fonte}')
        tarefas.append((instancia, inicial, dados))
    for instancia, inicial, dados in tarefas:
        if dados is not None:
            inicial.parent.mkdir(parents=True, exist_ok=True)
            with inicial.open('xb') as arquivo:
                arquivo.write(dados)
            if inicial.read_bytes() != dados:
                raise RuntimeError(f'Copia divergente: {inicial}')
            print(f'Inicial copiada sem alterar a origem: {inicial}', flush=True)
        else:
            subprocess.run(
                [sys.executable, '-m', 'timetable.cli', str(instancia),
                 '--config', str(config_path), '--etapa', 'construir', '--seed', '42',
                 '--dir-construtivos', str(diretorio),
                 '--construtivos', ','.join(CONSTRUTIVOS)], cwd=RAIZ, check=True,
            )
        fo = validar_inicial(inicial, instancia)
        print(f'Inicial validada: {inicial} | FO={fo}', flush=True)
    if not somente and config['execucao'].get('manifesto_iniciais_obrigatorio', False):
        from timetable.experiments.iniciais import registrar_manifesto

        registrar_manifesto(diretorio)


def main(argv: list[str] | None = None) -> None:
    """Seleciona conferência ou preparação explícita, após verificar as dependências."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('somente', choices=['True', 'False'], nargs='?', default='True')
    parser.add_argument('--config', type=Path, default=RAIZ / 'config/ufes/experimento.toml')
    parser.add_argument('--origem-iniciais', type=Path)
    args = parser.parse_args(argv)
    conferir_dependencias()
    preparar_iniciais(args.config, somente=args.somente == 'True', origem=args.origem_iniciais)


if __name__ == '__main__':
    main()
