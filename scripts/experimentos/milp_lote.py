"""MILP UFES em lote: CPLEX, HiGHS e GLPK no mesmo modelo, em processos sequenciais.

Cada execução grava o registro canônico na coleção da área. ``--excel`` exporta as
soluções e ``comparacao_solvers.xlsx``; por padrão ficam só registros e metadados.

Referência das aulas fixas (professor e horário congelados): inicial de produção quando
compatível com a instância; senão, uma inicial construída aqui com semente 42 em
``.tmp/testes/ufes/milp/referencias_lote/<instância>``, reaproveitada nas execuções seguintes
e não citável. ``--preservar`` exige referências citáveis e código commitado.

O resultado exato é referência (ótimo, limite inferior e gap), não concorrente do ALNS. Tempos
só são comparáveis na mesma máquina, com o mesmo número de threads e o mesmo limite.

Exemplos, na raiz, com a .venv:
    python scripts/experimentos/milp_lote.py --tempo-max-s 1800
    python scripts/experimentos/milp_lote.py --solvers highs --instancias VIX_20232 VIX_20241
    python scripts/experimentos/milp_lote.py --seeds 7 11 19 23 29 --tempo-max-s 3600
"""

import argparse
import json
import os
import platform
import subprocess
import sys
import time
import tomllib
from dataclasses import asdict, replace
from itertools import combinations
from pathlib import Path
from statistics import median

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.armazenamento import (  # noqa: E402
    area_preservada,
    area_teste,
    caminho_teste,
)
from timetable.experiments.catalogo import registrar_tarefa, resolver_campanha  # noqa: E402
from timetable.experiments.cplex import SOLVERS, executar, metricas_milp  # noqa: E402
from timetable.experiments.cplex_cli import ambiente_solver, carregar_config  # noqa: E402
from timetable.experiments.persistencia import (  # noqa: E402
    escrever_atomico,
    serializar_json,
    sha256_bytes,
)
from timetable.experiments.registros import ler_registro  # noqa: E402
from timetable.experiments.revisoes import codigo_em_execucao, raiz_dados, relancar  # noqa: E402

PRODUCAO = 'outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos'
REFERENCIAS_LOTE = '.tmp/testes/ufes/milp/referencias_lote'
SEED_REFERENCIA = 42
COMPONENTES = ('estabilidade_sala', 'estabilidade_horario', 'janelas_professor',
               'compactacao_curriculo', 'optativas_turno', 'sobrecarga_professor')


def caminho_instancia(nome: str) -> Path:
    return RAIZ / 'data/instances/ufes' / f'{nome}.txt'


def referencia_compativel(path: Path, instancia: Path) -> bool:
    if not path.is_file() or not (path.parent.parent / 'manifesto.json').is_file():
        return False
    dados = json.loads(path.read_bytes())
    return (dados.get('instancia_sha256') == sha256_bytes(instancia.read_bytes())
            and dados.get('seed_construcao') == SEED_REFERENCIA)


def construir_referencia(nome: str) -> Path:
    """Inicial determinística, com manifesto próprio por instância (nunca reescrito)."""
    from timetable.experiments.config_io import carregar_config_experimento
    from timetable.experiments.construcao import CONSTRUTIVOS, preparar_construtivos
    from timetable.experiments.iniciais import registrar_manifesto
    from timetable.problems.ufes.contexto import montar_contexto

    base = raiz_dados() / REFERENCIAS_LOTE / nome
    destino = base / nome / 'melhor.json'
    instancia = caminho_instancia(nome)
    if destino.exists():
        if referencia_compativel(destino, instancia):
            return destino
        raise SystemExit(f'Referência construída de {nome} não corresponde mais à instância; '
                         f'mova {base} para to_delete/ e rode de novo.')
    config = carregar_config_experimento(RAIZ / 'config/ufes/experimento.toml')
    nomes = [n for n in CONSTRUTIVOS if config['construtivos'][n]]
    destino.parent.mkdir(parents=True, exist_ok=True)
    print(f'{nome}: construindo referência de fixas (semente {SEED_REFERENCIA})', flush=True)
    preparar_construtivos(montar_contexto(instancia), instancia, destino,
                          seed=SEED_REFERENCIA, construtivos=nomes)
    registrar_manifesto(base)
    return destino


def preparar_referencias(nomes: list[str], dir_referencias: Path,
                         preservar: bool) -> dict[str, dict]:
    refs = {}
    for nome in nomes:
        candidato = dir_referencias / nome / 'melhor.json'
        if referencia_compativel(candidato, caminho_instancia(nome)):
            origem = ('producao' if dir_referencias.resolve()
                      == (raiz_dados() / PRODUCAO).resolve() else 'fornecida')
            refs[nome] = {'arquivo': candidato, 'origem': origem}
        elif preservar:
            raise SystemExit(f'{nome}: sem referência citável em {dir_referencias}. Rode a '
                             'construção preservada e informe --dir-referencias.')
        else:
            refs[nome] = {'arquivo': construir_referencia(nome),
                          'origem': 'construida_lote_seed42'}
        refs[nome]['sha256'] = sha256_bytes(refs[nome]['arquivo'].read_bytes())
    return refs


def worker(valores: list[str]) -> None:
    instancia, referencia, destino, solver, tempo, seed, threads, inicio_mip = valores
    destino_path = Path(destino)
    protocolo = json.loads((destino_path.parent / 'manifesto.json').read_bytes())
    parametros, _ = carregar_config(RAIZ / 'config/ufes/milp.toml')
    parametros = replace(parametros, tempo_max_s=float(tempo), seed=int(seed),
                         threads=int(threads))
    parametros.validar()
    codigo = (codigo_em_execucao(RAIZ) if os.environ.get('TIMETABLE_CODIGO_JSON')
              else {'tipo': 'checkout_descartavel', 'raiz': str(RAIZ)})
    nome = Path(instancia).stem
    executar(Path(instancia), parametros=parametros, codigo=codigo, destino=destino_path,
             run_id=f'{solver}_seed{seed}', referencia=Path(referencia),
             seed_referencia=SEED_REFERENCIA, solver=solver,
             inicio_mip=None if inicio_mip == '-' else Path(inicio_mip),
             protocolo={'tipo': 'lote_milp', 'solver': solver, 'instancia': nome,
                        'referencia': protocolo['referencias'][nome],
                        **{k: protocolo[k] for k in ('solvers', 'seeds', 'tempo_max_s',
                                                     'threads', 'ordem', 'codigo', 'papel')}})


def linha_execucao(r: dict, nome: str, seed: int, referencia: str, excel: str | None) -> dict:
    av = r['depois']['avaliacao'] if r['depois'] else {}
    return {'instancia': nome, 'seed': seed, **metricas_milp(r),
            'tempo_total_s': r['tempos_s'].get('total_sem_persistencia'),
            **{f'ocorrencias_{c}': av.get('soft_penalidades', {}).get(c) for c in COMPONENTES},
            'referencia_fixas': referencia, 'excel': excel, 'erro': None}


def pareamento(linhas: list[dict]) -> list[dict]:
    """Comparações par a par por instância e repetição, incluindo certificados divergentes."""
    grupos: dict[tuple, dict[str, dict]] = {}
    for linha in linhas:
        grupos.setdefault((linha['instancia'], linha['seed']), {})[linha['solver']] = linha
    saida = []
    for (nome, seed), por_solver in sorted(grupos.items()):
        for sa, sb in combinations(sorted(por_solver), 2):
            a, b = por_solver[sa], por_solver[sb]
            fos = [x['fo'] for x in (a, b) if x.get('fo') is not None]
            lbs = [x['limite_inferior'] for x in (a, b) if x.get('limite_inferior') is not None]
            ub, lb = (min(fos) if fos else None), (max(lbs) if lbs else None)
            ambos = bool(a.get('otimo_comprovado') and b.get('otimo_comprovado'))
            mesma = (abs(a['fo'] - b['fo']) <= 1e-6
                     if a.get('fo') is not None and b.get('fo') is not None else None)
            ta, tb = a.get('tempo_solver_s'), b.get('tempo_solver_s')
            saida.append({
                'instancia': nome, 'seed': seed, 'solver_a': sa, 'solver_b': sb,
                'status_a': a.get('status'), 'status_b': b.get('status'),
                'fo_a': a.get('fo'), 'fo_b': b.get('fo'), 'mesma_fo': mesma,
                'lb_a': a.get('limite_inferior'), 'lb_b': b.get('limite_inferior'),
                'melhor_fo': ub, 'melhor_lb': lb,
                'gap_combinado': max(0., ub - lb) / (1e-10 + abs(ub))
                if ub is not None and lb is not None else None,
                'tempo_a_s': ta, 'tempo_b_s': tb, 'razao_tempo_b_a': tb / ta if ta and tb else None,
                'nos_a': a.get('nos_processados'), 'nos_b': b.get('nos_processados'),
                'ambos_provaram': ambos,
                'alerta': ('DIVERGÊNCIA: certificados ou limites incompatíveis'
                           if ambos and not mesma or ub is not None and lb is not None
                           and lb > ub + 1e-4 else None)})
    return saida


def resumo_instancias(linhas: list[dict]) -> list[dict]:
    grupos: dict[tuple, list[dict]] = {}
    for linha in linhas:
        grupos.setdefault((linha['instancia'], linha['solver']), []).append(linha)
    saida = []
    for (nome, solver), itens in sorted(grupos.items()):
        tempos = [x['tempo_solver_s'] for x in itens if x.get('tempo_solver_s') is not None]
        fos = [x['fo'] for x in itens if x.get('fo') is not None]
        gaps = [x['gap_relativo'] for x in itens if x.get('gap_relativo') is not None]
        saida.append({'instancia': nome, 'solver': solver, 'execucoes': len(itens),
                      'otimos_comprovados': sum(bool(x.get('otimo_comprovado')) for x in itens),
                      'melhor_fo': min(fos) if fos else None,
                      'pior_fo': max(fos) if fos else None,
                      'mediana_gap_relativo': median(gaps) if gaps else None,
                      'mediana_tempo_solver_s': median(tempos) if tempos else None,
                      'pior_tempo_solver_s': max(tempos) if tempos else None,
                      'melhor_tempo_solver_s': min(tempos) if tempos else None})
    return saida


def escrever_comparacao(path: Path, linhas: list[dict], falhas: list[dict],
                        protocolo: dict) -> None:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    cabecalho = PatternFill(fill_type='solid', fgColor='FFD6E4F0')
    formatos = {'gap': '0.00%', 'tempo': '0.00', 'razao': '0.00'}

    def aba(wb, titulo: str, registros: list[dict]) -> None:
        ws = wb.create_sheet(titulo)
        if not registros:
            ws.cell(row=1, column=1, value='Sem registros')
            return
        colunas = list(registros[0])
        for j, nome in enumerate(colunas, start=1):
            c = ws.cell(row=1, column=j, value=nome)
            c.font, c.fill = Font(bold=True), cabecalho
            c.alignment = Alignment(wrap_text=True, vertical='top')
            ws.column_dimensions[get_column_letter(j)].width = max(12, min(40, len(nome) + 2))
        for i, reg in enumerate(registros, start=2):
            for j, nome in enumerate(colunas, start=1):
                valor = reg.get(nome)
                if isinstance(valor, bool):
                    valor = 'sim' if valor else 'não'
                elif isinstance(valor, (dict, list)):
                    valor = json.dumps(valor, ensure_ascii=False)
                elif isinstance(valor, float):
                    valor = round(valor, 6)
                c = ws.cell(row=i, column=j, value=valor)
                chave = next((k for k in formatos if k in nome), None)
                if chave and isinstance(valor, (int, float)):
                    c.number_format = formatos[chave]
        ws.freeze_panes = 'C2'
        ws.auto_filter.ref = ws.dimensions

    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    aba(wb, 'Execuções', linhas)
    aba(wb, 'Pareamento', pareamento(linhas))
    aba(wb, 'Resumo por instância', resumo_instancias(linhas))
    ws = wb.create_sheet('Protocolo')
    ws.column_dimensions['A'].width, ws.column_dimensions['B'].width = 28, 100
    notas = {
        'observacao': 'Mesmo modelo (ufes_milp_v1) para todos os solvers; FO e penalidades vêm '
                      'do avaliador canônico. Tempo do solver exclui montagem e validação.',
        'gap_relativo': '(FO - limite inferior) / |FO|, mesma definição do CPLEX.',
        'gap_combinado': 'Melhor FO e melhor limite inferior do par.',
    }
    for i, (chave, valor) in enumerate({**notas, **protocolo}.items(), start=1):
        ws.cell(row=i, column=1, value=chave).font = Font(bold=True)
        c = ws.cell(row=i, column=2, value=valor if isinstance(valor, (str, int, float))
                    else json.dumps(valor, ensure_ascii=False))
        c.alignment = Alignment(wrap_text=True, vertical='top')
    if falhas:
        aba(wb, 'Falhas', falhas)
    wb.save(path)


def main() -> None:
    """Executa solvers MILP sequencialmente e organiza os registros e exportações solicitados."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--solvers', nargs='+', choices=SOLVERS, default=list(SOLVERS))
    ap.add_argument('--papel', choices=('referencia', 'comparacao_solvers'),
                    default='comparacao_solvers')
    ap.add_argument('--instancias', nargs='+',
                    help='Nomes em data/instances/ufes (sem extensão); padrão: quatro de treino.')
    ap.add_argument('--tempo-max-s', type=float, default=1800.)
    ap.add_argument('--seeds', type=int, nargs='+', default=[7])
    ap.add_argument('--threads', type=int, default=1)
    ap.add_argument('--excel', action='store_true', help='Exportar soluções e comparação Excel.')
    ap.add_argument('--dir-referencias', type=Path,
                    help='Iniciais citáveis com manifesto; padrão: iniciais de produção.')
    ap.add_argument('--dir-inicios-mip', type=Path,
                    help='Mesma origem de início MIP para todos; indisponível no GLPK.')
    ap.add_argument('--preservar', metavar='NOME',
                    help='Campanha preservada em outputs/ufes/milp/campanhas (código commitado).')
    ap.add_argument('--_worker', nargs=8, help=argparse.SUPPRESS)
    args = ap.parse_args()
    if platform.python_version() != '3.11.9' or os.environ.get('PYTHONHASHSEED') != '0':
        ap.error('Use Python 3.11.9 e PYTHONHASHSEED=0')
    if args._worker:
        worker(args._worker)
        return
    retorno = relancar(RAIZ, ['scripts/experimentos/milp_lote.py', *sys.argv[1:]],
                       preservar=bool(args.preservar))
    if retorno is not None:
        if retorno:
            raise SystemExit(retorno)
        return
    nomes = args.instancias or tomllib.loads(
        (RAIZ / 'config/ufes/protocolo.toml').read_text(encoding='utf-8'))['treino']
    solvers = list(dict.fromkeys(args.solvers))
    if len(set(args.seeds)) != len(args.seeds) or len(set(nomes)) != len(nomes):
        ap.error('Sementes e instâncias não podem se repetir')
    if any(not caminho_instancia(n).is_file() for n in nomes):
        ap.error('Instância inexistente em data/instances/ufes: '
                 + ', '.join(n for n in nomes if not caminho_instancia(n).is_file()))
    parametros, _ = carregar_config(RAIZ / 'config/ufes/milp.toml')
    parametros = replace(parametros, tempo_max_s=args.tempo_max_s, threads=args.threads)
    if 'glpk' in solvers:
        from timetable.solver.cplex.ufes.glpk import validar_parametros
        validar_parametros(parametros, args.dir_inicios_mip)
    inicios = {n: args.dir_inicios_mip / n / 'melhor.json' for n in nomes} \
        if args.dir_inicios_mip else {}
    if any(not p.is_file() for p in inicios.values()):
        ap.error('Início MIP ausente em --dir-inicios-mip')
    for seed in args.seeds:
        replace(parametros, tempo_max_s=args.tempo_max_s, seed=seed,
                threads=args.threads).validar()
    ambientes = {}
    for solver in solvers:
        try:
            ambientes[solver] = ambiente_solver(solver)
        except RuntimeError as exc:
            ap.error(f'{solver} indisponível: {exc}. Rode com --solvers '
                     + ' '.join(s for s in solvers if s != solver))
    refs = preparar_referencias(nomes, args.dir_referencias or raiz_dados() / PRODUCAO,
                                bool(args.preservar))
    codigo = (codigo_em_execucao(RAIZ) if args.preservar else
              {'tipo': 'checkout_descartavel', 'raiz': str(RAIZ)})
    protocolo = {
        'tipo': 'lote_milp', 'formulacao': 'ufes_milp_v1', 'solvers': solvers,
        'papel': args.papel, 'variante': 'com_inicio_mip' if inicios else 'sem_inicio_mip',
        'seeds': args.seeds, 'tempo_max_s': args.tempo_max_s, 'threads': args.threads,
        'ordem': 'por instância e semente; posição inicial dos solvers rotacionada',
        'parametros': asdict(parametros), 'codigo': codigo, 'ambientes': ambientes,
        'inicios_mip': {n: sha256_bytes(p.read_bytes()) for n, p in inicios.items()},
        'instancias': {n: sha256_bytes(caminho_instancia(n).read_bytes()) for n in nomes},
        'referencias': {n: {'origem': r['origem'], 'sha256': r['sha256'],
                            'arquivo': r['arquivo'].resolve().relative_to(
                                raiz_dados().resolve()).as_posix()}
                        for n, r in refs.items()},
        'conclusao_competitiva': False}
    tarefas = [{'id': f'{n}_{s}_seed{seed}', 'instancia': n, 'solver': s, 'seed_solver': seed}
               for n in nomes for seed in args.seeds for s in solvers]
    area = (area_preservada(raiz_dados(), args.preservar, problema='ufes', algoritmo='milp',
                           finalidade='desempenho', tarefas=tarefas) if args.preservar
            else area_teste(raiz_dados(), 'milp_lote', problema='ufes', algoritmo='milp',
                            finalidade='desempenho'))
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    linhas: list[dict] = []
    falhas: list[dict] = []
    with area as pasta:
        escrever_atomico(pasta / 'manifesto.json', serializar_json(protocolo))
        destino = pasta / 'resultados'
        cplex_bloqueado = False
        for nome in nomes:
            for i, seed in enumerate(args.seeds):
                deslocamento = i % len(solvers)
                ordem = solvers[deslocamento:] + solvers[:deslocamento]
                for solver in ordem:
                    tarefa = f'{nome}_{solver}_seed{seed}'
                    if solver == 'cplex' and cplex_bloqueado:
                        falhas.append({'tarefa': tarefa, 'erro': 'limite de licença CPLEX'})
                        continue
                    inicio = time.perf_counter()
                    print(f'{tarefa}: iniciando (limite {args.tempo_max_s:g} s)', flush=True)
                    try:
                        proc = subprocess.run(
                            [sys.executable, str(Path(__file__).resolve()), '--_worker',
                             str(caminho_instancia(nome)), str(refs[nome]['arquivo']),
                             str(destino), solver, str(args.tempo_max_s), str(seed),
                             str(args.threads), str(inicios[nome]) if nome in inicios else '-'],
                            cwd=RAIZ, env=env, capture_output=True, text=True,
                            encoding='utf-8', timeout=600 + 3 * args.tempo_max_s)
                        erro = (proc.stderr.strip().splitlines() or ['sem mensagem'])[-1] \
                            if proc.returncode else None
                    except subprocess.TimeoutExpired:
                        erro = 'processo excedeu o teto externo de tempo'
                    if erro:
                        print(f'{tarefa}: FALHOU ({erro})', flush=True)
                        falhas.append({'tarefa': tarefa, 'erro': erro,
                                       'duracao_s': time.perf_counter() - inicio})
                        if args.preservar:
                            registrar_tarefa(pasta, tarefa, estado='falhou', valido=False,
                                             motivo=erro)
                        continue
                    r = ler_registro(destino / nome / f'{solver}_seed{seed}.json',
                                     detalhar=True)
                    excel = None
                    if args.excel and r['depois'] is not None:
                        from timetable.visualization.resultado_excel import (
                            exportar_resultado_excel,
                        )
                        pasta_excel = pasta / 'excel' / (f'seed{seed}' if len(args.seeds) > 1
                                                         else '')
                        excel = exportar_resultado_excel(r, pasta_excel).name
                    linhas.append(linha_execucao(r, nome, seed, refs[nome]['origem'], excel))
                    cplex_bloqueado |= r['status'] == 'limite_licenca'
                    if args.preservar:
                        registrar_tarefa(
                            pasta, tarefa, estado=r['execucao_status'],
                            valido=r['orcamento']['orcamento_completo'],
                            factivel=r['depois'] is not None,
                            fo=r['depois']['avaliacao']['objetivo'] if r['depois'] else None)
                    m = r['milp']
                    print(f"{tarefa}: {r['status']}; FO="
                          f"{r['depois']['avaliacao']['objetivo'] if r['depois'] else None}; "
                          f"LB={m['limite_inferior']}; gap={m['gap_relativo']}; "
                          f"solver {m.get('tempo_solver_s') or 0:.1f} s", flush=True)
        if falhas:
            escrever_atomico(pasta / 'falhas.json', serializar_json(falhas))
        if args.excel:
            escrever_comparacao(pasta / 'comparacao_solvers.xlsx', linhas, falhas, protocolo)
    final = (resolver_campanha(raiz_dados(), args.preservar, problema='ufes', algoritmo='milp',
                               finalidade='desempenho') if args.preservar
             else caminho_teste(raiz_dados(), 'milp_lote', problema='ufes', algoritmo='milp',
                                finalidade='desempenho') / 'atual')
    print(f'Saída: {final}')
    if args.excel:
        print(f"Comparação: {final / 'comparacao_solvers.xlsx'}")
        print(f"Excel por execução: {final / 'excel'}")
    if falhas:
        print(f'{len(falhas)} execução(ões) com falha; ver falhas.json.', flush=True)


if __name__ == '__main__':
    main()
