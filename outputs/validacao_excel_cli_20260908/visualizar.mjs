import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';
const base = 'C:/Users/Vitor/AppData/Local/Temp/pytest-of-Vitor/pytest-24/test_cli_excel_final_unico0/excel/toy_UFES.xlsx';
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(base));
for (const [sheetName, range, name] of [
  ['Salas', 'A1:F16', 'salas'], ['Curriculos', 'A1:F16', 'curriculos'],
  ['Professores', 'A1:F16', 'professores'], ['Análise FO', 'A1:E12', 'fo'],
]) {
  const blob = await wb.render({sheetName, range, scale: 1.5});
  await fs.writeFile(new URL(`./${name}.png`, import.meta.url), new Uint8Array(await blob.arrayBuffer()));
}
