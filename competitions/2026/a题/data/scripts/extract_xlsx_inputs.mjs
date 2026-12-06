import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile } from "file:///C:/Users/24307/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const [projectDir, outputPath] = process.argv.slice(2);
if (!projectDir || !outputPath) throw new Error("usage: node extract_xlsx_inputs.mjs PROJECT OUTPUT_JSON");

async function walk(dir) {
  const out = [];
  for (const entry of await fs.readdir(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...await walk(full));
    else if (entry.name.endsWith(".xlsx") && !entry.name.startsWith("~$")) out.push(full);
  }
  return out;
}

const workbooks = [];
for (const file of await walk(path.join(projectDir, "input"))) {
  const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(file));
  const sheets = [];
  for (let i = 0; i < wb.worksheets.items.length; i += 1) {
    const sheet = wb.worksheets.getItemAt(i);
    const used = sheet.getUsedRange(true);
    sheets.push({ name: sheet.name, values: used ? used.values : [] });
  }
  workbooks.push({ path: path.relative(projectDir, file).replaceAll("\\", "/"), sheets });
}

await fs.mkdir(path.dirname(outputPath), { recursive: true });
await fs.writeFile(outputPath, JSON.stringify({ workbooks }, null, 2), "utf8");
console.log(JSON.stringify(workbooks.map(w => ({ path: w.path, shapes: w.sheets.map(s => [s.values.length, s.values[0]?.length ?? 0]) }))));
