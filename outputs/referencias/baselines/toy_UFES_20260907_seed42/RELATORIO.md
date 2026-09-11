# Linha de base — Toy_UFES

Configuração atual, sem alteração dos algoritmos.

Sementes: construção=42; ALNS=42; PYTHONHASHSEED=0. Python 3.11.9.
ALNS reativo: 740 iterações; teto de 1500 s.
Inicial: fo_gulosa_cpp; 16 aulas alocadas.

| Penalidade | Peso | Bruta inicial | Bruta final | Custo inicial | Custo final |
| --- | ---: | ---: | ---: | ---: | ---: |
| estabilidade_sala | 2.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| janelas_professor | 3.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| estabilidade_horario | 1.0 | 6.0 | 5.0 | 6.0 | 5.0 |
| compactacao_curriculo | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| optativas_turno | 1.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| sobrecarga_professor | 4.0 | 0.0 | 0.0 | 0.0 | 0.0 |

FO: 6.0 → 5.0; violações duras: 0 → 0.
Aulas alteradas: 8.

## Tempos

- Construtivo escolhido: 0.090853 s.
- Soma dos quatro construtivos: 0.251725 s.
- Etapa construir, incluindo inicialização do processo, leitura e gravação: 0.721562 s.
- Busca Local: não executada (tempo null).
- Busca Tabu: não executada (tempo null).
- ALNS: 26.166574 s.

## Soluções completas

Dias e horários abaixo são índices do arquivo, começando em zero.

### Inicial

| Aula | Disciplina | Professor | Dia | Horário | Recurso |
| --- | --- | --- | --- | --- | --- |
| SceCosC#1 | SceCosC | Ocra | 0 | 2 | rA |
| SceCosC#2 | SceCosC | Ocra | 1 | 2 | rA |
| SceCosC#3 | SceCosC | Ocra | 2 | 2 | rA |
| ArcTec#1 | ArcTec | Indaco | 0 | 1 | rB |
| ArcTec#2 | ArcTec | Indaco | 2 | 1 | rB |
| ArcTec#3 | ArcTec | Indaco | 2 | 0 | rB |
| ArcTec#4 | ArcTec | Indaco | 1 | 1 | rB |
| TecCos#1 | TecCos | Rosa | 0 | 3 | rB |
| TecCos#2 | TecCos | Rosa | 2 | 5 | rB |
| TecCos#3 | TecCos | Rosa | 0 | 4 | rB |
| Geotec#1 | Geotec | Scarlatti | 0 | 9 | rC |
| Geotec#2 | Geotec | Scarlatti | 0 | 8 | rC |
| Geotec#3 | Geotec | Scarlatti | 0 | 10 | rC |
| Prog#1 | Prog | Maria | 0 | 7 | lab1 |
| Prog#2 | Prog | Maria | 0 | 6 | lab1 |
| Prog#3 | Prog | Maria | 2 | 6 | lab1 |

### Melhor encontrada

| Aula | Disciplina | Professor | Dia | Horário | Recurso |
| --- | --- | --- | --- | --- | --- |
| SceCosC#1 | SceCosC | Ocra | 0 | 2 | rA |
| SceCosC#2 | SceCosC | Ocra | 1 | 2 | rA |
| SceCosC#3 | SceCosC | Ocra | 2 | 2 | rA |
| ArcTec#1 | ArcTec | Indaco | 0 | 1 | rB |
| ArcTec#2 | ArcTec | Indaco | 1 | 1 | rB |
| ArcTec#3 | ArcTec | Indaco | 2 | 1 | rB |
| ArcTec#4 | ArcTec | Indaco | 2 | 0 | rB |
| TecCos#1 | TecCos | Rosa | 0 | 3 | rB |
| TecCos#2 | TecCos | Rosa | 0 | 4 | rB |
| TecCos#3 | TecCos | Rosa | 0 | 5 | rB |
| Geotec#1 | Geotec | Scarlatti | 0 | 9 | rC |
| Geotec#2 | Geotec | Scarlatti | 0 | 8 | rC |
| Geotec#3 | Geotec | Scarlatti | 4 | 8 | rC |
| Prog#1 | Prog | Maria | 4 | 6 | lab1 |
| Prog#2 | Prog | Maria | 0 | 6 | lab1 |
| Prog#3 | Prog | Maria | 4 | 7 | lab1 |

## Reprodução

Uma segunda execução em processo separado, com a mesma inicial e sementes, reproduziu os estados, penalidades, comparação, parâmetros, orçamento e trajetória. Os tempos foram excluídos dessa comparação.

Comandos exatos: comandos.json. Ambiente: dependencias.txt. Fontes, entrada e configuração: fontes.zip, com assinaturas em sha256_fontes.json.

baseline.json contém o registro completo da execução principal, incluindo alocações e detalhes de cada penalidade, e a referência à repetição.

Esta linha de base não certifica ótimo global nem compara o desempenho das buscas arquivadas. Tempos dependem da carga e da máquina.
