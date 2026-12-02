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

<details>
<summary>Alternativa: instalar manualmente com pip e R</summary>

Use esta opção se o servidor já oferece **CPython 3.11.9** (`python3.11`, com `venv` e
`pip`) e **R 4.6.1** (`Rscript`). A compilação e a execução também usam `make`, `g++`,
`gfortran` e `tini`. Se essas ferramentas estiverem disponíveis, basta ter permissão de
escrita na pasta `PTH`. Para um Ubuntu recém-instalado, use o preparo automático acima.

Na pasta `PTH`, cole o bloco abaixo. Ele instala os pacotes Python nas versões do projeto,
prepara o irace 4.4.3 e confere o ambiente e as seis grades de treino.

```bash
(
  set -e
  if [ ! -e .venv ]; then python3.11 -m venv .venv; fi
  .venv/bin/python -I -c 'import sys
if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 11, 9):
    sys.exit("A .venv precisa usar CPython 3.11.9.")'
  .venv/bin/python -m pip install -r requirements-lock.txt
  .venv/bin/python -m pip install --no-deps -e .
  .venv/bin/python -m pip check

  if [ -z "${TT_RSCRIPT:-}" ] && [ -x /opt/R/4.6.1/bin/Rscript ]; then
    export TT_RSCRIPT=/opt/R/4.6.1/bin/Rscript
  fi
  export R_LIBS_USER="$PWD/.venv/R-library"
  "${TT_RSCRIPT:-Rscript}" --vanilla scripts/manutencao/instalar_irace_professor.R
  python3 scripts/experimentos/rodar_irace.py conferir
)
```

Quando aparecer **“Seis grades conferidas”**, siga para a etapa 3.

</details>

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
