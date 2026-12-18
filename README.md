# Tabela-horário universitária

O projeto compara ALNS reativo e BRKGA para a UFES e o ITC-2007 CB-CTT/UD2,
com modelos independentes. O diagnóstico ITC inclui 21 execuções do ALNS e 21 do BRKGA
de uma chave por aula, com semente 7 e 180 s por execução. O projeto da dissertação
PPGI/UFES também oferece MILP (CPLEX, HiGHS ou GLPK).

O artigo será submetido ao **ICCSA 2027**, no workshop
[Computational Optimization and Applications (COA 2027)](https://iccsa.org/workshops), com prazo em
**23 de março de 2027**. A [pasta do artigo ICCSA](Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md)
reúne o [rascunho em português (PDF)](Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/build/rascunho_pt.pdf),
o template LNCS e as instruções. A versão SBPO 2026 fica
no acervo. [PDF preservado](Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/build/tabela_horario_atualizado.pdf) · [Fonte preservado](Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex)

Entrada: `python -m timetable.cli --problema ufes|itc --metodo alns|brkga|milp`.
ALNS exige inicial salva e validada. Ambiente experimental: Python 3.11.9 na `.venv`,
`requirements-lock.txt` e `PYTHONHASHSEED=0`; sintonia: R 4.6.1 e irace 4.4.3.

## Experimento de 14 dias na UFES

[Guia do professor para rodar com Python no Ubuntu](docs/IRACE_PROFESSOR.md)

Um comando prepara o ambiente e outro inicia a sintonia do ALNS e do BRKGA de uma
chave. Ao final, o professor envia um único ZIP com os resultados e tempos.
Os orçamentos, as sementes e as instâncias estão no
[protocolo da campanha](docs/EXPERIMENTOS.md#sintonia-de-14-dias-no-computador-da-ufes).

## Organização

| Pasta | Conteúdo |
|---|---|
| `timetable/problems/` | Modelos e avaliadores separados UFES/ITC |
| `timetable/solver/` | Construtivos, ALNS, BRKGA e MILP |
| `timetable/experiments/` | Protocolos, execução e registros canônicos |
| `config/`, `data/` | Parâmetros, entradas e fontes institucionais |
| `tuning/irace/` | Espaços de busca e executores |
| `scripts/`, `tests/` | Ferramentas e validação |
| `Artigo_Dissertacao/` | Textos acadêmicos e pseudocódigos |
| `outputs/` | Iniciais e resultados científicos |

Na UFES, a CLI interpreta os argumentos e delega a execução a
[`experiments/execucao_ufes.py`](timetable/experiments/execucao_ufes.py).
A projeção da grade de referência pertence ao domínio UFES. A consulta aos resultados
salvos e a montagem do relatório ficam em
[`experiments/referencia_ufes/`](timetable/experiments/referencia_ufes/).

## Guias

- [Execução e testes](docs/EXECUCAO_WINDOWS.md).
- [Modelo UFES e ALNS](docs/MODELO_E_ALGORITMO.md).
- [Protocolo e revisão científica](docs/EXPERIMENTOS.md).
- [Plano por entrega para o ICCSA 2027 na VIX](docs/campanha_iccsa/README.md).
- [Registro central de pendências](docs/PENDENCIAS.md).
- [Parâmetros e domínios](docs/espaco_de_busca.md).
- [ITC-2007](docs/ITC2007.md).
- [BRKGA e MILP](docs/BRKGA_E_CPLEX.md).
- [Resultados: mínimo necessário](outputs/README.md).
- [Dados UFES](data/pacotes_instancias/README.md), [scripts](scripts/README.md),
  [testes](tests/README.md) e [referências](docs/referencias/README.md).
- [Decisões importantes](CHANGELOG.md).

A UFES tem doze instâncias reais: seis de treino e seis de teste, com três de Alegre
e três de Vitória em cada grupo, conforme o [protocolo](config/ufes/protocolo.toml).
As partições e o alcance das coletas anteriores constam dos respectivos manifestos.
As duas ALG de 2025 têm grades completas revalidadas pelo avaliador canônico;
caracterização e evidências em [dados UFES](data/pacotes_instancias/README.md).

O espaço temporal ALNS `alns_ufes_11` explora 11 parâmetros conjuntamente, com reais
em escala linear e temperaturas inicial e mínima absolutas. Na VIXNBK235659, a sequência
de cinco dias por método preparou as iniciais e calibrou seu conjunto de seis instâncias.
Após duas rodadas, o ALNS selecionou `r02_elite004` em 330 reavaliações factíveis
a 180 s. Para o BRKGA de uma chave, a sintonia a 600 s no treino atual selecionou
`r02_elite002` em 150 reavaliações factíveis. Estas são as duas referências do
experimento de 14 dias. As campanhas anteriores permanecem no
[acervo local](outputs/README.md#campanhas-preservadas).
O [perfil comparativo de 24 h na VIX](docs/EXPERIMENTOS.md#avaliação-comparativa-do-brkga-com-20-sementes)
descreve a matriz de 20 sementes por instância, 180 s totais por execução e uma thread.
As próximas avaliações oficiais de ALNS e BRKGA usam dez sementes por instância e método.
O piloto UFES usa 480 s, com marcos a 180, 360 e 480 s. No ITC, o limite comum de
78 s por execução corresponde a duas medições do benchmark na VIX.
Prioridades e entregas permanecem no
[registro de pendências](docs/PENDENCIAS.md#prioridades-e-decisões-para-as-próximas-campanhas).

O [estudo dos construtivos](docs/EXPERIMENTOS.md#estudo-dos-construtivos-ufes) usa 100 sementes
compartilhadas no treino; a [comparação de chaves BRKGA](docs/BRKGA_E_CPLEX.md#comparação-ufes-de-uma-ou-duas-chaves-por-aula)
tem perfis separados para Brisingr e VIXNBK235659. A
[referência Manual](outputs/ufes/referencia_ufes/README.md) está calculada para as seis VIX
atuais; compará-la com ALNS exige resultados com os mesmos hashes de entrada e pesos.
Não modificar código, dados ou dependências de uma campanha em execução.
