# Execução da campanha ALNS UFES por tempo

- [ ] **Campanha a executar.** Avaliar a configuração já selecionada pelo irace,
  `r03_c374`, com **180 segundos de busca por execução** nas **10 instâncias reais
  da UFES**, usando **20 sementes por instância**. São **200 execuções** com os
  parâmetros fixos. O único critério automático de parada é o tempo. O valor
  **740** serve exclusivamente para calcular o resfriamento.

- Máquina: BRISINGR, `.venv` da raiz, Python 3.11.9.
- Configuração: `r03_c374`; construção com semente 42 e inicial salva por instância.
- Sementes ALNS: `20261201` a `20261220`.
- O horizonte de 740 controla somente o resfriamento. Atingir Tmin não encerra a busca.
- Nova campanha: `ufes_20_sementes_180s`, protocolo versão 2.
- Toy-UFES não integra essas 200 execuções. O script auxiliar `tmp/executar_toy_180s.py`
  foi removido a pedido do autor; a Toy pode ser executada pela CLI geral.

## Antes de preparar

Os comandos preservados exigem revisão experimental limpa e commitada contendo
as alterações do protocolo temporal. Não iniciar enquanto houver mudanças pendentes
nos caminhos protegidos. Não alterar código ou dependências durante a campanha.

```powershell
Set-Location "C:\Users\Vitor\Documents\Mestrado UFES\Problema-de-Tabela-Horario"
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"

# Somente conferência, sem executar buscas.
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --conferir

# Apenas após a revisão estar commitada; cria um novo plano, sem executar buscas.
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --preparar ufes_20_sementes_180s

# Inicia ou retoma exclusivamente o novo lote temporal.
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --executar ufes_20_sementes_180s
```

Uma retomada pula somente execuções completas do mesmo plano temporal. Tentativas
interrompidas são preservadas e refeitas desde a inicial, com a mesma semente e outro
identificador. Atingir 180 s é conclusão normal; não exige atingir 740 ou 1480 iterações.
O prazo é cooperativo: operações em andamento podem causar uma pequena ultrapassagem.

## Resultados existentes

A campanha `outputs/ufes/alns/campanhas/ufes_20_sementes_1480/` permanece preservada
com seu orçamento por iterações e sua revisão original. Não alterar seu plano, seus
manifestos ou registros para convertê-la ao regime temporal. Seus resultados não
contam como execuções concluídas do novo lote de 180 s. Uma eventual retomada antiga
exige o checkout da revisão declarada no plano antigo, conforme o guia de execução.

O novo lote registra plano, sementes, parâmetros, revisão, ambiente, histórico da FO,
tempo de cada melhoria e motivo de parada. As saídas incluem `execucoes.csv`,
`eventos_fo.csv` e `resumo.json`/`resumo.csv`. O artigo precisa ser atualizado a partir
dos resultados reais do protocolo correspondente; não é atualizado automaticamente.

Referências: [experimentos](docs/EXPERIMENTOS.md) e
[execução no Windows](docs/EXECUCAO_WINDOWS.md).
