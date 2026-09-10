# Validação do cenário e preparação do piloto — 10/09/2026

O código e a documentação foram preparados para o cenário `alns_reativo_740`.
O ALNS e a semântica das restrições não foram alterados. O cenário anterior e
cópias da documentação e dos wrappers anteriores foram preservados.

## Verificações executadas

- Python 3.11.9 e `PYTHONHASHSEED=0`.
- Suíte completa inicial: **563 passaram e 1 falhou**. A falha apontou duas
  âncoras do verificador documental: capitalização de “Dos” e quebra de linha
  depois de “aproximadamente”. Os padrões foram atualizados, mantendo os números
  esperados derivados do código. Reexecução dos testes de consistência e protocolo:
  **7 passaram**, incluindo o teste antes falho. Nenhuma falha ficou pendente.
- Verificador documental: **34 declarações conferidas**.
- `irace --check`: aprovado no irace 4.4.3.dd8d85f / R 4.6.1, com orçamento
  reduzido de duas iterações. Três chamadas reais ao wrapper receberam B=100,
  122 e 121, e kappa=5, 3,727970 e 1,371285. Houve avisos de locale do R,
  sem falha do cenário. Essa verificação não mede qualidade da busca.
- Teste de regressão do wrapper Windows: variável antiga de ambiente B=777
  não sobrescreve o B=80 enviado pela configuração. Sintaxe dos dois scripts
  Bash conferida com `bash -n`.
- Duas execuções Toy, referência e configuração sorteada, semente 42:
  ambas completaram 740 iterações e produziram solução factível com FO 35.
- A referência reproduziu exatamente a solução final, a avaliação e toda a
  trajetória não temporal da linha de base. FO inicial 40, final 35; onze aulas
  alteradas. Componente final: estabilidade de horário 35, demais componentes
  zero. Nenhuma alteração de comportamento identificada nessa regressão.
- Tempo ALNS da referência: 2,22 s na linha de base e 5,10 s no teste paralelo;
  configuração sorteada: 11,15 s. As condições de concorrência diferem;
  esses números não sustentam conclusão de aceleração ou regressão de custo.
- Artigo e dissertação compilados pelo latexmk; trechos novos revisados por
  renderização. Sem citações indefinidas ou caixas excedendo a margem nos logs
  finais; permanecem avisos de pacotes e espaçamento do material existente.
- Planilha regenerada pelo script do projeto; quatro abas renderizadas e fórmulas
  de contagem recalculadas para conferência, sem erros identificados.

As evidências locais estão em `outputs/validacao_irace_740_20260910`, inclusive
`comparacao_referencia.json` e os registros canônicos do piloto Toy. Uma primeira
tentativa de preparo Toy falhou na captura das dependências via pip, antes de
executar ALNS; foi preservada. A captura foi substituída pela leitura de metadados
instalados, e a segunda tentativa completou o fluxo.

## Plano entregue, ainda não executado

Pasta: `outputs/piloto_irace_740_20260910`.

- 12 configurações: referência mais 11 sorteadas, semente de amostragem 20260910.
- Sementes ALNS: 20260910, 20260911, 20260912, 20260913 e 20260914.
- Instâncias: ALG_20232 e VIX_20232; iniciais salvas com semente de construção 42.
- 120 tarefas; 740 iterações; estagnação desativada; teto de segurança 2400 s.
- Seis processos concorrentes; 109 arquivos congelados com hashes conferidos.
- Nenhuma execução de treino deste plano foi iniciada nesta preparação.

O plano já existe: **não repetir o comando de preparo com a mesma pasta**.
Na raiz do projeto, PowerShell:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --executar outputs/piloto_irace_740_20260910
```

Ao terminar, o executor grava `resumo.json`. A análise deve conferir completude,
factibilidade, dispersão por instância, custo, remoções efetivas, candidatas
incompletas e aceitação tardia antes de confirmar os domínios para o racing.
O piloto não estima contribuição causal de cada parâmetro nem substitui a
avaliação final com sementes novas e conjunto temporal reservado.
