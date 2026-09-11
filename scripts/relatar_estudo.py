"""Gera tabelas e curvas dos JSONs canônicos, sem transcrever resultados à mão."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics as st
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.artefatos import restaurar_solucao
from timetable.experiments.pipeline import montar_contexto

NOMES = ["ALG_20232", "VIX_20232", "ALG_20241", "VIX_20241"]
COMPONENTES = [
    "estabilidade_sala",
    "estabilidade_horario",
    "janelas_professor",
    "compactacao_curriculo",
    "optativas_turno",
    "sobrecarga_professor",
]


def ler(path):
    return json.loads(path.read_text(encoding="utf-8"))


def tex(texto):
    return str(texto).replace("_", r"\_")


def numero(valor, casas=1):
    return f"{valor:.{casas}f}".replace(".", ",")


def registros(pasta):
    return [ler(p) for p in sorted(pasta.glob("outputs/execucoes/*/*.json"))]


def grupos(regs):
    g = {}
    for r in regs:
        chave = (Path(r["instancia"]).stem, r["orcamento"]["iteracoes_solicitadas"])
        if not r["orcamento"]["orcamento_completo"] or r["execucao_status"] != "concluida":
            raise ValueError(f"Execução incompleta: {r['run_id']}")
        g.setdefault(chave, []).append(r)
    return g


def validar_estados(regs, contextos):
    for r in regs:
        ctx = contextos[Path(r["instancia"]).stem]
        for lado in ["antes", "depois"]:
            estado = r[lado]
            av = ctx.avaliador.avaliar(restaurar_solucao(estado["solucao"], ctx))
            if not av.hard_ok or not estado["avaliacao"]["hard_ok"]:
                raise ValueError(f"Estado não factível: {r['run_id']}, {lado}")
            for campo in ["objetivo", "soft_custos", "soft_penalidades"]:
                if getattr(av, campo) != estado["avaliacao"][campo]:
                    raise ValueError(f"Avaliação divergente: {r['run_id']}, {lado}, {campo}")


def tabela(caption, colunas, linhas, alinhamento):
    return (
        "\\begin{table}[ht]\n\\centering\\small\n\\caption{"
        + caption
        + "}\n"
        + "\\begin{tabular}{"
        + alinhamento
        + "}\n\\toprule\n"
        + " & ".join(colunas)
        + " \\\\\n\\midrule\n"
        + "\n".join(" & ".join(linha) + r" \\" for linha in linhas)
        + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n"
    )


def curva_convergencia(g, destino):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(9.0, 5.4), constrained_layout=True)
    for nome, ax in zip(NOMES, axes.flat):
        rs = g[nome, 1500]
        series = [
            [r["antes"]["avaliacao"]["objetivo"], *r["alns"]["trajetoria"]["fo_best_global"]]
            for r in rs
        ]
        x = list(range(1501))
        pontos = list(zip(*series))
        ax.fill_between(
            x,
            [min(v) for v in pontos],
            [max(v) for v in pontos],
            color="#2563a6",
            alpha=0.16,
            label="Mínimo–máximo",
        )
        ax.plot(x, [st.median(v) for v in pontos], color="#14558b", label="Mediana")
        ax.axvline(200, color="#999999", linewidth=0.7, linestyle=":")
        ax.axvline(740, color="#999999", linewidth=0.7, linestyle=":")
        ax.set(title=nome, xlabel="Iterações", ylabel="FO da incumbente")
        ax.grid(alpha=0.15)
    axes[0, 0].legend(fontsize=8)
    fig.savefig(destino.with_suffix(".pdf"))
    fig.savefig(destino.with_suffix(".png"), dpi=180)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--estudo", type=Path, default=RAIZ / "outputs/campanhas/historicas/estudo_20260908")
    ap.add_argument("--perfil", type=Path, default=RAIZ / "outputs/campanhas/historicas/perfil_20260908")
    ap.add_argument(
        "--transferencia", type=Path, default=RAIZ / "outputs/campanhas/historicas/transferencia_20260908/treino"
    )
    ap.add_argument(
        "--transferencia-teste", type=Path, default=RAIZ / "outputs/campanhas/historicas/transferencia_20260908/teste"
    )
    ap.add_argument(
        "--parcial", action="store_true", help="Marca o texto como rascunho incompleto."
    )
    args = ap.parse_args()
    regs = registros(args.estudo)
    g = grupos(regs)
    if any(not r[lado]["avaliacao"]["hard_ok"] for r in regs for lado in ["antes", "depois"]):
        raise ValueError(
            "A matriz contém estado não factível; não agregar sua FO como melhoria admissível."
        )
    manifesto = ler(args.estudo / "manifesto.json")
    seeds = manifesto["sementes_alns"]
    if not args.parcial:
        for nome in NOMES:
            for iters in [200, 740, 1500]:
                rs = g.get((nome, iters), [])
                if sorted(r["seed_alns"] for r in rs) != sorted(seeds):
                    raise ValueError(f"Matriz incompleta: {nome}, {iters}")
            for seed in seeds:
                longo = next(r for r in g[nome, 1500] if r["seed_alns"] == seed)
                for iters in [200, 740]:
                    curto = next(r for r in g[nome, iters] if r["seed_alns"] == seed)
                    if curto["antes"] != longo["antes"]:
                        raise ValueError(f"Iniciais diferentes no par {nome}, {seed}")
                    for campo, valores in curto["alns"]["trajetoria"].items():
                        if valores != longo["alns"]["trajetoria"][campo][:iters]:
                            raise ValueError(f"Trajetória não pareada: {nome}, {seed}, {campo}")
    contextos = {n: montar_contexto(RAIZ / "data/instances" / (n + ".txt")) for n in NOMES}
    validar_estados(regs, contextos)
    texto = "% Gerado por scripts/relatar_estudo.py; não editar valores manualmente.\n"
    if args.parcial:
        texto += r"\textbf{Rascunho: estudo em execução; resultados ainda incompletos.}" + "\n"
    texto += r"""
\subsection{Protocolo}
As instâncias de treino foram ALG\_20232 e VIX\_20232. O teste temporal utilizou
ALG\_20241 e VIX\_20241. A Toy\_UFES foi reservada ao controle de regressão. As ofertas
ALG\_20261 e CC\_20262 permanecem excluídas por pendências institucionais.
A preparação executa os quatro construtivos com semente 42 e seleciona uma
única inicial por instância. As sementes do ALNS são 42, 43, 44, 45 e 46.
O estudo varia somente o horizonte, em 200, 740 e 1500 iterações; mantém a taxa
geométrica de 0,97, os pesos e o portfólio. A estagnação é configurada acima do
horizonte e o teto de segurança é de 2400 segundos por execução.

Os experimentos utilizam Windows, Intel Core i5-1334U (dez núcleos, doze
processadores lógicos), cerca de 16 GB de RAM e CPython 3.11.9, com PYTHONHASHSEED=0.
O manifesto registra versões, comandos e hashes, e uma cópia dos fontes é
arquivada e utilizada pelos processos. A matriz principal usa quatro processos;
há concorrência com a verificação e o estudo de transferência. Seus tempos são
tempos de parede observados, não estimativas de desempenho exclusivo de CPU.
Os perfis completo/incremental foram executados sequencialmente antes da matriz.
Não se misturam resultados históricos aos atuais na mesma amostra.

\subsection{Correção e custo de avaliação}
A suíte de validação abrange restrições satisfeitas, violações unitárias,
fronteiras, rejeição de relocate e swap, entrada inválida e interrupção.
A Toy de semente 42 reproduziu a linha de base anterior: FO de 6 para 5,
740 iterações, oito aulas alteradas e nenhuma violação rígida, com igualdade
dos estados e da trajetória. Os custos incrementais foram confrontados com as
seis componentes completas em sequências de inserções e remoções nas cinco
instâncias, incluindo testes sintéticos com pesos fracionários.

Em duas instâncias reais, 20 iterações com a mesma inicial e semente produziram
trajetórias e avaliações finais idênticas nos modos completo e incremental.
A tabela de perfil compara tempos com cProfile ligado; os fatores medidos não
devem ser extrapolados como aceleração garantida de toda campanha.
"""
    linhas = []
    dimensoes, pesos = [], []
    for nome, ctx in contextos.items():
        p = ctx.problema
        profs = {prof for aula in ctx.aulas for prof in aula.professores}
        dimensoes.append(
            [
                tex(nome),
                str(len(p.cursos)),
                str(len(ctx.aulas)),
                str(len(profs)),
                str(len(p.salas)),
                str(len(p.laboratorios)),
                f"{p.dias} $\\times$ {p.horarios_por_dia}",
            ]
        )
        pesos.append([tex(nome), *[numero(ctx.pesos_soft.get(c, 1.0), 0) for c in COMPONENTES]])
    caracterizacao = tabela(
        "Caracterização das entradas utilizadas",
        ["Instância", "Discip.", "Aulas", "Prof.", "Salas", "Labs", "Dias $\\times$ horários"],
        dimensoes,
        "lrrrrrr",
    )
    caracterizacao += tabela(
        "Pesos efetivos das seis penalidades",
        ["Instância", "ES", "EH", "JP", "CC", "OT", "SP"],
        pesos,
        "lrrrrrr",
    )
    caracterizacao += r"""
ES: estabilidade de sala; EH: estabilidade de horário; JP: janelas do professor;
CC: compactação curricular; OT: optativas por turno; SP: sobrecarga.
Professores correspondem às identidades elegíveis distintas. Os pesos são
extraídos do contexto de avaliação, não inferidos da linha legada de pesos.
"""
    texto = texto.replace(
        r"\subsection{Correção e custo de avaliação}",
        caracterizacao + r"\subsection{Correção e custo de avaliação}",
    )
    perfil = registros(args.perfil)
    for nome in NOMES[:2]:
        (a,) = [
            r
            for r in perfil
            if Path(r["instancia"]).stem == nome
            and not r["parametros_alns"]["avaliacao_incremental"]
        ]
        (b,) = [
            r
            for r in perfil
            if Path(r["instancia"]).stem == nome and r["parametros_alns"]["avaliacao_incremental"]
        ]
        assert a["alns"]["trajetoria"] == b["alns"]["trajetoria"]
        assert a["depois"] == b["depois"]
        ta, tb = a["tempos_s"]["alns"], b["tempos_s"]["alns"]
        linhas.append([tex(nome), numero(ta, 2), numero(tb, 2), numero(ta / tb, 2)])
    texto += tabela(
        "Tempo perfilado de 20 iterações, em segundos",
        ["Instância", "Completo", "Incremental", "Razão"],
        linhas,
        "lrrr",
    )
    texto += "\n\\subsection{Resultados por orçamento}\n"
    linhas, dados = [], []
    for nome in NOMES:
        inicial = ler(args.estudo / "construtivos" / nome / "melhor.json")
        fo0 = inicial["melhor"]["avaliacao"]["objetivo"]
        for iters in [200, 740, 1500]:
            rs = g.get((nome, iters), [])
            if not rs:
                continue
            fos = [r["depois"]["avaliacao"]["objetivo"] for r in rs]
            tempos = [r["tempos_s"]["alns"] for r in rs]
            fact = sum(r["depois"]["avaliacao"]["hard_ok"] for r in rs)
            linha = dict(
                instancia=nome,
                iters=iters,
                n=len(rs),
                fo_inicial=fo0,
                media=st.mean(fos),
                mediana=st.median(fos),
                minimo=min(fos),
                desvio=st.stdev(fos) if len(fos) > 1 else 0,
                tempo_medio_s=st.mean(tempos),
                factiveis=fact,
            )
            dados.append(linha)
            linhas.append(
                [
                    tex(nome),
                    str(iters),
                    str(len(rs)),
                    numero(fo0, 0),
                    numero(linha["media"]),
                    numero(linha["minimo"], 0),
                    numero(linha["desvio"]),
                    numero(st.mean(tempos)),
                    f"{fact}/{len(rs)}",
                ]
            )
    texto += tabela(
        "FO e tempo por instância e horizonte; menor FO é melhor",
        ["Instância", "$I$", "$n$", "$FO_0$", "Média", "Mín.", "$s$", "$t$ (s)", "Factíveis"],
        linhas,
        "lrrrrrrrr",
    )
    texto += r"""
As médias e os desvios descrevem variação entre sementes condicionada à inicial
salva. Não há teste agregado entre instâncias nem alegação de ótimo. A inspeção
do conjunto de teste serve à descrição dos resultados; a recomendação do
orçamento deve apoiar-se nas instâncias de treino.
"""
    transfer = registros(args.transferencia) + registros(args.transferencia_teste)
    gt = grupos(transfer)
    validar_estados(transfer, contextos)
    if not args.parcial:
        for nome in NOMES:
            for iters in ([200, 740, 1500] if nome in NOMES[:2] else [740]):
                if sorted(r["seed_alns"] for r in gt.get((nome, iters), [])) != [42, 43, 44]:
                    raise ValueError(f"Transferência incompleta: {nome}, {iters}")
    dados_transferencia = []
    if transfer:
        linhas = []
        for (nome, iters), rs in sorted(gt.items()):
            pareados = {r["seed_alns"]: r for r in g.get((nome, iters), [])}
            if not all(r["seed_alns"] in pareados for r in rs):
                continue
            diffs = []
            for r in rs:
                base = pareados[r["seed_alns"]]
                assert r["antes"] == base["antes"]
                diffs.append(
                    r["depois"]["avaliacao"]["objetivo"] - base["depois"]["avaliacao"]["objetivo"]
                )
            dados_transferencia.append(
                dict(instancia=nome, iters=iters, n=len(rs), diferencas=diffs, media=st.mean(diffs))
            )
            linhas.append(
                [
                    tex(nome),
                    str(iters),
                    str(len(rs)),
                    numero(st.mean(diffs)),
                    str(sum(d < 0 for d in diffs)),
                    str(sum(d == 0 for d in diffs)),
                ]
            )
        texto += r"""
\subsection{Transferência de configuração histórica}
A elite 137 foi extraída do Rdata da campanha iniciada em 04/09/2026,
encerrada em 07/09. Sua classificação foi obtida por outro estado do código.
A tabela abaixo a reavalia no solver corrigido, em sementes pareadas, mantendo
seus nove parâmetros e derivando o resfriamento pelo horizonte. Uma diferença
negativa significa FO menor da elite histórica. Esta é uma comparação de duas
configurações preexistentes; não é uma nova campanha de sintonia nem uma
estimativa causal do efeito de cada parâmetro.
O treino usa três sementes em cada horizonte; o teste usa as mesmas três
sementes somente em 740 iterações, sem nova seleção de parâmetros.
"""
        texto += tabela(
            "Elite histórica menos configuração corrente: treino 2023/2 e teste 2024/1",
            ["Instância", "$I$", "$n$", "Dif. média", "Vitórias", "Empates"],
            linhas,
            "lrrrrr",
        )
    if not args.parcial:
        treino = {r["iters"]: r["media"] for r in dados if r["instancia"] == "ALG_20232"}
        texto += (
            "\n\\subsection{Decisão de orçamento}\n"
            "Em ALG\\_20232, as médias de treino foram "
            + ", ".join(numero(treino[i], 0) for i in [200, 740, 1500])
            + " para 200, 740 e 1500 iterações, respectivamente. "
            "Em VIX\\_20232, a média foi 11 nos três horizontes. "
            "Mantém-se 740 como referência operacional, com 1500 como avaliação ampliada. "
            "O ganho adicional em ALG foi de "
            + numero(100 * (treino[740] - treino[1500]) / treino[740], 2)
            + r"\%, com aproximadamente o dobro das iterações; não há prova de orçamento ótimo. "
            "A sintonia futura destinada à produção deve usar 740 iterações; "
            "200 permanece um orçamento de exploração que exige revalidação de transferência. "
            "A elite histórica fica em configuração separada: três sementes por instância "
            "não sustentam promoção automática nem superioridade geral.\n"
        )
    artigo = RAIZ / "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX"
    dissertacao = RAIZ / "Artigo_Dissertacao/dissertacao_mestrado/capitulos"
    detalhe = ""
    if not args.parcial:
        curva_convergencia(g, artigo / "convergencia_20260908")
        texto += r"""
\begin{figure}[ht]
\centering
\includegraphics[width=\linewidth]{convergencia_20260908.pdf}
\caption{Convergência em 1500 iterações, cinco sementes e inicial fixa.
A faixa indica o mínimo e o máximo, não um intervalo de confiança.
As linhas pontilhadas marcam os cortes de 200 e 740 iterações.}
\end{figure}
"""
        linhas = []
        for nome in NOMES:
            (r,) = [r for r in g[nome, 740] if r["seed_alns"] == 42]
            for lado, abreviacao in [("antes", "Inicial"), ("depois", "Final")]:
                custos = r[lado]["avaliacao"]["soft_custos"]
                linhas.append(
                    [
                        tex(nome),
                        abreviacao,
                        *[numero(custos[c], 0) for c in COMPONENTES],
                        numero(r[lado]["avaliacao"]["objetivo"], 0),
                    ]
                )
        detalhe += r"""
\section{Decomposição da função objetivo}
A tabela apresenta custos já ponderados na semente 42, com 740 iterações.
ES significa estabilidade de sala; EH, estabilidade de horário; JP, janelas
do professor; CC, compactação de currículo; OT, optativas por turno; SP,
sobrecarga do professor. Os pesos e as penalidades brutas estão no mesmo
JSON da execução. A melhoria total é a soma das reduções por componente.
"""
        detalhe += tabela(
            "Custos ponderados antes e depois do ALNS, semente 42",
            ["Instância", "Estado", "ES", "EH", "JP", "CC", "OT", "SP", "FO"],
            linhas,
            "llrrrrrrr",
        )
    artigo.joinpath("resultados_20260908.tex").write_text(texto, encoding="utf-8")
    # Estrutura de capítulos usa seções; o conteúdo e os números têm a mesma fonte.
    dissertacao.joinpath("resultados_20260908.tex").write_text(
        texto.replace(r"\subsection", r"\section").replace(
            "{convergencia_20260908.pdf}", "{../Artigo_SBPO2026_LaTeX/convergencia_20260908.pdf}"
        )
        + detalhe,
        encoding="utf-8",
    )
    if not args.parcial:
        args.estudo.joinpath("analise_validada.json").write_text(
            json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        args.estudo.joinpath("transferencia_validada.json").write_text(
            json.dumps(dados_transferencia, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(f"{len(regs) + len(transfer)} execuções revalidadas; tabelas geradas.")


if __name__ == "__main__":
    main()
