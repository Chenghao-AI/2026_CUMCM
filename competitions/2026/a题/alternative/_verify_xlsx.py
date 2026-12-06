# -*- coding: utf-8 -*-
import openpyxl
for f in ["result2_wa.xlsx","result3_wa.xlsx"]:
    wb=openpyxl.load_workbook(f"output_wa/{f}",read_only=True)
    print("="*50,f,wb.sheetnames)
    for ws in wb.worksheets:
        print(f" sheet {ws.title} rows={ws.max_row} cols={ws.max_column}")
        rows=ws.iter_rows(values_only=True)
        h=next(rows); print("  header:",h[:6],"...",h[-2:])
        first=next(rows); print("  row2  :",first[:6],"...",first[-2:])
        # 末行
        last=None
        for x in ws.iter_rows(values_only=True): last=x
        print("  last  : t=",last[0],"vals",last[1:6],"...",last[-2:])
    wb.close()
