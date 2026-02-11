# Problema de Tabela-Horário (ITC / CCTT)

Este repositório implementa um **solver para o Problema de Tabela-Horário** (Course Timetabling Problem),
baseado em uma variação do formato ITC/CCTT, utilizando **modelagem explícita de domínio**,
**restrições hard**, e um **algoritmo construtivo guloso** como ponto de partida.

O projeto foi desenvolvido com foco em **clareza conceitual**, **separação de responsabilidades**
e **facilidade de extensão**, tanto para fins acadêmicos quanto experimentais.


---

##  Visão geral do problema

O objetivo do problema de tabela-horário é **alocar aulas** a:
- um **slot de tempo** (dia, período),
- um **recurso físico** (sala ou laboratório),
- e um **professor**,

de modo a **satisfazer restrições obrigatórias (hard constraints)** e,
futuramente, **minimizar penalidades associadas a restrições suaves (soft constraints)**.

No modelo adotado:
- Cursos são **expandidos em aulas individuais** (`Curso#1`, `Curso#2`, ...);
- A **aula** é a unidade atômica de decisão do problema;
- A solução pode ser **parcial ou completa**.

---

## Arquitetura e fluxo do algoritmo

O fluxo principal do sistema segue as etapas abaixo:

1. **Leitura da instância (`.ctt`)**  
   Arquivo de entrada contendo cursos, salas, turnos, currículos, restrições e parâmetros.

2. **Parsing do problema** (`parser_ctt.py`)  
   Leitura e validação do arquivo `.ctt`, resultando em uma instância `Problema`.

3. **Expansão de cursos em aulas** (`expandir_aulas.py`)  
   Conversão de cada curso em aulas individuais (`Curso#1`, `Curso#2`, ...).

4. **Cálculo do domínio por aula** (`dominio.py`)  
   Geração das combinações possíveis `(slot, recurso)` para cada aula,
   considerando apenas restrições estruturais e de entrada.

5. **Pré-processamento de restrições HARD** (`hard_preprocess.py`)  
   Construção de estruturas auxiliares (cache) para acelerar checagens HARD.

6. **Algoritmo construtivo guloso** (`construtivo.py`)  
   Alocação incremental das aulas, utilizando heurísticas como Minimum Remaining Values e  ordenação de candidatos.

7. **Geração da solução** (`solucao.py`)  
   Produção de uma solução parcial ou completa, contendo as alocações
   e índices auxiliares.

Cada etapa é isolada em um módulo próprio, permitindo:
- debug independente;
- substituição de heurísticas;
- evolução incremental do solver.

---

<details close>
  <summary>
    <b>Estrutura de diretórios</b><br>
  </summary>

```text
timetable/
├── cli.py
│   Interface de linha de comando para executar o solver e imprimir resultados.
│
├── parsing/
│   └── parser_ctt.py
│       Parser do arquivo .ctt e definição da estrutura Problema.
│
├── models/
│   └── aula.py
│       Entidade de domínio que representa uma aula individual.
│
├── domain/
│   ├── slots.py
│   │   Definição de slots de tempo (dia, período).
│   │
│   ├── recursos.py
│   │   Definição de recursos físicos (salas e laboratórios).
│   │
│   └── dominio.py
│       Cálculo do domínio de cada aula (slot × recurso).
│
├── constraints/
│   ├── hard_preprocess.py
│   │   Pré-processamento e cache de informações para checagem HARD eficiente.
│   │
│   └── hard_checks.py
│       Implementação das restrições HARD.
│
├── solution/
│   ├── solucao.py
│   │   Estrutura da solução e índices auxiliares.
│   │
│   └── operacoes.py
│       Operações de alocação e desalocação.
│
├── visualization/
│   └── grade.py
│       Geração de grades (por sala, currículo ou professor).
│
├── construtivo.py
│   Algoritmo construtivo guloso com heurísticas (MRV, ordenação de candidatos).
│
├── expandir_aulas.py
│   Expansão de cursos em aulas individuais.
│
data/
├── brutos/
│   └── toy_UFES.ctt
│       Instância de entrada do problema.
│
outputs/
│   ├── horarios_pdf/
│   ├── grades_curriculos.pdf
│   ├── grades_professores.pdf
│   └── horarios_por_sala.pdf
│
README.md
requirements.txt
LICENSE
``` 
</details>  



---

## Principais entidades do modelo

### Aula
- Unidade atômica de decisão.
- Identificada por `id_aula` (ex.: `TecCos#1`).
- Possui professores possíveis, tipo (S/L), número de alunos e currículos associados.

### Slot
- Representa um intervalo de tempo `(dia, período)`.
- Não contém informação de recurso ou aula.

### Recurso
- Representa um ambiente físico (sala ou laboratório).
- Possui tipo e capacidade.

### Opção de alocação
- Combinação `(slot, recurso)`.
- Expandida posteriormente para `(slot, recurso, professor)`.

### Solução
- Mapeia `id_aula → Alocacao`.
- Mantém índices auxiliares para checagem HARD em O(1).

---

## Restrições HARD implementadas

As seguintes restrições obrigatórias são consideradas:

- **RFt1**: aulas do mesmo curso não podem ocorrer no mesmo slot.
- **RFt2**: professor não pode ministrar duas aulas simultaneamente.
- **RFt2 (currículo)**: currículos não podem ter conflitos de horário.
- **RFt3**: recurso físico não pode ser utilizado por mais de uma aula no mesmo slot.
- **RFt4**: respeitar indisponibilidades declaradas.
- **RFt5**: respeitar aulas fixas.
- **RFt6**: compatibilidade entre tipo da aula e tipo do recurso.
- **RFt8**: capacidade do recurso deve ser suficiente para o número de alunos.

> Algumas restrições (ex.: turno de currículo) estão em processo de migração de HARD para SOFT.

---

## Algoritmo construtivo

O algoritmo construtivo implementado é **guloso**, com as seguintes heurísticas:

- **MRV (Minimum Remaining Values)**:
  - Aulas com menor domínio são alocadas primeiro.
- **Ordenação de candidatos**:
  - Preferência por slots que respeitam turnos.
  - Ordem previsível por período, dia e professor.
- **Checagem HARD incremental**:
  - Cada tentativa é validada antes da alocação.

O construtivo retorna:
- uma solução (possivelmente parcial);
- uma lista de falhas com número de tentativas e motivo ilustrativo.

---

## Execução

O ponto de entrada é o script de linha de comando:

```bash
python -m timetable.cli caminho/para/arquivo.ctt
```




---

## Principais entidades do modelo

### Aula
- Unidade atômica de decisão.
- Identificada por `id_aula` (ex.: `TecCos#1`).
- Possui professores possíveis, tipo (S/L), número de alunos e currículos associados.

### Slot
- Representa um intervalo de tempo `(dia, período)`.
- Não contém informação de recurso ou aula.

### Recurso
- Representa um ambiente físico (sala ou laboratório).
- Possui tipo e capacidade.

### Opção de alocação
- Combinação `(slot, recurso)`.
- Expandida posteriormente para `(slot, recurso, professor)`.

### Solução
- Mapeia `id_aula → Alocacao`.
- Mantém índices auxiliares para checagem HARD em O(1).

---

## Restrições HARD implementadas

As seguintes restrições obrigatórias são consideradas:

- **RFt1**: aulas do mesmo curso não podem ocorrer no mesmo slot.
- **RFt2**: professor não pode ministrar duas aulas simultaneamente.
- **RFt2 (currículo)**: currículos não podem ter conflitos de horário.
- **RFt3**: recurso físico não pode ser utilizado por mais de uma aula no mesmo slot.
- **RFt4**: respeitar indisponibilidades declaradas.
- **RFt5**: respeitar aulas fixas.
- **RFt6**: compatibilidade entre tipo da aula e tipo do recurso.
- **RFt8**: capacidade do recurso deve ser suficiente para o número de alunos.

> Algumas restrições (ex.: turno de currículo) estão em processo de migração de HARD para SOFT.

---

## Algoritmo construtivo

O algoritmo construtivo implementado é **guloso**, com as seguintes heurísticas:

- **MRV (Minimum Remaining Values)**:
  - Aulas com menor domínio são alocadas primeiro.
- **Ordenação de candidatos**:
  - Preferência por slots que respeitam turnos.
  - Ordem previsível por período, dia e professor.
- **Checagem HARD incremental**:
  - Cada tentativa é validada antes da alocação.

O construtivo retorna:
- uma solução (possivelmente parcial);
- uma lista de falhas com número de tentativas e motivo ilustrativo.

---

## Execução

O ponto de entrada é o script de linha de comando:

```
python -m timetable.cli caminho/para/arquivo.ctt
```

Estado atual do projeto

<ul style="list-style: none; padding-left: 0;">
  <li>☑ Parser completo do formato <code>.ctt</code></li>
  <li>☑ Modelagem explícita de domínio</li>
  <li>☑ Restrições HARD implementadas</li>
  <li>☑ Algoritmo construtivo guloso</li>
  <li>☐ Implementação de soft constraints</li>
  <li>☐ Função objetivo</li>
  <li>☐ Métodos de busca local / metaheurísticas</li>
  <li>☐ Exportação estruturada de resultados (PDF / CSV)</li>
</ul>



---

#### Observações finais

Este projeto foi estruturado com foco em:

- legibilidade do código;
- correspondência clara entre modelo e teoria;
- facilidade de extensão para experimentos acadêmicos.

Ele pode ser utilizado como base para:

- estudo do ITC / CCTT;
- comparação de heurísticas;
- implementação de metaheurísticas;
- trabalhos acadêmicos e dissertações.







