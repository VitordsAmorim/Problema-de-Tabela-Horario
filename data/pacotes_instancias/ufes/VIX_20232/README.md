# VIX_20232

Instância de treino do ERI-ES (Lima et al., 2024), congelada nos bytes usados pelas campanhas.
Este pacote não gera a instância: guarda só a grade publicada pela UFES em 2023/2, para calcular
a FO da oferta institucional na mesma régua do ALNS (`outputs/ufes/referencia_ufes/`).
Regras comuns: [guia de dados](../../README.md).

- `fontes_originais/grades/CC_Alocacao_Oferta_2023_2.xlsx` e `EC_Alocacao_Oferta_2023_2.xlsx`:
  planilhas "Horários e Locais" de CC e EC da página Oferta de Disciplinas do DI, exportadas
  em 10/11/2026; identificadores do Drive, data de modificação e SHA-256 em
  `manifesto_fontes.json`.
- `referencia_ufes.csv`: 65 aulas dos 33 cursos da instância, com dia e bloco de 2 h da grade,
  gerado por `outputs/ufes/referencia_ufes/referencia_vix_antigas.py`. Professor, alunos,
  tipo e currículos vêm da instância.
- `manifesto_fontes.json`: correspondência curso da instância para código e turma da grade,
  regra usada em cada caso e decisões.

As 21 aulas fixas da instância coincidem com as células publicadas. A instância simplifica a
oferta (uma turma por disciplina, só os períodos regulares, docentes genéricos nas disciplinas
de outros departamentos); a referência respeita essas premissas e não as corrige.
