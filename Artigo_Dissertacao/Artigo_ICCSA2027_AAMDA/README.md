# Artigo para o ICCSA 2027 · AAMDA 2027

O destino de submissão é o **Workshop on Advancements in Applied Machine-learning and
Data Analytics (AAMDA 2027)**, da 27ª International Conference on Computational Science
and Its Applications. O prazo publicado pelo workshop é **23 de março de 2027**. A
conferência acontece de **22 a 25 de junho de 2027**, em Bali, Indonésia.
[Lista de workshops](https://ess.iccsa.org/workshops/) · [Datas do ICCSA](https://iccsa.org/important-dates)

## Regras de submissão do ICCSA

- **Extensão.** Artigo completo de workshop em formato LNCS com **12 a 18 páginas**.
  A categoria de artigo curto aceita **8 a 11 páginas** e se destina a resultados
  preliminares. A categoria do manuscrito ainda está em aberto.
  [Chamada](https://iccsa.org/call-for-papers)
- **Envio inicial.** Cadastrar o resumo no ESS, selecionar **AAMDA 2027**, vincular os
  coautores já cadastrados e validados no sistema e enviar o artigo em PDF na segunda
  etapa. A lista do workshop publica a data, sem informar a hora de fechamento.
  [Instruções do ICCSA](https://iccsa.org/instructions-for-authors) · [ESS](https://ess.iccsa.org/)
- **Originalidade.** O trabalho deve ser inédito e estar fora de avaliação simultânea em
  outro evento ou periódico. O ICCSA anuncia triagem por iThenticate e rejeição antes
  da revisão se o índice de plágio ou de IA superar 40%. A Springer exige responsabilidade
  humana e transparência no uso de IA, com verificação e declaração quando houver
  contribuição substantiva. [Instruções do ICCSA](https://iccsa.org/instructions-for-authors)
  · [Política editorial da Springer](https://www.springernature.com/gp/policies/book-publishing-policies)
- **Após aceite.** O calendário geral prevê notificação em **20 de abril** e prazo final
  em **3 de maio de 2027** para a versão definitiva, inscrição e pagamento. Entregar o
  PDF definitivo, os fontes reproduzíveis e o PDF da licença assinada. Pelo menos um
  autor deve se inscrever e apresentar o trabalho oralmente.
  [Datas](https://iccsa.org/important-dates) · [Instruções do ICCSA](https://iccsa.org/instructions-for-authors)

## Orientações da Springer para o manuscrito

- **LaTeX.** Usar a classe [`llncs.cls`](template_lncs/llncs.cls), com formatação do
  modelo. O [`samplepaper.tex`](template_lncs/samplepaper.tex) exemplifica um resumo
  de **150 a 250 palavras** e palavras-chave. A editora insere a paginação final e os
  cabeçalhos. Usar citações numéricas e DOIs quando disponíveis. O estilo BibTeX
  do exemplo é [`splncs04.bst`](template_lncs/splncs04.bst).
- **Figuras, tabelas e equações.** Manter tabelas e equações editáveis e sem cores.
  Preferir figuras vetoriais, com texto de pelo menos 6 pt e leitura em escala de cinza.
  Citar cada figura e tabela no texto, com legenda abaixo da figura e acima da tabela.
  Preparar texto alternativo para figuras e demais conteúdos não textuais. Os editores
  podem solicitar uma planilha de textos alternativos para a versão final.
- **Autoria e declarações.** Conferir nomes, ordem, afiliações e ORCID de todos. Indicar
  um único autor correspondente e informar seu e-mail. Incluir declaração de conflitos de
  interesse, inclusive quando ausentes, abaixo dos agradecimentos, se houver.
- **Versão final.** Entregar o PDF gerado dos mesmos fontes entregues, com os `.tex`,
  estilos, figuras e arquivos de referências (`.bib`/`.bbl`). O autor correspondente
  assina a licença à mão em nome de todos e revisa a prova editorial no prazo informado,
  normalmente de 72 horas.

[PDF de instruções fornecido](instrucoes_autores_springer.pdf) ·
[Página oficial da Springer LNCS](https://link.springer.com/series/558/information-for-authors-and-editors)

## Pontos para a escrita do trabalho

Antes de revisar o artigo, consultar o [estudo comparativo do ICCSA 2025](../../docs/referencias/comparacao_iccsa_2025.md).
O diagnóstico do estudo se refere à versão anterior. Na próxima coleta, conferir a
[procedência e a certificação dos resultados](../../docs/campanha_iccsa/05-artigo.md)
e substituir a previsão da seção 9 pelos resultados validados. Atualizar também o
resumo, a discussão e a conclusão. As tabelas históricas completas do ITC continuam
em [diagnóstico](../tabelas/itc_diagnostico_21.tex) e [comparação de chaves](../tabelas/itc_brkga_chaves_21.tex).

- O encaixe mais próximo no AAMDA é a análise de dados dos experimentos com
  tabelas-horário. Convém explicitar no resumo qual pergunta a análise responde e
  como os resultados se aplicam ao planejamento. Descrever ALNS e BRKGA como
  meta-heurísticas de otimização. [Temas do AAMDA](https://ess.iccsa.org/workshops/)
- Manter UFES e ITC-2007 CB-CTT/UD2 separados e identificar a finalidade de cada
  coleta. Para cada comparação, informar orçamento, máquina, instâncias, sementes,
  factibilidade, procedência da configuração e alcance dos diagnósticos e pilotos.
  [Plano das coletas ICCSA](../../docs/campanha_iccsa/README.md)
- Nas curvas de melhor FO factível ao longo do tempo, diferenciar os métodos com
  traços ou marcadores que sobrevivam à impressão em cinza. No texto alternativo,
  explicar o que a comparação mostra. Nas tabelas, manter legíveis a unidade, o
  orçamento e os denominadores.

## Arquivos locais

| Arquivo | Uso |
|---|---|
| [Rascunho em português (PDF)](build/rascunho_pt.pdf) · [Fonte principal](rascunho_pt.tex) | A seção 6 reúne os dados históricos a 180 s. A seção 7 apresenta o treino do ITC a 78 s e os estudos de tempo e resfriamento da UFES a 480 s. A seção 9 identifica a sintonia de duas chaves, a seleção do ITC, as 330 buscas reservadas e as análises ainda pendentes. |
| [Métodos](metodos_pt.tex) · [Resultados UFES](resultados_ufes_pt.tex) · [Resultados ITC](resultados_itc_pt.tex) | Seções incluídas pelo fonte principal. As tabelas e os comentários de procedência identificam os dados usados. |
| [Modelo em inglês](modelo_en.tex) | Estrutura LNCS com campos para o autor escrever. Substituir as marcações `\draftfield` e os campos de autoria, título e palavras-chave. |
| [Bibliografia de trabalho](referencias.bib) | O rascunho cita 18 artigos científicos. O catálogo de dados OptHub é identificado em nota de rodapé na seção 6.1. |

Para a versão em inglês, o autor escreve o texto a partir das fontes e dos resultados validados.
A [seção 2 das instruções da Springer](instrucoes_autores_springer.pdf) remete à
[política de IA para livros e anais](https://www.springernature.com/gp/policies/book-publishing-policies).
Houve assistência de IA na redação preliminar e na comparação dos resultados com a
literatura. Antes da submissão, os autores devem conferir as fontes, os números e a
interpretação e declarar a assistência efetivamente utilizada. A seção 2 não exige
uma nota sobre a revisão pendente do rascunho.
A compilação da versão de trabalho, a partir desta pasta, gera `build/rascunho_pt.pdf`.

```powershell
latexmk -pdf -interaction=nonstopmode -halt-on-error rascunho_pt.tex
```

`template_lncs/` guarda a extração integral do ZIP da Springer. O arquivo
[`samplepaper.pdf`](template_lncs/samplepaper.pdf) mostra o resultado do exemplo e
[`llncsdoc.pdf`](template_lncs/llncsdoc.pdf) documenta a classe LaTeX.
