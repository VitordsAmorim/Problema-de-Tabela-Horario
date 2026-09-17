# Migração da estrutura UFES

Marco: UFES reorganizada, ALNS equivalente à referência e comparação institucional
preservada. Origem: commit `e923ed4`, Python 3.11.9, PYTHONHASHSEED=0.

## Plano e escopo

1. Registrar controles anteriores e corrigir o teste desatualizado da política Git.
2. Preparar resolução de caminhos e compatibilidade estrita de artefatos.
3. Isolar modelo, parsing, domínio, solução, restrições e FO em `problems/ufes`.
4. Agrupar construtivos e ALNS-UFES, sem modificar suas decisões ou aleatoriedade.
5. Organizar scripts, testes, configurações e dados; atualizar os consumidores ativos.
6. Comparar controles, testar o fluxo completo, conferir hashes e registrar no Git.

Não inclui implementar BRKGA, CPLEX ou ALNS-ITC. A pasta `alns/selecao` contém a
seleção dos operadores (atualmente reativa); não é um problema ou conjunto de dados.
CB-CTT é um problema separado, com espaço reservado e sem solver registrado.

## Referência anterior

A suíte inicial registrou 646 aprovações, quatro falhas e um skip. As quatro
expectativas de ignore exigiam versionar iniciais de qualquer campanha/piloto,
contrariando o commit `9904996` e a política de AGENTS.md. Foram corrigidas em
separado, acrescentando verificações positivas das iniciais de produção. Nenhuma
regra de ignore, restrição, FO ou expectativa de resultado do ALNS foi alterada.

Evidência: `outputs/testes/migracao_ufes_antes/falha/`.
Os controles comportamentais são produzidos por
`scripts/manutencao/verificar_migracao_ufes.py`, na área de testes. Eles incluem a
Toy de 740 iterações, quatro instâncias reais por 40 iterações, os quatro
construtivos Toy e uma autocomparação institucional identificada como controle sem
busca. Esta última não é resultado científico de um ALNS executado sobre VIX_20262.

Campanhas, iniciais, planos e fontes congeladas permanecem imutáveis. Mover um
arquivo científico não autoriza reescrever seus bytes ou atualizar seus manifestos.
