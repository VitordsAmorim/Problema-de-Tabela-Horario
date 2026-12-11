# Entrega 4 · Avaliação oficial e resultados para o ICCSA

Esta etapa entrega resultados por instância e semente, melhores grades factíveis no prazo,
certificados de validação e tabelas rastreáveis para o artigo e a dissertação.
As configurações, os prazos, os contrastes e a análise devem estar congelados antes da coleta.

## Matriz da avaliação final

| Problema e métodos | Instâncias reservadas | Sementes por instância e método | Buscas | Prazo total por busca | Tempo nominal |
|---|---|---:|---:|---:|---:|
| UFES · ALNS reativo e BRKGA de uma chave | 2025/2, 2026/1 e 2026/2 em Alegre e Vitória | 10 | 120 | 480 s, sujeito à confirmação no piloto | 16 h |
| ITC · ALNS reativo e BRKGA de uma chave | `comp15`–`comp21` | 10 | 140 | 78 s | 3 h 02 min |
| ITC · BRKGA de duas chaves, adicional | As mesmas sete | 10 | 70 | 78 s | 1 h 31 min |
| **ITC completo** | **7** | **10** | **210** | **78 s** | **4 h 33 min** |

Com 480 s confirmados para a UFES, as duas coletas oficiais somam **330 buscas e
20 h 33 min nominais**. O cálculo exclui pilotos, sintonia, seleção, preparação externa,
certificação e gravação. No ITC, reutilizar as mesmas 70 execuções do BRKGA de uma chave
nos dois contrastes. Em cada problema, registrar dez sementes de busca inéditas,
distintas entre si e das etapas anteriores, e aplicar a mesma lista aos métodos.

## Avaliação prospectiva da UFES

Alegre 2025/2 integra as seis reservadas. A aprovação vale para o arquivo de SHA-256
`8337b2a44aa2a6bd5b22007090dc0dd7822446bac56a3a86c2a78a8fd426fa8f`.
O resultado de cada busca identifica a modalidade prospectiva e o hash aprovado.
Para Alegre 2025/2 registra também `independencia_historica = false`. Um plano que
exija independência histórica continua a recusar essa entrada. A auditoria confere
os bytes e a procedência dos usos anteriores nas cópias locais. Um uso adicional
encontrado na VIX exige conferência antes de preparar a avaliação.
[Aprovações e metadados conferidos](../../config/ufes/protocolo.toml).

Depois de examinar as 36 buscas de treino, gravar a decisão UFES em um JSON na pasta
de decisões da campanha em `outputs/`. O documento registra `tempo_total_s`,
`horizonte_resfriamento_iteracoes`, `sementes` (as dez finais, na ordem pareada)
e `justificativa`. Os campos `manifesto_piloto_sha256` e `resumo_pilotos_sha256`
contêm os hashes SHA-256 dos bytes de `manifesto.json` e `resumo_pilotos.json`
do piloto ICCSA na VIX. A decisão vale para os dois métodos. A fila confere a revisão,
a cobertura das seis instâncias, as três sementes, as elites e a API de uma chave.
Este fluxo conserva o horizonte de 4.757 iterações avaliado no treino.

Com as referências das seis reservadas medidas na VIX, a fila monta os dois planos.
Também se pode gerar cada plano sem executar buscas com
`python -m timetable.experiments.comparacao.cli final-ufes-iccsa --metodo METODO --nome NOME --entradas REFERENCIAS.json --decisao DECISAO.json --saida PLANO.json`.
O argumento `--entradas` recebe o dicionário por instância devolvido pela preparação
das referências. Cada plano preserva a ficha e o orçamento de origem da elite
(`r02_elite004` a 180 s no ALNS e `r02_elite002` a 600 s no BRKGA).
O prazo da nova comparação vem da decisão registrada após o piloto.
[Gerador e conferência dos planos](../../timetable/experiments/comparacao/avaliacao_ufes_iccsa.py).

## Identificação e ordem das buscas

O coordenador e o analisador distinguem o método e a representação declarada. As séries
são `alns`, `brkga_uma_chave` e `brkga_duas_chaves`. A comparação identifica cada
série nas médias e nas curvas e conserva a procedência de cada plano.
[Coordenador](../../timetable/experiments/comparacao/execucao_pareada.py) ·
[Analisador](../../timetable/experiments/comparacao/analise.py).

Para esta entrega, usar o **método e a representação** para identificar cada série nos
manifestos, pastas, fila, recibos, retomada, curvas e tabelas. Manter a leitura
dos registros existentes. Conferir em execução curta que os três planos produzem três
séries distintas, que a contagem por instância e semente é correta e que uma retomada
preserva todos os resultados e a ordem.

O acionamento previsto deve percorrer ambas as matrizes com um processo de busca por vez
e uma thread na VIX. Fixar antes a ordem por bloco instância–semente. Na UFES, cada
método começa cinco das dez sementes de cada instância. No ITC, distribuir as três
posições da ordem por representação e pelo ALNS, com três ou quatro ocorrências em
cada posição por instância. Guardar a ordem realizada. Medir no relógio total a
preparação, a construção creditada do ALNS e a busca, incluindo a formação da população
no BRKGA. Na UFES, usar as referências de fixações previstas no protocolo.

## Análise definida antes dos resultados

A fila certifica os resultados depois de cada matriz, fora do tempo de busca.
Cada tentativa concluída tem um recibo em `certificacao` no diretório do braço,
ligado ao manifesto e ao hash do registro de execução. No ITC, cada grade disponível
gera o TXT oficial e o log do validador. Na UFES, o avaliador confere a grade, as
fixações e as seis parcelas do custo. O recibo identifica as buscas sem solução.
Uma retomada confere os artefatos existentes antes de reaproveitar o certificado.

- O **contraste principal** em cada problema compara ALNS reativo e BRKGA de uma chave.
  O **contraste secundário ITC** compara uma e duas chaves depois das sintonias próprias.
  Condicionar a interpretação aos respectivos modelos, instâncias e prazos.
- Para medir **factibilidade**, contar quantas das dez buscas chegaram a uma grade factível no
  prazo. Registrar a ausência de incumbente, interrupções e falhas técnicas separadamente.
  Conferir a matriz completa antes de consolidar. Manter um registro por tentativa.
- Para medir **qualidade**, apresentar, por instância e configuração, média, mediana, desvio
  padrão amostral, melhor e pior FO entre as grades factíveis, indicando o denominador.
  Usar a melhor FO para comparação com o melhor resultado publicado nas mesmas condições.
  Apresentar a diferença em pontos quando a referência for zero. Validar a melhor grade
  de cada busca pelo avaliador canônico e, no ITC, conferir o TXT com o validador oficial
  nas quatro parcelas rígidas e nas quatro de custo.
- Na **comparação entre métodos**, resumir as sementes por instância e tratar a instância
   como unidade dos testes. Para o teste pareado, usar a média das dez FO factíveis de
   cada método em cada instância quando a matriz estiver integralmente factível. Há seis
   blocos UFES e sete ITC. As dez repetições estimam a variabilidade dentro de cada bloco.
   Relatar magnitudes por instância, acompanhadas da evolução da
  melhor FO factível no prazo. Nas matrizes integralmente factíveis, usar Wilcoxon pareado
  para dois métodos, quando aplicável, e Friedman para o conjunto ITC de três versões,
  com correção de Holm para os contrastes pareados da família. Com médias ausentes,
  apresentar factibilidade e qualidade condicional, indicando a cobertura disponível.
- Na **publicação**, vincular cada tabela aos registros por execução, à configuração, ao
  commit e aos hashes dos dados. Nas tabelas UFES, identificar o tipo de referência
  (Manual, ótimo certificado ou limite inferior) e na comparação ITC distinguir ótimo
  comprovado de melhor valor conhecido. Preservar a origem de cada grade e verificar os
  números nos dois documentos após a compilação.

[Protocolo de análise](../EXPERIMENTOS.md#inferência-e-referências) ·
[Próxima entrega · tabelas e manuscrito](05-artigo.md)
