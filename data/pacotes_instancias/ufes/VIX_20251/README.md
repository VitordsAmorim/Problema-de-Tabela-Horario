# VIX_20251

Instância conjunta CC/EC reservada para teste, aprovada pelo autor por hash.
Regras comuns e confirmações: [guia de dados](../../README.md).

Fontes CC/EC, optativas e relatórios INF/ELE/STA/FIS/MAT em `manifesto_fontes.json`.
Faltam HID/DEA e EPR: dez ofertas têm quantidades imputadas pelo maior número de vagas
da mesma disciplina nos outros semestres. São identificadas nos diagnósticos, com
docentes genéricos distintos, tipo S, horário/vínculo preservados e sala do solver.
Não interpretar imputação como confirmação institucional.

A aba `Todas Optativas 20242` é aceita para 2025/1 por confirmação do autor.
`MAT15925` T05Nov usa `PROF_MAT_01`; `ELE16011` usa a oferta 06.1, 20 vagas,
Eliete Maria de Oliveira Caldeira, currículo EC_OPT. O grupo HST preserva HID07777
e usa códigos equivalentes como evidência da imputação de 45 alunos.

Versão de 11/11/2026: só a turma regular do semestre (períodos ímpares, primeira turma
de cada curso CC/EC, subgrupo 1 nos laboratórios, sem optativas), um perfil por período.
A versão anterior, com perfis A/B e optativas, está em `data/instances_historicas/ufes/v20261109`.
Instância: 45 componentes, 9 perfis, 43 encontros fixos. Das dez ofertas imputadas,
três permanecem: EPR07923 T03, EPR07935 T01 e EPR12990 T05.1. `ELE16011` (optativa)
não compõe esta versão.

Entradas: `data/instances/ufes/VIX_20251.txt`, `referencia_ufes.csv` e extrações/
diagnósticos em `dados_derivados/`. Preservar bytes e hashes. A referência não
informa salas reais; recursos atribuídos para avaliá-la são uma projeção.
