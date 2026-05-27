# Notebooks de analise

Esta pasta guarda notebooks exploratorios do projeto.

## `avaliacao_alpha_fo_elite.ipynb`

Avalia o parametro `alpha`/`--elite` do construtivo `fo_elite`.

O notebook executa o construtivo para uma grade de valores de `alpha`, multiplas
sementes e instancias, depois salva:

- resultados brutos em Excel;
- resumo por `alpha`;
- ranking do melhor `alpha`;
- graficos em PNG e PDF.

Por padrao, as saidas ficam em:

```text
outputs/analise_alpha_fo_elite/<timestamp>/
```

No codigo, `alpha = 0` nao e permitido. Para aproximar o comportamento guloso
do `fo_gulosa_cpp`, use um valor pequeno, como `0.01` ou `0.05`.
