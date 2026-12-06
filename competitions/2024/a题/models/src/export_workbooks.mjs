import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

const modulePath = "C:/Users/24307/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
const { FileBlob, SpreadsheetFile } = await import(pathToFileURL(modulePath));

const project = process.argv[2];
const payload = JSON.parse(await fs.readFile(path.join(project, "data", "processed", "workbook-payload.json"), "utf8"));
const outputDir = path.join(project, "deliverables", "results");
const previewDir = path.join(project, "tmp", "result-previews");
await fs.mkdir(outputDir, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });

async function edit(name, writer) {
  const source = path.join(project, "input", "附件", name);
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
  await writer(workbook);
  const firstSheet = workbook.worksheets.getItemAt(0);
  const inspect = await workbook.inspect({ kind: "sheet", include: "id,name", maxChars: 2000 });
  const preview = await workbook.render({ sheetName: firstSheet.name, range: name === "result2.xlsx" ? "A1:D20" : "A1:H20", scale: 1.3, format: "png" });
  await fs.writeFile(path.join(previewDir, name.replace(".xlsx", ".png")), new Uint8Array(await preview.arrayBuffer()));
  const output = await SpreadsheetFile.exportXlsx(workbook);
  await output.save(path.join(outputDir, name));
  return inspect.ndjson;
}

const inspections = {};
inspections.result1 = await edit("result1.xlsx", async (wb) => {
  const pos = wb.worksheets.getItem("位置");
  const speed = wb.worksheets.getItem("速度");
  pos.getRange("B2:KP449").values = payload.result1.position;
  speed.getRange("B2:KP225").values = payload.result1.speed;
  pos.getRange("B2:KP449").format.numberFormat = "0.000000";
  speed.getRange("B2:KP225").format.numberFormat = "0.000000";
});
inspections.result2 = await edit("result2.xlsx", async (wb) => {
  const sheet = wb.worksheets.getItemAt(0);
  sheet.getRange("B2:D225").values = payload.result2.values;
  sheet.getRange("B2:D225").format.numberFormat = "0.000000";
});
inspections.result4 = await edit("result4.xlsx", async (wb) => {
  const pos = wb.worksheets.getItem("位置");
  const speed = wb.worksheets.getItem("速度");
  pos.getRange("B2:GT449").values = payload.result4.position;
  speed.getRange("B2:GT225").values = payload.result4.speed;
  pos.getRange("B2:GT449").format.numberFormat = "0.000000";
  speed.getRange("B2:GT225").format.numberFormat = "0.000000";
});
console.log(JSON.stringify(inspections));
