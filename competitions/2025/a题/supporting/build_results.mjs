import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const project = path.resolve(process.argv[2] || ".");
const mode = process.argv[3] || "preview";
const inputs = ["result1.xlsx", "result2.xlsx", "result3.xlsx"];
const previewDir = path.join(project, "tmp", "spreadsheet-previews");
const outputDir = path.join(project, "supporting", "results");
await fs.mkdir(previewDir, { recursive: true });

const finalData = mode === "build"
  ? JSON.parse(await fs.readFile(path.join(project, "experiments", "results", "EXP202-final-solutions.json"), "utf8"))
  : null;

function planRow(p, includeUav, includeBomb, includeMissile, bombNo) {
  const row = [];
  if (includeUav) row.push(p.uav);
  row.push(p.heading_deg, p.speed);
  if (includeBomb) row.push(bombNo);
  row.push(...p.release_position, ...p.detonation_position, p.individual_duration);
  if (includeMissile) row.push(p.missile);
  return row;
}

for (let index = 0; index < inputs.length; index++) {
  const name = inputs[index];
  const sourcePath = mode === "verify"
    ? path.join(outputDir, name)
    : path.join(project, "input", "附件", name);
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(sourcePath));
  const sheet = workbook.worksheets.getItemAt(0);
  const used = sheet.getUsedRange();
  const summary = await workbook.inspect({
    kind: "sheet,table,computedStyle", sheetId: sheet.name, range: used.address,
    include: "values,formulas", maxChars: 5000, tableMaxRows: 20, tableMaxCols: 14,
  });
  console.log(`--- ${name} ---\n${summary.ndjson}`);

  if (mode === "build") {
    let plans;
    if (index === 0) plans = finalData.Q3.M1.plans;
    if (index === 1) plans = finalData.Q4.M1.plans;
    if (index === 2) plans = ["M1", "M2", "M3"].flatMap(m => finalData.Q5[m].plans);

    if (index === 0) {
      sheet.getRange("A2:J4").values = plans.map((p, i) => planRow(p, false, true, false, i + 1));
      sheet.getRange("A2:B4").format.numberFormat = "0.000000";
      sheet.getRange("D2:J4").format.numberFormat = "0.000000";
    } else if (index === 1) {
      sheet.getRange("A2:J4").values = plans.map(p => planRow(p, true, false, false, 1));
      sheet.getRange("B2:J4").format.numberFormat = "0.000000";
    } else {
      const uavOrder = ["FY1", "FY2", "FY3", "FY4", "FY5"];
      const rows = [];
      for (const uav of uavOrder) {
        const own = plans.filter(p => p.uav === uav);
        for (let k = 0; k < 3; k++) {
          if (k < own.length) rows.push(planRow(own[k], true, true, true, k + 1));
          else rows.push([uav, null, null, k + 1, null, null, null, null, null, null, null, null]);
        }
      }
      sheet.getRange("A2:L16").values = rows;
      sheet.getRange("B2:C16").format.numberFormat = "0.000000";
      sheet.getRange("E2:K16").format.numberFormat = "0.000000";
    }

    const errors = await workbook.inspect({
      kind: "match", searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
      options: { useRegex: true, maxResults: 100 }, summary: `formula error scan ${name}`,
    });
    console.log(errors.ndjson);
    await fs.mkdir(outputDir, { recursive: true });
    const exported = await SpreadsheetFile.exportXlsx(workbook);
    await exported.save(path.join(outputDir, name));
  }

  const rendered = await workbook.render({ sheetName: sheet.name, autoCrop: "all", scale: 1.5, format: "png" });
  await fs.writeFile(path.join(previewDir, `${mode}-${name}.png`), new Uint8Array(await rendered.arrayBuffer()));
}
