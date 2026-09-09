"""Confere o lock e prepara iniciais sem sobrescrever arquivos existentes.

Invocado por preparar_segundo_computador.ps1 na raiz do projeto.
"""

from importlib.metadata import version
from pathlib import Path
import subprocess
import sys
import tomllib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from timetable.experiments.artefatos import carregar_inicial
from timetable.experiments.construcao import CONSTRUTIVOS
from timetable.experiments.pipeline import montar_contexto

for linha in Path('requirements-lock.txt').read_text(encoding='utf-8').splitlines():
    linha = linha.strip()
    if not linha or linha.startswith('#'):
        continue
    pacote, esperado = linha.split('==')
    atual = version(pacote)
    if atual != esperado:
        raise SystemExit(f'{pacote}: instalado {atual}, exigido {esperado}')

config = tomllib.loads(Path('config/experimento.toml').read_text(encoding='utf-8'))
diretorio = Path(config['execucao']['dir_construtivos'])
somente = sys.argv[1] == 'True'
for instancia in config['execucao']['instancias']:
    inicial = diretorio / Path(instancia).stem / 'melhor.json'
    if not inicial.exists():
        if somente:
            raise SystemExit(f'Inicial ausente: {inicial}')
        subprocess.run([sys.executable, '-m', 'timetable.cli', instancia,
                        '--etapa', 'construir', '--seed', '42'], check=True)
    ctx = montar_contexto(Path(instancia))
    sol, registro = carregar_inicial(inicial, Path(instancia), ctx)
    if registro.get('seed_construcao') != 42:
        raise SystemExit(f'Inicial com semente diferente de 42: {inicial}')
    if set(registro.get('resultados_construtivos', {})) != set(CONSTRUTIVOS):
        raise SystemExit(f'Inicial sem comparacao dos quatro construtivos: {inicial}')
    aval = ctx.avaliador.avaliar(sol)
    if not aval.hard_ok:
        raise SystemExit(f'Inicial nao factivel: {inicial}')
    print(f'Inicial validada: {inicial} | FO={aval.objetivo}', flush=True)
