# Contratos docentes e integridade da solução — 09/09/2026

> Registro da etapa anterior: o autor posteriormente aprovou a fórmula de
> períodos vagos. Ela já é a métrica de produção; o estado "em discussão"
> abaixo descreve somente esta etapa histórica. Ver
> [PERIODOS_VAGOS_20260909.md](PERIODOS_VAGOS_20260909.md).

## Decisões implementadas

- `parsing/validacao.py::validar_instancia`: turnos não podem compartilhar
  períodos. Fronteiras são inclusivas: 0–2 e 3–5 são válidos; 0–2 e 2–5 não.
  A mensagem identifica o par de turnos e a interseção. As sete entradas atuais passam.
- `evaluation/sobrecarga_professor.py::_identificar_turnos`: a natureza do turno
  vem de seu nome, não de sua ordem no dia. Reconhece M/Mat/Matutino/Manhã e
  N/Not/Noturno/Noite, ignorando caixa, acentos e espaços externos. Outros nomes
  não são inferidos como manhã/noite. Instâncias novas devem usar esses nomes
  quando representarem tais turnos; nomes genéricos A/B não os substituem.
- `sobrecarga_professor`: por professor, soma uma unidade para cada dia com
  manhã e noite e uma para cada noite seguida de manhã no dia imediatamente
  seguinte. Cada ocorrência recebe o peso 1000; as duas podem se acumular.
  Quantidade de aulas no turno não multiplica a ocorrência. Não fecha a semana
  circularmente. Sem manhã ou sem noite, a componente é zero. O problema é
  obrigatório; não há fallback por primeiro/último índice do horizonte.
- `evaluation/incremental.py`: usa a mesma identificação semântica dos turnos;
  os deltas foram comparados ao cálculo completo após inserções e remoções.
- `evaluation/estabilidade_horario.py`: a frequência máxima define a penalidade;
  o menor horário empatado define `periodo_modal` no relatório.
- `solution/operacoes.py`: antes de inserir, verifica ocupação de recurso,
  professor, disciplina e todos os currículos. Antes de remover, verifica o
  proprietário de cada chave. Conflitos e índices ausentes/trocados geram erro
  sem alterar parcialmente a solução. Remover uma aula ausente permanece um no-op.
  Não substitui a checagem completa de capacidade, tipo, domínio e fixações.
  Edições diretas das estruturas ainda podem corrompê-las; o certificado final
  permanece independente dos índices para detectar tais estados.

## Nomes e questão de modelagem ainda aberta

| Nome descritivo | Função | Identificador histórico |
|---|---|---|
| Aulas isoladas do professor | `aulas_isoladas_professor` | `janelas_professor_v3`, v3 |
| Períodos vagos entre aulas do professor | `periodos_vagos_professor` em `legacy` | `janelas_professor`, v1 |

Os imports antigos continuam como aliases da mesma função. A chave da FO e do
arquivo de pesos continua `janelas_professor`, e a configuração ainda usa `v3`.
Assim, não há migração silenciosa de chaves dos registros. Os nomes de apresentação
no Excel, nos textos e na comparação da referência foram esclarecidos.
O campo legado `gaps` no detalhe da v3 continua sendo uma contagem de aulas
isoladas; não deve ser interpretado como quantidade de períodos vagos.

**Não houve alteração da fórmula de aulas isoladas.** A proposta em discussão
para compactar a agenda é, por professor e dia, ordenar os índices ocupados
distintos h1 < ... < hn e somar:

    G = soma(max(0, h[i+1] - h[i] - 1), i = 1..n-1)

Para zero ou uma aula, G = 0. O custo seria 50 vezes a soma de G em todos os
professores/dias. Cada período vazio interno conta uma vez; antes da primeira
aula e depois da última não há custo. Isso mede períodos, não minutos nem
quantidade de intervalos separados. Pressupõe que todos os períodos internos
sejam contáveis; pausas isentas precisam de definição explícita na entrada.

| Ocupados | Vazios internos | Unidades propostas |
|---|---|---:|
| 2 | nenhum | 0 |
| 0, 1, 3, 5 | 2, 4 | 2 |
| 0, 3, 4, 6 | 1, 2, 5 | 3 |
| 0, 1, 4, 5 | 2, 3 | 2 |
| 0, 5 | 1, 2, 3, 4 | 4 |

O autor indicou somente o período 4 no primeiro exemplo: aguarda esclarecimento
sobre a exclusão do 2. Não implementar uma exceção por inferência. Uma troca
futura da fórmula exige adaptar avaliação completa/incremental, atribuição de
custos, operadores relacionados e testes em uma alteração separada.

## Validação executada

Python 3.11.9 da `.venv`, `PYTHONHASHSEED=0`, `PYTHONUTF8=1`.

    .\.venv\Scripts\python.exe -m pytest -q --junitxml=outputs/revisao_contratos_20260909/testes_final.xml

**416 testes passaram em 91,23 s**, incluindo 63 novos casos. A primeira rodada
teve 408 aprovados e cinco falhas: quatro montavam estados conflitantes pela
API que agora os rejeita; foram adaptados para injetar tais estados diretamente,
mantendo os mesmos resultados esperados do certificado e da aritmética soft.
A quinta refletia a mudança de regra institucional na referência VIX_20262.
Não há testes omitidos ou marcados como falha esperada para ocultar esses casos.

Referência UFES projetada, mesma grade de 135 aulas: FO 19615 -> 6615, pela
retirada de 13 * 1000 em manhã+tarde. Outras penalidades brutas permanecem:
sala 0, aulas isoladas 17, horário 13, compactação 57, optativas 0. A nova
sobrecarga é 0. Isso é correção de avaliação, não melhoria obtida pela busca.

## Rodada Toy em duas versões do modelo

Construção: os quatro métodos, semente 42. ALNS: semente 42, 740 iterações,
teto 1500 s, configuração reativa atual. As duas rodadas completaram o orçamento,
com 16/16 aulas e zero violações duras na inicial e no final.

| Medida | Antes das correções | Depois das correções |
|---|---:|---:|
| FO guloso MRV/LCV | 1530 | 1530 |
| FO aleatório | 2620 | 1620 |
| FO gulosa C++ | 350 | 350 |
| FO elite | 840 | 650 |
| FO inicial escolhida | 350 | 350 |
| FO final ALNS | 35 | 35 |
| Tempo do construtivo escolhido, s | 0,0808 | 0,0630 |
| Tempo ALNS, s | 2,4835 | 2,3273 |
| Aulas alteradas inicial -> final | 12 | 13 |

As grades iniciais e finais diferem entre versões, apesar da igualdade das FOs.
Não se afirma preservação de trajetória entre modelos nem ganho de velocidade
com base em duas rodadas. Dentro da nova versão, os testes comparam trajetórias
com avaliação incremental e completa por 740 iterações.

Nas duas rodadas, os custos ponderados inicial -> final foram:
sala 0 -> 0; aulas isoladas 100 -> 0; horário 50 -> 35;
compactação 200 -> 0; optativas 0 -> 0; sobrecarga 0 -> 0.

Registros canônicos, sem duplicar suas grades neste documento:

- `outputs/execucoes/toy_UFES/20260909_164958_805599_seed42.json` (antes).
- `outputs/execucoes/toy_UFES/20260909_170136_929879_seed42.json` (depois).
- Iniciais separadas em `outputs/revisao_contratos_20260909/{antes,depois}/iniciais`.
- Modelo antes: `8c3d44dd8e53f563b429a122f9e04bd4b44c226c65504eacbcb6b994696f8a94`.
- Modelo depois: `fc9188fbd4dc246f099f3ee7d43582dd82cbb334729543d7c7d36ace5c6befa0`.

Comandos usados após as correções:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$iniciais = "outputs/revisao_contratos_20260909/depois/iniciais"
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa construir --seed 42 --dir-construtivos $iniciais
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --seed 42 --iters 740 --dir-construtivos $iniciais
```

Para uma nova rodada, escolher outra pasta de iniciais. Não sobrescrever iniciais
nem campanhas existentes. O hash do modelo mudou; iniciais antigas serão
rejeitadas pela CLI. Campanhas já congeladas preservam os próprios fontes e
pesos, e continuam pertencendo à definição anterior. A configuração global de
diretório não foi trocada, portanto usar `--dir-construtivos` com a nova pasta.

Os fontes LaTeX do artigo e da dissertação refletem as regras novas. Os
resultados datados de campanhas anteriores continuam históricos; não foram
substituídos por experimentos definitivos nesta revisão.

Ambos foram recompilados com `latexmk -pdf`: artigo com 9 páginas e dissertação
com 28. Inspeção visual das nove páginas do artigo e das páginas 16–18 da
dissertação, incluindo a formulação alterada. Sem `Overfull` ou referências
indefinidas nos logs finais. A dissertação emite aviso de âncora `page.1`
duplicada na parte pré-textual; essa questão de paginação não foi alterada aqui.
