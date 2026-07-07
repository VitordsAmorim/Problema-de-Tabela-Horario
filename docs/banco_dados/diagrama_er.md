# Diagrama Entidade-Relacionamento

Diagrama em [Mermaid](https://mermaid.js.org/syntax/entityRelationshipDiagram.html),
renderizado automaticamente no GitHub e no preview de Markdown do VS Code.
A descrição textual completa de cada entidade está em
[modelo_conceitual.md](modelo_conceitual.md).

As entidades `Execucao`, `SoftDetalhe` e `Periodo` são marcadas como
opcionais no texto acima delas — ver [decisoes_em_aberto.md](decisoes_em_aberto.md)
sobre guardar ou não histórico de execuções.

```mermaid
erDiagram
    INSTANCIA ||--o{ CURSO : possui
    INSTANCIA ||--o{ RECURSO : possui
    INSTANCIA ||--o{ TURNO : possui
    INSTANCIA ||--o{ CURRICULO : possui
    INSTANCIA ||--o{ EXECUCAO : possui

    CURSO ||--o{ AULA : "gera (expansao)"
    CURSO ||--o{ INDISPONIBILIDADE : tem
    CURSO ||--o{ AULA_FIXA : tem
    CURSO }o--o{ PROFESSOR : "e apto por (CURSO_PROFESSOR)"

    CURRICULO }o--o{ CURSO : "inclui (CURRICULO_CURSO, obrigatorio?)"
    CURRICULO }o--o{ TURNO : "aceita (CURRICULO_TURNO)"

    RECURSO ||--o{ AULA_FIXA : "sala fixa (opcional)"
    RECURSO ||--o{ ALOCACAO : "usado em"

    EXECUCAO ||--o{ ALOCACAO : produz
    EXECUCAO ||--o{ SOFT_DETALHE : detalha

    AULA ||--o{ ALOCACAO : "recebe (1 por execucao)"
    PROFESSOR ||--o{ ALOCACAO : leciona

    INSTANCIA {
        int id PK
        string codigo
        string nome
        int dias
        int horarios_por_dia
    }

    CURSO {
        int id PK
        int instancia_id FK
        string codigo
        int aulas
        int min_dias_trabalho
        int alunos
        string tipo "SALA ou LAB"
    }

    PROFESSOR {
        int id PK
        string nome
    }

    RECURSO {
        int id PK
        int instancia_id FK
        string codigo
        string tipo "SALA ou LAB"
        int capacidade
    }

    TURNO {
        int id PK
        int instancia_id FK
        string nome
        int periodo_inicio
        int periodo_fim
    }

    CURRICULO {
        int id PK
        int instancia_id FK
        string codigo
    }

    INDISPONIBILIDADE {
        int id PK
        int curso_id FK
        int dia
        int horario
    }

    AULA_FIXA {
        int id PK
        int curso_id FK
        int dia
        int horario
        int recurso_id FK "opcional"
    }

    AULA {
        int id PK
        string id_aula "ex: TecCos#1"
        int curso_id FK
        int indice
        boolean eh_fixa
    }

    EXECUCAO {
        int id PK
        int instancia_id FK
        string metodo "guloso/tabu_puro/tabu_hibrido/alns"
        int seed
        datetime executado_em
        float objetivo
        boolean hard_ok
        int qtd_alocadas
        int qtd_nao_alocadas
    }

    ALOCACAO {
        int id PK
        int execucao_id FK
        int aula_id FK
        int dia
        int horario
        int recurso_id FK
        int professor_id FK
    }

    SOFT_DETALHE {
        int id PK
        int execucao_id FK
        string componente
        float penalidade_bruta
        float penalidade_ponderada
    }
```

## Notas de leitura do diagrama

- `}o--o{` = muitos-para-muitos; `||--o{` = um-para-muitos (obrigatório do
  lado "um", opcional do lado "muitos").
- As tabelas associativas `CURSO_PROFESSOR`, `CURRICULO_CURSO` e
  `CURRICULO_TURNO` foram representadas como relacionamentos N:N diretos no
  diagrama para simplicidade visual, mas são tabelas físicas próprias (ver
  [modelo_conceitual.md](modelo_conceitual.md)) — `CURRICULO_CURSO` carrega
  o atributo `obrigatorio`.
- A tabela `PERIODO` (apoio para `(dia, horário)`) foi omitida do diagrama
  por ser opcional/normalizável; se adotada, substitui os pares de colunas
  `dia`/`horario` em `INDISPONIBILIDADE`, `AULA_FIXA` e `ALOCACAO` por uma
  FK única `periodo_id`.
