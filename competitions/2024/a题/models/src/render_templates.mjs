import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

const modulePath = "C:/Users/24307/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
const { FileBlob, SpreadsheetFile } = await import(pathToFileURL(modulePath));

const project = process.argv[2];
const outDir = path.join(project, "tmp", "template-previews");
await fs.mkdir(outDir, { recursive: true });

for (const name of ["result1.xlsx", "result2.xlsx", "result4.xlsx"]) {
  const source = path.join(project, "input", "附件", name);
  const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
  const sheet = workbook.worksheets.getItemAt(0);
  const preview = await workbook.render({ sheetName: sheet.name, range: name === "result2.xlsx" ? "A1:D20" : "A1:H20", scale: 1.3, format: "png" });
  await fs.writeFile(path.join(outDir, name.replace(".xlsx", ".png")), new Uint8Array(await preview.arrayBuffer()));
}
