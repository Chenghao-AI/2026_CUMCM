# -*- coding: utf-8 -*-
import pymupdf
doc=pymupdf.open(r"C:\Users\24307\Documents\xwechat_files\wxid_7153gq13vg5a22_6281\msg\file\2026-09\fep-3-1-15.pdf")
p=doc[2]
print("page rect",p.rect)
# Me(Tair,rhair) 公式在右栏中部，按比例裁剪并放大
clip=pymupdf.Rect(255,278,505,322)
pix=p.get_pixmap(matrix=pymupdf.Matrix(6,6),clip=clip)
pix.save("_fep_oswin_zoom.png"); print("saved zoom",pix.width,pix.height)
# 验算 θ3
T=50.165
for sgn,val in [("+",0.4164+0.001368*T),("-",0.4164-0.001368*T)]:
    print(f"指数 0.4164{sgn}0.001368T = {val:.5f} -> 1/ = {1/val:.5f}")
