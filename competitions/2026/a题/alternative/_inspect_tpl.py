# -*- coding: utf-8 -*-
import openpyxl
for f in ["result2","result3"]:
    wb=openpyxl.load_workbook(f"../input/附件/附件3/{f}.xlsx")
    print("="*60,f,"sheets:",wb.sheetnames)
    for ws in wb.worksheets:
        print(f"-- sheet '{ws.title}' dims={ws.dimensions} max_row={ws.max_row} max_col={ws.max_column}")
        for r in range(1,min(ws.max_row,16)+1):
            vals=[]
            for c in range(1,min(ws.max_column,14)+1):
                cell=ws.cell(r,c)
                if cell.value is not None:
                    vals.append(f"{cell.coordinate}={repr(cell.value)}|{cell.number_format}")
            if vals: print("   "," ; ".join(vals))
