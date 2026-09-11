from pathlib import Path
import json
import subprocess
import sys

raiz = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(raiz))
from timetable.experiments.armazenamento import area_teste

with area_teste(raiz, 'regressao_armazenamento') as saida:
    config = saida / 'experimento.toml'
    config.write_text((raiz / 'config/experimento.toml').read_text(encoding='utf-8')
                      + '\nrazao_declinio = 0.0476\n', encoding='utf-8')
    cmd = [sys.executable, '-m', 'timetable.cli', 'data/instances/toy_UFES.ctt',
           '--config', str(config), '--etapa', 'alns', '--seed', '42',
           '--iters', '740', '--tempo-max-s', '2400', '--dir-construtivos',
           'outputs/campanhas/iniciais_producao_20260909/construtivos']
    for _ in range(2):
        subprocess.run(cmd, cwd=raiz, check=True)
    antes = json.loads((raiz / 'outputs/referencias/validacao_irace_740_20260910/outputs/execucoes/toy_UFES/antes.json').read_text(encoding='utf-8'))
    depois = json.loads((raiz / 'outputs/testes/alns/atual/resultados/toy_UFES/ultimo.json').read_text(encoding='utf-8'))
    mesmo = {
        'solucao_identica': antes['depois']['solucao'] == depois['depois']['solucao'],
        'avaliacao_identica': antes['depois']['avaliacao'] == depois['depois']['avaliacao'],
        'trajetoria_identica': all(v == depois['alns']['trajetoria'][k]
                                  for k, v in antes['alns']['trajetoria'].items()
                                  if 'tempo' not in k),
    }
    assert all(mesmo.values()), mesmo
    resultado = {**mesmo, 'fo': depois['depois']['avaliacao']['objetivo'],
                 'componentes': depois['depois']['avaliacao']['soft_custos'],
                 'orcamento': depois['orcamento'],
                 'aulas_alteradas': depois['comparacao']['aulas_alteradas'],
                 'tempo_antes_s': antes['tempos_s']['alns'],
                 'tempo_depois_s': depois['tempos_s']['alns']}
    (saida / 'comparacao.json').write_text(json.dumps(resultado, indent=2), encoding='utf-8')
    print(json.dumps(resultado))
