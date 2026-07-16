# Modelagem de Banco de Dados do Projeto

Esta pasta reúne a preparação para uma futura persistência em banco de dados
do Problema de Tabela-Horário, hoje resolvido inteiramente em memória
(estruturas Python lidas de arquivos `.ctt` e exportadas para XLSX/JSON/PDF).

O objetivo aqui **não é implementar** o banco, mas registrar o modelo
conceitual (entidade-relacionamento), o dicionário de dados e as decisões
que precisam ser tomadas antes da implementação, para que a pessoa (ou
equipe) que for construir o banco tenha uma base clara para trabalhar.

## Como este material foi construído

O modelo parte da leitura do código atual do projeto, não de teoria genérica
de timetabling. As entidades e regras aqui descritas foram extraídas de:

- `timetable/models/problema.py` — entidades `Problema`, `Curso`, `Sala`,
  `Laboratorio`, `Turno`, `Curriculo`, `AulaFixa`, `Indisponibilidade`
  (o parser `timetable/parsing/parser_ctt.py` apenas as popula);
- `timetable/models/aula.py` — entidade `Aula` (aula expandida);
- `timetable/domain/recursos.py` e `timetable/domain/slots.py` — `Recurso`
  e `Periodo`;
- `timetable/solution/solucao.py` — `Alocacao` e os índices de ocupação
  (`ocupado_recurso`, `ocupado_professor`, `ocupado_curriculo`,
  `ocupado_curso`);
- `timetable/utils/` (experiment logger/exporter) — o que hoje vira XLSX/JSON
  de uma execução, candidato a virar tabelas de histórico de execuções.

Ver também [docs/guias/arquitetura.md](../guias/arquitetura.md) para o fluxo
completo do pipeline atual (parsing → expansão → domínio → construtivo →
Tabu/ALNS → exportação), que é a referência de onde os dados hoje "vivem".

## Arquivos desta pasta

| Arquivo | Conteúdo |
|---|---|
| [modelo_conceitual.md](modelo_conceitual.md) | Entidades, atributos, relacionamentos e regras de negócio (MER textual) |
| [diagrama_er.md](diagrama_er.md) | Diagrama entidade-relacionamento em Mermaid (renderiza no GitHub/VS Code) |
| [dicionario_dados.md](dicionario_dados.md) | Campo a campo, com tipo sugerido, obrigatoriedade e origem no código atual |
| [decisoes_em_aberto.md](decisoes_em_aberto.md) | Perguntas de arquitetura que precisam de decisão antes de implementar o schema |

## Status atual

- [x] Levantamento das entidades a partir do código existente
- [x] Modelo conceitual e diagrama ER de primeira versão
- [ ] Decisões de arquitetura (motor de banco, multi-instância, histórico de
      execuções, autenticação) — ver [decisoes_em_aberto.md](decisoes_em_aberto.md)
- [ ] Script DDL (SQL de criação das tabelas)
- [ ] Camada de acesso a dados (ORM ou SQL direto) integrada ao projeto Python

Nada neste diretório afeta o código em execução hoje (`timetable/` continua
lendo `.ctt` e trabalhando em memória). Esta pasta é só o material de design
para a etapa seguinte.
