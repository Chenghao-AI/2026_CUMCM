import fs from "node:fs/promises";
import fsSync from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { FileBlob, SpreadsheetFile } from "file:///C:/Users/24307/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const project = process.argv[2];
const only = process.argv[3] || "";
if (!project) throw new Error("usage: node build_result_workbooks.mjs PROJECT");
const csvDir = path.join(project, "supporting", "results", "csv");
const outDir = path.join(project, "supporting", "results");
const qaDir = path.join(project, "paper", "qa");
await fs.mkdir(outDir, { recursive: true }); await fs.mkdir(qaDir, { recursive: true });

async function walk(dir) {
  const out=[];
  for (const e of await fs.readdir(dir,{withFileTypes:true})) {
    const p=path.join(dir,e.name); if(e.isDirectory()) out.push(...await walk(p)); else out.push(p);
  }
  return out;
}
const inputFiles=await walk(path.join(project,"input"));
const template=(name)=>inputFiles.find(p=>path.basename(p).toLowerCase()===name.toLowerCase());

function parseCell(value, header=false) {
  const v=value.replace(/^\uFEFF/,""); if(v==="") return null;
  if(header && v.includes("时间")) return v;
  if(header && v==="药材表面") return v;
  const n=Number(v); return Number.isFinite(n)?n:v;
}

async function loadCsvIntoSheet(sheet,csvPath) {
  const used=sheet.getUsedRange(); if(used) used.clear({applyTo:"all"});
  const rl=readline.createInterface({input:fsSync.createReadStream(csvPath,{encoding:"utf8"}),crlfDelay:Infinity});
  let rowIndex=0, block=[], columns=0;
  async function flush(){
    if(!block.length)return;
    sheet.getRangeByIndexes(rowIndex-block.length,0,block.length,columns).values=block; block=[];
  }
  for await (const line of rl) {
    const parts=line.split(","); if(!columns) columns=parts.length;
    block.push(parts.map(v=>parseCell(v,rowIndex===0))); rowIndex++;
    if(block.length>=2500) await flush();
  }
  await flush();
  const lastCol="V";
  sheet.showGridLines=false; sheet.freezePanes.freezeRows(1); sheet.freezePanes.freezeColumns(1);
  const header=sheet.getRange(`A1:${lastCol}1`);
  header.format={fill:"#1F4E78",font:{name:"Microsoft YaHei",bold:true,color:"#FFFFFF"},horizontalAlignment:"center",verticalAlignment:"center",wrapText:true,borders:{preset:"all",style:"thin",color:"#9CA3AF"}};
  header.format.rowHeight=34;
  sheet.getRange(`A2:A${rowIndex}`).format.numberFormat="0.######";
  sheet.getRange(`B2:${lastCol}${rowIndex}`).format.numberFormat="0.0000";
  sheet.getRange(`A1:${lastCol}${Math.min(rowIndex,2000)}`).format.font={name:"Microsoft YaHei",size:9};
  sheet.getRange(`A1:A${rowIndex}`).format.columnWidth=17;
  sheet.getRange(`B1:${lastCol}${Math.min(rowIndex,2)}`).format.columnWidth=10;
  return {rows:rowIndex-1,columns};
}

const specs=[
 {name:"result1",sheets:[["温度","result1-temperature.csv"],["水分浓度","result1-moisture.csv"]]},
 {name:"result2",sheets:[["温度","result2-temperature.csv"],["水分浓度","result2-moisture.csv"]]},
 {name:"result3",sheets:[["Sheet1","result3-moisture.csv"]]},
 {name:"result4",sheets:[["Sheet1","result4-moisture.csv"]]},
];
const qa=[];
for(const spec of specs){
  if (only && spec.name !== only) continue;
  console.log(`START ${spec.name}`);
  const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(template(`${spec.name}.xlsx`)));
  const sheetStats=[];
  for(const [sheetName,csvName] of spec.sheets){
    console.log(`WRITE ${spec.name}/${sheetName}`);
    const sheet=wb.worksheets.getItem(sheetName);
    sheetStats.push({sheet:sheetName,...await loadCsvIntoSheet(sheet,path.join(csvDir,csvName))});
  }
  const output=path.join(outDir,`${spec.name}.xlsx`);
  console.log(`EXPORT ${spec.name}`);
  const blob=await SpreadsheetFile.exportXlsx(wb); await blob.save(output);
  console.log(`RENDER ${spec.name}`);
  const first=spec.sheets[0][0];
  const preview=await wb.render({sheetName:first,range:"A1:V20",scale:1.2,format:"png"});
  await fs.writeFile(path.join(qaDir,`${spec.name}-preview.png`),new Uint8Array(await preview.arrayBuffer()));
  const reopened=await SpreadsheetFile.importXlsx(await FileBlob.load(output));
  const checks=[];
  for(const stat of sheetStats){
    const sh=reopened.worksheets.getItem(stat.sheet); const last=stat.rows+1;
    checks.push({sheet:stat.sheet,first:sh.getRange("A1:V3").values,last:sh.getRange(`A${last}:V${last}`).values,rows:stat.rows,columns:stat.columns});
  }
  qa.push({workbook:spec.name,output,size_bytes:(await fs.stat(output)).size,sheets:checks});
}
await fs.writeFile(path.join(qaDir,"result-workbook-qa.json"),JSON.stringify({status:"completed",workbooks:qa},null,2),"utf8");
console.log(JSON.stringify(qa.map(x=>({workbook:x.workbook,size_bytes:x.size_bytes,sheets:x.sheets.map(s=>({name:s.sheet,rows:s.rows,columns:s.columns,last_time:s.last[0][0]}))})),null,2));
