import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

const modulePath = "C:/Users/24307/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
const { FileBlob, SpreadsheetFile } = await import(pathToFileURL(modulePath));
const project = process.argv[2];
const payload = JSON.parse(await fs.readFile(path.join(project, "data", "processed", "workbook-payload.json"), "utf8"));

function compare(actual, expected) {
  let maxAbs = 0;
  let blanks = 0;
  for (let r = 0; r < expected.length; r++) {
    for (let c = 0; c < expected[r].length; c++) {
      if (actual[r][c] === null || actual[r][c] === "") blanks++;
      const delta = Math.abs(Number(actual[r][c]) - Number(expected[r][c]));
      if (delta > maxAbs) maxAbs = delta;
    }
  }
  return { rows: expected.length, cols: expected[0].length, blanks, maxAbs };
}

async function load(name) {
  return SpreadsheetFile.importXlsx(await FileBlob.load(path.join(project, "deliverables", "results", name)));
}

const wb1 = await load("result1.xlsx");
const wb2 = await load("result2.xlsx");
const wb4 = await load("result4.xlsx");
const report = {
  result1_position: compare(wb1.worksheets.getItem("位置").getRange("B2:KP449").values, payload.result1.position),
  result1_speed: compare(wb1.worksheets.getItem("速度").getRange("B2:KP225").values, payload.result1.speed),
  result2: compare(wb2.worksheets.getItemAt(0).getRange("B2:D225").values, payload.result2.values),
  result4_position: compare(wb4.worksheets.getItem("位置").getRange("B2:GT449").values, payload.result4.position),
  result4_speed: compare(wb4.worksheets.getItem("速度").getRange("B2:GT225").values, payload.result4.speed),
};
for (const [name, wb] of [["result1", wb1], ["result2", wb2], ["result4", wb4]]) {
  const errors = await wb.inspect({ kind: "match", searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A", options: { useRegex: true, maxResults: 50 }, maxChars: 4000 });
  report[`${name}_formula_errors`] = errors.ndjson.includes("matched 0 entries") ? 0 : errors.ndjson.trim().split("\n").length;
}
await fs.writeFile(path.join(project, "experiments", "workbook-verification.json"), JSON.stringify(report, null, 2), "utf8");
console.log(JSON.stringify(report, null, 2));
