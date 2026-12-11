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

Os 288 pilotos estão concluídos. No checkout original da VIX, preservar a revisão
`2477d81`, a DLL, as iniciais, as medições e as pastas de campanha até conferir
a transição. A cópia da Brisingr contém quatro arquivos do pacote e o consolidado.
A VIX guarda os certificados, recibos e registros que o coordenador consulta.

### Conferência antes de trocar a revisão

Copiar o pacote local `pos_pilotos_iccsa.bundle` para a pasta **vizinha** ao
checkout da VIX. Na raiz do checkout, verificar que a máquina está livre e que
a branch ativa é `development`. O bloco lê o script do commit entregue e o
executa com os módulos da revisão **ainda instalada**.
Ele confere o SHA-256 do manifesto e a assinatura do checkout efetivamente usado
no piloto. O recibo de hashes individuais é gravado na pasta do novo estudo térmico.

```powershell
git status --short --branch
if ((git branch --show-current) -ne 'development') { throw 'Conferir a branch.' }
git diff --quiet HEAD --
if ($LASTEXITCODE -ne 0) { throw 'Preservar e conferir as alterações locais.' }
git bundle verify ..\pos_pilotos_iccsa.bundle
if ($LASTEXITCODE -ne 0) { throw 'Pacote incompatível com o checkout.' }
git fetch ..\pos_pilotos_iccsa.bundle development
if ($LASTEXITCODE -ne 0) { throw 'Falha ao ler a revisão entregue.' }
$entrega = git rev-parse FETCH_HEAD
git cat-file -e "${entrega}:scripts/manutencao/conferir_transicao_iccsa.py"
if ($LASTEXITCODE -ne 0) { throw 'A revisão entregue está incompleta.' }
git show "${entrega}:scripts/manutencao/conferir_transicao_iccsa.py" | .\.venv\Scripts\python.exe -
if ($LASTEXITCODE -ne 0) { throw 'Conferir o recibo na revisão original.' }
git merge --ff-only $entrega
if ($LASTEXITCODE -ne 0) { throw 'As revisões divergiram.' }
.\.venv\Scripts\python.exe -m timetable.experiments.pos_pilotos_iccsa conferir
```

O bundle incremental parte do commit dos pilotos `2477d81` e inclui o consolidado
de `b611491`. Se a mesma entrega já estiver publicada em `origin/development`,
usar `git fetch origin development` no lugar da verificação e leitura do bundle
e confirmar que `$entrega` corresponde ao hash informado na entrega.

O coordenador compara os arquivos de orquestração alterados com os objetos Git
declarados na transição e recompõe a assinatura original das entradas e do
código de busca. Confere ambiente, compilação da API, calibração ITC e os três
registros sem incumbente. Cada campanha nova grava sua própria revisão. A
retomada usa essa mesma revisão e os recibos dessa campanha.
[Conferência da transição](../../scripts/manutencao/conferir_transicao_iccsa.py) ·
[Blocos de execução e janelas](README.md#execução-a-partir-dos-pilotos-concluídos).

A auditoria do histórico das seis reservadas está registrada no item 6b. As listas de
sementes dos novos blocos têm auditoria própria, com identificação do acervo consultado
em cada máquina. A ocupação da VIX deve ser reconferida no início de cada janela.
[Pendências](../PENDENCIAS.md).
