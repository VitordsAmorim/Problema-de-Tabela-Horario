"""Figuras e relatório legível para a análise retrospectiva do orçamento UFES."""
from __future__ import annotations

import base64
import html
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

CORES = ["#176b87", "#c15d28", "#654b9e"]


def numero(valor: float, casas: int = 2) -> str:
    return f"{valor:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def tabela(cabecalho: list[str], linhas: list[list]) -> str:
    return "<div class='tabela'><table><thead><tr>" + "".join(
        f"<th>{html.escape(str(c))}</th>" for c in cabecalho
    ) + "</tr></thead><tbody>" + "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>"
        for r in linhas
    ) + "</tbody></table></div>"


def figura(path: Path, legenda: str) -> str:
    imagem = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"<figure><img src='data:image/png;base64,{imagem}' alt='{legenda}'>" \
           f"<figcaption>{legenda}</figcaption></figure>"


def graficos(dados: dict, destino: Path) -> list[Path]:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False})
    arquivos = []
    for campo, divisor, rotulo, nome in [
        ("avaliacoes", 1, "Avaliações acumuladas na rodada", "minimos_avaliacoes.png"),
        ("tempo_aprox_s", 3600, "Horas de parede aproximadas na rodada", "minimos_tempo.png"),
    ]:
        fig, axes = plt.subplots(2, 2, figsize=(11, 6.6), layout="constrained")
        for instancia, ax in zip(dados["instancias"], axes.flat, strict=True):
            for r, cor in zip(dados["rodadas"], CORES, strict=True):
                pontos = [c for c in r["curvas"] if instancia in c["minimos"]]
                xs = [c[campo] / divisor for c in pontos]
                ys = [c["minimos"][instancia] for c in pontos]
                fim = r["avaliacoes"] if divisor == 1 else r["tempo_parede_s"] / 3600
                ax.step([*xs, fim], [*ys, ys[-1]], where="post", color=cor,
                        label=f"Rodada {r['rodada']}", linewidth=2, alpha=0.9)
            ax.set(title=Path(instancia).stem, xlabel=rotulo, ylabel="Menor FO observada")
            ax.grid(alpha=0.18)
        axes[0, 0].legend(loc="upper right")
        fig.suptitle("Melhores soluções individuais observadas no racing", fontsize=15)
        path = destino / nome
        fig.savefig(path, dpi=170)
        plt.close(fig)
        arquivos.append(path)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    ref = next(r["rank_medio"] for r in dados["selecao"]["ranking"]
               if r["config"] == "referencia")
    for ax, campo, divisor, rotulo in [
        (axes[0], "avaliacoes", 1, "Avaliações acumuladas"),
        (axes[1], "tempo_aprox_s", 3600, "Horas de parede aproximadas"),
    ]:
        for r, cor in zip(dados["rodadas"], CORES, strict=True):
            xs, ys, melhor = [0], [ref], ref
            candidatas = sorted(r["finalistas"], key=lambda c: c["primeiro_lote"][campo])
            for c in candidatas:
                melhor = min(melhor, c["rank_medio"])
                xs.append(c["primeiro_lote"][campo] / divisor)
                ys.append(melhor)
            xs.append(r["avaliacoes"] if divisor == 1 else r["tempo_parede_s"] / 3600)
            ys.append(melhor)
            ax.step(xs, ys, where="post", color=cor, linewidth=2,
                    label=f"Rodada {r['rodada']}")
        ax.set(xlabel=rotulo, ylabel="Posto médio posterior (menor é melhor)", ylim=(7.1, 10.5))
        ax.grid(alpha=0.18)
    axes[1].legend()
    fig.suptitle("Retrospectiva das finalistas: qualidade medida depois em 15 sementes novas",
                 fontsize=13)
    path = destino / "finalistas_retrospectiva.png"
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return [*arquivos, path]


def renderizar(dados: dict, destino: Path) -> list[Path]:
    imagens = graficos(dados, destino)
    rodadas, selecao, instancias = dados["rodadas"], dados["selecao"], dados["instancias"]
    total = sum(r["avaliacoes"] for r in rodadas)
    horas = sum(r["tempo_parede_s"] for r in rodadas) / 3600
    campeas = [r["finalistas"][0] for r in rodadas]
    desvio_tempo = max(abs(e["desvio_fechamento_tempo_s"])
                       for r in rodadas for e in r["etapas"])
    medias = {(r["config"], r["instancia"]): r["fo"]["media"] for r in selecao["grupos"]}
    trechos = [
        "<p class='sobretitulo'>UFES · ALNS com 740 iterações · diagnóstico no treino</p>",
        "<h1>Quanto retornou o orçamento do irace?</h1>",
        "<p class='lead'>O ganho adicional da terceira rodada foi pequeno e não uniforme. "
        "Os históricos não estabelecem um ponto seguro de parada antecipada nem justificam, "
        "sozinhos, duplicar o orçamento.</p>",
        f"<div class='destaque'><b>{numero(total, 0)} avaliações · {numero(horas)} horas</b>"
        "<p>Três reinícios independentes, quatro workers, quatro instâncias de treino. "
        "Esta análise leu resultados existentes; nenhuma busca nova foi executada.</p></div>",
        "<h2>1. Orçamento realmente consumido</h2>",
        tabela(["Rodada", "Avaliações", "Configurações", "Horas decorridas"], [
            [r["rodada"], numero(r["avaliacoes"], 0), r["configuracoes"],
             numero(r["tempo_parede_s"] / 3600)] for r in rodadas]),
        "<p>Uma avaliação é uma chamada do ALNS para uma configuração, instância e semente. "
        "Cada chamada executou 740 iterações. Uma configuração pode receber muitas avaliações. "
        "As rodadas começaram com 125 configurações e exploraram 401, 408 e 444 ao todo "
        "(contagens locais, incluindo a referência). A soma 1.253 não é uma contagem deduplicada "
        "entre rodadas.</p>",
        "<p><code>maxExperiments</code> limita as avaliações; <code>nbConfigurations</code> "
        "controla quantas configurações participam de cada iteração e está automático neste "
        "cenário. Assim, 50/100/200 configurações não definem três orçamentos comparáveis. "
        "<a href='https://mlopez-ibanez.github.io/irace/reference/defaultScenario.html'>"
        "Definições oficiais do irace</a>.</p>",
        "<h2>2. Quando os mínimos deixaram de melhorar?</h2>",
        "<p>Para cada instância i e prefixo de b avaliações, calculamos "
        "<b>Mᵢ(b) = min{FO de avaliações elegíveis da instância i concluídas até b}</b>. "
        "Não há média de FOs de instâncias diferentes. Um novo degrau indica que ao menos "
        "uma execução encontrou solução melhor; não prova que sua configuração "
        "é melhor em média.</p>",
        figura(imagens[0], "Curvas ao fim dos lotes: mínimos de execuções individuais."),
        figura(imagens[1], "Mesmos mínimos por tempo aproximado; relógio reiniciado por rodada."),
        tabela(["Rodada", "Último lote com novo mínimo", "Horas aprox.",
                "Avaliações restantes", "% da rodada sem novo mínimo"], [
            [r["rodada"], numero(max(m["avaliacoes"] for m in r["ultimos_minimos"].values()), 0),
             numero(max(m["tempo_aprox_s"] for m in r["ultimos_minimos"].values()) / 3600),
             numero(r["avaliacoes"] - max(m["avaliacoes"]
                    for m in r["ultimos_minimos"].values()), 0),
             numero(100 * (1 - max(m["avaliacoes"] for m in r["ultimos_minimos"].values())
                           / r["avaliacoes"])) + "%"] for r in rodadas]),
        "<p>Na rodada 1, por exemplo, os últimos 5.488 testes não reduziram nenhum mínimo. "
        "Ainda assim, a configuração que venceu sua reavaliação apareceu depois desse ponto. "
        "Logo, a ausência de novos recordes não é um critério suficiente "
        "para encerrar a sintonia.</p>",
        tabela(["Rodada", "Instância", "Mínimo final", "Avaliações até o lote", "Horas aprox."], [
            [r["rodada"], Path(i).stem, numero(m["fo"], 0), numero(m["avaliacoes"], 0),
             numero(m["tempo_aprox_s"] / 3600)]
            for r in rodadas for i, m in sorted(r["ultimos_minimos"].items())]),
        "<h2>3. Quando surgiram as candidatas que funcionaram na reavaliação?</h2>",
        "<p>As 15 elites finais e a referência foram avaliadas nas mesmas 15 sementes novas "
        "por instância: 16 × 4 × 15 = 960 avaliações. Usamos o posto médio já adotado na "
        "seleção, calculado sempre entre as mesmas 16 configurações. O posto de uma "
        "configuração é a média dos seus 60 postos, com empates recebendo posto médio.</p>",
        figura(imagens[2], "Curva retrospectiva condicionada às finalistas que sobreviveram."),
        "<p class='nota'><b>Como ler:</b> cada degrau usa a qualidade medida posteriormente "
        "da melhor finalista que já tinha sido testada. A referência entra no início como "
        "comparador fixo. As configurações eliminadas não têm essa reavaliação. A curva usa "
        "informação futura e não é a qualidade que o irace teria entregue se interrompido naquele "
        "ponto. Um prefixo de uma corrida de 10.000 também não reproduz outra corrida planejada "
        "com orçamento menor.</p>",
        tabela(["Melhor finalista da rodada", "Posto posterior", "Primeiro lote até avaliação",
                "Horas aprox. do primeiro lote", "Primeira entrada nas elites (avaliações)"], [
            [c["config"], numero(c["rank_medio"], 4),
             numero(c["primeiro_lote"]["avaliacoes"], 0),
             numero(c["primeiro_lote"]["tempo_aprox_s"] / 3600),
             numero(c["avaliacoes_primeira_etapa_elite"], 0)] for c in campeas]),
        "<p>A selecionada r03_c374 foi elite nas iterações 5 e 6, saiu nas iterações 7–9 "
        "e retornou na pós-seleção. Descobrir cedo uma candidata e conseguir selecioná-la "
        "ao encerrar são eventos diferentes.</p>",
        "<h2>4. O retorno de uma, duas e três rodadas</h2>",
        "<p>A tabela usa as médias de FO da reavaliação comum. A melhor finalista de cada "
        "rodada foi identificada retrospectivamente pelo posto médio no conjunto fixo. "
        "As horas acumuladas abaixo contabilizam somente o racing, sem o custo adicional "
        "das 960 avaliações da seleção.</p>",
        tabela(["Origem", "Horas acumuladas", "Posto médio", *map(lambda i: Path(i).stem,
                                                                  instancias)], [
            ["Referência", "—", "10,2250", *[numero(medias[("referencia", i)], 3)
                                              for i in instancias]],
            *[[c["config"], numero(sum(r["tempo_parede_s"] for r in rodadas[:j + 1]) / 3600),
               numero(c["rank_medio"], 4), *[numero(medias[(c["config"], i)], 3)
                                           for i in instancias]]
              for j, c in enumerate(campeas)]]),
        tabela(["Acréscimo", "Horas adicionais", "Redução de posto", *[
            "Δ FO " + Path(i).stem for i in instancias]], [
            [f"Rodada {j} → {j + 1}", numero(rodadas[j]["tempo_parede_s"] / 3600),
             numero(campeas[j - 1]["rank_medio"] - campeas[j]["rank_medio"], 4),
             *[numero(medias[(campeas[j]["config"], i)]
                      - medias[(campeas[j - 1]["config"], i)], 3) for i in instancias]]
            for j in (1, 2)]),
        "<p>Δ FO negativa favorece a rodada adicional. A terceira rodada custou mais "
        "35,25 horas e trouxe −0,333 ponto de FO nas três primeiras instâncias e +0,667 na "
        "última. O ganho de posto foi 0,1167; posto é ordinal e não se interpreta como "
        "percentual de melhora da FO. Na estabilidade bootstrap já existente, r03_c374 fica "
        "no topo em 43,93% e r02_c393 em 30,68% das reamostragens: a liderança é sensível "
        "à amostra. Essas frequências não são probabilidades de superioridade nem p-valores.</p>",
        "<h2>5. Decisão sobre ampliar o orçamento</h2>",
        "<p><b>Recomendação: manter a escolha atual para o protocolo de 740 iterações e "
        "não duplicar agora o orçamento só para aumentar a quantidade de configurações.</b> "
        "Houve retorno na sintonia, sobretudo nas ALG, mas o ganho adicional da terceira "
        "rodada foi pequeno. As 29.984 avaliações não demonstram saturação definitiva.</p>",
        "<p>Se a decisão exigir medir o benefício de mais orçamento, o estudo precisa "
        "comparar orçamentos em avaliações, manter solver, domínios, iniciais e 740 iterações "
        "fixos, usar várias sementes irace e reavaliar as candidatas com sementes ALNS novas "
        "e pareadas nas quatro instâncias de treino. Declarar previamente o ganho mínimo "
        "relevante, a regra de seleção e o limite total. Orçamentos como 5.000, 10.000 e "
        "20.000 são hipóteses de comparação, não previsão de melhora nem campanha autorizada "
        "por este relatório. Não usar as seis instâncias reservadas para escolher orçamento.</p>",
        "<p>A comparação principal do projeto prevê sintonia por tempo. Os resultados "
        "deste protocolo de 740 iterações não escolhem automaticamente o orçamento nem os "
        "parâmetros do protocolo temporal. Inspecionar os operadores é uma próxima pergunta "
        "distinta; esta análise não atribui a eles os ganhos observados.</p>",
        "<h2>6. Precisão e rastreabilidade</h2>",
        "<ul><li>Custos, configuração, instância, semente, factibilidade registrada, orçamento "
        "e tempo foram cruzados entre os 29.984 registros canônicos e o experiment_log Rdata. "
        "As contagens por lote coincidem integralmente com o stdout. Não foram reavaliadas "
        "as grades de todas as execuções.</li><li>Os 960 registros da seleção foram relidos "
        "pelas APIs do projeto, e os postos foram recalculados com o método canônico.</li>"
        "<li>O eixo de avaliações é exato ao fim do lote. O ponto de uma descoberta dentro "
        "dele está entre a primeira e a última avaliação do lote; a ordem paralela de término "
        "não está registrada no Rdata. As horas por lote são aproximadas: início absoluto "
        "do race mais W time acumulado, arredondado a segundos, sem atribuir sobrecarga "
        "não observada a uma avaliação. No fechamento dos races, o maior desvio observado "
        f"foi {numero(desvio_tempo, 0)} "
        "segundos; isso não é um limite de erro de cada ponto intermediário. "
        "Os totais de parede vêm de execucao.json.</li>"
        "<li>Somar os tempos dos targets produz cerca de 378,22 horas de avaliações "
        "sobrepostas em quatro workers. Não são CPU-horas medidas. A energia elétrica em "
        "kWh não foi registrada; não se calcula consumo elétrico apenas com duração.</li>"
        "<li>Mean best do stdout mistura casos com escalas diferentes; não foi usado "
        "como curva de qualidade. Postos de races com concorrentes diferentes também não "
        "foram comparados como se estivessem na mesma escala.</li></ul>",
        "<p><code>dados.json</code> contém todos os pontos, etapas, finalistas e estatísticas. "
        "<code>origem.json</code> registra hashes das fontes e dos derivados. "
        "Fontes: rodada_01 a rodada_03 da campanha irace_ufes_4inst_10000_20260920_003026; "
        "seleção selecao_irace_10000_bloco01; irace 4.4.3, Python 3.11.9, VIXNBK235659.</p>",
    ]
    css = """
body{font:17px/1.65 system-ui,sans-serif;color:#23323e;background:#f3f6f8;margin:0}
main{max-width:1100px;margin:auto;padding:48px 36px 70px;background:white}
h1{font-size:38px;line-height:1.15;max-width:850px;color:#133f52}
h2{font-size:25px;line-height:1.3;margin-top:48px;color:#133f52}
.sobretitulo{font-size:14px;color:#526d7b}.lead{font-size:21px;max-width:950px}
.destaque{background:#eaf4f8;border-left:5px solid #176b87;padding:18px 24px}
.destaque b{font-size:25px}.destaque p{margin:8px 0 0}.nota{background:#fff5df;padding:20px}
img{width:100%;height:auto}figure{margin:24px 0}figcaption{font-size:14px;color:#4c6372}
table{border-collapse:collapse;width:100%;font-size:14px}th{background:#eaf0f3;text-align:left}
td,th{padding:10px 12px;border-bottom:1px solid #d9e2e7}td{font-variant-numeric:tabular-nums}
.tabela{overflow-x:auto;margin:22px 0}a{color:#086b93}code{font-size:.9em}
@media(max-width:700px){main{padding:22px 18px}h1{font-size:30px}}
@media print{body{background:white}main{padding:0}figure,table{break-inside:avoid}}
"""
    path = destino / "relatorio.html"
    path.write_text("<!doctype html><html lang='pt-BR'><meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width, initial-scale=1'>"
                    "<title>Retorno do orçamento irace UFES</title><style>" + css
                    + "</style><main>" + "\n".join(trechos) + "</main></html>", encoding="utf-8")
    return [*imagens, path]
