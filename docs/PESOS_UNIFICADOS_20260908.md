# Pesos unificados e recursos VIX_20262 — 08/09/2026

> **Registro datado de 08/09/2026. Não atualizar.** O perfil obrigatório de pesos
> continua vigente; a contagem de testes (314) é daquele dia.
> Estado atual: [README](../README.md) e [EXECUCAO_WINDOWS](EXECUCAO_WINDOWS.md).

## Decisões do autor implementadas

Todas as instâncias, inclusive Toy e a CC em elaboração, usam o arquivo
obrigatório `config/pesos_soft.toml`:

| Componente | Peso |
|---|---:|
| estabilidade_sala | 5 |
| estabilidade_horario | 5 |
| janelas_professor | 50 |
| compactacao_curriculo | 100 |
| optativas_turno | 100 |
| sobrecarga_professor | 1000 |

`min_dias_trabalho` continua sendo metadado. Não se impõe mínimo de dias,
nem como restrição dura nem como componente da FO. Os valores existentes
nesse campo foram preservados, inclusive os da Toy.

Os sete TXT/CTT foram atualizados com os pesos e um comentário datado:
as seções `PESOS`/`PESOS_SOFT` são apenas registro. Não altere duas fontes para
mudar a política: edite somente o TOML. Um registro antigo no TXT não substitui
o perfil operacional. Os arquivos anteriores estão preservados em
`legacy/entradas_antes_pesos_20260908/`.

Antes desta mudança, ALG_20261, VIX_20232 e VIX_20241 não declaravam nenhum
dos seis pesos nomeados. Tinham o vetor legado, que não era usado pela FO.
Usavam padrões 2/3/1/1/1/1 na ordem da tabela. A Toy usava 2/1/3/1/1/4.

## Contrato e reprodução

- `evaluation/pesos.py`: valida os seis nomes, valores numéricos finitos e
  não negativos. Ausência, duplicata TOML, chave extra, booleano, texto, NaN
  ou infinito causam erro. Peso zero é permitido somente quando explícito.
- `experiments/pipeline.py`: resolve o perfil, atribui os mesmos pesos ao
  problema e ao avaliador. Não completa dicionários parciais nem usa pesos
  de registro das instâncias. Experimentos sintéticos podem fornecer os seis
  pesos explicitamente em memória; a CLI não oferece esse override.
- `evaluation/f_objetivo.py`, `incremental.py`, `atribuicao.py` e leitores de
  pesos nos operadores: não usam mais `.get(..., 1)` para preencher ausências.
- `construcao.py`: inicial registra valores, conteúdo, caminho e SHA-256 do
  perfil. `artefatos.py::carregar_inicial` rejeita perfil/pesos incompatíveis.
- `runner.py`: o JSON final inclui o perfil efetivamente usado em
  `configuracao.extra.perfil_pesos`. A CLI lê uma vez para toda a invocação.
- Estudos de orçamento e ablação guardam o TOML no ZIP de fontes e registram
  o perfil no manifesto. Workers leem a cópia da campanha.
- Launchers irace PowerShell/Bash guardam `pesos_soft.toml` e `pesos_soft.json`
  por campanha. `target_runner.py` usa essa cópia e confere o hash antes de
  cada avaliação. O PowerShell rejeita retomada sem o mesmo perfil original.

Uma alteração no TOML vale para novas campanhas. As já iniciadas mantêm a cópia.
Isso não transforma o irace em execução inteiramente isolada: fontes, instâncias
e iniciais do checkout ainda precisam permanecer inalteradas enquanto ele roda.
O processo antigo do outro computador não foi interrompido ou modificado.

## Novas iniciais e execução

Diretório padrão: `outputs/construtivos_pesos_unificados_20260908`.
As iniciais antigas e todos os resultados anteriores foram preservados.

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
python -m timetable.cli --etapa construir --seed 42
python -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --seed 42
python -m pytest tests/test_pesos_unificados.py -q
```

As cinco iniciais já foram preparadas nesta atualização com os quatro
construtivos. Em todas, venceu `fo_gulosa_cpp`, com factibilidade completa:
ALG_20232=1635, ALG_20241=400, VIX_20232=565, VIX_20241=235, Toy=350.

O valor 1060 para VIX_20232 era a reponderação da MESMA grade inicial antiga.
A construção refeita sob novos pesos escolhe outra grade e produziu 565.
Não é esperado que reconstrução e mera reponderação tenham o mesmo resultado.

Verificação experimental desta atualização: semente 42, 740 iterações,
quatro instâncias reais, em pasta nova:

```powershell
python scripts/estudo_reprodutivel.py --modo orcamentos --iters 740 --seeds 42 --workers 4 --saida outputs/validacao_pesos_unificados_20260908/estudo_seed42
```

Essa rodada é validação da mudança, não substitui uma campanha com várias
sementes. Tempos obtidos simultaneamente à suíte não são perfil exclusivo de CPU.
Os experimentos históricos e os números do artigo/dissertação mantêm sua
ponderação original; não foram reclassificados como resultados novos.

## VIX_20262: capacidade recebida, ainda em elaboração

Instância e gerador atualizado com os mesmos códigos/capacidades:

| Recurso | Lugares |
|---|---:|
| Sala104 | 50 |
| Sala108 | 50 |
| Sala201 | 50 |
| Sala202 | 40 |
| Sala204 | 50 |
| Sala207 | 50 |
| Sala208 | 50 |
| Sala206 | 40 |
| CT13_Sala2 | 30 |
| CT13_Sala10 | 40 |
| LabGrad1 | 44 |
| LabGrad3 | 40 |
| LabGrad2 | 30 |
| LabGrad4 | 44 |

`CT13` identifica somente as duas salas que o autor agrupou abaixo desse rótulo.
Não foi inferido o prédio dos demais recursos. `Labgrad4` foi normalizado para
`LabGrad4` no cadastro. Nenhuma aula fixa de CC já possuía sala explícita.

Pendências que continuam sem inferências automáticas:

1. Confirmar disponibilidade/compartilhamento desses recursos.
2. Identificar quais disciplinas exigem laboratório; por enquanto todas estão S.
3. Informar docentes e vagas de ALGLIN_T05, CALC2_T02 e PROB_T11.
4. Resolver o vínculo curricular de AOC_T03.
5. Confirmar o tratamento dos encontros 08h–12h, anteriormente deslocados para
   09h–13h pela geração da referência, e eventuais blocos consecutivos.

CC não foi incluída no conjunto de treino/teste. O teste antes marcado como
xfail por ausência de salas passa a ser um teste normal. Passar na leitura
com recursos não certifica que as pendências institucionais foram resolvidas.

## Testes históricos

Contratos sintéticos que usavam pesos implícitos 1 agora declaram os seis
valores explicitamente. A regressão Toy de FO 26 continua verificando 26 sob
os seis pesos históricos explícitos. Não se trocou seu valor esperado pelo
novo resultado para esconder um erro.

## Resultados da validação concluída

Suíte completa: **314 aprovados**, sem xfail, em 83,47 s.
Evidência: `outputs/validacao_pesos_unificados_20260908/suite_aprovacao.xml`.
As execuções intermediárias com falhas de fixtures ficaram preservadas nos
XMLs anteriores da mesma pasta; todas foram resolvidas declarando os pesos
pretendidos pelos testes, sem relaxar a semântica das restrições.

| Instância | Inicial | Final | Violações duras | Iterações |
|---|---:|---:|---:|---:|
| ALG_20232 | 1635 | 1275 | 0 | 740 |
| ALG_20241 | 400 | 125 | 0 | 740 |
| VIX_20232 | 565 | 135 | 0 | 740 |
| VIX_20241 | 235 | 35 | 0 | 740 |
| Toy_UFES | 350 | 35 | 0 | 740 |

Todas usam semente 42. Os dez estados (antes/depois de cinco execuções)
foram restaurados e reavaliados integralmente, conferindo factibilidade,
FO e cada um dos seis componentes brutos e ponderados. Os cinco perfis
correspondem ao SHA-256
`239a6a0082b4ba65b7b6233841b28c4eeb9ae3db9f3ad269434e2c810d8490b6`.

Resultados, mudanças nas grades e tempos:
`outputs/validacao_pesos_unificados_20260908/resultados_conferidos.json`.
Na Toy, 12 aulas mudaram; custos de janelas 100→0, horário 50→35 e
compactação 200→0; demais componentes permaneceram zero.

O irace `-Check -Iters 2` concluiu três avaliações com sucesso usando o
perfil congelado, em
`outputs/tuning/irace/alns_proposto/check_20260908_162527_5904497`.
O R emitiu avisos de locale `C.UTF-8` no ambiente de execução, sem impedir
a conclusão. Não foi iniciada campanha completa de sintonia nesta atualização.
