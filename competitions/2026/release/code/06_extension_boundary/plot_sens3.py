# -*- coding: utf-8 -*-
"""绘制 θ1/θ2/θ3 单参数敏感性图（白参 Modified Oswin）。"""
import numpy as np, pandas as pd
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter, MaxNLocator
plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei"]
plt.rcParams["axes.unicode_minus"]=False
plt.rcParams["font.size"]=12

DATA=Path(__file__).resolve().parent.parent/"results"/"wa_sens3"   # 与 wa_sens3.py 输出目录一致
BASE=dict(t1=0.1272,t2=-0.000742,t3=2.06175)
TAIJI=dict(t1=0.105100,t2=-0.0008439,t3=1.59460)
T0=70.9547095662628
CFG={
 "t1":dict(name="$\\theta_1$",fix="$\\theta_2=-7.420\\times10^{-4},\\ \\theta_3=2.06175$",
           xfmt="%.4f",xlabel=r"$\theta_1$（尺度系数，无量纲）",tag="theta1",xdec=4),
 "t2":dict(name="$\\theta_2$",fix="$\\theta_1=0.1272,\\ \\theta_3=2.06175$",
           xfmt="%.5f",xlabel=r"$\theta_2$（温度系数，℃$^{-1}$）",tag="theta2",xdec=5),
 "t3":dict(name="$\\theta_3$",fix="$\\theta_1=0.1272,\\ \\theta_2=-7.420\\times10^{-4}$",
           xfmt="%.3f",xlabel=r"$\theta_3$（形状指数，50.165℃ 折叠值，无量纲）",tag="theta3",xdec=3),
}
C_LINE="#1f4e79"; C_BASE="#c0392b"; C_72="#e08a1e"; C_TJ="#9aa5b1"

def load(k):
    d=pd.read_csv(DATA/f"sens_{k}.csv")
    return d[k].values,d["tdry_h"].values

summary=[]
fig_all,axes_all=plt.subplots(1,3,figsize=(18,5.2))
for idx,k in enumerate(["t1","t2","t3"]):
    x,y=load(k); c=CFG[k]; b=BASE[k]; tj=TAIJI[k]
    # 基准点局部敏感度（中心差分）与弹性
    i0=int(np.argmin(np.abs(x-b)))
    slope=(y[i0+1]-y[i0-1])/(x[i0+1]-x[i0-1])
    elast=slope*b/y[i0]
    summary.append((k,x.min(),x.max(),y.min(),y.max(),y.max()-y.min(),slope,elast,
                    float(y[np.argmin(np.abs(x-tj))])))
    for ax in (None,):  # placeholder
        pass
    # ---- 独立图 ----
    fig,ax=plt.subplots(figsize=(8.4,6.0))
    ax.plot(x,y,"-",color=C_LINE,lw=2.2,zorder=3)
    ax.axhline(72,color=C_72,ls="--",lw=1.4,zorder=2)
    ax.text(x[-1],72.18,"72 h（3 天）",color=C_72,ha="right",va="bottom",fontsize=10.5)
    ax.axvline(tj,color=C_TJ,ls=":",lw=1.6,zorder=1)
    ax.text(tj,-0.135,f"太极参 {c['xfmt']%tj}",transform=ax.get_xaxis_transform(),
            color="#6b7684",ha="center",va="top",fontsize=9.5)
    ax.scatter([b],[y[i0]],s=110,color=C_BASE,marker="*",zorder=5,edgecolor="white",linewidth=0.8)
    ax.annotate(f"白参基准（原点）\n{c['xfmt']%b} → {y[i0]:.2f} h",
                xy=(b,y[i0]),xytext=(0.13,0.30),textcoords="axes fraction",
                fontsize=10.5,color=C_BASE,
                arrowprops=dict(arrowstyle="->",color=C_BASE,lw=1.2),
                bbox=dict(boxstyle="round,pad=0.3",fc="#fdecea",ec=C_BASE,lw=0.8))
    ax.set_xlabel(c["xlabel"],fontsize=12)
    ax.set_ylabel("烘干时间 t（h，中心含水首次降至 0.15）",fontsize=12)
    ax.set_title(f"Modified Oswin 参数 {c['name']} 单因素敏感性\n固定：{c['fix']}",fontsize=12.5)
    ax.grid(alpha=0.28,lw=0.7); ax.xaxis.set_major_formatter(FormatStrFormatter(c["xfmt"]))
    fig.tight_layout(); fig.savefig(DATA/f"fig_sens_{c['tag']}.png",dpi=300,bbox_inches="tight"); plt.close(fig)
    # ---- 总览子图 ----
    ax=axes_all[idx]
    ax.plot(x,y,"-",color=C_LINE,lw=2.0,zorder=3)
    ax.axhline(72,color=C_72,ls="--",lw=1.2)
    ax.axvline(tj,color=C_TJ,ls=":",lw=1.4)
    ax.scatter([b],[y[i0]],s=90,color=C_BASE,marker="*",zorder=5,edgecolor="white",linewidth=0.6)
    ax.set_xlabel(c["xlabel"],fontsize=10.5); ax.grid(alpha=0.25,lw=0.6)
    if idx==0: ax.set_ylabel("烘干时间 t（h）",fontsize=11)
    if k=="t2":
        ax.ticklabel_format(axis="x",style="sci",scilimits=(0,0),useMathText=True)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=6))
    else:
        ax.xaxis.set_major_formatter(FormatStrFormatter(c["xfmt"]))
        ax.xaxis.set_major_locator(MaxNLocator(nbins=6))
    ax.set_title(f"{c['name']}（固定其余两参数为白参基准）",fontsize=11)
fig_all.suptitle(r"白参解吸 Modified Oswin：$\theta_1/\theta_2/\theta_3$ 单参数对烘干时间的敏感性（N=1601，高保真）",fontsize=13)
fig_all.tight_layout(rect=[0,0,1,0.96]); fig_all.savefig(DATA/"fig_sens_all.png",dpi=200,bbox_inches="tight"); plt.close(fig_all)

print(f"{'参数':4s}{'区间':28s}{'tmin':>8s}{'tmax':>8s}{'跨度h':>8s}{'局部dt/dθ':>14s}{'弹性':>10s}{'太极x处t':>10s}")
for k,xlo,xhi,yl,yh,span,sl,el,ttj in summary:
    print(f"{k:4s}[{xlo:.6f},{xhi:.6f}]      {yl:8.3f}{yh:8.3f}{span:8.3f}{sl:14.2f}{el:10.4f}{ttj:10.3f}")
print("\n基准 t0=%.4fh；注：太极参仅界定横轴取点，图中不标其烘干点。"%T0)
import csv as _csv
with open(DATA/"sens_summary.csv","w",newline="",encoding="utf-8-sig") as f:
    w=_csv.writer(f)
    w.writerow(["参数","白参基准值","太极参x值(不画点)","扫描下限","扫描上限","t_min_h","t_max_h","全区间跨度h","基准点局部斜率dt/dθ","基准点弹性(∂lnt/∂lnθ)","太极x处t_h"])
    name={"t1":"theta1","t2":"theta2","t3":"theta3"}
    for (k,xlo,xhi,yl,yh,span,sl,el,ttj) in summary:
        w.writerow([name[k],BASE[k],TAIJI[k],xlo,xhi,round(yl,4),round(yh,4),round(span,4),round(sl,4),round(el,5),round(ttj,4)])
    w.writerow(["共同原点t0_h","","","","","","","",round(T0,4),"",""])
print("已存 sens3/sens_summary.csv")
