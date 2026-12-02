# Rodar o irace da UFES no Ubuntu

O experimento sintoniza o ALNS e o BRKGA de uma chave nas seis instâncias de treino.
Abra o terminal do Ubuntu 22.04, 24.04 ou 26.04 (x86-64) em uma pasta onde possa
guardar o projeto e os resultados.

## 1. Clonar ou atualizar o repositório

Se já tem a pasta `PTH` e a campanha ainda não começou, entre nela e atualize a versão.

```bash
git fetch origin tag irace-ufes-14dias-python && git switch --detach irace-ufes-14dias-python
```

Na primeira instalação, use este comando para criar a pasta `PTH` e entrar nela.

```bash
git clone --branch irace-ufes-14dias-python https://github.com/VitordsAmorim/Problema-de-Tabela-Horario.git PTH && cd PTH
```

Se faltar o Git, rode `sudo apt-get update && sudo apt-get install -y git ca-certificates`
e repita a clonagem. Como `root`, omita o `sudo`.

## 2. Instalar as dependências

```bash
bash scripts/manutencao/preparar_irace_professor.sh
```

O preparo usa `sudo` ou `root` para instalar os pacotes do Ubuntu, cria a `.venv` com
Python 3.11.9 e instala R 4.6.1, irace 4.4.3 e o compilador C++.
Prossiga quando aparecer **“Seis grades conferidas”**.

## 3. Rodar o experimento com Python

```bash
python3 scripts/experimentos/rodar_irace.py
```

O comando usa a `.venv` automaticamente e roda os dois métodos em sequência.
Deixe a sessão aberta e a máquina ligada e acordada durante a coleta, que pode levar até 14 dias.

Ao terminar, envie **`PTH/outputs/ufes/alns/irace/professor_14dias_entrega.zip`**.
O ZIP reúne os resultados e os tempos dos dois métodos.

Para acompanhar de outro terminal, entre na pasta `PTH` e rode
`python3 scripts/experimentos/rodar_irace.py status`. Se a coleta parar, repita o
comando da etapa 3 na mesma pasta e no mesmo ambiente para retomar dentro do prazo original.
Para entregar resultados parciais após a parada, use `python3 scripts/experimentos/rodar_irace.py empacotar`.
