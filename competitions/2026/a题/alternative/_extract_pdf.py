# -*- coding: utf-8 -*-
import fitz, re
src=r"C:\Users\24307\Documents\xwechat_files\wxid_7153gq13vg5a22_6281\msg\file\2026-09\fep-3-1-15.pdf"
doc=fitz.open(src)
print("pages:",doc.page_count)
full=[]
for i,p in enumerate(doc):
    t=p.get_text()
    full.append(f"\n===== PAGE {i+1} =====\n"+t)
alltext="\n".join(full)
open("_fep_text.txt","w",encoding="utf-8").write(alltext)
# 定位关键词所在页
for kw in ["Oswin","太极","白参","θ1","theta","0.1272","0.1051","2.06175","1.59460","解吸","等温"]:
    hits=[i+1 for i,p in enumerate(doc) if kw in p.get_text()]
    print(f"{kw!r:12s} -> pages {hits}")
