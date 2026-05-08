# legacy/cpp — construtor_ic

Implementacao original em C++ do solver de timetabling, mantida como
baseline para comparacao experimental contra a versao em Python
(pacote `timetable/` na raiz do projeto).

## Estado

- Codigo congelado: nao recebe novas features, apenas correcoes pontuais
  necessarias para reproduzir resultados antigos.
- Saidas geradas por esta versao alimentam `scripts/comparativo_cpp_python.py`,
  que produz a planilha `outputs/comparativo_cpp_vs_python.xlsx`.

## Como compilar e rodar

Compilacao via Makefile (g++ requerido):

```bash
cd legacy/cpp
make            # compila bin/main
make run        # compila + executa com a instancia padrao
make clean      # remove obj/ e bin/
```

Para escolher a instancia, edite a variavel `INPUT` no Makefile, ou
passe `ARGS` na linha de comando:

```bash
make run ARGS="instancias/toy_UFES.ctt"
```

## Estrutura esperada

```
legacy/cpp/
├── Makefile
├── main.cpp
├── src/             # arquivos .cpp e .h da implementacao
├── instances/       # instancias de entrada usadas pela versao C++
├── obj/             # gerado em build (ignorado no git)
├── bin/             # gerado em build (ignorado no git)
└── README.md
```

## Importando o projeto original (`construtor_ic`)

O codigo fonte vive em uma pasta separada do Mestrado, em
`C:\Users\Vitor\Documents\Mestrado UFES\construtor_ic`. Para trazer o
codigo para esta pasta, rode no PowerShell (a partir da raiz do projeto):

```powershell
robocopy "C:\Users\Vitor\Documents\Mestrado UFES\construtor_ic" `
         "legacy\cpp" `
         /E /XD .git obj bin .vscode .idea
```

Flags usadas:
- `/E` copia subdiretorios incluindo vazios.
- `/XD` exclui diretorios `.git`, `obj`, `bin` e configuracoes de IDE
  (queremos so o codigo fonte; o repo C++ original mantem seu .git
  proprio que nao deve invadir este repositorio).

Apos a copia, `legacy/cpp/Makefile` ja esta no lugar (foi movido da
raiz do projeto Python). Se o `construtor_ic` original tinha seu proprio
Makefile, decida qual manter e remova o duplicado.
