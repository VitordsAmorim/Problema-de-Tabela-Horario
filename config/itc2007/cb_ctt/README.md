# Configuração ITC-2007 / CB-CTT

O modelo usa os pesos oficiais fixos UD2: capacidade 1, mínimo de dias 5,
compactação curricular 2 e estabilidade de sala 1, definidos em
`timetable/problems/itc2007/cb_ctt/avaliacao.py`. Não lê pesos nem perfis UFES.

Os parâmetros da construção são explícitos na CLI e salvos com a inicial.
`experimento.toml` contém o perfil base ALNS; `protocolo.toml` fixa grupos, sementes
e orçamento da sintonia piloto. O espaço irace próprio fica em
`tuning/irace/itc2007/parameters.txt`. Consulte o
[guia ITC](../../../docs/ITC2007.md).

Estado da implementação: [problema ITC](../../../timetable/problems/itc2007/cb_ctt/README.md).

## Perfil do piloto

`piloto_sintonizado.toml` é opcional e reproduz os parâmetros escolhidos no piloto
de 19/09/2026. Usar com `--config`; `experimento.toml` continua o perfil base padrão.
Consulte [a validação](../../../docs/ITC2007.md#resultado-do-piloto-de-sintonia-19092026) antes da campanha final.
