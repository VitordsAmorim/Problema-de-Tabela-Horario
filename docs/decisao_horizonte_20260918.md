# Decisão de horizonte: 740 → 1480 iterações

**Data:** 18/09/2026. **Escopo:** orçamento por execução do ALNS (`iters`), usado
tanto na sintonia pelo irace quanto na produção.

## 1. Decisão

O horizonte passa de **740** para **1480** iterações por execução.

Não é o ótimo certificado, nem o joelho da curva de retorno. É uma escolha de
custo-benefício, declarada como tal na seção 5. Em ALG_20232 o orçamento **ainda
apertava em 2960**, e isso está registrado na seção 4.

Adotar 1480 **exige uma nova campanha de sintonia**. A configuração 110 da rodada
02 da campanha `irace_final_vix_01` foi sintonizada em 740 e não é transferível
sem verificação: `razao_declinio` entra na derivação `beta = rho^(1/I)`, e o
domínio de `selecao_reativa_b` era limitado pelo horizonte antigo (seção 6).

## 2. Regra de decisão, fixada ANTES de rodar o piloto

Registrada em conversa em 18/09, antes da execução, para que a escolha do
horizonte não fosse feita olhando o resultado.

| Condição | Decisão |
|---|---|
| 1480 vence 740 com p < 0,05 em ao menos uma instância de treino, e não perde na outra | adotar 1480 |
| Nenhuma instância mostra vantagem de 1480 | manter 740 |
| 2960 vence 1480 com p < 0,05 | só então considerar 2960 |

## 3. Proveniência

Dois pilotos, mesmo desenho, mesma configuração, apenas as instâncias diferem.

| | piloto de teste | piloto de treino |
|---|---|---|
| Campanha | `piloto_orc_c110` | `piloto_horizonte_treino_c110` |
| Área | `outputs/completas/ufes/alns/` | `outputs/completas/ufes/alns/` |
| Instâncias | ALG_20241, VIX_20241 (`test.txt`) | ALG_20232, VIX_20232 (`train.txt`) |
| Sementes ALNS | 90001–90010 | 91001–91010 |
| Orçamentos | 740 / 1480 / 2960 | 740 / 1480 / 2960 |
| Execuções | 60 | 60 |
| TOML | `config/ufes/experimento_piloto_orcamento_r02_c110.toml` | `config/ufes/experimento_piloto_horizonte_treino_c110.toml` |
| Papel | exploratório, **não** decide | **decide** |

Configuração em ambos: elite `.ID. = 110` da rodada 02 de `irace_final_vix_01`,
extraída de `tmp/analise_vix_20260917/rodada_02/elites.csv`. O bloco
`[parametros.alns]` dos dois TOML foi conferido por diff e é idêntico.

Solução inicial em ambos: a congelada de produção, semente 42, a mesma que o
irace usou (`outputs/iniciais/ufes/iniciais_producao_20260909/construtivos`).

**O piloto de teste não decide nada.** Usá-lo para escolher o horizonte
transformaria `test.txt` em conjunto de validação. Ele fica no registro como
evidência exploratória e como termo de comparação, nada além disso.

Ferramentas: execução por `scripts/experimentos/avaliar_orcamentos.py`; leitura e
teste estatístico por `tmp/exploratorio_20260917/ler_piloto_orcamento.py`.

## 4. Resultados

FO por instância e orçamento, 10 sementes cada. Fonte: saída do leitor sobre as
duas campanhas, 18/09.

| instância | orç. | FO média | desvio | melhor | eventos de melhoria | última melhoria | % do orç. |
|---|---:|---:|---:|---:|---:|---:|---:|
| ALG_20232 | 740 | 1324,5 | 11,89 | 1310 | 13,7 | 573 | 77,4% |
| ALG_20232 | 1480 | 1311,5 | 9,73 | 1295 | 17,0 | 1055 | 71,3% |
| ALG_20232 | 2960 | 1305,5 | 5,50 | 1300 | 18,7 | 2146 | 72,5% |
| VIX_20232 | 740 | 135,0 | **0,00** | 135 | 7,4 | 169 | 22,8% |
| VIX_20232 | 1480 | 134,5 | 1,58 | 130 | 7,6 | 335 | 22,6% |
| VIX_20232 | 2960 | 134,0 | 2,11 | 130 | 8,0 | 586 | 19,8% |
| ALG_20241 | 740 | 124,0 | 5,68 | 115 | 15,0 | 531 | 71,8% |
| ALG_20241 | 1480 | 118,5 | 2,42 | 115 | 15,5 | 881 | 59,5% |
| ALG_20241 | 2960 | 119,5 | 2,84 | 115 | 15,6 | 994 | 33,6% |
| VIX_20241 | 740 | 34,0 | 2,11 | 30 | 7,9 | 133 | 18,0% |
| VIX_20241 | 1480 | 33,5 | 2,42 | 30 | 8,0 | 152 | 10,3% |
| VIX_20241 | 2960 | 33,5 | 2,42 | 30 | 8,0 | 322 | 10,9% |

Wilcoxon dos postos sinalizados, pareado por semente, exato por enumeração de
sinais, bilateral. Implementação em `ler_piloto_orcamento.py`, sem scipy, mesma
abordagem de `tuning/irace/bin/confrontar_configuracoes.py`.

| instância | comparação | vitórias | empates | Hodges-Lehmann | p |
|---|---|---|---:|---:|---:|
| **ALG_20232** | 1480 vs 740 | 7 a 0 | 3 | −17,50 | **0,0156** |
| ALG_20232 | 2960 vs 740 | 7 a 0 | 3 | −27,50 | **0,0156** |
| ALG_20232 | 2960 vs 1480 | 5 a 2 | 3 | −8,75 | 0,1094 |
| VIX_20232 | 1480 vs 740 | 1 a 0 | 9 | −5,00 | 1,0000 |
| VIX_20232 | 2960 vs 740 | 2 a 0 | 8 | −5,00 | 0,5000 |
| VIX_20232 | 2960 vs 1480 | 2 a 1 | 7 | −2,50 | 1,0000 |
| ALG_20241 | 1480 vs 740 | 7 a 0 | 3 | −7,50 | **0,0156** |
| ALG_20241 | 2960 vs 740 | 8 a 2 | 0 | −5,00 | 0,0742 |
| ALG_20241 | 2960 vs 1480 | 2 a 4 | 4 | +0,00 | 0,6875 |
| VIX_20241 | 1480 vs 740 | 2 a 1 | 7 | −2,50 | 1,0000 |
| VIX_20241 | 2960 vs 740 | 2 a 1 | 7 | −2,50 | 1,0000 |
| VIX_20241 | 2960 vs 1480 | 1 a 1 | 8 | +0,00 | 1,0000 |

A regra da seção 2 é satisfeita: ALG_20232 dá p = 0,0156 para 1480 sobre 740, e
VIX_20232 não perde. A terceira linha da regra não é satisfeita.

### O que a regra não captura

Em ALG_20232 o orçamento **ainda aperta em 2960**, e três diagnósticos
independentes dizem isso:

- **0 de 10** sementes terminaram até a iteração 1480 quando dispunham de 2960.
  Em ALG_20241, para comparação, foram 8 de 10.
- A última melhoria, como fração do orçamento, fica estável em 77,4% / 71,3% /
  72,5%. Em ALG_20241 ela desaba de 71,8% para 33,6%, que é a assinatura da
  saturação. Estabilidade é a assinatura do contrário.
- Os eventos de melhoria crescem de 13,7 para 18,7. Em ALG_20241 ficam planos
  (15,0 → 15,6).

O teste de 1480 contra 2960 **não podia** detectar isso: com 5 a 2 e 3 empates
restam 7 pares não nulos, e com 7 pares o menor p bilateral alcançável é
2/2⁷ = 0,0156, o que exige 7 a 0. Um placar de 5 a 2 nunca cruza 0,05, quaisquer
que sejam os valores. Falta de poder, não evidência de igualdade.

**Não se deve acrescentar sementes agora para tentar baixar esse p.** Escolher o
tamanho da amostra depois de ver o resultado invalida o p que sair. Se a pergunta
for retomada, é experimento novo, com sementes próprias e tamanho declarado antes.

## 5. Por que 1480 e não 2960

Custo-benefício em ALG_20232, a instância que discrimina:

| passo | ganho de FO | ganho relativo | tempo por semente, as duas instâncias |
|---|---:|---:|---|
| 740 → 1480 | 13,0 | 0,98% | 198 s → 381 s (1,9×) |
| 1480 → 2960 | 6,0 | 0,45% | 381 s → 809 s (2,1×) |

A parede de uma campanha de irace é linear em `I`. Adotar 2960 multiplicaria a
campanha por quatro em relação a 740, por 0,45% adicionais de FO.

## 6. Consequências no espaço de busca

### 6.1 `razao_declinio`: nada muda, e isso é o resultado esperado

rho é **invariante ao horizonte por construção** (decisão D9, 02/09): como
T_min = rho·T₀ e beta = rho^(1/I), a trajetória em tempo normalizado t = i/I é
rho^t, a mesma em qualquer I. O domínio (0,0001, 0,1) e o default 0,0476 seguem
válidos. Foi exatamente para isso que rho substituiu `taxa_resfriamento` e
`temperatura_minima`.

O **valor sintonizado** 0,005686, esse sim, foi escolhido em I = 740 e precisa
ser re-sintonizado. É a campanha, não uma edição de arquivo.

### 6.2 `selecao_reativa_b`: teto 140 → 290

Os dois critérios de projeto estão em `docs/espaco_de_busca.md`, seção 9:

    m = B / P          >= 5     amostras por operador por segmento
    floor((I-1) / B)   >= 5     atualizações que ainda afetam escolhas

O piso não depende do horizonte: 5P = 5 × 16 = 80. O teto depende:

| I | maior B com 5 atualizações | teto adotado |
|---:|---:|---:|
| 740 | 147,8 | 140 |
| 1480 | 295,8 | 290 |

Conferido: com B = 290 e I = 1480 são floor(1479/290) = 5 atualizações e
m = 18,1 amostras. Com B = 296 caem para 4.

**Havia sinal de que o teto de 140 apertava.** Nas 50 elites finais das 10
rodadas de `irace_final_vix_01` (fonte: `tmp/analise_vix_20260917/rodada_*/elites.csv`):

| estatística de B | valor |
|---|---|
| mediana | 124 |
| 3º quartil | 129 |
| elites com B ≥ 120 | 33 de 50 |
| elites com B ≥ 135 | 5 de 50 |
| elites com B ≤ 85 | 1 de 50 |

Dois terços no terço superior e uma única encostando no piso. Compatível com teto
limitante, não com ótimo interior. **Não é prova**: pode refletir correlação com
outros parâmetros.

## 7. Achado colateral, não relacionado ao horizonte

**O piso do domínio de `razao_declinio` aparenta estar apertando.** Nas mesmas 50
elites: 45 com rho < 0,01, **8 coladas no piso** (rho ≤ 0,0002, com piso 0,0001),
mediana 0,000708, contra o default 0,0476. O sintonizador foi duas ordens de
grandeza abaixo do default e 16% das elites bateram no limite inferior.

Isso levanta uma pergunta sobre o método, não só sobre o domínio: rho → 0 leva
T_min → 0 e o critério de aceitação para perto de descida pura. Se o irace empurra
nessa direção, a hipótese a testar é que o recozimento simulado esteja
contribuindo pouco nestas instâncias. Alargar o piso sem testar isso troca um
limite arbitrário por outro.

**Não aplicado.** Está preparado e desarmado em
`tuning/irace/scenarios/alns_reativo_1480/parameters.txt`. Ver seção 9.

## 8. Verificações que saíram de brinde

**O pipeline reproduz o regime da campanha.** A campanha do irace reportou, para a
config 110, média 1316,15 em ALG_20232 e 135,77 em VIX_20232 com 13 sementes
(fonte: `03_leitura_estatistica.md` em `outputs/completas/ufes/alns/irace_final_vix_01/derivadas/`).
O piloto de 18/09, com 10 sementes novas, código já refatorado e orçamento 740,
deu **1324,50** e **135,00**. Em ALG a diferença é 0,7 desvio-padrão; em VIX é
praticamente nula. Validação que faltava depois da reorganização do `timetable/`.

**VIX_20232 no orçamento 740 teve desvio zero:** as dez sementes deram exatamente
135. Com 7,4 eventos de melhoria e a última na iteração 169 em mediana, a busca
converge cedo para um atrator forte. Uma instância de treino que não distingue
nada com dez sementes limita o que o irace consegue aprender nela. Registrar.

**Os horizontes necessários escalam com a instância.**

| instância | disciplinas | satura em |
|---|---:|---|
| ALG_20232 | 50 | não saturou até 2960 |
| ALG_20241 | 43 | ~1480 |
| VIX_20241 | 38 | bem antes de 740 |
| VIX_20232 | 33 | bem antes de 740 |

Um horizonte único é compromisso, não ótimo: favorece as instâncias pequenas e
penaliza a maior. Declarar como limitação do protocolo.

## 9. Decisões em aberto

**(a) Alargar o piso de `razao_declinio` na nova campanha?**

- *Alargar para (0,000001, 0,1).* Remove um limite que 16% das elites tocaram.
  Custo: muda dois domínios na mesma campanha, e o efeito de cada um deixa de ser
  separável.
- *Manter (0,0001, 0,1).* A nova campanha difere da anterior em uma única
  dimensão, o horizonte, e continua comparável com `irace_final_vix_01`. Custo: a
  campanha nova herda o mesmo limite suspeito.
- **Recomendação: manter.** Rodar a campanha de 1480 com um só fator alterado, e
  tratar o piso de rho como estudo próprio depois, junto com a pergunta de se o
  recozimento está contribuindo. A linha alternativa já está escrita e comentada
  no `parameters.txt`.

**(b) `maxExperiments` da nova campanha.**

- *Manter 2400.* Cumpre a regra de bolso do projeto (200 avaliações por
  parâmetro; 10 parâmetros pedem 2000). Custo: a parede dobra em relação a 740,
  porque cada avaliação custa o dobro. A campanha de 10 rodadas de `irace_final_vix_01`
  levou cerca de 3 dias (manifesto de 14/09, análise de 17/09); a de 1480 deve
  levar da ordem de 6, estimativa por proporcionalidade, não medida.
- *Reduzir para caber no mesmo tempo.* Cairia abaixo da regra de bolso.
- **Recomendação: manter 2400 e aceitar os ~6 dias.** Reduzir o orçamento de
  sintonia para pagar o aumento do orçamento de execução anula o motivo da
  mudança.

**(c) Resolver 1480 contra 2960 em ALG_20232.** Em aberto por falta de poder, não
por evidência de empate. Se for retomado: experimento novo, sementes próprias,
tamanho declarado antes, e provavelmente incluindo 5920 para ver onde satura.

**(d) Horizonte por instância.** Descartado por ora: quebraria a comparabilidade
entre instâncias e a estrutura da campanha. Fica como limitação declarada.

## 10. Estado

| Item | Estado |
|---|---|
| Piloto de teste (`piloto_orc_c110`, 60 execuções) | feito, 17/09 |
| Piloto de treino (`piloto_horizonte_treino_c110`, 60 execuções) | feito, 18/09 |
| Regra de decisão fixada antes de rodar | feito |
| Decisão registrada | feito, este documento |
| `config/ufes/experimento.toml` em 1480 | feito |
| Cenário `alns_reativo_1480` criado | feito |
| Padrão dos launchers apontando para 1480 | feito |
| **Campanha de sintonia em 1480** | **pendente, ~6 dias de CPU** |
| Extrair elites, gerar TOML sintonizado | pendente, depende da campanha |
| Confronto default × sintonizado no teste | pendente, depende da campanha |
| Nota de atualização em `docs/espaco_de_busca.md` e `docs/EXPERIMENTOS.md` | feito |
| Padrões de `timetable/experiments/irace_campanha.py` em 1480 | feito |
| Reescrever as derivações de `espaco_de_busca.md` para I = 1480 | pendente, as tabelas seguem escritas para 740 |
| Estudo do piso de rho e da contribuição do SA | pendente, seção 9(a) |
