# Tabela-horário universitária — UFES

Projeto de dissertação sobre geração de tabelas-horário com ALNS e seleção reativa.
A construção é uma etapa independente: o ALNS carrega uma inicial salva compatível,
preserva a melhor solução completa factível e registra resultados e procedência.

Documentação atual: **[docs/README.md](docs/README.md)**.

| Assunto | Guia |
|---|---|
| Instalação, testes e segundo computador | [Windows](docs/EXECUCAO_WINDOWS.md) |
| Restrições, pesos, construção e ALNS | [Modelo](docs/MODELO_E_ALGORITMO.md) |
| Dez parâmetros e fundamentação dos intervalos | [Espaço de busca](docs/espaco_de_busca.md) |
| Pilotos, irace e avaliação oficial | [Experimentos](docs/EXPERIMENTOS.md) |
| Saídas descartáveis, preservação e cópia | [Acervo](docs/ACERVO_RESULTADOS.md) |
| Entradas institucionais e comparação UFES | [Dados](docs/DADOS_E_REFERENCIAS.md) |

## Uso rápido

PowerShell na raiz, com Python 3.11.9 e `.venv` preparada pelo guia Windows:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe scripts/verificar_iniciais_preparacao.py True
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --seed 42 --iters 30 --excel
```

Testes rápidos reutilizam `outputs/testes`. `--preservar NOME` exige nome novo e conserva
uma execução. Campanhas científicas congelam fontes, entradas, iniciais, pesos e ambiente;
os comandos estão no guia de experimentos. Não reconstruir iniciais para contornar erros de hash.

## Fontes operacionais

- `config/experimento.toml`: instâncias, inicial, parâmetros e orçamento da CLI.
- `config/pesos_soft.toml`: seis pesos obrigatórios; produção usa `periodos_vagos`.
- `tuning/irace/scenarios/alns_reativo_740/`: cenário vigente, dez parâmetros e 740 iterações.
- `tests/`: contratos e regressões; `Artigo_Dissertacao/`: textos e pseudocódigos.
- `outputs/`: resultados por finalidade; `legacy/`: implementações e material histórico.

O piloto de 120 execuções está concluído. Ainda cabe analisar o piloto, validar o racing
no treino e fechar o protocolo antes das dez rodadas oficiais. ALG_20232/VIX_20232 são treino;
ALG_20241/VIX_20241 são teste reservado. VIX_20262 e ALG_20261 têm questões institucionais
em aberto. As tabelas históricas nos textos não são avaliação definitiva do modelo atual.

```powershell
.\.venv\Scripts\python.exe scripts/gerar_planilha_parametros.py
.\.venv\Scripts\python.exe -m pytest -q
```

R/irace é necessário à sintonia, não ao solver. Não há aplicação Streamlit ativa.
