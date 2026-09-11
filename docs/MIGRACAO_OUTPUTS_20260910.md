# Migração dos resultados — 10/09/2026

A migração reduziu a raiz de `outputs` de 26 para sete subpastas. Foram movidos
20 conjuntos e compactados sete históricos. Nos conjuntos migrados, 2.699 arquivos
passaram a 1.485 arquivos físicos, preservando todos os conteúdos; o volume caiu
de 435,08 MiB para 224,45 MiB (economia de aproximadamente 210,63 MiB).
Esses totais excluem as categorias que já existiam e não foram migradas.

## Onde encontrar

Todos os caminhos abaixo são relativos a `outputs/`.

| Caminho antigo | Caminho atual |
| --- | --- |
| `piloto_irace_740_20260910/` | `pilotos/irace_740_20260910/` |
| `construtivos/<instancia>/` | `construtivos/legado_20260907/<instancia>/` |
| `construtivos_periodos_vagos_20260909/` | `construtivos/periodos_vagos_20260909/` |
| `construtivos_avaliacao_20260909/` | `construtivos/avaliacao_20260909/` |
| `construtivos_pesos_unificados_20260908/` | `construtivos/pesos_unificados_20260908/` |
| `construtivos_fixas_BRISINGR-20260908_114314/` | `construtivos/fixas_BRISINGR-20260908_114314/` |
| `estudo_20260908/`, `perfil_20260908/`, `transferencia_20260908/` | `campanhas/historicas/<mesmo_nome>/` |
| `solucoes/`, `baselines/` | `referencias/<mesmo_nome>/` |
| `execucoes/` | `referencias/execucoes_ate_20260910/` |
| `validacao_irace_740_20260910/` | `referencias/validacao_irace_740_20260910/` |
| `comparacoes/`, `avaliacao_parametros_irace_20260910/` | `results/<mesmo_nome>/` |

Os seguintes conjuntos estão em `arquivo/historicos/<nome>.zip`:

- `ablacao_BRISINGR-20260908_114314`
- `baseline_BRISINGR-20260908_032024`
- `avaliacao_manual_20260908_164123`
- `periodos_vagos_20260909`
- `revisao_contratos_20260909`
- `verificacao_avaliacao_20260909`
- `tuning_ate_20260910` (antiga pasta `tuning`)

Cada ZIP contém o conteúdo da pasta original, sem uma pasta externa adicional.
Para consultar, abrir o ZIP; para executar ferramentas antigas, extrair em destino
separado e informar seus caminhos explicitamente. Os ZIPs da migração são arquivos
históricos, não pacotes do protocolo `fechar_campanha.py`; a conferência é a seguir.

## Integridade e reprodução

O plano completo está em [migracao_outputs_20260910.json](migracao_outputs_20260910.json).
O manifesto em `outputs/arquivo/migracao_20260910/manifesto.json` registra cada arquivo,
tamanho, SHA-256, origem, destino e resultado da operação. Para conferir novamente:

```powershell
.\scripts\migrar_outputs_20260910.ps1 -Conferir
```

`-Aplicar` é uma operação única, voltada ao layout anterior; recusa uma migração já
iniciada e destinos existentes. Para recuperar uma execução interrompida, consultar
o estado de cada item no manifesto antes de qualquer ação. Não apagar o manifesto.

O piloto foi validado no destino: 109 fontes conferidas, 120 registros lidos e
resumo recalculado idêntico ao original, sem escrever no piloto. As iniciais de
treino vigentes são idênticas às cópias congeladas. A conferência derivada fica em
`outputs/testes/migracao/atual/`, sendo substituível como os demais testes.

Planos, manifestos, fontes e JSONs científicos não foram reescritos. Caminhos
absolutos ou comandos antigos dentro deles documentam a execução original; o índice
acima traduz sua localização. Métricas históricas continuam históricas e não devem
ser reinterpretadas pela configuração vigente.

Os scripts operacionais, configurações e guias de uso passaram a indicar os novos
caminhos. As pastas internas `outputs/execucoes` de campanhas congeladas mantêm seu
formato canônico. Chamadas diretas ao runner na raiz usam `outputs/results/execucoes`;
a CLI continua usando a política de testes/preservação. Irace sem nome de campanha
usa `outputs/campanhas/irace/<cenario>/<carimbo>` e `-Recuperar auto` busca essa área.

## Git e segundo computador

Os artefatos anteriormente versionados permanecem incluídos no Git em seus novos
caminhos ou nos ZIPs correspondentes. As exceções de `.gitignore` preservam essa
continuidade sem incluir automaticamente o piloto completo, novas campanhas e logs.
O manifesto da migração é versionável. Para dados antes ignorados, continua necessário
copiar o piloto e as iniciais entre máquinas, conforme [o guia](SEGUNDO_COMPUTADOR.md).
Os conteúdos científicos nos novos caminhos usam `-text` em `.gitattributes`,
evitando conversões LF/CRLF que alterariam os hashes em outro checkout.

As sete pastas de históricos compactados já foram retiradas. Não excluir `arquivo/`:
é onde estão os conteúdos preservados, não uma segunda cópia descartável.
