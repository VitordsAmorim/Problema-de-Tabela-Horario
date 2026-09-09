# Situação do desenvolvimento — 08/09/2026

> **Atualização de 08/09/2026 — pesos e recursos:** perfil único obrigatório
> `config/pesos_soft.toml` adotado; os sete arquivos registram os mesmos pesos.
> VIX_20262 recebeu 10 salas e 4 laboratórios. A ausência de recursos deixou
> de ser pendência, mas a instância permanece em construção e fora dos estudos.
> `min_dias_trabalho` não será exigido, por decisão explícita do autor.
> As próximas campanhas precisam usar novas iniciais e a ponderação unificada.
> [Detalhamento](PESOS_UNIFICADOS_20260908.md).

O backlog anterior foi preservado em
[legacy/documentos_antes_20260908/docs/PENDENCIAS.md](../legacy/documentos_antes_20260908/docs/PENDENCIAS.md).
Resultados e afirmações desse arquivo pertencem às versões indicadas em cada registro.

## Escopo desta atualização

1. Vínculos curriculares repetidos: rejeitados pelo leitor.
2. Identificadores globais de recursos: colisões entre sala e laboratório rejeitadas.
3. Validação estrutural e numérica: implementada, com testes de entradas inválidas.
4. Progresso e Ctrl+C: incumbente salva como execução interrompida; retomada exata ainda não implementada.
5. Avaliação incremental: seis deltas e comparação com o cálculo completo; perfis pareados preservados.
6. Orçamento e transferência: estudo concluído de 200/740/1500; referência mantida em 740; elite histórica reavaliada separadamente.
7. Linha de base ampliada: 60 rodadas em quatro instâncias, cinco sementes e três horizontes; todas factíveis e sem cortes. Mais 24 rodadas pareadas de transferência concluídas.
9. Artigo e dissertação: reescritos e compilados, com tabelas geradas dos JSONs; artigo com 8 páginas (limite 14), dissertação com 26.
10. Dependências e verificação: `requirements-lock.txt`, hashes dos fontes no JSON e CI Windows.

Os resultados executados, comandos, contagens de testes e limitações ficam em
[ATUALIZACAO_20260908.md](ATUALIZACAO_20260908.md).
A existência de um workflow não significa que já foi executado no GitHub.

## Pendências e reabertura do item 11

- **Item 8 — dados e decisões institucionais.** Não alterar pesos, vínculos ou
  instâncias por inferência. A oferta VIX_20262 recebeu recursos, mas ainda tem dados institucionais pendentes;
  ALG_20261 mantém as pendências de capacidade, turnos e fixações já documentadas.
  Os responsáveis precisam confirmar essas informações antes de inclusão no estudo.
- **Item 11 — reaberto pelo autor.** Implementada a mobilidade de sala das aulas
  fixas sem sala explícita, preservando horário e docente da inicial. Salas
  explícitas continuam obrigatórias em todas as instâncias. O script de ablação
  foi corrigido e validado na Toy; a campanha de treinamento ainda está pendente.
  Ver [política, testes e comandos](FIXAS_E_ABLACAO_20260908.md).
  Ampliação do portfólio, seleção alternativa e limpeza abrangente continuam
  adiadas. Não promover várias alterações no mesmo experimento comparativo.
- **Próximos experimentos:** executar ablação no treino, decidir o portfólio,
  confirmar orçamento, rodar nova sintonia e experimentos definitivos. Atualizar
  os textos distinguindo os resultados anteriores dos obtidos com a política nova.
- **Comparação com a grade oficial da UFES:** o procedimento e as limitações
  metodológicas estão implementados, mas salas oficiais, semântica da sobrecarga,
  efeito da malha de duas horas, validação institucional das ocorrências e análise
  com múltiplas sementes permanecem pendentes. Ver
  [registro específico](COMPARACAO_REFERENCIA_UFES.md#pendências-para-retomada-futura).
  A decisão semântica já está tomada: somente `MATUTINO` + `NOTURNO` formam os
  extremos; `VESPERTINO` não pode ser usado como substituto de `NOTURNO`.

## Protocolo de sintonia vigente

**Espaço de busca:** **9 parâmetros**.
Nenhum parâmetro condicional: as 9 declarações são exercitadas no cenário.
O período reativo B permanece fixo em 100; 200 iterações não equivalem ao
horizonte de produção de 740. Manter a razão final de temperatura não prova
transferência de qualidade. Uma nova campanha completa sobre o modelo corrigido
não deve ser confundida com a reavaliação de uma configuração histórica.
O espaço hoje está em **9 parâmetros** (eram 8 até 04/09), e não foi ampliado.

## Limitações que permanecem explícitas

- Poucas instâncias; variação de sementes não comprova generalização entre instituições.
- A comparação é condicionada à construção salva; ainda não mede várias iniciais.
- O teto de tempo é verificado entre iterações, não é um prazo rígido.
- Ctrl+C preserva a incumbente; não salva o estado inteiro para retomada exata.
- A verificação automatizada é evidência de correção, não uma prova formal.
