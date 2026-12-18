# Rodar a campanha UFES com reserva docente no Ubuntu

Professor, esta campanha compara ALNS e BRKGA nas grades de Alegre e Vitória com a
regra de reserva docente. A previsão é de **cerca de 10 dias**, com limite de **14 dias
corridos**. Uma consulta por dia é suficiente.

## 1. Baixar a campanha

No contêiner Ubuntu do Labotim, entre na pasta `PTH` usada na coleta anterior.
Execute este bloco uma vez. Ele cria a pasta `PTH-reserva` ao lado de `PTH` e
copia a versão da campanha que será usada até o fim.

```bash
git fetch origin main &&
mkdir ../PTH-reserva &&
git archive dcf68c1cc09f421b62852d77f908bd1624dd5b16 campanha_ufes_reserva_docente | tar -x -C ../PTH-reserva &&
cd ../PTH-reserva
```

Se precisar baixar o repositório pela primeira vez, escolha uma pasta persistente no
contêiner, rode o comando abaixo e depois execute o bloco acima.

```bash
git clone --branch main --single-branch https://github.com/VitordsAmorim/Problema-de-Tabela-Horario.git PTH && cd PTH
```

## 2. Preparar o ambiente

Use o contêiner com Python 3 e `venv`, g++ e R 4.6.1 da coleta anterior. A campanha
também usa `screen` para a sessão SSH e LaTeX para gerar os dois PDFs. Se essas
ferramentas faltarem, instale-as no contêiner (como `root`, omita `sudo`).

```bash
sudo apt-get update && sudo apt-get install -y screen latexmk lmodern \
  texlive-lang-portuguese texlive-latex-extra texlive-fonts-recommended \
  texlive-fonts-extra texlive-publishers
```

Na pasta `PTH-reserva`, execute o preparo.

```bash
bash campanha_ufes_reserva_docente/preparar.sh
```

O preparo instala o Python 3.11.9 e o irace 4.4.3 no ambiente da campanha e testa
a compilação dos PDFs. Prossiga quando aparecer **“Pacote, instâncias, versões,
orçamento do irace e API C++ conferidos.”**

## 3. Iniciar a campanha e acompanhar

Na mesma pasta, inicie a campanha em uma sessão `screen`.

```bash
screen -S reserva-docente bash campanha_ufes_reserva_docente/iniciar.sh
```

Quando a primeira etapa começar, pressione **Ctrl+A** e depois **D**. Pode fechar
o SSH. Mantenha o contêiner em execução. Para voltar à tela, entre no mesmo
contêiner e rode `screen -r reserva-docente`.

Para consultar o andamento de outro terminal, rode o comando abaixo em `PTH-reserva`.

```bash
python3 campanha_ufes_reserva_docente/rodar.py status
```

Se o processo parar, repita o comando de início na mesma pasta. Ele retoma pelos
registros já concluídos, dentro da janela original de 14 dias.

Quando aparecer **“Campanha concluída”**, envie o arquivo
**`PTH-reserva/campanha_ufes_reserva_docente/outputs/entrega_ufes.zip`**.
