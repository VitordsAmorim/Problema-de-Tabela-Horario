# GRASP, α Reativo e a Seleção de Operadores do ALNS

Material didático para entender, de forma simples, dois conceitos da
literatura (GRASP e GRASP com α reativo) e como o projeto reaproveitou a
ideia do α reativo na última semana para escolher operadores de
destruição/reparo do ALNS.

## Arquivos desta pasta

| Arquivo | Conteúdo |
|---|---|
| [01_o_que_e_grasp.md](01_o_que_e_grasp.md) | O que é GRASP: construção gulosa randomizada + busca local, papel do parâmetro α |
| [02_alpha_reativo.md](02_alpha_reativo.md) | O que é GRASP com α reativo: por que existe, como as probabilidades são recalculadas |
| [03_como_usamos_no_projeto.md](03_como_usamos_no_projeto.md) | Onde isso aparece no código hoje — construtivo `fo_elite` vs. seleção de operadores do ALNS |
| [pseudocodigo_grasp_reativo.tex](pseudocodigo_grasp_reativo.tex) / `.pdf` | Pseudocódigo do ALNS **sob a ótica do grasp reativo**: (1) laço limpo, (2) laço comentado/realçado, (3) a rotina `SelecaoGraspReativa` (escolha + recálculo das probabilidades) |

## Leitura sugerida (em ordem)

1. Leia [01_o_que_e_grasp.md](01_o_que_e_grasp.md) se quiser relembrar o
   GRASP "clássico" antes de entrar no α reativo.
2. Leia [02_alpha_reativo.md](02_alpha_reativo.md) para entender a mecânica
   de recálculo de probabilidades (é a base matemática usada no código).
3. Leia [03_como_usamos_no_projeto.md](03_como_usamos_no_projeto.md) para
   ver exatamente qual parte do projeto usa isso hoje — e qual parte
   **parece** GRASP mas ainda não é reativa.
4. Compile [pseudocodigo_grasp_reativo.tex](pseudocodigo_grasp_reativo.tex)
   (`pdflatex` duas vezes) para o pseudocódigo do laço do ALNS (versão limpa e
   versão comentada) e da rotina de recálculo de probabilidades.

## Referência direta no código

- [`timetable/solver/selecao/grasp_reativo.py`](../../../timetable/solver/selecao/grasp_reativo.py) — implementação (`SelecaoGraspReativa`).
- [`timetable/solver/alns.py`](../../../timetable/solver/alns.py) — laço principal do ALNS, onde a seleção é usada.
- [`timetable/solver/config.py`](../../../timetable/solver/config.py) — flag `SELECAO_OPERADOR` e parâmetros `grasp_reativo_b` / `grasp_reativo_delta`.
- [`docs/alns.md`](../../alns.md) §2.3 e §6 — documentação de referência do ALNS como um todo (este material aqui é um recorte aprofundado só da parte GRASP/α reativo).
