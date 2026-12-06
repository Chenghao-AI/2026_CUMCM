from __future__ import annotations
import argparse,json,re,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
p=argparse.ArgumentParser();p.add_argument("workbook",type=Path);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
ns={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main","r":"http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
records=[]
with zipfile.ZipFile(a.workbook) as z:
    crc=z.testzip(); root=ET.fromstring(z.read("xl/workbook.xml")); relroot=ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rels={x.attrib["Id"]:x.attrib["Target"].lstrip("/") for x in relroot}
    for sheet in root.find("m:sheets",ns):
        name=sheet.attrib["name"]; target=rels[sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]]
        if not target.startswith("xl/"): target="xl/"+target
        row_count=0; max_col=0; first_time=None; last_time=None; last_value=None
        with z.open(target) as stream:
            for event,elem in ET.iterparse(stream,events=("end",)):
                if elem.tag.endswith("}row"):
                    row_count+=1; vals={}
                    for cell in elem:
                        if not cell.tag.endswith("}c"): continue
                        ref=cell.attrib.get("r",""); letters=re.match(r"[A-Z]+",ref)
                        if letters:
                            col=0
                            for ch in letters.group(0): col=col*26+ord(ch)-64
                            max_col=max(max_col,col)
                        v=cell.find("m:v",ns)
                        if v is not None: vals[col]=v.text
                    if row_count==2: first_time=vals.get(1)
                    if row_count>1: last_time=vals.get(1); last_value=vals.get(22)
                    elem.clear()
        records.append({"sheet":name,"rows_including_header":row_count,"data_rows":row_count-1,"max_column":max_col,"first_time":float(first_time),"last_time":float(last_time),"last_value_col22":float(last_value)})
payload={"status":"completed" if crc is None and len(records)==2 and all(x["data_rows"]==205842 and x["max_column"]==22 for x in records) else "failed","crc_error":crc,"size_bytes":a.workbook.stat().st_size,"records":records}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8");print(json.dumps(payload,ensure_ascii=False,indent=2))
