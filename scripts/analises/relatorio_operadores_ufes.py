"""Apresentação do diagnóstico de operadores, sem inferir efeitos causais."""
from __future__ import annotations

import statistics as st
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from relatorio_orcamento_irace import figura, numero, tabela


def graficos(dados: dict, destino: Path) -> list[Path]:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False})
    arquivos = []
    for campo, titulo, nome in [
        ("melhoria_corrente_pct", "Melhorias aceitas da pontuação corrente / usos (%)",
         "melhorias_por_uso.png"),
        ("uso_pct", "Participação dos operadores nas aplicações (%)", "uso_operadores.png"),
    ]:
        fig, axes = plt.subplots(1, 2, figsize=(13, 8), layout="constrained")
        for ax, tipo, titulo_tipo in zip(axes, ("destroy", "repair"),
                                        ("Destruição", "Reparo"), strict=True):
            rs = sorted([r for r in dados["media_igual_instancias"]
                         if r["config"] == dados["configuracao"] and r["tipo"] == tipo],
                        key=lambda r: r[campo], reverse=True)
            nomes = [r["operador"].removesuffix("_" + tipo).replace("_", " ") for r in rs]
            valores = [r[campo] for r in rs]
            ax.barh(nomes, valores, color=["#b85733" if r["operador"] == "greedy_repair"
                                          else "#176b87" for r in rs])
            for j, valor in enumerate(valores):
                ax.text(valor + 0.12, j, numero(valor), va="center", fontsize=9)
            ax.invert_yaxis()
            ax.set(title=titulo_tipo, xlabel="Média das quatro instâncias (%)",
                   xlim=(0, max(valores) * 1.2))
            ax.grid(axis="x", alpha=0.15)
        fig.suptitle(titulo + "\nr03_c374 · 15 sementes por instância · crédito do par",
                     fontsize=13)
        path = destino / nome
        fig.savefig(path, dpi=170)
        plt.close(fig)
        arquivos.append(path)
    return arquivos


def tabela_operadores(linhas: list[dict]) -> str:
    return tabela(["Operador", "Usos", "Uso %", "Aceites %", "Melhorias %",
                   "Prob. final média %"], [
        [r["operador"], numero(r["usos"], 0), numero(r["uso_pct"]),
         numero(r["aceitacao_pct"]), numero(r["melhoria_corrente_pct"]),
         numero(r["probabilidade_final_media_pct"])]
        for r in sorted(linhas, key=lambda r: r["melhoria_corrente_pct"], reverse=True)])


def renderizar(dados: dict, destino: Path) -> list[Path]:
    imagens = graficos(dados, destino)
    selecionada = dados["configuracao"]
    resumo = dados["media_igual_instancias"]
    greedy = [r for r in dados["por_instancia"] if r["operador"] == "greedy_repair"]
    partes = [
        "<p class='sobretitulo'>UFES · ALNS · diagnóstico descritivo dos operadores</p>",
        "<h1>Quais operadores estão produzindo melhorias?</h1>",
        "<p class='lead'>O reparo greedy merece a primeira investigação: foi aplicado 1.708 "
        "vezes sem melhorar a pontuação corrente. Os reparos em duas etapas apresentaram "
        "as maiores taxas de melhoria por uso. Estes dados orientam testes; não justificam "
        "eliminar operadores automaticamente.</p>",
        "<div class='destaque'><b>60 execuções da configuração escolhida</b><p>r03_c374 · "
        "4 instâncias de treino × 15 sementes · 740 iterações por execução. "
        "São 44.400 aplicações de destruição e 44.400 de reparo. "
        "A referência tem outras 60 execuções, analisadas separadamente.</p></div>",
        "<h2>1. O que já estava registrado</h2>",
        "<p>As 960 execuções da seleção guardam os contadores dos 16 destrutivos e 11 "
        "reparos. Todas têm orçamento completo e solução final factível registrada. "
        "As 29.984 avaliações do próprio racing não guardam essa telemetria; portanto, "
        "o diagnóstico usa a reavaliação posterior. Não mistura os parâmetros das 16 "
        "configurações nem usa as seis instâncias reservadas.</p>",
        tabela(["Métrica", "Definição", "Limite de interpretação"], [
            ["Uso", "Quantidade de vezes em que foi selecionado",
             "Depende das probabilidades e dos estados visitados."],
            ["Aceite", "Candidata do par foi aceita", "Inclui empate e piora aceita por SA."],
            ["Melhoria", "Candidata aceita reduziu F = FO + λ × faltantes em mais de 10⁻⁹",
             "É melhoria da corrente, não um novo melhor global."],
            ["Ganho positivo", "Σ max(0, FO anterior − FO candidata), nas melhorias correntes",
             "Pode contar reconquistas; não equivale à redução líquida inicial→final."],
            ["Probabilidade final", "Distribuição produzida pela última janela completa",
             "Não é participação no ganho nem frequência observada durante toda a execução."],
        ]),
        "<p class='nota'>Uma melhoria do par soma uma unidade ao destrutivo e uma ao reparo. "
        "O mesmo vale para o ganho positivo de FO. Comparar as famílias separadamente; "
        "somar os dois créditos duplicaria o mesmo resultado. A qualidade do parceiro e "
        "da solução recebida também influenciam as taxas.</p>",
        "<h2>2. Como as taxas foram calculadas</h2>",
        "<p>Para operador o e instância i, somam-se as 15 sementes: "
        "<b>taxaᵢ(o) = 100 × Σ melhorias(o,i,s) / Σ usos(o,i,s)</b>. "
        "O resumo geral é <b>[taxa₁(o) + taxa₂(o) + taxa₃(o) + taxa₄(o)] / 4</b>. "
        "Assim, cada instância tem peso igual. A taxa de aceitação segue a mesma regra. "
        "Uso percentual = 100 × Σ usos / (15 × 740). A probabilidade final é a média "
        "das probabilidades salvas, sem reconstruí-la pela média de pontuação da execução.</p>",
    ]
    exemplo = [r for r in dados["por_instancia"] if r["config"] == selecionada
               and r["operador"] == "random_penalty_destroy"]
    valores = [r["melhoria_corrente_pct"] for r in exemplo]
    partes.extend([
        "<p>Exemplo com <code>random_penalty_destroy</code>:</p>",
        tabela(["Instância", "Melhorias", "Usos", "100 × melhorias / usos"], [
            [Path(r["instancia"]).stem, r["melhorias_corrente"], r["usos"],
             numero(r["melhoria_corrente_pct"], 4) + "%"] for r in exemplo]),
        "<p>Média com peso igual = (" + " + ".join(numero(v, 4) for v in valores)
        + ") / 4 = <b>" + numero(st.mean(valores), 4) + "%</b>. "
        "Os cálculos usam valores completos; só a apresentação é arredondada.</p>",
        "<h2>3. Resultado da configuração selecionada</h2>",
        figura(imagens[0], "Taxas nas 60 execuções; não são efeitos isolados do operador."),
        figura(imagens[1], "Frequência de uso, distinta da probabilidade ao término da execução."),
    ])
    for tipo, nome in (("destroy", "Destruição"), ("repair", "Reparo")):
        partes.extend([f"<h3>{nome}</h3>", tabela_operadores([
            r for r in resumo if r["config"] == selecionada and r["tipo"] == tipo])])
    partes.extend([
        "<h2>4. Por que investigar greedy_repair primeiro?</h2>",
        tabela(["Configuração", "Instância", "Usos", "Aceitos", "Melhorias", "Ganho FO"], [
            [r["config"], Path(r["instancia"]).stem, r["usos"], r["aceitos"],
             r["melhorias_corrente"], numero(r["ganho_fo_positivo_acumulado"], 0)]
            for r in greedy]),
        "<p>Na selecionada: 1.708 usos e 61 aceitações, com zero melhorias correntes e zero "
        "ganho positivo registrado. Na referência: 1.649 usos e 54 aceitações, também sem "
        "melhorias. Os outros 26 operadores participaram de melhorias em cada uma das quatro "
        "instâncias, agregando as 15 sementes. Nas VIX, greedy não teve nenhuma aceitação "
        "na configuração selecionada.</p>",
        "<p>Isso o torna candidato prioritário a uma ablação: portfólio completo versus "
        "o mesmo portfólio sem greedy. Seus aceites nas ALG podem ter alterado estados "
        "posteriores; os resumos não identificam esse efeito. Zero melhoria imediata não "
        "demonstra contribuição indireta zero. Os tempos por operador também não foram salvos, "
        "então ainda não sabemos quanto tempo seria economizado.</p>",
        "<p><b>O código ajuda a formular uma hipótese:</b> greedy escolhe o primeiro "
        "candidato admissível pela ordem de turno, horário, dia, recurso e professor, "
        "sem comparar custos soft. Best insertion escolhe o menor custo entre os candidatos. "
        "Assim, greedy pode desfazer uma organização soft já melhorada ou ocupar posições "
        "necessárias a aulas seguintes. Os contadores não distinguem essas causas. "
        "A inspeção da revisão histórica não encontrou tratamento que artificialmente "
        "impedisse registrar suas melhorias. Tampouco é possível afirmar que ele é barato: "
        "ele enumera toda a lista admissível antes de escolher o primeiro candidato.</p>",
        "<h2>5. A seleção reativa e a última janela</h2>",
        "<p>Ambos os operadores recebem a pontuação da candidata antes da decisão de aceite. "
        "A cada B iterações, M é a média dessas pontuações, q = (1/max(M,ε))ᵟ e P = q/Σq. "
        "Sem observação na janela, usa-se a média das médias dos operadores observados. "
        "Portanto, o mecanismo favorece candidatas de baixa pontuação; ele não usa a taxa "
        "de melhorias por chamada mostrada acima como recompensa.</p>",
        "<p>Em r03_c374, B=85. A probabilidade final vem da janela <b>596–680</b>; as "
        "60 iterações 681–740 não geram nova atualização. Exemplo real: em ALG_20232, "
        "semente 20261001, random_destroy teve 45 usos, 22 aceitações, uma melhoria e ganho "
        "FO 10. Sua probabilidade final foi 8,042%, calculada com apenas seis observações "
        "na última janela. Ela não corresponde a 45/740 nem a 1/45.</p>",
    ])
    distrib = dados["distribuicoes"]
    partes.append(tabela(["Configuração", "Família", "Entropia média", "Mínima", "Máxima"], [
        [config, tipo, numero(st.mean(vs), 4), numero(min(vs), 4), numero(max(vs), 4)]
        for config in (selecionada, "referencia") for tipo in ("destroy", "repair")
        if (vs := [r["entropia_normalizada_final"] for r in distrib
                   if r["config"] == config and r["tipo"] == tipo])]))
    partes.extend([
        "<p>Entropia normalizada H = −Σ P log(P)/log(K): 1 representa distribuição uniforme; "
        "valores menores, maior concentração. A selecionada terminou com distribuições "
        "relativamente dispersas. Isso não prova defeito da adaptação nem superioridade sobre "
        "o controle uniforme; os parâmetros das duas configurações são diferentes.</p>",
        "<h2>6. O que falta para medir contribuição e custo</h2>",
        "<p>O perfil compacto preservou os contadores, mas descartou a sequência de pares "
        "e as remoções/inserções por iteração. Não é possível recuperar desses 960 registros "
        "quais pares produziram novos melhores globais, quais destrutivos nada removeram, "
        "quando cada operador atuou ou seu ganho por segundo.</p>",
        "<p>O perfil diagnóstico já disponível conserva a trajetória, permitindo atribuir "
        "melhorias globais aos pares e estudar fases. Para eficiência temporal, uma coleta "
        "futura também precisa persistir os tempos separados de destruição e reparo. "
        "Essa instrumentação deve preservar chamadas e ordem do RNG e passar pela regressão "
        "congelada antes de uma campanha.</p>",
        "<p><b>Próximo experimento mais informativo:</b> manter a configuração escolhida, "
        "iniciais, pesos, quatro instâncias de treino e orçamento comuns; comparar portfólio "
        "completo com portfólio sem greedy em sementes novas e pareadas. Para investigar "
        "benefício da adaptação, realizar separadamente reativa versus uniforme. "
        "Comparar FO final, factibilidade, dispersão e tempo. Não mudar simultaneamente "
        "operadores, orçamento e parâmetros; selecionar um portfólio novo exigiria depois "
        "sintonia compatível. Pares fixos destrutivo × reparo constituem um estudo fatorial, "
        "não uma estimativa da contribuição marginal no portfólio.</p>",
        "<p>Nenhuma campanha foi iniciada e nenhum operador foi removido. Os dados sustentam "
        "priorizar a investigação de greedy, sem descartar automaticamente os operadores "
        "com taxa baixa. A avaliação confirmatória continua separada do treino.</p>",
        "<h2>7. Tabelas completas por instância</h2>",
    ])
    for config in (selecionada, "referencia"):
        for instancia in dados["instancias"]:
            partes.append(f"<details><summary>{config} · {Path(instancia).stem}</summary>")
            for tipo in ("destroy", "repair"):
                partes.extend([f"<h3>{tipo}</h3>", tabela_operadores([
                    r for r in dados["por_instancia"] if r["config"] == config
                    and r["instancia"] == instancia and r["tipo"] == tipo])])
            partes.append("</details>")
    partes.append("<h2>Rastreabilidade</h2><p>Fonte: selecao_irace_10000_bloco01, revisão "
                  "6e73f573b6140d6b4fe597cb26a6e9601cc8bc90. Foram relidos os registros "
                  "pelas APIs canônicas; usos e aceites conferem com os totais; melhorias "
                  "e ganhos das duas famílias conferem; probabilidades conferem com os q "
                  "da última janela. dados.json preserva os valores extraídos e os resumos; "
                  "origem.json identifica fontes e derivados por hash.</p>")
    css = """
body{font:17px/1.65 system-ui,sans-serif;color:#243542;background:#f2f5f7;margin:0}
main{max-width:1150px;margin:auto;padding:48px 36px;background:white}
h1{font-size:38px;line-height:1.2;color:#12475d}h2{margin-top:45px;color:#12475d;font-size:25px}
h3{font-size:20px}.lead{font-size:21px}.sobretitulo{font-size:14px;color:#577585}
.destaque{padding:18px 24px;background:#e9f4f8;border-left:5px solid #176b87}
.destaque b{font-size:24px}.nota{background:#fff3dd;padding:18px}
table{border-collapse:collapse;width:100%;font-size:14px}th{text-align:left;background:#eaf0f4}
td,th{padding:10px;border-bottom:1px solid #d9e3e9}td{font-variant-numeric:tabular-nums}
.tabela{overflow-x:auto;margin:22px 0}figure{margin:24px 0}img{width:100%;height:auto}
figcaption{font-size:14px;color:#536c7b}details{border-top:1px solid #d8e2e8;padding:14px 0}
summary{cursor:pointer;font-weight:600}code{font-size:.9em}
@media(max-width:700px){main{padding:24px 16px}h1{font-size:30px}}
"""
    path = destino / "relatorio.html"
    path.write_text("<!doctype html><html lang='pt-BR'><meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width, initial-scale=1'>"
                    "<title>Operadores ALNS UFES</title><style>" + css
                    + "</style><main>" + "\n".join(partes) + "</main></html>", encoding="utf-8")
    return [*imagens, path]
