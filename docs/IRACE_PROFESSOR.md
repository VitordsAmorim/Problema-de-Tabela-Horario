# Rodar o irace da UFES no Docker com Ubuntu

Abra um terminal Bash **dentro do container** Ubuntu 22.04, 24.04 ou 26.04 (x86-64).
Use uma pasta em volume persistente para guardar o repositório e os resultados.

## 1. Clonar ou atualizar o repositório

**Se já clonou e o erro do systemd ocorreu antes da campanha**, cole este bloco
dentro da pasta `PTH` e siga para a etapa 2.

```bash
git fetch origin tag irace-ufes-14dias-docker && git switch --detach irace-ufes-14dias-docker
```

**Na primeira instalação**, cole este bloco na pasta persistente onde deseja criar `PTH`.

```bash
if ! command -v git >/dev/null || [ ! -s /etc/ssl/certs/ca-certificates.crt ]; then
    admin=()
    if [ "$(id -u)" != 0 ]; then admin=(sudo); fi
    "${admin[@]}" apt-get update && "${admin[@]}" apt-get install -y git ca-certificates
fi
git clone --branch irace-ufes-14dias-docker https://github.com/VitordsAmorim/Problema-de-Tabela-Horario.git PTH && cd PTH
```

## 2. Instalar as dependências

```bash
bash scripts/manutencao/preparar_irace_professor.sh --docker
```

Execute como usuário com acesso a `sudo` ou como `root` no container.
O script prepara a `.venv` com Python 3.11.9 e instala R 4.6.1, irace 4.4.3, o compilador
C++ e o supervisor leve Tini. Prossiga quando aparecer **“Seis grades conferidas”**.

## 3. Rodar o experimento com Python

```bash
.venv/bin/python -m timetable.experiments.irace_professor executar --docker
```

Esse comando já usa o Python da `.venv`. Ele chama o irace no R e sintoniza primeiro o
ALNS e depois o BRKGA de uma chave nas seis instâncias de treino.
A execução fica em primeiro plano. Mantenha a sessão, o container e o servidor ativos
durante a coleta, que pode levar até 14 dias.

Para consultar o progresso em outro terminal do mesmo container, entre na pasta `PTH` e rode
`.venv/bin/python -m timetable.experiments.irace_professor status`. Se a execução for interrompida,
repita o comando da etapa 3 na mesma máquina, no mesmo container e na mesma pasta.
O prazo conta do início original.

Ao terminar, envie **`PTH/outputs/ufes/alns/irace/professor_14dias_entrega.zip`**.
O arquivo reúne os resultados e os tempos dos dois métodos. Para enviar uma coleta interrompida,
após a parada rode `.venv/bin/python -m timetable.experiments.irace_professor empacotar`.
