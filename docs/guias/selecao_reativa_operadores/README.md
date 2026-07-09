# Seleção Reativa dos Operadores do ALNS

Material didático sobre o mecanismo de **seleção reativa dos operadores** usado no
ALNS deste projeto: a cada iteração, decidir qual operador de destruição e qual de
reparo aplicar por meio de **distribuições de probabilidade que se ajustam ao
desempenho observado**. O mecanismo é **inspirado no GRASP com α reativo**
(Prais & Ribeiro, 2000; Souza, 2024) — do qual se reaproveita apenas a ideia de manter
candidatos com probabilidades adaptativas.

## Arquivos desta pasta

| Arquivo | Conteúdo |
|---|---|
| [01_origem_e_motivacao.md](01_origem_e_motivacao.md) | De onde vem a ideia (mecanismo reativo do GRASP com α reativo) e por que usar probabilidades adaptativas em vez de pesos fixos |
| [02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md) | A mecânica: como as probabilidades Pᵢ são recalculadas (Mᵢ, qᵢ = (1/Mᵢ)^δ, normalização), o papel de δ e de B, warm-up |
| [03_selecao_reativa_no_projeto.md](03_selecao_reativa_no_projeto.md) | Onde isso aparece no código — seleção de operadores do ALNS vs. o construtivo `fo_elite` |
| [pseudocodigo_selecao_reativa.tex](pseudocodigo_selecao_reativa.tex) / `.pdf` | Pseudocódigo: (1) laço do ALNS limpo, (2) laço comentado/realçado, (3) rotina `SelecaoReativa` (escolha + recálculo das probabilidades) |
| [anotacoes_reunioes/](anotacoes_reunioes/) | Anotações de reunião preservadas (PDF comentado, nomeado por data) |

## Leitura sugerida (em ordem)

1. [01_origem_e_motivacao.md](01_origem_e_motivacao.md) — a origem e a motivação.
2. [02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md) — a mecânica de recálculo das probabilidades.
3. [03_selecao_reativa_no_projeto.md](03_selecao_reativa_no_projeto.md) — como o projeto usa isso hoje (e qual parte ainda não é reativa).
4. Compile [pseudocodigo_selecao_reativa.tex](pseudocodigo_selecao_reativa.tex) (`pdflatex` duas vezes) para o pseudocódigo.

## Referência direta no código

> **Nota (rename pendente).** Os identificadores abaixo ainda usam "grasp_reativo"; a
> renomeação para refletir *seleção reativa* está prevista para uma etapa posterior
> (Parte 2) e não altera o comportamento.

- `timetable/solver/selecao/grasp_reativo.py` — implementação (classe `SelecaoGraspReativa`).
- `timetable/solver/alns.py` — laço principal do ALNS, onde a seleção é usada.
- `timetable/solver/config.py` — flag `SELECAO_OPERADOR` e parâmetros `grasp_reativo_b` / `grasp_reativo_delta`.
- `docs/alns.md` — documentação de referência do ALNS como um todo (este material é um recorte só da seleção reativa).
