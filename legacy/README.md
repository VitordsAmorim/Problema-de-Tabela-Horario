# legacy/

Codigo historico relacionado ao projeto, mantido por motivos de
rastreabilidade cientifica e comparacao experimental — **nao faz parte do
pipeline atual**.

## cpp/

Implementacao original em C++ (`construtor_ic`) usada como baseline de
comparacao na dissertacao. Producao oficial dos artefatos de comparacao
hoje vive em `scripts/comparativo_cpp_python.py`, que consome saidas
geradas por esta versao.

A pasta nao e construida automaticamente nem importada pelo Python; serve
apenas como referencia historica e para reproducao de execucoes antigas.

## evaluation_janelas/ (arquivado em 2026-07)

Variantes v1 (`janelas_professor.py`, gaps internos) e v2
(`janelas_professor_v2.py`, aulas isoladas em todos os dias) da soft
constraint de janelas de professor. A formulação de produção é a v3
(`timetable/evaluation/janelas_professor_v3.py`). Para reativar uma
variante, mova o módulo de volta para `timetable/evaluation/` e registre-a
em `_VARIANTES_JANELAS` no `avaliador.py`.
Obs.: `analise_sensibilidade/sensibilidade_alns.py` usava "v1" por default
e requer essa reativação para reproduzir execuções antigas.
