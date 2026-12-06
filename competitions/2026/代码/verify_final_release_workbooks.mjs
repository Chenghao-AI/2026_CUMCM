import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const releaseDir = path.resolve(process.argv[2]);
const qaDir = path.resolve(process.argv[3]);
await fs.mkdir(qaDir, { recursive: true });

const specs = {
  "result1.xlsx": { sheets: ["温度", "水分浓度"], rows: 1801, cols: 22, firstTime: 1, lastTime: 1800 },
  "result2.xlsx": { sheets: ["温度", "水分浓度"], rows: 10801, cols: 22, firstTime: 1, lastTime: 10800 },
  "result3.xlsx": { sheets: ["Sheet1"], rows: 3432, cols: 22, firstTime: 60, lastTime: 205836.636 },
  "result4.xlsx": { sheets: ["Sheet1"], rows: 3050, cols: 22, firstTime: 60, lastTime: 182940 },
};

const report = [];
for (const [fileName, spec] of Object.entries(specs)) {
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path.join(releaseDir, fileName)));
  const names = workbook.worksheets.items.map((sheet) => sheet.name);
  if (JSON.stringify(names) !== JSON.stringify(spec.sheets)) {
    throw new Error(`${fileName}: sheet names ${JSON.stringify(names)} do not match ${JSON.stringify(spec.sheets)}`);
  }
  for (const sheetName of spec.sheets) {
    const sheet = workbook.worksheets.getItem(sheetName);
    const used = sheet.getUsedRange(true);
    const values = used.values;
    if (values.length !== spec.rows || values[0].length !== spec.cols) {
      throw new Error(`${fileName}/${sheetName}: ${values.length}x${values[0].length}, expected ${spec.rows}x${spec.cols}`);
    }
    if (values[0][0] !== "时间\\到药材中心的距离" || values[0][1] !== 0) {
      throw new Error(`${fileName}/${sheetName}: invalid template header`);
    }
    if (Number(values[1][0]) !== spec.firstTime || Math.abs(Number(values.at(-1)[0]) - spec.lastTime) > 5e-4) {
      throw new Error(`${fileName}/${sheetName}: invalid time range`);
    }
    let nonFourDecimal = 0;
    for (const row of values.slice(1)) {
      for (const value of row.slice(1)) {
        if (typeof value === "number" && Number.isFinite(value) && Math.abs(value * 10000 - Math.round(value * 10000)) > 1e-7) {
          nonFourDecimal += 1;
        }
      }
    }
    if (nonFourDecimal !== 0) throw new Error(`${fileName}/${sheetName}: ${nonFourDecimal} values exceed four decimals`);

    const topRange = `${sheetName}!A1:V12`;
    const tailStart = Math.max(2, spec.rows - 10);
    const tailRange = `${sheetName}!A${tailStart}:V${spec.rows}`;
    const top = await workbook.inspect({ kind: "table", range: topRange, include: "values,formulas", tableMaxRows: 12, tableMaxCols: 22 });
    const tail = await workbook.inspect({ kind: "table", range: tailRange, include: "values,formulas", tableMaxRows: 12, tableMaxCols: 22 });
    const errors = await workbook.inspect({
      kind: "match",
      searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
      options: { useRegex: true, maxResults: 100 },
      summary: `${fileName}/${sheetName} formula error scan`,
    });
    await fs.writeFile(path.join(qaDir, `${fileName}-${sheetName}-inspect.ndjson`), `${top.ndjson}\n${tail.ndjson}\n${errors.ndjson}\n`, "utf8");

    const topImage = await workbook.render({ sheetName, range: "A1:V18", scale: 1.4, format: "png" });
    await fs.writeFile(path.join(qaDir, `${fileName}-${sheetName}-top.png`), new Uint8Array(await topImage.arrayBuffer()));
    const tailImage = await workbook.render({ sheetName, range: `A${tailStart}:V${spec.rows}`, scale: 1.4, format: "png" });
    await fs.writeFile(path.join(qaDir, `${fileName}-${sheetName}-tail.png`), new Uint8Array(await tailImage.arrayBuffer()));

    report.push({
      file: fileName,
      sheet: sheetName,
      rows: values.length,
      columns: values[0].length,
      first_time_s: values[1][0],
      last_time_s: values.at(-1)[0],
      formula_error_matches:
        errors.ndjson.includes('"matches":[]') ||
        errors.ndjson.includes('Cell search matched 0 entries.')
          ? 0
          : null,
      values_exceeding_four_decimals: nonFourDecimal,
    });
  }
}

await fs.writeFile(path.join(qaDir, "verification-summary.json"), JSON.stringify({ status: "passed", rows: report }, null, 2), "utf8");
console.log(JSON.stringify({ status: "passed", rows: report }, null, 2));
