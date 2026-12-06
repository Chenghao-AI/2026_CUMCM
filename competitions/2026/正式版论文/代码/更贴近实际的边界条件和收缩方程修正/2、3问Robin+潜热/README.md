# Q2--Q3 三种边界情景高精度复算

主程序：`q23_boundary_latent_high_precision.py`。

三种情景共享附件1分段线性插值、Q2--Q3变物性公式、3200单元圆柱有限体积离散、Radau积分和全域 `C<=0.15 kg/kg` 事件，仅改变外表面闭合：

1. `robin_no_latent`：原干基含水率差 Robin 边界，不计潜热；
2. `robin_latent_mismatch`：按 `J_old=rho*h_m*(C_s-C_inf)` 机械换算蒸发通量并加入潜热，仅作失配诊断；
3. `modified_oswin_latent`：以水活度映射后的水蒸气质量浓度差计算通量，并加入潜热。

Modified Oswin 参数固定为用户确认值：

`A(T)=0.1272-0.000742*T`，`B(T)=0.4164+0.001368*T`，
`a_w=1/[1+(A(T_s)/C_s)^(1/B(T_s))]`。

正式运行采用 `N=3200`，以 `N=1600` 作网格复核；三种情景串行运行。表面温度前1800 s每1 s记录一次，之后每300 s记录一次。所有曲线统一截断到最慢情景的Q3达标时刻，数值积分本身不受输出采样间隔限制。

运行命令见项目计算日志 `a题/logs/compute/q23-boundary-latent-production-3200.stdout.log` 及对应运行摘要。
