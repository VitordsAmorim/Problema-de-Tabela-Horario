# Como rodar o experimento da UFES

O experimento sintoniza o ALNS e o BRKGA de uma chave no mesmo computador.
Salve o arquivo **`irace_ufes.bundle`** recebido do pesquisador em uma pasta nova.
Abra um terminal nessa pasta e siga apenas a seção do seu sistema.
A preparação usa internet e pode pedir autorização para instalar programas. Ela
cria a `.venv` com Python 3.11.9 e instala as dependências do projeto, R 4.6.1,
irace 4.4.3 e o compilador C++.

## Windows

Use o **PowerShell** no Windows x64. Se o Git ainda não estiver instalado, cole o
comando abaixo. Ao terminar, reabra o PowerShell na mesma pasta.

```powershell
winget install --id Git.Git --exact --source winget
```

**1. Prepare o computador uma vez.** Cole as linhas abaixo. A primeira cria a pasta
`PTH`. A segunda instala as dependências e confere as seis grades de treino.

```powershell
git clone --branch development .\irace_ufes.bundle PTH
.\PTH\scripts\manutencao\preparar_irace_professor.bat
```

**2. Inicie a coleta** quando a conferência terminar com sucesso.

```powershell
.\PTH\scripts\experimentos\irace_professor_ufes.bat executar
```

## Ubuntu

Use o **Terminal** em uma sessão local do Ubuntu Desktop x86-64 (22.04, 24.04 ou 26.04).

**1. Prepare o computador uma vez.** Cole as linhas abaixo. Elas instalam o Git,
criam a pasta `PTH`, instalam as dependências e conferem as seis grades de treino.

```bash
sudo apt-get update && sudo apt-get install -y git
git clone --branch development ./irace_ufes.bundle PTH
bash PTH/scripts/manutencao/preparar_irace_professor.sh
```

**2. Inicie a coleta** quando a conferência terminar com sucesso.

```bash
bash PTH/scripts/experimentos/irace_professor_ufes.sh executar
```

## O que enviar

Deixe o computador ligado à tomada e o terminal aberto durante a coleta. A janela
é de até 14 dias para os dois métodos juntos. Ao terminar, envie ao pesquisador
o ZIP que o programa salvou neste caminho.

```text
PTH/outputs/ufes/alns/irace/professor_14dias_entrega.zip
```

Para acompanhar, abra outro terminal na mesma pasta e troque `executar` por
`status`. Se o computador reiniciar, repita o comando do passo 2 para retomar.
Para enviar um resultado parcial após uma interrupção, use `empacotar`.
