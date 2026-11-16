# ALNS

`ufes/` e `itc2007/` têm operadores e estados próprios. `selecao/` escolhe operadores;
`mecanismos.py` compartilha SA, resfriamento e orçamento sem regras de domínio.
A ordem dos sorteios UFES é protegida pelo controle Toy.
UFES usa T0/Tmin absolutos e taxa geométrica derivada do horizonte; configurações
térmicas legadas são explícitas. O espaço temporal `alns_ufes_11` explora onze parâmetros
juntos, com reais lineares; ITC mantém parametrização própria.
UFES aceita `selecao_reativa` e o controle `uniforme`: aquecimento comum, probabilidades
constantes no controle. A campanha de ablação altera somente essa seleção.

[Guia](../../../docs/MODELO_E_ALGORITMO.md).
