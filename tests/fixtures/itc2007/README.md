# Validar uma solução ITC no terminal do VS Code

Abra **Terminal → Novo Terminal** e selecione **PowerShell**. Execute os blocos
abaixo, na ordem, no mesmo terminal. O exemplo usa **comp01, execução seed7 do ALNS**.

> **Novas execuções ALNS-ITC já salvam o TXT oficial automaticamente.**
> A melhor grade de cada execução fica em `resultados/<instancia>/<execucao>.txt`;
> o JSON ao lado guarda FO, parâmetros, sementes e tempos. O validador recebe
> a instância `.ctt` e esse TXT. Resultados antigos em SQLite continuam legíveis.

## 1. Localizar o resultado

```powershell
$raiz = 'C:\Users\Vitor\Documents\Mestrado UFES\Problema-de-Tabela-Horario'
$python = "$raiz\.venv\Scripts\python.exe"
$consulta = "$raiz\scripts\analises\consultar_resultado.py"
$lote = "$raiz\outputs\itc\alns\testes\atual"
$env:PYTHONUTF8 = '1'

& $python $consulta "$lote\resultados" --listar
```

A lista mostra os identificadores disponíveis, como `comp01/seed7.json`.
Nos resultados novos, mantenha o par TXT/JSON e as iniciais referenciadas.
Nos antigos, o JSON pode ser um **identificador lógico** dentro do SQLite;
nesse caso, mantenha a coleção e as iniciais.

Para uma campanha preservada, troque `$lote` pelo caminho completo de
`outputs/itc/alns/campanhas/NOME_DA_CAMPANHA`. Use a pasta da execução desejada.

## 2. Selecionar o TXT da execução

Escolha a instância e a execução que apareceram na lista:

```powershell
$instancia = 'comp01'
$execucao = 'seed7'
$registro = "$lote\resultados\$instancia\$execucao.json"
$txt = "$lote\resultados\$instancia\$execucao.txt"

# Compatibilidade: se o resultado antigo está no SQLite, exportar sem nova busca.
if (-not (Test-Path -LiteralPath $txt)) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $txt) | Out-Null
    & $python $consulta $registro --exportar-itc $txt
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao exportar o resultado.' }
}
Write-Host "TXT da solução: $txt"
```

**Neste exemplo, o caminho do TXT é:**

```text
C:\Users\Vitor\Documents\Mestrado UFES\Problema-de-Tabela-Horario\outputs\itc\alns\testes\atual\resultados\comp01\seed7.txt
```

A gravação confere a instância e a factibilidade da grade; não sobrescreve um TXT
existente. O slot `testes/atual` é substituível por novos testes. Para resultados
preservados, use o lote da campanha. Não edite o TXT: seu hash está registrado no JSON.

## 3. Compilar e executar o validador

O compilador instalado nesta máquina fica em `C:\Strawberry\c\bin\g++.exe`.
O executável será criado na pasta temporária do Windows. Compile uma vez por sessão:

```powershell
$validador = Join-Path $env:TEMP 'itc2007_validator.exe'
& 'C:\Strawberry\c\bin\g++.exe' -include cstdlib -O2 `
    "$raiz\tests\fixtures\itc2007\validator.cc" -o $validador
if ($LASTEXITCODE -ne 0) { throw 'Falha ao compilar o validador.' }

& $validador "$raiz\data\instances\itc2007\cb_ctt\$instancia.ctt" $txt
```

**De onde ele lê:** o primeiro argumento é a instância original; o segundo é o
TXT selecionado no passo 2. Ele não lê o JSON, o SQLite, o Excel ou o PDF. Para outro
resultado, repita o passo 2 e a última linha do passo 3, usando a instância correspondente.

## 4. Entender a resposta

- As quatro linhas **`Violations ... (hard)`** devem mostrar **0**.
- Não deve haver **`WARNING`** ou **`warnings!`**.
- As quatro linhas **`Cost ... (soft)`** já incluem os pesos oficiais **1, 5, 2, 1**.
- **`Total Cost`** é a FO; deve coincidir com a salva no resultado do ALNS.
- O código de saída zero, sozinho, **não comprova factibilidade nem otimalidade**.

O TXT contém uma linha por aula: `disciplina sala dia período`, sem cabeçalho,
com dia e período começando em zero. **Este validador é exclusivo do ITC; não usar na UFES.**

---

Fonte preservada: [validador oficial v1.1](https://www.eeecs.qub.ac.uk/itc2007/curriculmcourse/validator.cc).
SHA-256: `994234100519ace008926c55e08ede9c638dbb5fb054b7b2cda02de468cd345a`.
Não alterar `validator.cc`. Os testes do projeto também o compilam em temporário
com `g++ -include cstdlib` e comparam as oito parcelas.
