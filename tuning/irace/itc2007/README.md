# Sintonia piloto ITC

O piloto temporal ajusta oito parâmetros do ALNS-ITC, incluindo T0 e Tmin absolutos, com B fixo. O [target](target.py) devolve a FO
oficial da melhor grade factível. O [executor](../../../scripts/experimentos/itc_piloto_sintonia.py)
usa iniciais explícitas, ajusta no treino (comp01–07) e compara a elite com a
configuração-base na validação (comp08–14). Comp15–21 ficam reservadas para a
avaliação final. O [perfil da coleta histórica](../../../config/itc2007/cb_ctt/piloto_sintonizado.toml) identifica os resultados antigos por iterações. A campanha comparável atual usa o espaço `alns_itc_absoluto`, com B e outros oito parâmetros.

[Guia](../../../docs/ITC2007.md).
