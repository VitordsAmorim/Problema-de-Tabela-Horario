# Entrega 1 · Acervo e preparação da VIX

As seis iniciais UFES, as duas configurações de referência e as entradas dos pilotos
chegam à VIX pelo Git. A preparação deve medir localmente a construção creditada à UFES e
preparar as iniciais do ITC. Os arquivos históricos abaixo servem à escrita e à auditoria
na Brisingr. Combinar a janela de máquina pelo [registro do projeto](../PENDENCIAS.md).

## Acervo conferido na Brisingr

| Evidência | Conferência executada | Disponibilidade para o ICCSA |
|---|---|---|
| Iniciais UFES do treino | Os seis arquivos coincidem com os seis SHA-256 do perfil. O manifesto do conjunto tem SHA-256 `b0203e3b77e196959d5117f3b05f9698b3c667680252d24ff36078b61e996fa8`. | Git, em [referências de treino 3×3](../../data/pacotes_instancias/ufes/referencias_irace_treino_3x3/manifesto.json). |
| ALNS UFES `r02_elite004`, escolhido a 180 s | Conferidos o hash da ficha e os três hashes de origem do manifesto, resumo e conclusão no recorte local `outputs/ufes/alns/irace/alns_ufes_11_vix_5dias/`. | [Ficha com parâmetros e procedência](../../config/ufes/alns_r02_brisingr.json) no Git. |
| BRKGA UFES `r02_elite002`, uma chave, escolhido a 600 s | Conferidos o hash da ficha e os sete hashes de origem de orçamento, parâmetros, elites e seleção na entrega externa `brkga_api_uma_chave_vix_5dias_600s_treino_3x3/`. | [Ficha do BRKGA](../../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_irace_uma_chave_600s.json) no Git. |
| Referência Manual | Seis grades factíveis de Vitória, 456 aulas. As seis planilhas e os três arquivos de publicação conferem com os hashes do manifesto. | [Referência e resultados](../../outputs/ufes/referencia_ufes/README.md) no Git. |
| Referência MILP | Leitura pela API do acervo dos 39 registros de `referencia_milp_ufes_3600s` e dos 14 da extensão `tempo_ate_otimo_milp_ufes_10800s`. O consolidado do primeiro lote registra pelo menos um ótimo comprovado para cada uma das 12 reais e a Toy. | Manter as coleções em `outputs/ufes/milp/campanhas/` na Brisingr para consulta dos certificados. |
| Comparação UFES de 48 h | O resumo registra 960 buscas concluídas, 920 factíveis, com 40 sementes. O ZIP de origem passou na leitura integral e no CRC. | [Resumo usado no SBPO](../../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/resumo_ufes_vix_48h.json) no Git. Identificar no rascunho ICCSA como dado provisório da campanha SBPO. |
| Acervos históricos dos dois problemas | Na UFES, as seis árvores conferem com o índice, incluindo 4.301 arquivos. No ITC, os 61 arquivos dos seis conjuntos conferem em SHA-256. | Preservar `outputs/acervo/{ufes,itc}/legacy/` na Brisingr para consulta. |

O índice geral `outputs/acervo/indice.json` ainda identifica nove pacotes históricos cujos
ZIPs estão ausentes nos caminhos nele registrados. No ITC, o índice local explicita duas
lacunas: o pacote completo das 252 execuções de diagnóstico e os objetos das 14 iniciais
de um piloto antigo. O resumo preservado e os índices identificam seu alcance histórico.

As cinco sementes de busca do piloto não apareceram na consulta aos arquivos de texto
dos resultados disponíveis na Brisingr, nos worktrees, nas entregas externas e nos oito
ZIPs abaixo. Essa consulta cobre os arquivos pesquisáveis recebidos nesta máquina.

Em 11/12/2026, a auditoria dos planos, pedidos, conclusões e registros deste checkout
conferiu as sementes UFES `76381011`, `76381012` e `76381013` em 3.538 arquivos de
metadados e 6.485 registros, dos quais 6.085 eram de busca. A auditoria também percorreu
432 linhas em três arquivos `sementes.csv` das rodadas do irace UFES. No ITC, conferiu `862601`
e `862602` em 34 arquivos de metadados e 330 registros de busca. Houve zero colisões
nos dois grupos. A consulta lê a semente gravada no registro de execução e verifica os
hashes das coleções e dos ponteiros. Assim foi possível conferir inclusive a semente 11
do registro histórico de `comp01`, cuja grade inicial está ausente. A confirmação na
VIX exige repetir a consulta sobre o acervo próprio daquela máquina.

### Entregas compactadas

A leitura integral dos oito ZIPs abaixo conferiu o CRC de todos os arquivos internos.
`../` designa a pasta vizinha ao checkout **na Brisingr**. A última linha identifica o
ZIP dentro do acervo ITC. Os prefixos SHA-256 servem para localizar a cópia conferida.

| ZIP | Arquivos | SHA-256, primeiros 16 dígitos |
|---|---:|---|
| `comparacao_alns_brkga_vix_18h.zip` | 791 | `0de1049a85fd36da` |
| `comparacao_alns_brkga_vix_48h.zip` | 1.991 | `5cb02a54f443d08f` |
| `sintonia_irace_ufes_vix_essencial.zip` | 9 | `7981f21cd67ddafc` |
| `../brkga_api_uma_chave_r02_vix_180s_5sementes.zip` | 207 | `6bcdc3a88ceeae51` |
| `../brkga_api_uma_chave_vix_5dias_600s_treino_3x3.zip` | 1.860 | `4d5541336f1f54db` |
| `../comparacao_alns_brkga_vix_24h.zip` | 1.013 | `313de5372626915f` |
| `../resultados_vix_5dias_20261123_172012.zip` | 10.592 | `476639c57aa2d1f4` |
| `outputs/acervo/itc/legacy/alns/irace/orcamentos_360_720_1440_2880_s101_211_307_anterior.zip` | 19 | `0b655a2301655211` |

A conferência complementar das cinco sementes nos oito ZIPs encontrou **zero colisões**.
Foram lidos 5.410 arquivos JSON/TOML, 13 CSVs com colunas de sementes (11.087 linhas)
e 5.103 bancos SQLite. Os hashes dos 35.498 itens dos bancos conferiram. Entre os
registros lógicos havia 5.226 buscas com semente, sendo 3.131 ALNS e 2.095 BRKGA.
Em dez arquivos de rodada do irace, a leitura de Rdata recuperou 1.429 pares
instância–semente, incluindo cópias. Um Rdata adicional continha somente parâmetros
de elite. Dois CSVs da entrega expandida ao lado do checkout trouxeram mais 216 linhas
conferidas. Há cópias entre os suportes, portanto essas contagens descrevem a cobertura
da auditoria. [Conferência dos arquivos do checkout](#acervo-conferido-na-brisingr).

[Layout de saídas e acervo](../../outputs/README.md) ·
[Destino e modelo do artigo ICCSA](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md).

## Ordem de execução na VIX

### 1. Sincronizar a cópia de trabalho

No **PowerShell da VIX**, com as campanhas anteriores encerradas, execute o bloco
abaixo no checkout existente. Ele traz a `development` publicada na Brisingr e confere
se a revisão local coincide com o remoto. O Git preserva a `.venv` e os resultados
ignorados. Se a cópia tiver mudanças rastreadas ou commits locais divergentes, o bloco
interrompe a atualização. Compare o hash impresso com o da entrega antes de lançar buscas.

```powershell
Set-Location -LiteralPath 'C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario' -ErrorAction Stop
git status --short --branch
git diff --quiet HEAD --
if ($LASTEXITCODE -ne 0) { throw 'Conferir as alterações locais antes de sincronizar.' }
git fetch origin development
if ($LASTEXITCODE -ne 0) { throw 'Falha ao consultar origin/development.' }
git switch development
if ($LASTEXITCODE -ne 0) { throw 'Falha ao selecionar a development.' }
git merge --ff-only origin/development
if ($LASTEXITCODE -ne 0) { throw 'As revisões divergiram. Conservar o checkout para conferência.' }
$revisaoPilotos = git rev-parse HEAD
if ($revisaoPilotos -ne (git rev-parse origin/development)) { throw 'A revisão local difere do remoto.' }
$revisaoPilotos
.\scripts\experimentos\pilotos_iccsa_vix.bat conferir
.\scripts\experimentos\pilotos_iccsa_vix.bat auditar-sementes
```

O comando `conferir` verifica a matriz, a revisão, a máquina, a versão do Python, as
dependências e a disponibilidade do compilador. O comando `auditar-sementes` consulta os
planos, sorteios de rodadas do irace e resultados presentes no checkout da própria máquina
e imprime um resumo para
UFES e ITC. Ambos os comandos podem ser usados com a campanha parada. Para concluir a
conferência das sementes na VIX, registrar a revisão e as contagens impressas para os
dois problemas. Uma colisão ou um erro de leitura interrompe a auditoria e identifica o
registro que precisa de revisão.

Para um checkout novo, criar a
`.venv` Python **3.11.9** e instalar o projeto conforme o [guia Windows](../EXECUCAO_WINDOWS.md#instalação).
O piloto usa `g++` para a API BRKGA e para o validador oficial. R e irace entram na entrega 3.

### 2. Executar os pilotos quando houver uma janela dedicada

Na mesma pasta, uma chamada executa as **36 buscas UFES e 252 buscas ITC**, uma por vez.
O prazo nominal soma **10 h 15 min 36 s**. Reservar também tempo para compilação, construção
e conferência das grades, inicialização de processos e persistência.

```powershell
.\scripts\experimentos\pilotos_iccsa_vix.bat executar
```

Para consultar o andamento em outro terminal, usar `pilotos_iccsa_vix.bat status` no
diretório do BAT ou chamá-lo pelo caminho acima com `status`. Após uma interrupção,
repetir `executar` na mesma revisão para aproveitar as buscas concluídas e certificadas.
A entrega do piloto termina em `outputs/ufes/alns/campanhas/pilotos_iccsa_vix/resumo_pilotos.json`,
acompanhada de `marcos_ufes.csv`, `ganhos_ufes.csv` e dos resumos por braço do ITC.

### 3. Ler os resultados antes da próxima fila

Usar os ganhos UFES para decidir o limite final e as medições ITC para fixar domínios,
horizonte e teto do irace. A [entrega 3](03-sintonia-itc.md) prepara a fila de sintonia.
A [entrega 4](04-avaliacao.md) usa dez sementes em cada instância de teste e a
[entrega 5](05-artigo.md) atualiza as tabelas. A promoção de uma revisão à `main` requer a
aprovação do autor pelo hash. A remoção dos resultados antigos da VIX é uma operação
separada da sincronização. Conferir o inventário local e o alvo exato antes dessa limpeza.
