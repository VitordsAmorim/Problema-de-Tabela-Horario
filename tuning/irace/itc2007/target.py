"""Target ITC: custo oficial da melhor factível, inicial explícita, resultado na coleção."""

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.comparacao.adaptadores import custo_irace  # noqa: E402
from timetable.experiments.itc import executar  # noqa: E402
from timetable.solver.alns.itc2007.config import ParametrosALNS  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pasta', type=Path, required=True)
    ap.add_argument('--instancia', type=Path, required=True)
    ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--run-id', required=True)
    nomes = ('destroy_fracao_max', 'destroy_kappa', 'regret_k', 'ruido',
             'selecao_reativa_delta', 'temperatura_inicial', 'temperatura_minima',
             'penalidade_nao_alocada')
    for nome in nomes:
        ap.add_argument('--' + nome.replace('_', '-'), type=float, required=True)
    args = ap.parse_args()
    m = json.loads((args.pasta / 'manifesto.json').read_bytes())
    nome = args.instancia.stem
    if nome not in m['protocolo']['treino']:
        raise ValueError('Target irace não pode consultar validação ou avaliação final')
    if m['protocolo'].get('criterio_parada') != 'tempo':
        raise ValueError('Protocolo histórico ITC: use a revisão da coleta')
    params = ParametrosALNS(**m['parametros_base'])
    valores = {nome: getattr(args, nome) for nome in nomes}
    valores['regret_k'] = int(valores['regret_k'])
    params = replace(params, **valores)
    registro = executar(
        args.instancia, args.pasta / 'iniciais.json', seed=args.seed,
        seed_construcao=m['protocolo']['seed_construcao'], parametros=params,
        codigo=m['codigo'], destino=args.pasta / 'resultados', run_id=args.run_id,
        protocolo={'etapa': 'sintonia', 'protocolo_sha256': m['protocolo_sha256']},
        tempo_total_s=params.tempo_max_s)
    if not registro['orcamento']['orcamento_completo']:
        raise RuntimeError('Avaliação truncada não pode ser pontuada como execução completa')
    print(custo_irace(registro))


if __name__ == '__main__':
    main()
