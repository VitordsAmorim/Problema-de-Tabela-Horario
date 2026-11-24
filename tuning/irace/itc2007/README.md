# Sintonia piloto ITC

O piloto ajusta oito parâmetros do ALNS-ITC. O [target](target.py) devolve a FO
oficial da melhor grade factível. O [executor](../../../scripts/experimentos/itc_piloto_sintonia.py)
usa iniciais explícitas, ajusta no treino (comp01–07) e compara a elite com a
configuração-base na validação (comp08–14). Comp15–21 ficam reservadas para a
avaliação final. O [perfil selecionado](../../../config/itc2007/cb_ctt/piloto_sintonizado.toml)
é a referência exploratória desse piloto.

[Guia](../../../docs/ITC2007.md).
