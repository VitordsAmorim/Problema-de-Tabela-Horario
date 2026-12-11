# Configuração ITC

`experimento.toml`: perfil base; `piloto_sintonizado.toml`: perfil histórico por iterações, para leitura dos resultados antigos. O perfil atual usa 180 s e temperaturas absolutas.
`protocolo.toml` identifica as partições e a sintonia do piloto histórico.
O [protocolo ICCSA](protocolo_iccsa.toml) define as duas partições e o prazo da VIX.
Pesos UD2 fixos 1/5/2/1 no avaliador.
Planos temporais da CLI de comparação congelam seu próprio orçamento.

[Guia](../../../docs/ITC2007.md).
