# Ressalvas sobre o pseudocódigo do artigo

Registro de 15/09/2026, para revisão posterior. Estas observações se referem à
substituição do Algoritmo 2 do artigo pelo Algoritmo 1 do documento de referência.
Não constituem uma auditoria completa do artigo.

Registro histórico: as referências a "atual" abaixo descrevem a edição de 15/09.
A revisão documental de 17/09 não alterou o artigo nem declarou essas ressalvas
resolvidas. Para a implementação vigente, consultar [Modelo e algoritmo](MODELO_E_ALGORITMO.md).

## Contexto da alteração

- Artigo editável: [tabela_horario.tex](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex).
- PDF atualizado: [tabela_horario.pdf](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.pdf).
- Referência: [pseudocodigo_selecao_reativa.pdf](../Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.pdf), Algoritmo 1, página 2.
- Implementação consultada, no caminho após a migração: [algoritmo.py](../timetable/solver/alns/ufes/algoritmo.py).

A substituição preservou a lógica das 30 linhas do pseudocódigo de referência,
adaptando sua apresentação ao formato do artigo. O comentário que remetia às
equações 1/2 foi ajustado para não apontar para as equações de restrições do artigo.
O PDF de referência e seu arquivo `.tex` não foram modificados; sua integridade
foi conferida por SHA-256. O artigo compilado ficou com 17 páginas nessa edição.

## 1. Preservação da melhor solução factível

O pseudocódigo atualiza a melhor solução quando `f(s') < f*`. Nesse esquema,
`f` inclui penalidades suaves e penalidade por aulas não alocadas. Uma solução
incompleta pode, portanto, ter pontuação menor que uma solução completa e passar
a ser registrada como a melhor. Uma penalidade finita, sem uma garantia adicional,
não assegura a preservação da factibilidade.

O código atual usa uma comparação lexicográfica: primeiro factibilidade, depois
quantidade de aulas ausentes e, por último, função objetivo suave. Uma candidata
parcial não substitui uma melhor solução factível apenas por ter pontuação menor.
Uma melhoria dessa comparação também é aceita incondicionalmente pelo código.

**Recomendação:** explicitar no pseudocódigo a proteção da melhor solução pela
chave `χ` já definida no artigo, distinguindo-a da pontuação `F` usada na aceitação.

## 2. Rejeição de conflitos rígidos

O pseudocódigo não apresenta uma verificação explícita para rejeitar candidatas
com violações rígidas além de possíveis aulas ausentes. Sua regra de Simulated
Annealing, isoladamente, não representa essa proteção.

A implementação verifica a consistência da candidata antes de decidir sua
aceitação. Estados parciais podem ser explorados, mas conflitos rígidos não são
aceitos por uma decisão probabilística.

**Recomendação:** incluir essa condição antes da aceitação, preservando o registro
da pontuação da candidata para os dois operadores, inclusive quando rejeitada.

## 3. Consistência da notação

Há símbolos reutilizados com significados diferentes:

| Símbolo | Na formulação do artigo | No pseudocódigo substituído |
|---|---|---|
| `D` | Conjunto de dias | Conjunto de operadores de destruição |
| `R` | Conjunto de salas e laboratórios | Conjunto de operadores de reparo |
| `A` | Conjunto de todas as aulas individuais | Conjunto de aulas removidas |
| `f` / `F` | `F` é a pontuação de busca, distinta da FO suave | `f` representa essa pontuação |
| `γ` / `β` | `β` é o fator de resfriamento | `γ` representa esse fator |

**Recomendação:** utilizar símbolos distintos para os portfólios e para as aulas
removidas; alinhar `f` com `F` e `γ` com `β`. As entradas e os comentários devem
manter clara a distinção entre pontuação penalizada e função objetivo suave.

## 4. Sorteio e reprodução das trajetórias

O pseudocódigo sorteia `u` em toda iteração. Na implementação, o sorteio da
aceitação ocorre apenas quando necessário, depois das verificações de
consistência e melhoria. Como o gerador aleatório também é usado pela busca,
consumir um sorteio adicional pode alterar os sorteios posteriores e a trajetória,
mesmo com a mesma semente.

**Recomendação:** representar o sorteio no ramo correspondente da aceitação se
o objetivo for descrever fielmente a execução. Em uma apresentação apenas
conceitual, deixar explícito que o pseudocódigo não especifica a sequência exata
de consumo de números aleatórios.

## 5. Coerência com o texto ao redor

O parágrafo próximo ao Algoritmo 2 ainda afirma que o pseudocódigo omite apenas
detalhes de instrumentação e tolerâncias numéricas. Essa afirmação deixou de ser
adequada após a substituição: as diferenças acima também envolvem a lógica de
aceitação e preservação da melhor solução.

**Recomendação:** após decidir a versão definitiva do algoritmo, revisar esse
parágrafo e conferir sua correspondência com a formulação, o fluxograma e a
descrição do critério de aceitação.

## Encaminhamento recomendado

Manter a apresentação detalhada do pseudocódigo escolhido, mas incorporar as
proteções da implementação e uniformizar a notação antes da publicação. Fazer
esses ajustes somente no artigo; os arquivos de referência devem permanecer
intactos, conforme solicitado.

As correções acima não foram aplicadas nesta etapa. A substituição solicitada
foi realizada e as ressalvas ficaram registradas para decisão posterior.
