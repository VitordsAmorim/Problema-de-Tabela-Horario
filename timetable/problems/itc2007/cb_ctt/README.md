# ITC-2007 / CB-CTT

Modelo ativo do Track 3, CB-CTT/UD2: parser estrito, solução mínima, verificação
das quatro restrições hard e avaliação das quatro penalidades oficiais.
As regras são independentes da UFES, incluindo capacidade como soft e mínimo de dias.

Entrada: `python -m timetable.problems.itc2007.cb_ctt`, subcomandos `avaliar` e `construir`.
O construtivo fica em `solver/construtivos/itc2007/` e o ALNS em `solver/alns/itc2007/`.
A CLI principal aceita `--problema itc`, mantendo UFES como padrão.
Comandos e validação: [guia ITC](../../../../docs/ITC2007.md).
Procedência: [manifesto CB-CTT](../../../../data/instances/itc2007/cb_ctt/MANIFESTO.md).
