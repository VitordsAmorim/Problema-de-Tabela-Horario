# Preparar o segundo computador para a campanha

Desde 11/09/2026, resultados fechados podem ser transferidos como um único ZIP,
conferidos e restaurados com `scripts/acervo.py`. O piloto de 120 avaliações está
em `outputs/arquivo/irace_740_20260910.zip` (aproximadamente 5,72 MiB), com originais
preservados. Veja os [comandos de cópia e restauração](ACERVO_RESULTADOS.md).
O ZIP novo é ignorado pelo Git; resumos, índice e origem podem ser versionados.

Versão de produção: períodos vagos entre aulas do professor, peso 50.
Use o mesmo commit nos dois computadores. As iniciais citáveis vigentes e seu
manifesto agora entram no Git; resultados brutos continuam separados.
Veja a [política das iniciais citáveis](INICIAIS_CITAVEIS.md).

Após a migração de 10/09/2026, o piloto existente fica em
`outputs/pilotos/irace_740_20260910` e as iniciais vigentes em
`outputs/campanhas/iniciais_producao_20260909/construtivos`. Para continuar esse piloto, copiar
o piloto completo preservando os bytes e conferir a compatibilidade, sem
regenerar as iniciais que integram o plano congelado. `git pull` transfere o conjunto
citável de produção depois do commit, mas não os resultados ignorados do piloto.
O script de migração do primeiro computador
pressupõe o inventário antigo completo; não aplicá-lo a um clone sem esses dados.
Veja o [índice da migração](MIGRACAO_OUTPUTS_20260910.md).

Se a segunda máquina ainda tiver as cinco iniciais no caminho antigo, reaproveitar
os arquivos. Com o ambiente já instalado, na raiz e após atualizar o código:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe scripts/verificar_iniciais_preparacao.py False --origem-iniciais outputs/construtivos_periodos_vagos_20260909
.\.venv\Scripts\python.exe scripts/verificar_iniciais_preparacao.py True
```

O primeiro comando confere o lock, valida as origens e copia somente iniciais
ausentes para o destino do TOML. Preserva os bytes, a pasta antiga e quaisquer
iniciais existentes. Fonte ausente/incompatível interrompe a preparação; não há
reconstrução como alternativa à cópia. `True` apenas verifica, sem criar pastas.
Sem `--origem-iniciais`, `False` detecta o caminho antigo e orienta a reutilização,
em vez de executar os construtivos novamente.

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
- passa explicitamente o destino do TOML à CLI, sem gravar iniciais na área de testes;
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

Na preparação completa, `-OrigemIniciais outputs/construtivos_periodos_vagos_20260909`
reaproveita as iniciais antigas. Essa opção não pode ser combinada com
`-SomenteVerificar`, pois copiar arquivos é uma operação de preparação.

As iniciais ficam em `outputs/campanhas/iniciais_producao_20260909/construtivos`:

| Instância | FO de referência (semente 42) |
|---|---:|
| ALG_20232 | 1685 |
| ALG_20241 | 400 |
| VIX_20232 | 565 |
| VIX_20241 | 285 |
| toy_UFES | 40 |

Esses valores servem à conferência; igualdade da FO não prova igualdade da grade.
Ausência no caminho configurado não implica reconstrução: primeiro localizar e
validar a inicial existente. Divergência de hash exige conferir commit, ambiente,
bytes das fontes/entradas, pesos e protocolo. Reconstruir somente para um novo
conjunto experimental, se não houver inicial compatível disponível; não substituir
uma inicial de campanha congelada. Falha de factibilidade ou da avaliação exige
investigação, não uma reconstrução automática que oculte o problema.

## 3. Conferir a integração com o irace

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Iters 2 -Check
```

Exigir `Check successful`. Este check executa avaliações curtas; não inicia
a campanha completa nem mede sua duração. `-Parallel` permite informar o paralelismo.
O cenário `alns_reativo_740` é o protocolo de dez parâmetros com treino separado;
a preparação não autoriza nem inicia a campanha final.

Durante a campanha, não alterar nem atualizar o clone de execução. O lançador
congela pesos, mas continua lendo código, entradas e iniciais desse clone.

## Transferência dos resultados

Use pendrive para um ZIP contendo a pasta da corrida do irace e as iniciais
utilizadas; preserve também o commit, ambiente e configurações correspondentes.
Guarde o pacote neste computador em `outputs/arquivo/`, ignorado pelo Git.
`scripts/fechar_campanha.py` ainda não aceita campanhas irace.
Versione somente a seleção de resultados publicados em `outputs/results/`.
