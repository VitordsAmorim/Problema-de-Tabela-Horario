# Como rodar o experimento da UFES no Ubuntu

O experimento sintoniza o ALNS e o BRKGA de uma chave nas seis instâncias de treino.
Em um computador com Ubuntu Desktop 22.04, 24.04 ou 26.04 (x86-64), abra o
Terminal e cole os três blocos abaixo, em ordem, na mesma janela.

## 1. Clonar o repositório

O comando instala o Git se necessário, baixa do GitHub a versão do experimento
e entra na pasta `PTH`.

```bash
command -v git >/dev/null || (sudo apt-get update && sudo apt-get install -y git)
git clone --branch irace-ufes-14dias-ubuntu https://github.com/VitordsAmorim/Problema-de-Tabela-Horario.git PTH && cd PTH
```

## 2. Instalar as dependências

```bash
bash scripts/manutencao/preparar_irace_professor.sh
```

O script cria a `.venv` com Python 3.11.9, instala R 4.6.1, irace 4.4.3 e o compilador C++.
Se o Ubuntu pedir a senha de instalação, digite-a no terminal.
Prossiga quando aparecer **“Seis grades conferidas”**.

## 3. Rodar o experimento

```bash
bash scripts/experimentos/irace_professor_ufes.sh executar
```

Esse comando roda os dois métodos. Deixe o computador ligado e o terminal aberto.
A coleta pode levar até 14 dias. Se precisar retomar, abra o terminal na pasta `PTH`
e repita o comando desta etapa.

Ao terminar, envie ao pesquisador o arquivo **`professor_14dias_entrega.zip`**.
Ele fica em `PTH/outputs/ufes/alns/irace/` e contém os resultados e os tempos dos dois métodos.
