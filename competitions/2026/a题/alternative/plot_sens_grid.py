# -*- coding: utf-8 -*-
"""
================================================================================
绘制：① θ2 单参数敏感性柱状图（格式仿参考图一）
      ② θ1×θ3 联合敏感性热力图（格式仿参考图二）
【微调】改本文件 CONFIG；数据来自 sens_grid/ 下两个 csv（由 wa_sens_grid.py 生成）
================================================================================
"""
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors
from matplotlib.patches import Rectangle
plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei"]
plt.rcParams["axes.unicode_minus"]=False
plt.rcParams["font.size"]=12

OUT="sens_grid"
T0=70.9547
DPI=260
C_RED="#dc2f2f"; C_BLUE="#2b63e0"; C_GREY="#6b7280"

# ---------- 图一：θ2 单参数柱状 ----------
def plot_bar():
    d=pd.read_csv(f"{OUT}/sens_theta2_bar.csv")
    pct=d["相对变化pct"].values*100
    dt=d["delta_t_h"].values
    labels=[f"{p:+.0f}%" for p in pct]
    x=np.arange(len(pct))
    fig,ax=plt.subplots(figsize=(14,7.2))
    for xi,v in zip(x,dt):
        if abs(v)<1e-9:
            ax.scatter(xi,0,marker="D",s=90,color=C_GREY,zorder=5)
        else:
            c=C_RED if v>0 else C_BLUE
            ax.bar(xi,v,width=0.62,color=c,edgecolor="#333",linewidth=0.7,zorder=3)
            off=0.18 if v>=0 else -0.18
            ax.text(xi,v+off,f"{v:+.2f} h",ha="center",
                    va="bottom" if v>=0 else "top",fontsize=12)
    ax.axhline(0,color="#222",lw=1.3,zorder=2)
    ax.set_xticks(x); ax.set_xticklabels(labels,fontsize=14)
    ax.set_xlim(-0.6,len(x)-0.4)
    ax.grid(axis="y",ls="--",alpha=0.35,lw=1)
    ax.set_axisbelow(True)
    ax.set_ylim(min(dt.min()-1.2,-3.5), max(dt.max()+1.6,1.0))
    ax.set_xlabel(r"温度系数 $\theta_2$ 相对基准值（$-7.420\times10^{-4}\,℃^{-1}$）的变化程度",fontsize=14,labelpad=8)
    ax.set_ylabel(r"相对基准烘干时间变化  $\Delta t=t-t_0$ / h",fontsize=14)
    ax.set_title(r"水活度（Modified Oswin）边界下第3问：温度系数 $\theta_2$ 敏感性",fontsize=17,pad=12)
    ax.text(0.985,0.955,f"基准工况：$t_0$ = {T0:.3f} h",transform=ax.transAxes,
            ha="right",va="top",fontsize=14,bbox=dict(boxstyle="round,pad=0.35",fc="white",ec=C_GREY,lw=1.2))
    fig.text(0.5,0.018,r"固定 $\theta_1=0.1272$、$\theta_3=2.06175$（N=1601 高保真）；红色表示烘干时间增加，蓝色表示烘干时间减少",
             ha="center",fontsize=12.5,color="#374151")
    fig.tight_layout(rect=[0,0.045,1,1])
    fig.savefig(f"{OUT}/fig_theta2_bar.png",dpi=DPI,bbox_inches="tight"); plt.close(fig)
    print("saved fig_theta2_bar.png")

# ---------- 图二：θ1×θ3 联合热力图 ----------
def plot_heat():
    d=pd.read_csv(f"{OUT}/grid_theta1_theta3.csv")
    p1=np.sort(d.pct1.unique()); p3=np.sort(d.pct3.unique())
    n1,n3=len(p1),len(p3)
    Z=np.full((n3,n1),np.nan); KIND=np.zeros((n3,n1),int)
    for i3,q in enumerate(p3):
        for i1,p in enumerate(p1):
            r=d[(abs(d.pct1-p)<1e-9)&(abs(d.pct3-q)<1e-9)].iloc[0]
            if r.reached==1: Z[i3,i1]=r.tdry_h
            elif r.Ce_eq>=0.15: KIND[i3,i1]=1
            else: KIND[i3,i1]=2
    vmin,vmax=67.0,110.0
    cmap=plt.cm.YlGnBu.copy(); cmap.set_bad("#e8e8e8")
    Zm=np.ma.masked_invalid(Z)
    fig,ax=plt.subplots(figsize=(13.5,8.6))
    im=ax.imshow(Zm,origin="lower",cmap=cmap,norm=mcolors.Normalize(vmin,vmax),aspect="auto",zorder=1)
    for i3 in range(n3):
        for i1 in range(n1):
            center=(abs(p1[i1])<1e-9 and abs(p3[i3])<1e-9)
            if KIND[i3,i1]==1:
                ax.add_patch(Rectangle((i1-.5,i3-.5),1,1,facecolor="#cfcfcf",edgecolor="white",lw=1.2,zorder=2))
                ax.text(i1,i3,"—",ha="center",va="center",fontsize=15,color="#555",zorder=3)
            elif KIND[i3,i1]==2:
                ax.add_patch(Rectangle((i1-.5,i3-.5),1,1,facecolor="#e3e3e3",edgecolor="white",lw=1.2,hatch="///",zorder=2))
                ax.text(i1,i3,"×",ha="center",va="center",fontsize=14,color="#777",zorder=3)
            else:
                ax.text(i1,i3,f"{Z[i3,i1]:.1f}",ha="center",va="center",fontsize=10.3,
                        color="#10304a" if Z[i3,i1]<95 else "white",zorder=3,
                        fontweight="bold" if center else "normal")
    ax.add_patch(Rectangle((5-.5,5-.5),1,1,fill=False,edgecolor="#111",lw=2.6,zorder=4))
    ax.set_xticks(range(n1)); ax.set_xticklabels([f"{p*100:+.0f}%" for p in p1],fontsize=12)
    ax.set_yticks(range(n3)); ax.set_yticklabels([f"{q*100:+.0f}%" for q in p3],fontsize=12)
    ax.set_xlabel(r"$\theta_1$ 相对基准（0.1272）的变化（实际 0.0636→0.1908）",fontsize=14,labelpad=8)
    ax.set_ylabel(r"$\theta_3$ 相对基准（2.06175）的变化（实际 1.0309→3.0926）",fontsize=14,labelpad=8)
    ax.set_title(r"$\theta_1\times\theta_3$ 联合敏感性热力图：可达标的「参数高原」（$\theta_2=-7.420\times10^{-4}$ 固定，N=1601）",
                 fontsize=15.5,pad=12,fontweight="bold")
    cb=fig.colorbar(im,ax=ax,orientation="horizontal",pad=0.10,fraction=0.055,shrink=0.82,extend="max")
    cb.set_label("烘干时间 t / h（格内数值；中心黑框=白参基准 70.95h）",fontsize=12.5)
    fig.text(0.5,0.012,r"灰格为 8 天(192h)内不能干至中心含水 0.15：「—」=终态平衡含水≥0.15，数学上不可达；「×」(斜纹)=$\theta_1$ 过小致表面结壳、内部扩散锁死",
             ha="center",fontsize=11.5,color="#374151")
    fig.tight_layout(rect=[0,0.04,1,1])
    fig.savefig(f"{OUT}/fig_heatmap_theta1_theta3.png",dpi=DPI,bbox_inches="tight"); plt.close(fig)
    print("saved fig_heatmap_theta1_theta3.png  达标格数:",int((KIND==0).sum()))

if __name__=="__main__":
    plot_bar(); plot_heat()
