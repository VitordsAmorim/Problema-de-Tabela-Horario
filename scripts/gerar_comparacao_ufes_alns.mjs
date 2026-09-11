import fs from "node:fs/promises";
import { createRequire } from "node:module";
import path from "node:path";
import { pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);
const artifactEntry = require.resolve("@oai/artifact-tool");
const { SpreadsheetFile, Workbook } = await import(pathToFileURL(artifactEntry).href);

const [payloadPath, outputPath, previewDir] = process.argv.slice(2);
if (!payloadPath || !outputPath) {
  throw new Error("Uso: gerar_comparacao_ufes_alns.mjs payload.json saida.xlsx previews/");
}
const report = JSON.parse(await fs.readFile(payloadPath, "utf8"));
await fs.mkdir(path.dirname(outputPath), { recursive: true });
if (previewDir) await fs.mkdir(previewDir, { recursive: true });

const wb = Workbook.create();
const font = "Arial";
const colors = {
  navy: "#17365D",
  blue: "#D9EAF7",
  blueStrong: "#5B9BD5",
  green: "#E2F0D9",
  greenStrong: "#70AD47",
  amber: "#FFF2CC",
  red: "#FCE4D6",
  gray: "#E7E6E6",
  line: "#B4C6E7",
  text: "#1F2937",
  white: "#FFFFFF",
};

function colName(index) {
  let value = index + 1;
  let result = "";
  while (value > 0) {
    value -= 1;
    result = String.fromCharCode(65 + (value % 26)) + result;
    value = Math.floor(value / 26);
  }
  return result;
}

function title(sheet, text, lastCol) {
  sheet.showGridLines = false;
  sheet.getRange(`A1:${colName(lastCol)}1`).format.rowHeight = 8;
  sheet.getRange("A2").values = [[text]];
  sheet.getRange("A2").format.font = { name: font, size: 14, bold: true, color: colors.navy };
  sheet.getRange(`A3:${colName(lastCol)}3`).format.borders = {
    bottom: { style: "thin", color: colors.line },
  };
}

function header(range) {
  range.format.fill = colors.navy;
  range.format.font = { name: font, size: 10, bold: true, color: colors.white };
  range.format.horizontalAlignment = "center";
  range.format.verticalAlignment = "center";
  range.format.wrapText = true;
  range.format.borders = {
    insideVertical: { style: "thin", color: colors.white },
    bottom: { style: "medium", color: colors.navy },
  };
}

function bodyFormat(range) {
  range.format.font = { name: font, size: 10, color: colors.text };
  range.format.verticalAlignment = "center";
}

function addFlatTable(sheet, startRow, headers, rows, tableName) {
  const endCol = colName(headers.length - 1);
  sheet.getRange(`A${startRow}:${endCol}${startRow}`).values = [headers];
  header(sheet.getRange(`A${startRow}:${endCol}${startRow}`));
  if (rows.length) {
    sheet.getRange(`A${startRow + 1}`).write(rows);
    bodyFormat(sheet.getRange(`A${startRow + 1}:${endCol}${startRow + rows.length}`));
    sheet.tables.add(
      `A${startRow}:${endCol}${startRow + rows.length}`,
      true,
      tableName,
    ).style = "TableStyleMedium2";
  }
  return startRow + rows.length;
}

// Resumo
const summary = wb.worksheets.add("Resumo");
title(summary, "Comparação da grade UFES com a solução ALNS", 8);
summary.getRange("A5:B5").values = [["Indicador", "Valor"]];
header(summary.getRange("A5:B5"));
summary.getRange("A6:A13").values = [
  ["FO UFES projetada"],
  ["FO ALNS"],
  ["Redução absoluta"],
  ["Redução percentual"],
  ["UFES factível"],
  ["ALNS factível"],
  ["Aulas UFES / total"],
  ["Aulas ALNS / total"],
];
summary.getRange("B6:B9").formulas = [
  ["='Componentes FO'!D11"],
  ["='Componentes FO'!F11"],
  ["=B6-B7"],
  ["=IF(B6=0,\"\",B8/B6)"],
];
summary.getRange("B10:B13").values = [
  [report.resumo.hard_ufes ? "SIM" : "NÃO"],
  [report.resumo.hard_alns ? "SIM" : "NÃO"],
  [`${report.resumo.aulas_ufes} / ${report.avaliacao_ufes.stats.total_aulas}`],
  [`${report.resumo.aulas_alns} / ${report.avaliacao_alns.stats.total_aulas}`],
];
bodyFormat(summary.getRange("A6:B13"));
summary.getRange("B6:B8").format.numberFormat = "0";
summary.getRange("B9").format.numberFormat = "0.0%";
summary.getRange("A6:B13").format.borders = {
  bottom: { style: "thin", color: colors.gray },
};
summary.getRange("A15:H15").values = [["Leitura principal", "", "", "", "", "", "", ""]];
summary.getRange("A15:H15").format.fill = colors.blue;
summary.getRange("A15").format.font = { name: font, size: 10, bold: true, color: colors.navy };
summary.getRange("A16").values = [[
  "A FO menor é melhor. A comparação usa exatamente os mesmos seis componentes, pesos e validador. " +
  "A referência UFES é projetada na malha de 2 horas. Como suas salas reais não estão no CSV, " +
  "foi construída uma atribuição factível com estabilidade de sala igual a zero; isso favorece a referência.",
]];
summary.getRange("A16").format.wrapText = true;
summary.getRange("A16").format.verticalAlignment = "top";
summary.getRange("A16").format.font = { name: font, size: 10, color: colors.text };
summary.getRange("A16").format.rowHeight = 72;
summary.getRange("A:A").format.columnWidth = 80;
summary.getRange("B:B").format.columnWidth = 18;
summary.getRange("C:H").format.columnWidth = 14;

// Componentes
const components = wb.worksheets.add("Componentes FO");
title(components, "Decomposição da função objetivo", 10);
const componentHeaders = [
  "Componente", "Peso", "Penalidade UFES", "Custo UFES",
  "Penalidade ALNS", "Custo ALNS", "Δ custo (ALNS−UFES)", "Melhor",
];
components.getRange("A4:H4").values = [componentHeaders];
header(components.getRange("A4:H4"));
components.getRange("A5").write(report.componentes.map((item) => [
  item.nome, item.peso, item.penalidade_ufes, null,
  item.penalidade_alns, null, null, null,
]));
for (let row = 5; row <= 10; row += 1) {
  components.getRange(`D${row}`).formulas = [[`=B${row}*C${row}`]];
  components.getRange(`F${row}`).formulas = [[`=B${row}*E${row}`]];
  components.getRange(`G${row}`).formulas = [[`=F${row}-D${row}`]];
  components.getRange(`H${row}`).formulas = [[
    `=IF(D${row}=F${row},\"Empate\",IF(D${row}<F${row},\"UFES\",\"ALNS\"))`,
  ]];
}
components.getRange("A11:H11").values = [["TOTAL", null, null, null, null, null, null, null]];
components.getRange("D11").formulas = [["=SUM(D5:D10)"]];
components.getRange("F11").formulas = [["=SUM(F5:F10)"]];
components.getRange("G11").formulas = [["=F11-D11"]];
components.getRange("A11:H11").format.fill = colors.gray;
components.getRange("A11:H11").format.font = { name: font, size: 10, bold: true, color: colors.text };
bodyFormat(components.getRange("A5:H10"));
components.getRange("B5:G11").format.numberFormat = "0";
components.getRange("G5:G10").conditionalFormats.add("cellIs", {
  operator: "lessThan",
  formula: 0,
  format: { fill: colors.green, font: { color: "#375623" } },
});
components.getRange("G5:G10").conditionalFormats.add("cellIs", {
  operator: "greaterThan",
  formula: 0,
  format: { fill: colors.red, font: { color: "#9C0006" } },
});
components.freezePanes.freezeRows(4);
components.getRange("A:A").format.columnWidth = 30;
components.getRange("B:G").format.columnWidth = 18;
components.getRange("H:H").format.columnWidth = 12;
const chart = components.charts.add("bar", [
  components.getRange("A4:A10"),
  components.getRange("D4:D10"),
  components.getRange("F4:F10"),
]);
chart.title = "Custo ponderado por componente";
chart.titleTextStyle.typeface = font;
chart.titleTextStyle.fontSize = 12;
chart.legend = { position: "top", textStyle: { typeface: font } };
chart.xAxis = { axisType: "textAxis", textStyle: { typeface: font, fontSize: 10 } };
chart.yAxis = {
  numberFormatCode: "0",
  numberFormatSourceLinked: false,
  textStyle: { typeface: font, fontSize: 10 },
};
chart.setPosition("J4", "R20");
if (chart.series.items.length >= 2) {
  chart.series.items[0].fill = colors.blueStrong;
  chart.series.items[1].fill = colors.greenStrong;
}

function penaltySheet(name, events, tableName) {
  const sheet = wb.worksheets.add(name);
  title(sheet, `Ocorrências que compõem a FO — ${name.replace("Penalidades ", "")}`, 8);
  const rows = events.map((event) => [
    event.componente_nome,
    event.entidade,
    event.dia,
    event.horario,
    event.penalidade,
    event.peso,
    event.custo,
    event.motivo,
    event.contexto,
  ]);
  addFlatTable(
    sheet,
    5,
    ["Componente", "Entidade", "Dia", "Horário", "Penalidade", "Peso", "Custo", "Por quê", "Contexto"],
    rows,
    tableName,
  );
  sheet.freezePanes.freezeRows(5);
  sheet.getRange("A:A").format.columnWidth = 29;
  sheet.getRange("B:B").format.columnWidth = 28;
  sheet.getRange("C:D").format.columnWidth = 14;
  sheet.getRange("E:G").format.columnWidth = 12;
  sheet.getRange("H:H").format.columnWidth = 58;
  sheet.getRange("I:I").format.columnWidth = 58;
  if (rows.length) {
    sheet.getRange(`H6:I${5 + rows.length}`).format.wrapText = true;
    sheet.getRange(`E6:G${5 + rows.length}`).format.numberFormat = "0";
  }
  return sheet;
}

penaltySheet("Penalidades UFES", report.penalidades_ufes, "PenalidadesUfesTable");
penaltySheet("Penalidades ALNS", report.penalidades_alns, "PenalidadesAlnsTable");

// Comparação por curso
const courses = wb.worksheets.add("Comparação por curso");
title(courses, "Mudanças de horário e recurso por curso", 10);
const courseRows = report.comparacao_cursos.map((item) => [
  item.curso,
  item.disciplina,
  item.turma,
  item.horarios_ufes,
  item.horarios_alns,
  item.mudou_horario ? "SIM" : "NÃO",
  item.recursos_ufes,
  item.recursos_alns,
  item.mudou_recurso ? "SIM" : "NÃO",
  item.professores_alns,
]);
addFlatTable(
  courses,
  5,
  ["Curso", "Disciplina", "Turma", "Horários UFES", "Horários ALNS", "Mudou horário", "Recurso UFES*", "Recurso ALNS", "Mudou recurso", "Professor"],
  courseRows,
  "ComparacaoCursosTable",
);
courses.freezePanes.freezeRows(5);
courses.getRange("A:A").format.columnWidth = 25;
courses.getRange("B:B").format.columnWidth = 34;
courses.getRange("C:C").format.columnWidth = 12;
courses.getRange("D:E").format.columnWidth = 32;
courses.getRange("F:F").format.columnWidth = 15;
courses.getRange("G:H").format.columnWidth = 20;
courses.getRange("I:I").format.columnWidth = 15;
courses.getRange("J:J").format.columnWidth = 24;
courses.getRange(`F6:F${5 + courseRows.length}`).conditionalFormats.add("containsText", {
  text: "SIM", format: { fill: colors.amber, font: { bold: true } },
});

// Dados atômicos
const allocations = wb.worksheets.add("Alocações");
title(allocations, "Alocações atômicas reavaliadas", 13);
const allocationRows = report.alocacoes.map((item) => [
  item.origem, item.id_aula, item.curso, item.disciplina, item.turma, item.professor,
  item.alunos, item.curriculos, item.tipo, item.fixa ? "SIM" : "NÃO", item.dia,
  item.horario, item.recurso,
]);
addFlatTable(
  allocations,
  5,
  ["Origem", "ID aula", "Curso", "Disciplina", "Turma", "Professor", "Alunos", "Currículos", "Tipo", "Fixa", "Dia", "Horário", "Recurso"],
  allocationRows,
  "AlocacoesTable",
);
allocations.freezePanes.freezeRows(5);
allocations.getRange("A:A").format.columnWidth = 27;
allocations.getRange("B:C").format.columnWidth = 24;
allocations.getRange("D:D").format.columnWidth = 34;
allocations.getRange("E:E").format.columnWidth = 12;
allocations.getRange("F:F").format.columnWidth = 24;
allocations.getRange("G:G").format.columnWidth = 10;
allocations.getRange("H:H").format.columnWidth = 28;
allocations.getRange("I:M").format.columnWidth = 13;

function gradeSheet(name, grades, fill) {
  const sheet = wb.worksheets.add(name);
  title(sheet, `Representação visual — ${name.replace("Grade ", "")}`, 5);
  let row = 5;
  for (const grade of grades) {
    sheet.getRange(`A${row}:F${row}`).values = [[grade.curriculo, "", "", "", "", ""]];
    sheet.getRange(`A${row}:F${row}`).format.fill = fill;
    sheet.getRange(`A${row}:F${row}`).format.font = {
      name: font, size: 10, bold: true, color: colors.navy,
    };
    row += 1;
    sheet.getRange(`A${row}:F${row}`).values = [[
      "Horário", "Segunda", "Terça", "Quarta", "Quinta", "Sexta",
    ]];
    header(sheet.getRange(`A${row}:F${row}`));
    sheet.getRange(`A${row + 1}`).write(grade.matriz);
    bodyFormat(sheet.getRange(`A${row + 1}:F${row + 6}`));
    sheet.getRange(`A${row + 1}:F${row + 6}`).format.borders = {
      bottom: { style: "thin", color: colors.gray },
    };
    sheet.getRange(`B${row + 1}:F${row + 6}`).format.wrapText = true;
    sheet.getRange(`B${row + 1}:F${row + 6}`).format.fill = "#F8FBFE";
    sheet.getRange(`A${row + 1}:A${row + 6}`).format.fill = colors.gray;
    sheet.getRange(`A${row + 1}:F${row + 6}`).format.rowHeight = 52;
    row += 8;
  }
  sheet.getRange("A:A").format.columnWidth = 14;
  sheet.getRange("B:F").format.columnWidth = 33;
  sheet.freezePanes.freezeRows(4);
  return sheet;
}

gradeSheet("Grade UFES", report.grades_ufes, colors.blue);
gradeSheet("Grade ALNS", report.grades_alns, colors.green);

// Metodologia e rastreabilidade
const methods = wb.worksheets.add("Metodologia");
title(methods, "Metodologia, premissas e rastreabilidade", 4);
const meta = report.metadados;
const methodRows = [
  ["Instância", meta.instancia],
  ["SHA-256 da instância", meta.instancia_sha256],
  ["Referência UFES", meta.referencia],
  ["SHA-256 da referência", meta.referencia_sha256],
  ["Execução ALNS", meta.resultado_alns],
  ["SHA-256 da execução", meta.resultado_alns_sha256],
  ["Run ID ALNS", meta.run_id_alns],
  ["Seed ALNS", meta.seed_alns],
  ["PYTHONHASHSEED", meta.pythonhashseed ?? "não registrado"],
  ["Variante de janelas", meta.variante_janelas],
  ["Salas da referência", meta.observacao_salas],
  ["Projeção temporal", meta.observacao_projecao],
  ["Interpretação do Δ", "Δ custo = ALNS − UFES; valor negativo favorece o ALNS."],
  ["Critério de comparação", "Ambas as soluções são reavaliadas pelo avaliador canônico atual; FO menor é melhor."],
];
addFlatTable(methods, 5, ["Item", "Valor"], methodRows, "MetodologiaTable");
methods.getRange("A:A").format.columnWidth = 28;
methods.getRange("B:B").format.columnWidth = 110;
methods.getRange(`B6:B${5 + methodRows.length}`).format.wrapText = true;
methods.freezePanes.freezeRows(5);

// Recalcula, verifica os principais resultados e renderiza todas as abas.
wb.recalculate();
const expectedUfes = report.resumo.fo_ufes;
const expectedAlns = report.resumo.fo_alns;
const componentUfes = report.componentes.reduce((sum, item) => sum + item.custo_ufes, 0);
const componentAlns = report.componentes.reduce((sum, item) => sum + item.custo_alns, 0);
if (Math.abs(componentUfes - expectedUfes) > 1e-9 || Math.abs(componentAlns - expectedAlns) > 1e-9) {
  throw new Error("A decomposição da FO não fecha com os totais do avaliador.");
}
if (previewDir) {
const inspection = await wb.inspect({
  kind: "workbook,sheet,table",
  maxChars: 5000,
  tableMaxRows: 12,
  tableMaxCols: 10,
});
await fs.writeFile(path.join(previewDir, "inspecao_componentes.txt"), inspection.ndjson, "utf8");
}
const valuesToCheck = [
  ...components.getRange("D5:H11").values.flat(),
  ...summary.getRange("B6:B13").values.flat(),
];
const formulaErrors = valuesToCheck.filter(
  (value) => typeof value === "string" && /^#(REF!|DIV\/0!|VALUE!|NAME\?|N\/A)/.test(value),
);
if (formulaErrors.length) {
  throw new Error(`Erros de fórmula encontrados: ${formulaErrors.join(", ")}`);
}
if (previewDir) await fs.writeFile(
  path.join(previewDir, "inspecao_erros.txt"),
  "Nenhum erro de fórmula encontrado nos totais e indicadores verificados.\n",
  "utf8",
);

const previewRanges = {
  "Resumo": "A1:H18",
  "Componentes FO": "A1:R21",
  "Penalidades UFES": "A1:I40",
  "Penalidades ALNS": "A1:I40",
  "Comparação por curso": "A1:J35",
  "Alocações": "A1:M35",
  "Grade UFES": "A1:F35",
  "Grade ALNS": "A1:F35",
  "Metodologia": "A1:B20",
};
for (const sheet of previewDir ? wb.worksheets.items : []) {
  const preview = await wb.render({
    sheetName: sheet.name,
    range: previewRanges[sheet.name],
    scale: 1,
    format: "png",
  });
  const safeName = sheet.name.normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[^A-Za-z0-9_-]+/g, "_").toLowerCase();
  await fs.writeFile(
    path.join(previewDir, `${safeName}.png`),
    new Uint8Array(await preview.arrayBuffer()),
  );
}

const output = await SpreadsheetFile.exportXlsx(wb);
// FileBlob.save também grava um NDJSON completo; mantê-lo só em diagnóstico.
if (previewDir) await output.save(outputPath);
else await fs.writeFile(outputPath, output.data, { flag: "wx" });
process.exit(0);
