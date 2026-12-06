# -*- coding: utf-8 -*-
import pymupdf
doc=pymupdf.open(r"C:\Users\24307\Documents\xwechat_files\wxid_7153gq13vg5a22_6281\msg\file\2026-09\fep-3-1-15.pdf")
for pg in [2,3]:
    p=doc[pg]
    pix=p.get_pixmap(matrix=pymupdf.Matrix(3,3))
    out=f"_fep_page{pg+1}.png"; pix.save(out); print("saved",out,pix.width,pix.height)
