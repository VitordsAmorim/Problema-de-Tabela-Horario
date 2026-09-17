# VIX_20262

Pacote de procedência da instância conjunta de Ciência da Computação e
Engenharia de Computação da UFES para 2026/2.

## Artefatos principais

- Instância: `data/instances/ufes/VIX_20262.txt`.
- Grade institucional projetada: `referencia_ufes.csv`.
- Fontes originais preservadas: planilhas de CC, EC e optativas, mais os
  relatórios de INF, HID, ELE, EPR, STA, FIS e MAT.
- Extrações congeladas: `dados_derivados/oferta_di_20262.json` e
  `dados_derivados/oferta_externa_20262.json`.

Os originais foram recuperados dos links institucionais e revalidados em
15/09/2026. Os sete PDFs baixados nessa data são idênticos, por SHA-256, às
cópias obtidas em 08/09/2026. As planilhas de CC e EC exportadas novamente
também têm o mesmo conteúdo de células das cópias já preservadas.

Há duas ressalvas de procedência:

- o PDF de Informática disponível no link foi emitido em 21/08/2026, enquanto
  `oferta_di_20262.json` registra o relatório emitido em 23/07/2026. Por isso,
  o JSON permanece congelado como fonte efetivamente usada para construir a
  instância; o gerador não o substitui automaticamente pelo PDF recuperado;
- a planilha cujo documento se chama `Optativas - 2026_2` conserva internamente
  a aba `Todas Optativas 20242`. Ela é arquivada como recebida e deve ser
  conferida antes de ser usada como evidência específica de 2026/2.

Links, nomes locais, tamanhos e hashes constam em `manifesto_fontes.json`.

## Decisões vigentes

- `alunos` usa a coluna **Ofertadas**.
- Ofertas compartilhadas por CC e EC são eventos únicos, com vagas somadas.
- Indicação explícita `Sala/Lab` torna toda a turma laboratorial.
- As salas e os laboratórios estão disponíveis em todos os períodos.
- Por orientação de professores da UFES, `Sala104`, `Sala108`, `Sala201`,
  `Sala204`, `Sala207` e `Sala208` têm capacidade 55 nas instâncias VIX novas;
  anteriormente estavam cadastradas com 50.
- O solver escolhe a sala, inclusive para ofertas externas.
- Horário e professor das ofertas externas são fixos.
- Indisponibilidades docentes não integram esta instância.
- Encontros internos 08h–12h são projetados como 09h–13h na referência.

O pacote permanece fora da campanha vigente até as confirmações institucionais.
Detalhes, perfis sintéticos e comparação com ALNS estão no
[guia de dados](../../../../docs/DADOS_E_REFERENCIAS.md).
Consultar também o [índice dos pacotes](../../README.md).
