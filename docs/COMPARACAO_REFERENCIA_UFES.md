# Comparação da referência UFES com o ALNS

> **Revisão de 09/09/2026:** a regra de sobrecarga foi corrigida para manhã/noite
> pelos nomes dos turnos. A mesma referência projetada VIX_20262 agora custa
> **6.615**, com as demais componentes inalteradas: as 13 ocorrências Mat/Vesp
> deixam de contribuir 13.000 pontos. A tabela de 19.615 abaixo é um registro
> histórico da regra anterior, não uma medida da formulação vigente. A busca
> deve ser repetida sob a nova regra antes de atualizar a comparação experimental.
> [Detalhes e testes](CONTRATOS_DOCENTES_20260909.md).

O comando abaixo reavalia, com o mesmo avaliador canônico, a grade oficial
projetada e a execução ALNS concluída mais recente compatível com a instância:

```powershell
python scripts/avaliar_referencia_ufes.py `
  data/instances/VIX_20262.txt `
  outputs/referencias/solucoes/VIX_20262/referencia_ufes.csv
```

É possível escolher uma execução e o destino explicitamente:

```powershell
python scripts/avaliar_referencia_ufes.py `
  data/instances/VIX_20262.txt `
  outputs/referencias/solucoes/VIX_20262/referencia_ufes.csv `
  --resultado-alns outputs/execucoes/VIX_20262/EXECUCAO.json `
  --saida outputs/results/comparacoes/VIX_20262/comparacao_ufes_alns.xlsx
```

## Artefatos

O destino padrão é `outputs/results/comparacoes/VIX_20262/` e contém:

- `comparacao_ufes_alns.xlsx`: relatório final com resumo, gráfico por componente,
  ocorrências penalizadas, comparação por curso, alocações atômicas, grades visuais
  da UFES e do ALNS e rastreabilidade;
- `comparacao_ufes_alns.json`: auditoria completa, incluindo os detalhes nativos do
  avaliador e os hashes das fontes;
- `comparacao_ufes_alns_previews/`: renderizações das abas usadas na verificação
  visual do Excel.

Cada ocorrência positiva informa componente, entidade, dia/horário, penalidade
crua, peso, custo ponderado, motivo e contexto. O gerador confere que essas
ocorrências somam exatamente a penalidade e o custo registrados pelo avaliador.

## Condições de comparabilidade

- As duas soluções precisam ser completas e factíveis pelas restrições duras.
- Os seis componentes, os pesos de `config/pesos_soft.toml` e a variante de
  janelas são os mesmos.
- Os intervalos da UFES são projetados nos blocos de duas horas da instância;
  intervalos ímpares ocupam todos os blocos interceptados.
- O CSV da referência não registra a sala real de cada encontro. O comando cria
  uma atribuição de recursos admissível, sem conflitos e estável por curso.
  Assim, a estabilidade de sala da UFES vale zero e sua FO é favorecida nesse
  componente. Sem as salas oficiais, o resultado não deve ser apresentado como
  uma medição exata dessa parcela.

## Resultado de referência em 9 de setembro de 2026

Com a execução ALNS `20260909_004916_651798_seed42`, ambas as soluções têm
135 de 135 aulas alocadas e são factíveis. A FO da referência projetada é
19.615 e a FO do ALNS é 1.725, redução de 17.890 (91,2%).

| Componente | UFES | ALNS | Diferença ALNS − UFES |
|---|---:|---:|---:|
| Estabilidade de sala | 0 | 0 | 0 |
| Janelas do professor | 850 | 0 | -850 |
| Estabilidade de horário | 65 | 125 | +60 |
| Compactação do currículo | 5.700 | 1.600 | -4.100 |
| Optativas no turno | 0 | 0 | 0 |
| Sobrecarga do professor | 13.000 | 0 | -13.000 |

Logo, o ALNS é pior apenas em estabilidade de horário (+60), mas elimina a
sobrecarga docente e as janelas e reduz fortemente a falta de compactação dos
currículos. A aba de penalidades deve ser usada para verificar se cada evento
identificado corresponde à interpretação desejada do modelo.

## Pendências para retomada futura

Estas pendências ficam apenas registradas. Nenhuma delas altera a instância,
o avaliador ou os resultados atuais.

1. **Confirmar as salas realmente utilizadas pela UFES.** O CSV de referência
   não contém o recurso de cada encontro. Até essa informação ser incorporada,
   a parcela de estabilidade de sala da referência é um limite favorável à UFES,
   e a FO 19.615 deve ser chamada de *FO da referência projetada*.
2. **Repetir a busca após a correção da sobrecarga.** A implementação agora
   reconhece matutino e noturno pelos nomes e retorna zero sem ambos. A parcela
   indevida de 13.000 saiu da referência projetada. A redução decorrente dessa
   correção é uma mudança de avaliação, não um ganho do ALNS; a comparação
   histórica não deve fundamentar uma conclusão sobre a nova formulação.
3. **Validar institucionalmente cada ocorrência.** Conferir nas abas
   `Penalidades UFES` e `Penalidades ALNS` se janelas, aulas isoladas de currículo,
   instabilidade de horário e sobrecargas correspondem ao significado pretendido,
   e não apenas à implementação atual da fórmula.
4. **Reavaliar o efeito da malha de duas horas.** Aulas de duração ímpar ocupam
   todos os blocos interceptados, e os casos originalmente entre 08h e 12h foram
   deslocados para 09h–13h. Essa projeção pode criar ou remover adjacências usadas
   por janelas, compactação e estabilidade de horário.
5. **Confirmar as premissas dos dados de entrada.** Permanecem relevantes a
   interpretação de `Oferta` como número de alunos, os vínculos obrigatórios e
   optativos inferidos das matrizes e a completude dos horários/professores das
   ofertas externas.
6. **Congelar as fontes oficiais usadas na comparação.** Preservar, junto à
   campanha, cópias das planilhas/PDFs, do CSV projetado e seus hashes. Uma
   atualização posterior dos documentos da UFES não pode substituir
   silenciosamente a referência deste resultado.
7. **Ampliar a comparação experimental.** A diferença 19.615 versus 1.725 usa
   uma execução ALNS específica. Para uma conclusão na dissertação, comparar a
   referência com várias sementes/iniciais e relatar distribuição, melhor,
   mediana e variabilidade, mantendo pesos e orçamento congelados.
8. **Revalidar após qualquer mudança semântica.** Alterações em turnos, pesos,
   componentes, vínculos, salas ou projeção temporal invalidam a comparação
   numérica atual e exigem uma nova construção, uma nova campanha ALNS e uma nova
   geração do relatório.
9. **Acompanhar o exportador de planilhas no Windows.** A versão 2.8.58 do runtime
   pode encerrar o processo nativo depois de salvar o arquivo. O comando aceita a
   saída somente quando o `.xlsx` é um ZIP válido e as nove prévias foram geradas;
   remover essa contingência quando o runtime for corrigido.
