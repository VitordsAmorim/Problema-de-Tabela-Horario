# Preparar o segundo computador para a campanha

Versão de produção: períodos vagos entre aulas do professor, peso 50.
Use o mesmo commit nos dois computadores. Os resultados brutos e iniciais não
entram no commit; serão gerados no clone de execução.

Após a migração de 10/09/2026, o piloto existente fica em
`outputs/pilotos/irace_740_20260910` e as iniciais vigentes em
`outputs/construtivos/periodos_vagos_20260909`. Para continuar esse piloto, copiar
essas pastas completas preservando os bytes e conferir a compatibilidade, sem
regenerar as iniciais que integram o plano congelado. `git pull` sozinho não
transfere os dados ignorados pelo Git. O script de migração do primeiro computador
pressupõe o inventário antigo completo; não aplicá-lo a um clone sem esses dados.
Veja o [índice da migração](MIGRACAO_OUTPUTS_20260910.md).

## 1. Atualizar o clone

Na raiz do repositório do segundo computador, sem alterações locais pendentes:

```powershell
git status --short
git pull --ff-only
git rev-parse HEAD
```

Compare o hash com o informado pelo computador de desenvolvimento. Se o pull
falhar, não use reset/force: preserve as alterações e investigue a divergência.

## 2. Preparar ambiente e iniciais

Instale Python **3.11.9** e R **4.6.1** no Windows antes deste passo. Não copie
a `.venv` de outro computador. O script procura Python na instalação por usuário
ou Microsoft Store, e R em `C:\Program Files\R\R-4.6.1`.

```powershell
.\scripts\preparar_segundo_computador.ps1
```

Para instalações em caminhos diferentes:

```powershell
.\scripts\preparar_segundo_computador.ps1 -PythonExe 'C:\caminho\python.exe' -RscriptExe 'C:\caminho\Rscript.exe'
```

O script:

- exige exatamente Python 3.11.9, R 4.6.1 e irace 4.4.3;
- cria `.venv` se ausente, instala `requirements-lock.txt` e o projeto editável;
- instala irace somente se ausente e se o binário disponível for 4.4.3;
- verifica as versões de todas as dependências Python fixadas e `pip check`;
- fixa `PYTHONHASHSEED=0` e `PYTHONUTF8=1`;
- gera os quatro construtivos com semente 42 somente nas instâncias sem inicial;
- valida as iniciais existentes contra instância, modelo, pesos e certificado;
- executa a suíte de testes e imprime o commit utilizado.

Qualquer falha interrompe a preparação. Uma `.venv` com Python errado, um irace
com versão diferente ou uma inicial incompatível exige intervenção explícita;
o script não apaga nem substitui esses arquivos. Se o binário irace 4.4.3 não
estiver disponível, não aceitar outra versão apenas para prosseguir.

Para conferir uma preparação já concluída, sem instalar, construir ou testar:

```powershell
.\scripts\preparar_segundo_computador.ps1 -SomenteVerificar
```

As iniciais ficam em `outputs/construtivos/periodos_vagos_20260909`:

| Instância | FO de referência (semente 42) |
|---|---:|
| ALG_20232 | 1685 |
| ALG_20241 | 400 |
| VIX_20232 | 565 |
| VIX_20241 | 285 |
| toy_UFES | 40 |

Esses valores servem à conferência; igualdade da FO não prova igualdade da grade.
Prefira regerar no clone: as assinaturas usam bytes dos fontes e entradas, e uma
conversão LF/CRLF pelo Git pode tornar uma inicial copiada incompatível.

## 3. Conferir a integração com o irace

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_proposto -Iters 2 -Check
```

Exigir `Check successful`. Este check executa três avaliações curtas; não inicia
a campanha de 2400 avaliações nem mede a duração da campanha completa.
O modo `-Check` atual usa o paralelismo do cenário, mesmo com `-Parallel` informado.

Esta preparação não altera o cenário: ele ainda avalia elites nas instâncias de
teste. Antes da sintonia exclusivamente em treino, resolver esse ajuste de protocolo
e sincronizar o respectivo commit. Não iniciar a campanha por este documento.

Durante a campanha, não alterar nem atualizar o clone de execução. O lançador
congela pesos, mas continua lendo código, entradas e iniciais desse clone.

## Transferência dos resultados

Use pendrive para um ZIP contendo a pasta da corrida do irace e as iniciais
utilizadas; preserve também o commit, ambiente e configurações correspondentes.
Guarde o pacote neste computador em `outputs/arquivo/`, ignorado pelo Git.
`scripts/fechar_campanha.py` ainda não aceita campanhas irace.
Versione somente a seleção de resultados publicados em `outputs/results/`.
