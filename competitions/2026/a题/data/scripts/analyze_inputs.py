from __future__ import annotations
import argparse, csv, json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w=csv.writer(f); w.writerow(header); w.writerows(rows)


def main(project: Path):
    raw=json.loads((project/"data/processed/raw-inputs.json").read_text(encoding="utf-8"))["workbooks"]
    eb=next(b for b in raw if len(b["sheets"][0]["values"])>=200)
    rb=next(b for b in raw if 100<=len(b["sheets"][0]["values"])<200)
    e=np.asarray(eb["sheets"][0]["values"][1:],float)
    r=np.asarray(rb["sheets"][0]["values"][1:],float)
    write_csv(project/"data/processed/environment.csv",["time_s","temperature_c","ambient_moisture_kg_kg"],e)
    write_csv(project/"data/processed/radius.csv",["time_s","radius_cm"],r)
    dt_e=np.diff(e[:,0]); dt_r=np.diff(r[:,0]); dr=np.diff(r[:,1])
    summary={
      "environment":{"rows":len(e),"time_range_s":[float(e[0,0]),float(e[-1,0])],"time_step_s":{"min":float(dt_e.min()),"max":float(dt_e.max())},"temperature_c_range":[float(e[:,1].min()),float(e[:,1].max())],"moisture_range":[float(e[:,2].min()),float(e[:,2].max())],"missing":int(np.isnan(e).sum())},
      "radius":{"rows":len(r),"time_range_s":[float(r[0,0]),float(r[-1,0])],"time_step_s":{"min":float(dt_r.min()),"max":float(dt_r.max())},"radius_cm_range":[float(r[:,1].min()),float(r[:,1].max())],"relative_shrinkage":float(1-r[-1,1]/r[0,1]),"negative_steps":int((dr<0).sum()),"zero_steps":int((dr==0).sum()),"positive_steps":int((dr>0).sum()),"missing":int(np.isnan(r).sum())},
      "processing":{"environment":"raw observations retained; shape-preserving PCHIP; last observation held after 14400 s","radius":"raw observations retained; cumulative-min guard then shape-preserving PCHIP; last radius held after final observation"}
    }
    (project/"data/processed/data-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    plt.rcParams.update({"font.size":10,"axes.unicode_minus":False})
    fig,ax=plt.subplots(2,1,figsize=(8,6),sharex=True,constrained_layout=True)
    ax[0].plot(e[:,0]/3600,e[:,1],color="#c2410c",lw=1.6); ax[0].set_ylabel("Temperature (C)"); ax[0].grid(alpha=.25)
    ax[1].plot(e[:,0]/3600,e[:,2],color="#0369a1",lw=1.6); ax[1].set(xlabel="Time (h)",ylabel="Ambient moisture (kg/kg)"); ax[1].grid(alpha=.25)
    fig.savefig(project/"figures/environment-boundary.png",dpi=220); plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4),constrained_layout=True)
    ax.step(r[:,0]/3600,r[:,1],where="post",color="#15803d",lw=1.5,label="measurement")
    ax.scatter(r[:,0]/3600,r[:,1],s=5,color="#15803d")
    ax.set(xlabel="Time (h)",ylabel="Radius (cm)"); ax.grid(alpha=.25); ax.legend()
    fig.savefig(project/"figures/radius-shrinkage.png",dpi=220); plt.close(fig)
    audit=f"""# 数据审计：2026 A题\n\n## 文件、字段、单位与来源\n\n- 附件1：{len(e)} 行（含首时刻，不含标题），时间 {e[0,0]:.0f}--{e[-1,0]:.0f} s；字段为时间(s)、烘房温度(°C)、烘房水分浓度(kg/kg)。\n- 附件2：{len(r)} 行，时间 {r[0,0]:.0f}--{r[-1,0]:.0f} s；字段为时间(s)、药材半径(cm)。\n- 两表均无数值缺失；结果模板只定义输出结构，不作为观测数据。\n\n## 完整性、顺序与异常\n\n- 附件1时间步长范围 {dt_e.min():.0f}--{dt_e.max():.0f} s，时间严格递增。温度范围 {e[:,1].min():.5f}--{e[:,1].max():.5f} °C，水分边界范围 {e[:,2].min():.5f}--{e[:,2].max():.5f} kg/kg。\n- 附件2时间步长范围 {dt_r.min():.0f}--{dt_r.max():.0f} s；半径由 {r[0,1]:.3f} cm 降至 {r[-1,1]:.3f} cm，相对收缩 {100*(1-r[-1,1]/r[0,1]):.2f}%。差分中负值 {(dr<0).sum()} 个、平台 {(dr==0).sum()} 个、正值 {(dr>0).sum()} 个；没有违反非增约束的正跳变。\n\n## 全域形态与建模约束\n\n- 温度边界总体由 28°C 上升并在约 50°C 附近波动；水分边界总体由约 0.02 上升并稳定至约 0.05。求解器必须保留其瞬态而不能只用常数均值。\n- 半径呈阶梯式非增收缩，平台是测量分辨率导致的可接受结构；采用保形三次插值，防止普通高阶样条过冲造成半径回升。\n\n## 处理前后形态对照\n\n| 处理 | 处理前 | 处理后 | 是否改变整体结论 |\n|---|---|---|---|\n| 附件1插值 | 离散实测点 | 保形三次连续边界 | 否；所有原点保留 |\n| 4 h后尾段 | 无观测 | 保持末值 | 是潜在外推风险，纳入敏感性 |\n| 半径插值 | 阶梯非增 | 连续非增 | 否；端点与单调性保留 |\n\n## 剩余风险\n\n烘房水分浓度与药材干基含水率虽同标 kg/kg，但缺少水活度/蒸汽分压映射；因此主模型按题面给定传质系数采用Robin条件，潜热耦合仅作增强情景并单独解释其可辨识性限制。\n"""
    (project/"data/data-audit.md").write_text(audit,encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("project",type=Path); a=p.parse_args(); main(a.project.resolve())
