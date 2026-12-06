# -*- coding: utf-8 -*-
import openpyxl
# result2
wb=openpyxl.load_workbook("../release/result2.xlsx",read_only=True)
for ws in wb.worksheets:
    print("result2 sheet",ws.title,"max",ws.max_row,ws.max_column)
    rows=list(ws.iter_rows(values_only=True))
    print(" header:",rows[0])
    for r in rows[1:]: print("  ",r[:5],"...",r[-2:])
wb.close()
print()
wb=openpyxl.load_workbook("../release/result3.xlsx",read_only=True)
ws=wb["Sheet1"] if "Sheet1" in wb.sheetnames else wb.worksheets[0]
print("result3 sheet",ws.title,"max",ws.max_row,ws.max_column)
rows=list(ws.iter_rows(values_only=True))
print(" header:",rows[0])
for r in rows[:4]: print("  head",r[:5],"...",r[-2:])
for r in rows[-4:]: print("  tail",r[:5],"...",r[-2:])
wb.close()
