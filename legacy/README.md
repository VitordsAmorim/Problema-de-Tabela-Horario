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
