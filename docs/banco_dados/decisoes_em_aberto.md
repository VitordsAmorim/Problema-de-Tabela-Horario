# Decisões em Aberto

Estas são escolhas de arquitetura que mudam o schema e que dependem do que
a aplicação futura precisa fazer — não dá para decidir só olhando o código
atual do solver, que hoje é 100% em memória. Registrar aqui para a pessoa
que for implementar o banco decidir conscientemente, em vez de herdar uma
suposição implícita.

## 1. Escopo: só o estado corrente, ou também histórico de execuções?

- **Opção A — só estado corrente**: o banco guarda uma instância e a
  "solução vigente" dela (a última/melhor gerada). Mais simples: dispensa
  `execucao` e `soft_detalhe`; `alocacao` referencia `instancia_id`
  diretamente.
- **Opção B — histórico completo**: o banco guarda toda execução (guloso,
  Tabu puro, Tabu híbrido, ALNS) com suas métricas, reproduzindo o que hoje
  vai para o XLSX/JSON em `outputs/`. Necessário se o banco também vai
  servir para análise experimental da dissertação.

Isso muda diretamente as tabelas `execucao`, `alocacao` e `soft_detalhe`
descritas em [modelo_conceitual.md](modelo_conceitual.md).

## 2. Motor de banco de dados

- **SQLite**: simples, sem servidor, arquivo único — bom para protótipo,
  para uso local/desktop, ou se a "aplicação" for uma ferramenta acadêmica
  de uso individual.
- **PostgreSQL**: mais robusto, suporta acesso concorrente e múltiplos
  usuários — melhor se a ideia é uma aplicação web real (ex.: coordenação
  de curso acessando via navegador).

A escolha influencia detalhes de tipo (ex.: `BOOLEAN` nativo no Postgres vs
`INTEGER 0/1` no SQLite) mas não muda o modelo conceitual.

## 3. Camada de acesso a dados

Se o banco vai ser consumido a partir do próprio código Python do projeto
(reaproveitando `timetable/parsing`, `timetable/models`, etc.), faz sentido
usar um ORM como **SQLAlchemy**, que já é comum no ecossistema Python e
permitiria mapear `Curso`, `Aula`, `Alocacao` diretamente. Se o banco for
consumido por uma aplicação separada (ex.: front-end web + API), a escolha
de ORM/driver depende da stack dessa aplicação.

## 4. Multi-instância e multi-instituição

Hoje cada `.ctt` é um mundo isolado (uma instância = um semestre de um
curso). Perguntas a decidir:

- O banco vai guardar várias instâncias ao mesmo tempo (histórico de
  semestres) ou só a instância corrente?
- Existe a necessidade de suportar múltiplas instituições/departamentos no
  mesmo banco (ex.: DI e outro departamento), ou é sempre um único
  contexto (UFES/departamento específico)?

Se multi-instituição for necessário, provavelmente entra uma entidade
`Instituicao` acima de `Instancia`.

## 5. Autenticação e permissões

Se a "aplicação" mencionada for algo que outras pessoas vão acessar (não só
scripts), é preciso decidir se existe:

- cadastro de usuários (coordenador, professor, administrador);
- controle de quem pode editar `curso`/`recurso`/`indisponibilidade` versus
  quem só visualiza o horário gerado.

Isso adicionaria uma entidade `Usuario` (e possivelmente `Papel`/`Permissao`)
fora do escopo core do timetabling, que não foi incluída no modelo
conceitual por não haver ainda indicação de que a aplicação terá múltiplos
perfis de acesso.

## 6. Professor como entidade própria

O `.ctt` trata professor como texto livre (`Curso.professores`), sem
cadastro central. Ao promover `Professor` a entidade (como proposto no
modelo), é preciso decidir a política de correspondência: nomes iguais
(string exata) são o mesmo professor? Isso importa porque hoje pequenas
variações de grafia no `.ctt` já causariam professores duplicados no banco.
Recomenda-se, na importação, normalizar (trim, capitalização) e no mínimo
logar candidatos a duplicata para revisão manual.

## 7. Tabela `periodo` normalizada ou colunas soltas

`(dia, horario)` pode ser:

- colunas inteiras repetidas em `indisponibilidade`, `aula_fixa` e
  `alocacao` (mais simples, é o que o código em memória já faz); ou
- uma tabela `periodo` própria, referenciada por FK (mais normalizado,
  facilita relatórios e valida que `dia`/`horario` estão dentro do range da
  instância via FK em vez de `CHECK` duplicado em três tabelas).

Recomendação: começar com colunas soltas (mais simples, menos joins) e só
normalizar para `periodo` se surgir necessidade real de relatório cruzando
períodos.

## 8. Versionamento de edições na instância

Quando um `.ctt` for reimportado (ex.: coordenação corrigiu a grade), o
banco deve:

- sobrescrever a instância existente (perde histórico de edição); ou
- criar uma nova versão da instância, mantendo a anterior para auditoria?

Isso é relevante sobretudo se o banco também vai armazenar `execucao`
(decisão 1) — execuções antigas ficam órfãs ou inválidas se a instância for
sobrescrita.

## Como usar esta lista

Sugestão de fluxo: decidir os itens 1, 2 e 4 primeiro (eles têm maior
impacto estrutural no schema), documentar a decisão tomada substituindo o
texto desta seção por "Decidido: ..." com a data, e só então escrever o
script DDL definitivo a partir de
[modelo_conceitual.md](modelo_conceitual.md) e
[dicionario_dados.md](dicionario_dados.md).
