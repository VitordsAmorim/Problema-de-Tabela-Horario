import fs from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';
const root = new URL('../', import.meta.url);
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(
  fileURLToPath(new URL('docs/parametros_espaco_busca_alns_proposto_20260910.xlsx', root))));
wb.recalculate();
console.log((await wb.inspect({ kind: 'sheet', include: 'id,name' })).ndjson);
for (const [i, sheet] of ['Ficha tecnica', 'O que cada um faz', 'Contagem', 'Protocolo'].entries()) {
  const preview = await wb.render({ sheetName: sheet, autoCrop: 'all', scale: 1, format: 'png' });
  await fs.writeFile(new URL(`outputs/validacao_irace_740_20260910/planilha_${i}.png`, root),
    new Uint8Array(await preview.arrayBuffer()));
}
console.log(JSON.stringify(wb.worksheets.getItem('Ficha tecnica').getRange('I5:I14').values));
