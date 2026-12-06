# 模型推导与模型卡

## M0：相位/频域基线

设真空波数为 \(\tilde\nu\)，空气侧入射角为 \(\theta_0\)，外延层厚度为 \(d\)。由 Snell 定律定义

\[
q(\tilde\nu,\theta_0)=\sqrt{\tilde n_1^2(\tilde\nu)-\sin^2\theta_0}.
\]

相邻出射光束的往返传播相位为

\[
\Phi=4\pi d\tilde\nu q+\phi_r.
\]

若选定频段内 \(q\) 与反射相位缓慢变化，条纹关于波数的频率 \(f_{\tilde\nu}\) 满足

\[
d\approx \frac{f_{\tilde\nu}}{2q}=\frac{1}{2q\,\Delta\tilde\nu}.
\]

实现同时使用加窗 FFT 主频和 Hilbert 连续相位斜率。零填充只用于细化频率网格，不视为新增信息。M0 是可审计基线和 M1/M2 初值，不是最终色散修正结果。

## M1：双光束模型

对 s、p 偏振分别计算 Fresnel 振幅系数，只保留空气/外延层表面反射与外延层/衬底界面第一次返回的光束：

\[
r^{(2)}=r_{01}+t_{01}t_{10}r_{12}\exp(2i\beta),\qquad
\beta=2\pi\tilde\nu\tilde n_1d\cos\theta_1.
\]

无偏振反射率取 \(R^{(2)}=(|r_s^{(2)}|^2+|r_p^{(2)}|^2)/2\)。每个角度只允许正尺度、常数偏置和线性慢变基线作为仪器响应干扰项；同一样片的厚度和光学参数跨角度共享。

## M2：完全相干多光束模型

相干高阶往返求和得到 Airy 单层模型

\[
r^{(\infty)}=
\frac{r_{01}+r_{12}\exp(2i\beta)}
{1+r_{01}r_{12}\exp(2i\beta)}.
\]

当 \(|r_{01}r_{12}\exp(2i\beta)|\to0\) 时，M2 退化到 M1。多光束可辨识需同时满足：界面反射不弱、层内吸收不强、光源相干长度覆盖往返光程、界面近似平行、光谱分辨率可解析自由光谱范围。

## M3：部分相干桥接模型

为避免把现实谱强制归入两个端点，引入高阶相干保留系数 \(\eta\in[0,1]\)：

\[
r^{(\eta)}=r_{01}+
\frac{t_{01}t_{10}r_{12}\exp(2i\beta)}
{1+\eta r_{01}r_{12}\exp(2i\beta)}.
\]

\(\eta=0\) 为双光束极限，\(\eta=1\) 为完全相干 Airy 极限。用同一稳健损失和复杂度惩罚判断新增参数是否必要。

## M4：硅片收敛包络的双 Drude-Airy 模型

附件 3、4 的条纹幅值随波数显著衰减。若把外延层折射率固定为实常数、把衬底写成空气，界面反射系数不会在高波数处趋零，因而任何厚度都只能产生近似恒幅振荡。为解释观测机制，分别写出硅外延层和高掺杂衬底的 Drude 介电函数：

\[
\varepsilon_j(\tilde\nu)=\varepsilon_\infty-
\frac{\tilde\nu_{p,j}^{,2}}
{\tilde\nu^2+i\gamma_j\tilde\nu},\qquad
\tilde n_j=\sqrt{\varepsilon_j},\quad j=1,2.
\]

高波数下自由载流子项衰减，\(\tilde n_1\) 与 \(\tilde n_2\) 均趋近 \(\sqrt{\varepsilon_\infty}\)，故 \(|r_{12}|\) 和条纹包络收敛。将两层复折射率代入 M2 的 Airy 公式，同时联合 10°、15° 光谱。五个物理参数为

\[
\Theta=(d,\tilde\nu_{p,1},\tilde\nu_{p,2},\gamma_1,\gamma_2).
\]

问题三使用全频段平方预测误差而非截断稳健损失；否则 450–1500 cm^-1 的大振幅真结构会被误判为异常。每个角度的尺度、偏置和线性基线仍由稳健线性迭代估计，并强制尺度为正。常折射率 Airy、双 Drude 双光束和双 Drude-Airy 构成“色散—高阶反射”两层消融链。

## SiC 复折射率

采用文献锚定的 Lorentz–Drude 形式

\[
\varepsilon(\tilde\nu)=\varepsilon_\infty
\frac{\tilde\nu_L^2-\tilde\nu^2-i\Gamma_L\tilde\nu}
{\tilde\nu_T^2-\tilde\nu^2-i\Gamma_T\tilde\nu}
-\frac{\tilde\nu_p^2}{\tilde\nu^2+i\gamma_p\tilde\nu},
\qquad \tilde n=\sqrt{\varepsilon}.
\]

声子参数作为有来源的固定锚点，外延层和衬底的等离子体参数在预先登记的有限区间搜索。主拟合频段为 1500–4000 cm⁻¹，以避开最强 Reststrahlen 区及附件 2 的超 100% 标定异常段。

## 数值目标与实现

1. M0 给出厚度初值。
2. 固定随机种子做有边界随机搜索，再做厚度剖面和光学参数坐标细化；所有细化都投影回配置边界。
3. SiC 使用 Huber 型稳健截断损失降低慢变模型误差对条纹相位的支配；Si 收敛谱使用未截断平方误差，防止真实大振幅结构被降权。
4. 模型选择采用稳健信息准则 RIC：`n log(robust_loss)+k log(n)`。它是 BIC 型惩罚而非标准 BIC；普通 RSS/RMSE 只作为描述性残差指标。
5. M1、M2、M3 均对 10°/15° 联合拟合，共享厚度。
6. M2 以 M1 最优参数作为暖启动候选，防止复杂模型因随机搜索漏解而产生虚假劣势。

## 已知限制

- 厚度与光学常数存在耦合；种子实验中部分载流子参数触及边界，因此这些参数不能解释为精确材料表征。
- 残差具有强相邻相关，独立同分布误差假设不成立；不能由点数庞大推导虚假的极窄置信区间。
- Si 模型已包含外延层和衬底的动态复折射率，但未包含表面粗糙度、角度展宽和仪器线形；等效载流子浓度依赖有效质量假设，最低波数段整体留出时识别仍弱。
- 没有独立截面测量真值，因此只能主张内部一致性、模型比较和敏感性范围，不能主张绝对测量准确度。

## 可复现入口

- 主模型：`models/src/run_models.py`
- 验证：`models/src/validate_models.py`
- 随机种子：`models/src/seed_robustness.py`
- 高阶反射诊断：`models/src/multibeam_diagnostics.py`
- 部分相干模型：`models/src/partial_coherence.py`
- Si 收敛包络模型：`models/src/si_convergence_model.py`
- 固定配置：`models/configs/r3-default.json`
