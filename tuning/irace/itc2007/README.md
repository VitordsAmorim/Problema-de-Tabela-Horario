# Sintonia ITC-2007 CB-CTT/UD2

Target e espaço independentes dos cenários UFES. Executar pelo orquestrador
`scripts/experimentos/itc_piloto_sintonia.py`, com manifesto de iniciais explícito.
O target retorna somente a FO oficial da melhor factível e recusa execuções truncadas.
Resultados e grades finais ficam na coleção comum; o `irace.Rdata` preserva a auditoria.

Treino, validação, conjunto final, sementes e limites são definidos em
`config/itc2007/cb_ctt/protocolo.toml`. Não rodar o target sobre instâncias finais.
O espaço tem oito parâmetros; pesos oficiais UD2 não são sintonizados.

Comandos, alcance do piloto e interpretação da validação: [guia ITC](../../../docs/ITC2007.md).
