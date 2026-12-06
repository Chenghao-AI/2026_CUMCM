# -*- coding: utf-8 -*-
import fitz
doc=fitz.open("../2026年A题题目/A题.pdf")
txt="\n".join(p.get_text() for p in doc)
import re
# 打印含关键词的段落
for kw in ["问题2","问题二","问题3","问题三","result2","result3","分钟","小时","距离","表3","表4","表5","2-3","2～3","两到三"]:
    pass
print(txt)
