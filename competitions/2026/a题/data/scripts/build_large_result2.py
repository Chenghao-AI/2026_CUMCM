from __future__ import annotations
import argparse,csv,json,time,zipfile
from pathlib import Path
import xlsxwriter

p=argparse.ArgumentParser();p.add_argument("project",type=Path);a=p.parse_args();project=a.project.resolve()
csv_dir=project/"supporting/results/csv"; out=project/"supporting/results/result2.xlsx"; started=time.time()
book=xlsxwriter.Workbook(out,{"constant_memory":True,"use_zip64":True})
header_fmt=book.add_format({"font_name":"Microsoft YaHei","font_size":9,"bold":True,"font_color":"#FFFFFF","bg_color":"#1F4E78","align":"center","valign":"vcenter","border":1,"text_wrap":True})
time_fmt=book.add_format({"font_name":"Microsoft YaHei","font_size":9,"num_format":"0.######"})
value_fmt=book.add_format({"font_name":"Microsoft YaHei","font_size":9,"num_format":"0.0000"})
stats=[]
for sheet_name,csv_name in [("温度","result2-temperature.csv"),("水分浓度","result2-moisture.csv")]:
    ws=book.add_worksheet(sheet_name);ws.hide_gridlines(2);ws.freeze_panes(1,1);ws.set_column(0,0,17,time_fmt);ws.set_column(1,21,10,value_fmt);ws.set_row(0,34)
    count=0;last=None
    with (csv_dir/csv_name).open("r",encoding="utf-8-sig",newline="") as f:
        for row_i,row in enumerate(csv.reader(f)):
            if row_i==0:
                for col,v in enumerate(row):
                    try: ws.write_number(row_i,col,float(v),header_fmt)
                    except ValueError: ws.write(row_i,col,v,header_fmt)
            else:
                ws.write_number(row_i,0,float(row[0]))
                for col,v in enumerate(row[1:],1):
                    if v!="": ws.write_number(row_i,col,float(v))
                count+=1;last=float(row[0])
    stats.append({"sheet":sheet_name,"rows":count,"columns":22,"last_time":last})
book.close()
with zipfile.ZipFile(out) as z:
    bad=z.testzip(); names=set(z.namelist()); required={"xl/workbook.xml","xl/worksheets/sheet1.xml","xl/worksheets/sheet2.xml"}
qa={"status":"completed" if bad is None and required<=names else "failed","writer":"XlsxWriter constant_memory fallback after artifact-tool OOM at 10GB heap","output":str(out),"size_bytes":out.stat().st_size,"zip_crc_error":bad,"required_parts_present":required<=names,"sheets":stats,"runtime_s":time.time()-started}
(project/"paper/qa/result2-streaming-qa.json").write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(qa,ensure_ascii=False,indent=2))
