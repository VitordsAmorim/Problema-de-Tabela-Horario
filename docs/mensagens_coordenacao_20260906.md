# Mensagens para as coordenações: dados pendentes de duas instâncias

> Redigidas em 2026-09-06 para os dois itens do `PENDENCIAS.md` que dependem de resposta de
> terceiros. **Autoria e orientação preenchidas em 2026-09-06** a partir da folha de aprovação
> da dissertação. Restam três lacunas, todas de informação que o repositório não contém:
> o destinatário (`[nome / coordenação]`), o nome oficial do curso do noturno de Alegre
> (`[curso]`, que a instância não registra: ela traz só os códigos das disciplinas) e o
> contato de retorno, deixado como `[e-mail institucional / telefone]` de propósito, porque
> mensagem a coordenação convém sair de endereço institucional. **Preencher as três e enviar.** Enquanto não
> forem enviadas, as duas instâncias seguem fora do experimento, e o conjunto de avaliação
> continua com duas instâncias, que é a limitação declarada no artigo.
>
> As duas mensagens foram escritas para serem respondidas por quem não conhece o trabalho:
> cada pergunta diz o que se pretende fazer com a resposta e o que acontece sem ela. Perguntas
> abertas sem contexto tendem a voltar sem resposta ou com resposta genérica.

---

## 1. Campus Alegre: instância `ALG_20261`

**Assunto sugerido:** Confirmação de três dados da grade do noturno, 2026/1

Prezado(a) [nome / coordenação],

sou aluno do mestrado em Informática da UFES e desenvolvo, sob orientação da Prof.ª Dr.ª Maria Claudia Boeres e coorientação do
Prof. Dr. Edmar Hell Kampke, um
método automático de geração de tabelas-horário. O trabalho usa grades reais da universidade
como casos de teste, e uma delas é a do noturno de [curso], semestre 2026/1.

Ao montar essa grade encontrei três pontos que não consigo confirmar a partir dos documentos
que tenho, e que mudam o resultado. Se puder confirmar, mesmo que de forma breve, ajuda muito.

1. **O noturno tem dois horários de aula por dia?** É o que os dados indicam, mas com dois
   horários por dia três currículos ocupam 100% do turno, sem nenhuma folga. Isso é possível na
   prática, ou existe um terceiro horário que não aparece na minha fonte?

2. **A disciplina `REDESCOMP` tem 40 alunos matriculados?** Pergunto porque, com 40, ela não
   cabe no `lab2`, que tem 30 lugares. Se o número real for menor ou igual a 30, a alocação
   muda.

3. **As aulas fixas de `PROG1MAT` estão em horários imutáveis?** Elas aparecem em dois
   horários fixos na grade, e preciso saber se são realmente inegociáveis, por exemplo por
   compartilhamento com outro curso, ou se poderiam ser reposicionadas.

Sem essas três confirmações a grade fica com uma inconsistência que impede usá-la como caso de
teste, e ela sai do conjunto de instâncias do trabalho.

Fico à disposição para explicar melhor qualquer ponto, e posso enviar a grade como a montei,
se ajudar a conferir.

Atenciosamente,
Vitor dos Santos Amorim
Programa de Pós-Graduação em Informática, UFES
[e-mail institucional / telefone]

---

## 2. Departamento de Informática: instância `VIX_20262`

**Assunto sugerido:** Salas e laboratórios da oferta de Ciência da Computação, 2026/2

Prezado(a) [nome / coordenação],

sou aluno do mestrado em Informática da UFES e desenvolvo, sob orientação da Prof.ª Dr.ª Maria Claudia Boeres e coorientação do
Prof. Dr. Edmar Hell Kampke, um
método automático de geração de tabelas-horário. Estou montando um caso de teste com a oferta
de Ciência da Computação de 2026/2, a partir da planilha de alocação e do relatório de oferta
do departamento emitido em 23/07/2026.

As duas fontes coincidem no horário de todas as 33 turmas do departamento, o que é um bom
sinal, e a grade que vocês praticam é uma solução válida do modelo que montei. **Falta um dado
que nenhuma das duas fontes traz, e sem ele o caso de teste não fica utilizável.**

### O que bloqueia

1. **Quais salas e laboratórios ficam disponíveis para o curso, com código (prédio e número) e
   capacidade?** A planilha traz `CT? - Sala ?` em todas as células e o relatório não tem
   coluna de sala. Sem a lista, o modelo não tem onde alocar as aulas.

2. **Essas salas são de uso exclusivo do departamento ou compartilhadas com outros
   departamentos do CT?** A resposta muda se o modelo pode assumir a sala sempre livre ou não.

3. **Quais disciplinas precisam de laboratório de informática?** Nenhuma fonte distingue sala
   comum de laboratório, então hoje as 38 estão marcadas como sala comum. As candidatas
   naturais seriam Programação I e II, POO, Estruturas de Dados, Técnicas de Busca e
   Ordenação, Banco de Dados I, Redes, Computação Gráfica, Mobile, Introdução à Ciência de
   Dados e Sistemas Orientados a Eventos, mas prefiro confirmar em vez de supor.

### O que ajudaria, quando houver oportunidade

4. **Três disciplinas de outros departamentos** aparecem na grade sem professor e sem número
   de vagas no relatório: `MAT15931` turma 02 (Cálculo 2), `MAT15932` turma 05 (Álgebra
   Linear) e `STA15932` turma 11 (Probabilidade). Tratei as três como horário fixo, por não
   serem controladas pelo departamento. **Os horários delas são de fato imutáveis?**

5. **Dois encontros de quatro horas começam às 8h**, `INF16159` Computação e Sociedade turma
   03 na sexta e `INF17421` Tópicos em Engenharia de Software turma 01 na quarta, enquanto o
   restante da grade segue blocos de duas horas a partir das 7h. Reposicionei os dois para
   9h às 13h, preservando dia e duração. **O início às 8h é intencional?**

6. **Três turmas constam do relatório mas não da planilha de alocação:** `INF16154` turma 03
   (Arquitetura e Organização de Computadores), `INF17407` turma 01 (Meta-heurísticas) e
   `INF17421` turma 01 (Tópicos em Engenharia de Software). **A planilha está desatualizada,
   ou essas turmas foram deliberadamente deixadas fora da grade sugerida?**

7. Ainda sobre a `INF16154` turma 03: ela está em terça e quinta, 7h às 9h, exatamente o mesmo
   horário da turma 05 de Álgebra Linear, que é a outra disciplina do terceiro período nesse
   horário. Nenhuma combinação de turmas do terceiro período acomoda as duas. **A que perfil
   de aluno essa turma se destina, alunos fora de fase que já cursaram Álgebra Linear?**

Os itens 1 a 3 são os que bloqueiam. Os demais posso tratar com as suposições que descrevi, se
não houver como confirmar, desde que fiquem declaradas no texto do trabalho.

Fico à disposição, e posso enviar a grade como a montei ou a planilha com as suposições
marcadas, se ajudar a conferir.

Atenciosamente,
Vitor dos Santos Amorim
Programa de Pós-Graduação em Informática, UFES
[e-mail institucional / telefone]

---

## Depois de receber as respostas

**`ALG_20261`:** corrigir a instância conforme as confirmações e reavaliar a decisão D6, que a
retirou do conjunto de teste por inviabilidade medida, com 1e12 em três sementes de 20 minutos.
Se a inviabilidade vier de um dos três pontos acima, ela volta ao conjunto.

**`VIX_20262`:** preencher `SALAS_UFES` e `LABS_UFES` em
`scripts/gerar_instancia_cc_20262.py`, mais `DISCIPLINAS_LABORATORIO`, e regerar. O
`scripts/validar_instancia_cc_20262.py` confirma se a grade praticada continua sendo solução
viável. O teste `test_parse_instancia[VIX_20262.txt]` está marcado como `xfail` e deve voltar a
passar, então a suíte acusa sozinha quando o dado chegar.
