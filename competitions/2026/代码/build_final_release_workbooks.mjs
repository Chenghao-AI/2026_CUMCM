import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const yearDir = path.resolve(process.argv[2]);
const releaseDir = path.resolve(process.argv[3]);
const sourceDir = path.join(yearDir, "result");

const outputPositions = Array.from({ length: 21 }, (_, i) => i / 10);

async function importWorkbook(filePath) {
  return SpreadsheetFile.importXlsx(await FileBlob.load(filePath));
}

function rounded4(value) {
  if (value === null || value === undefined || value === "") return null;
  if (typeof value !== "number" || !Number.isFinite(value)) return value;
  return Math.round((value + Number.EPSILON) * 10000) / 10000;
}

function formatSheet(sheet, rowCount, columnCount, timeFormat = "0") {
  const used = sheet.getRangeByIndexes(0, 0, rowCount, columnCount);
  used.format.font = { name: "SimSun", size: 10 };
  used.format.horizontalAlignment = "center";
  used.format.verticalAlignment = "center";
  used.format.rowHeight = 14.1;
  sheet.getRangeByIndexes(0, 0, rowCount, 1).format.columnWidth = 19.625;
  if (columnCount > 1) {
    sheet.getRangeByIndexes(0, 1, rowCount, columnCount - 1).format.columnWidth = 13;
    sheet.getRangeByIndexes(0, 1, rowCount, 1).format.columnWidth = 9.625;
  }
  if (rowCount > 1) {
    sheet.getRangeByIndexes(1, 0, rowCount - 1, 1).format.numberFormat = timeFormat;
    sheet.getRangeByIndexes(1, 1, rowCount - 1, columnCount - 1).format.numberFormat = "0.0000";
  }
}

function writeRows(sheet, rows, chunkSize = 800) {
  for (let start = 0; start < rows.length; start += chunkSize) {
    const chunk = rows.slice(start, start + chunkSize);
    sheet.getRangeByIndexes(start, 0, chunk.length, chunk[0].length).values = chunk;
  }
}

async function buildTwoSheetResult(sourceName, outputName, finalTime) {
  const source = await importWorkbook(path.join(sourceDir, sourceName));
  const workbook = Workbook.create();
  for (let index = 0; index < 2; index += 1) {
    const sourceSheet = source.worksheets.getItemAt(index);
    const sourceRows = sourceSheet
      .getRangeByIndexes(0, 0, finalTime + 2, 22)
      .values;
    const dataRows = sourceRows.slice(1)
      .filter((row) => Number(row[0]) >= 1 && Number(row[0]) <= finalTime)
      .map((row) => [Math.round(Number(row[0])), ...row.slice(1, 22).map(rounded4)]);
    if (dataRows.length !== finalTime) {
      throw new Error(`${sourceName}/${sourceSheet.name}: expected ${finalTime} one-second rows, got ${dataRows.length}`);
    }
    const sheet = workbook.worksheets.add(sourceSheet.name);
    writeRows(sheet, [["时间\\到药材中心的距离", ...outputPositions], ...dataRows]);
    formatSheet(sheet, dataRows.length + 1, 22, "0");
  }
  const output = await SpreadsheetFile.exportXlsx(workbook);
  await output.save(path.join(releaseDir, outputName));
}

async function buildQ3() {
  const source = await importWorkbook(path.join(sourceDir, "result3.xlsx"));
  const sourceSheet = source.worksheets.getItemAt(0);
  const sourceRows = sourceSheet.getRangeByIndexes(0, 0, 3433, 22).values;
  const dataRows = sourceRows.slice(1)
    .filter((row) => Number(row[0]) >= 60)
    .map((row) => [rounded4(Number(row[0])), ...row.slice(1, 22).map(rounded4)]);
  const workbook = Workbook.create();
  const sheet = workbook.worksheets.add("Sheet1");
  writeRows(sheet, [["时间\\到药材中心的距离", ...outputPositions], ...dataRows]);
  formatSheet(sheet, dataRows.length + 1, 22, "0.####");
  const output = await SpreadsheetFile.exportXlsx(workbook);
  await output.save(path.join(releaseDir, "result3.xlsx"));
}

async function buildQ4() {
  const source = await importWorkbook(path.join(sourceDir, "result4.xlsx"));
  const sourceSheet = source.worksheets.getItemAt(0);
  const sourceRows = sourceSheet.getRangeByIndexes(0, 0, 3051, 24).values;
  const dataRows = sourceRows.slice(1)
    .filter((row) => Number(row[0]) >= 60)
    .map((row) => [
      Math.round(Number(row[0])),
      ...row.slice(1, 21).map(rounded4),
      rounded4(row[23]),
    ]);
  const workbook = Workbook.create();
  const sheet = workbook.worksheets.add("Sheet1");
  const headers = ["时间\\到药材中心的距离", ...outputPositions.slice(0, 20), "药材表面"];
  writeRows(sheet, [headers, ...dataRows]);
  formatSheet(sheet, dataRows.length + 1, 22, "0");
  const output = await SpreadsheetFile.exportXlsx(workbook);
  await output.save(path.join(releaseDir, "result4.xlsx"));
}

await fs.mkdir(releaseDir, { recursive: true });
await buildTwoSheetResult("result1.xlsx", "result1.xlsx", 1800);
await buildTwoSheetResult("result2.xlsx", "result2.xlsx", 10800);
await buildQ3();
await buildQ4();
