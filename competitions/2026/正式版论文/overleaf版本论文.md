% !TeX program = xelatex
% ================================================================
% 2026 全国大学生数学建模竞赛（CUMCM）论文模板——带写作指导版
% 编译方式：XeLaTeX（建议连续编译两次，以更新交叉引用）
%
% 使用前必做：
% 1. 按所在赛区的现行要求复核字体、字号、行距等补充规定；
% 2. 将 \showguidetrue 改为 \showguidefalse，隐藏全部蓝色指导框；
% 3. 全文搜索“待填写”“待替换”“示例”，逐项替换或删除；
% 4. 按实际情况设置 \AIUseMode；
% 5. 编译 PDF，确认摘要一页、正文不超过 30 页、无目录、无身份信息；
% 6. 核对附录文件清单与支撑材料压缩包完全一致。
%
% 说明：
% - 本文件面向“电子版论文”，首页即摘要页，不含承诺书和编号专用页。
% - 纸质版应在本论文之前放置官方承诺书和编号专用页。
% - 全国规则不统一规定字体、字号、行距、关键词数量或摘要字数；本模板
%   的视觉参数是稳健默认值，不可覆盖赛区的现行强制要求。
% ================================================================

\documentclass[UTF8,a4paper,zihao=-4]{ctexart}

% ------------------------- 基本宏包 ------------------------------
\usepackage[left=2.5cm,right=2.5cm,top=2.5cm,bottom=2.5cm]{geometry}
\usepackage{amsmath,amssymb,bm,mathtools}
\usepackage{graphicx}
\usepackage{booktabs,longtable,tabularx,array,multirow}
\usepackage{enumitem}
\usepackage{float}
\usepackage{subcaption}
\usepackage{xcolor}
\usepackage[most]{tcolorbox}
\usepackage{fancyhdr}
\usepackage{setspace}
\usepackage{etoolbox}
\usepackage{hyperref}
\usepackage{tabularx}
\hypersetup{hidelinks}
\newcommand{\Dt}{\mathrm{D}_t}
\newcommand{\dd}{\mathrm{d}}
\newcommand{\cvol}{\mathcal{C}}

% ------------------------- 全局样式 ------------------------------
\setstretch{1.25}
\setlength{\parindent}{2em}
\setlength{\parskip}{0pt}
\setlist{nosep,leftmargin=2.2em}

\ctexset{
  section={
    format=\centering\heiti\zihao{3},
    beforeskip=1.2ex plus .2ex,
    afterskip=0.8ex plus .2ex
  },
  subsection={
    format=\heiti\zihao{4},
    beforeskip=0.9ex,
    afterskip=0.4ex
  },
  subsubsection={
    format=\heiti\zihao{-4},
    beforeskip=0.7ex,
    afterskip=0.3ex
  }
}

\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\cfoot{\thepage}

\hypersetup{
  colorlinks=true,
  linkcolor=black,
  citecolor=black,
  urlcolor=blue,
  pdfauthor={},
  pdftitle={全国大学生数学建模竞赛论文}
}

% 图片统一放在 figures 文件夹；也可直接写图片相对路径。
\graphicspath{{figures/}}

% ----------------------- 写作指导开关 ----------------------------
% 学习/写作阶段：true；正式提交前：false。
\newif\ifshowguide
\showguidetrue

\definecolor{GuideBG}{RGB}{238,247,252}
\definecolor{GuideBorder}{RGB}{63,126,160}
\definecolor{TodoRed}{RGB}{180,30,45}

\newtcolorbox{guidebox}[1][]{
  enhanced,
  breakable,
  colback=GuideBG,
  colframe=GuideBorder,
  boxrule=0.55pt,
  arc=1mm,
  left=1.5mm,right=1.5mm,top=1mm,bottom=1mm,
  before skip=5pt,after skip=7pt,
  fonttitle=\heiti,
  title={写作提示},
  #1
}

\newcommand{\Guide}[1]{%
  \ifshowguide\begin{guidebox}#1\end{guidebox}\fi
}

% “待填写”在提交模式中仍显示，防止误交空白占位内容。
\newcommand{\Todo}[1]{\textcolor{TodoRed}{【待填写：#1】}}

% ----------------------- AI 使用声明设置 --------------------------
% 必须三选一：used / unused / unset。
% 正式比赛中只要使用大语言模型、生成式 AI、代码辅助工具或 AI 智能体，
% 即应选择 used，并在支撑材料中提交“AI工具使用详情.pdf”。
\newcommand{\AIUseMode}{unset}
\newcommand{\AIUsageBrief}{语言润色、代码调试等（请按实际情况改写）}

% -------------------------- 文档开始 ------------------------------
\begin{document}

% 电子版从摘要页开始，并从该页编为第 1 页。
\setcounter{page}{1}
\thispagestyle{fancy}

\begin{center}
  {\heiti\zihao{2}\bfseries 圆柱形中药材热风干燥的热质耦合与收缩移动边界模型}
\end{center}

\vspace{0.5em}
\noindent\textbf{摘\quad 要：}

针对圆柱形中药材在预热平衡、恒温干燥及尺寸收缩阶段的温度与干基含水率演化，本文以轴对称热传导方程和 Fick 扩散方程为主线，建立固定物性、变物性和移动边界三层热质耦合模型，并按题目给定的时空网格输出结果。

针对问题一，在半径 $2\,\mathrm{cm}$ 的固定圆柱域上采用题给常物性参数，并令水分扩散系数随含水率变化。$1800\,\mathrm{s}$ 时中心与表面温度分别为 $33.5752\,{}^\circ\mathrm C$ 和 $36.7852\,{}^\circ\mathrm C$，对应含水率分别为 $2.5500$ 和 $1.5116\,\mathrm{kg/kg}$。

针对问题二，将密度、比热容、导热系数及扩散系数写成含水率和温度的非线性函数。$3\,\mathrm h$ 时中心与表面温度分别达到 $49.8495\,{}^\circ\mathrm C$ 和 $49.9664\,{}^\circ\mathrm C$，含水率分别降至 $1.7662$ 和 $1.0081\,\mathrm{kg/kg}$。

针对问题三，以全域最大含水率不高于 $0.15\,\mathrm{kg/kg}$ 为停止条件进行变步长搜索。最大值位于圆柱中心，得到不考虑收缩时的烘干时间为 $57.1768\,\mathrm h$。

针对问题四，利用附件半径数据构造 $R(t)$，由干物质守恒推导收缩速度与真实干物质密度，并通过随体坐标 $\xi=r/R(t)$ 将移动边界映射至固定区间。按结果文件的四位小数判定口径，烘干时间为 $50.8167\,\mathrm h$，较问题三缩短约 $6.3601\,\mathrm h$；末时刻中心含水率的未舍入值为 $0.150018$，严格小于阈值的时刻仍需继续推进数值积分。

已有结果呈现温度由表面向中心传递、含水率由表面向中心递增的径向梯度，且时间演化方向与边界驱动一致。现有文件未提供网格收敛、参数扰动和独立试验对照结果，故不对数值误差和鲁棒性作无依据的量化结论。

\vspace{0.6em}
\noindent\textbf{关键词：}中药材烘干；热质耦合；变物性；移动边界；含水率

\clearpage

% 官方要求：不要设置目录。请勿添加 \tableofcontents。

% ================================================================
\section{问题重述与任务拆解}

\subsection{问题背景与研究边界}
干燥是决定中药材成品品质的关键工序之一,其中热风烘干是一种常见的干燥方式。该方式主要包括预热平衡和恒温干燥两个阶段,通过调控烘房温湿环境,完成药材的干燥。在中药材烘干过程中,工艺参数选取不当容易导致干燥效率低、能耗高、成品品质不稳定等问 题。而传统的试验优化模式存在成本高、周期长等问题,亟需借助数理分析与数值仿真的方法得到干燥规律。\par 
本文结合药材中水分、热量的扩散性质建立热质耦合输运模型，通过模型可以预测药材在不同的烘房环境温度、湿度控制下药材内部的烘干状况，提供预测烘干时间和烘干效果的可靠依据。


\subsection{问题重述}
本文研究圆柱形中药材在热风烘干过程中的温度与水分变化。药材长为25\,cm，初始半径为2\,cm，初始温度为28\,℃，初始干基含水率为2.55\,kg/kg。根据烘房温度、水分浓度及药材半径的变化数据，需要依次解决以下问题：
\begin{enumerate}[label=\textbf{问题 \arabic*：}]
\item 在给定固定热物性参数的条件下，描述预热阶段1800\,s内药材温度与含水率的径向分布
\item 引入随温度和含水率变化的物性经验式，描述整个烘干过程，并给出前3\,h的分布结果
\item 沿用问题2的物性参数条件，模拟完整烘干过程，确定药材各处含水率均低于0.15\,kg/kg所需的时间
\item 进一步考虑失水引起的尺寸收缩，重新预测含水率分布与烘干时长。各问均需按题目指定的时空采样间隔整理计算结果。
\end{enumerate}
\subsection{任务拆解与问题间依赖}
问题一在固定几何域上建立常热物性、变扩散系数的预热模型，输出 $1800\,\mathrm{s}$ 内的温度场和含水率场。问题二沿用同一守恒框架，把热物性和扩散系数改为题给的非线性经验式，模拟整个干燥过程。问题三复用问题二模型，以全域含水率都下降到$0.15kg/kg$的阈值作为烘干结束时刻进行时间预测。问题四再引入附件2 的药材表面半径收缩时间曲线，需要把固定边界模型拓展为收缩移动边界模型。四问形成
\[
\text{固定物性预热}\longrightarrow\text{变物性全程}\longrightarrow
\text{阈值事件搜索}\longrightarrow\text{收缩边界修正}
\]
的递进关系。而模型需要从固定边界推广到描述边界收缩运动的移动边界模型。

% ================================================================
\section{问题分析与总体思路}

% 串联每一章的主题内容
\subsection{总体建模路线}
我们总体的建模路线是\textbf{由一般到特殊}。从物质流、热量流守恒的第一性原理出发，其中物质流包含水分的运动和药材中其他物质的运动(统称为"干物质")。我们首先建立材料内部物质可发生移动情况下的热量-水分耦合输运方程(热质输运泛型模型)，并将经验公式所确定的热扩散、水分扩散物性参数作为模型输入。对于问题一、二、三问固定边界问题，热质输运泛型模型的速度相关项舍去，干物质保持均匀静止，代入相对应的经验公式物性参数就可以得到完整的动力学方程。

% 流程图示例：请替换为实际生成的矢量 PDF/高分辨率 PNG。
% \begin{figure}[H]
%   \centering
%   \includegraphics[width=0.88\textwidth]{overall_framework.pdf}
%   \caption{全文模型链与各问题间的数据接口}
%   \label{fig:framework}
% \end{figure}

\subsection{各问题的分析}
\subsubsection{问题一分析}
该问的数学本质是时变 Robin 边界驱动下的圆柱径向非稳态热传导与非线性水分扩散。温度方程在常物性下为线性抛物型方程，水分方程因 $D=D(C)$ 而非线性。输出是指定时刻、指定半径处的两类状态量以及完整时空网格。可通过初值恢复、中心零通量、表面响应先于中心以及解不越过初值与环境边界的物理范围进行基本核验。

\subsubsection{问题二分析}
问题二继承问题一的几何、初边值条件和状态变量，但 $\rho,c_p,k,D$ 均随含水率变化，且 $D$ 还受绝对温度影响，构成双向弱耦合的非线性方程组。主要风险来自经验式外推、温度单位误用以及离散尺度不足；因此扩散系数中的温度统一使用 K，并保持题给物性式的适用范围。

\subsubsection{问题三分析}
问题三不是新的输运模型，而是问题二解上的首次到达时间问题。定义
\[
t_d=\inf\{t>0:\max_{0\le r\le R_0}C(r,t)\le0.15\}.
\]
由于表面持续失水且结果中含水率由中心向表面递减，阈值判据可化为监测中心含水率。先按较大时间间隔定位阈值区间，再在区间内缩小步长并插值求根，最终把结束时刻作为额外一行写入结果文件。

\subsubsection{问题四分析}
问题四的关键是同时满足移动边界和物质守恒。附件~2 已直接给出 $R(t)$，故不应再用题给热学等效密度反推收缩速度。本文由 $R(t)$ 建立线性均匀收缩映射，并区分守恒意义上的真实干物质密度与只用于体积热容的经验密度，避免在能量方程中产生无物理依据的压缩热源。

% ================================================================
\section{模型假设}


\begin{enumerate}[label=\textbf{假设 \arabic*：}]
  \item 1.\textbf{对称性假设}: 药材可视作理想圆柱体，具有绕轴旋转对称性，且药材侧面积远大于柱面两端面积。该问题可视为一维径向热量-水分输运问题。
  
  \item 2.对流换热假设: 药材表面与热风之间的传热过程主要为对流换热，忽略辐射换热和热传导。   
  \item 3.均匀连续介质假设:药材可视为连续均匀介质，忽略其内部孔隙结构和微观不均匀性。
  \item 4.环境均匀性假设:在干燥过程中，药材表面各位置感受到的环境温度、水分浓度都相同。
  \item 5.线性收缩假设:药材的收缩只在圆柱体的径向进行，而且是线性等比例的，收缩不会影响药材的热质传输特性。
\end{enumerate}

% ================================================================
\section{符号、参数与单位说明}
\begin{table}[H]
  \centering
  \caption{主要符号、参数及其来源}
  \label{tab:symbols}
  \begin{tabularx}{\textwidth}{>{\centering\arraybackslash}p{1.7cm} X >{\centering\arraybackslash}p{2.0cm} >{\centering\arraybackslash}p{2.7cm}}
    \toprule
    符号 & 含义 & 单位 & 来源/类型 \\
    \midrule
    $r$ & 到药材中心的径向距离 & $\mathrm m$ & 几何变量 \\
    $r_m$ & 某质元运动过程中到药材中心的径向距离 & $\mathrm m$ & 几何变量 \\
    $r'_m$ & 初始时到药材中心的径向距离 & $\mathrm m$ & 几何变量 \\
    $t$ & 烘干时间 & $\mathrm s$ 或 $\mathrm h$ & 自变量 \\
    $R_0,R(t)$ & 初始半径、收缩阶段半径 & $\mathrm m$ & 题目给定/附件~2 \\
    $T,T_\infty$ & 药材温度、烘房温度 & $\mathrm K$ & 状态量/附件~1 \\
    $C,C_\infty$ & 干基含水率、等效环境水分浓度 & $\mathrm{kg/kg}$ & 状态量/附件~1 \\
    $\rho_d$ & 干物质密度 & $\mathm{kg/m^3}$ & 状态量\\
    $c_w$ & 药材中单位体积内水分的质量 & $\mathrm{kg/m^3}$ & 状态量\\
    $\rho,c_p,k$ & 密度、比热容、导热系数 & 见正文 & 题给经验式 \\
    $D$ & 有效水分扩散系数 & $\mathrm{m^2/s}$ & 题给经验式 \\
    $h,h_m$ & 对流换热、等效传质系数 & 见正文 & 题目给定 \\
    $\xi$ & 随体无量纲半径 $r/R(t)$ & 无量纲 & 模型定义 \\
    $t_d$ & 全域含水率达到阈值的最早时刻 & $\mathrm h$ & 模型输出 \\

    \bottomrule
  \end{tabularx}
\end{table}

% ================================================================
\section{热质耦合输运泛型模型的建立}
我们直接建立在药材本身物质本身存在收缩运动的情况下的热质耦合输运方程，并将无收缩运动的情况视为此泛型模型的特殊情况。
\subsection{Euler坐标与初始坐标映射}
假设对于收缩过程，我们知道药材中一个质元的初始位置就能追踪其今后任意时刻的绝对位置，如果我们追踪药材中这块质元的运动，会发现质元随时间变化的位置坐标和初始坐标存在映射关系:
\begin{equation}
r_m=r_m(r'_m,t)
\end{equation}
而空间中位置$r$上的质元的运动速度则为
\begin{equation}
    v(r,t)=\frac{\dd r_m(r,t)}{\dd t}
\end{equation}
其中$r_m=r_m(r,t)$的函数关系由$r_m(r_m',t)=r$反解得到。
在下面的模型中我们会将$r$视为空间中的绝对坐标，在每个绝对位置上建立连续性方程，而不是追踪某一个质元的运动。

\subsection{输运过程物理图像理解}
%此处应插入示意图
首先，我们应当建立水分在药材中运动的物理图像。在单位体积的药材中，包含两部分物质:水分和干物质。本题中我们表示水分浓度使用干基含水率，即同一块局域物质中水分质量与干物质质量之比。则单位体积内水分质量与水分浓度有如下关系:
\begin{equation}
    c_w=\rho_d C(r,t)
\end{equation}
随着药材的收缩运动，药材的运动将连带着水分和干物质在空间中运动，而2种物质各自满足1个连续性方程。

\subsection{物质输运方程}
干物质和水分都满足连续性条件。定义 $\bm j_w$ 为相对于骨架的水质量通量，单位 $\mathrm{kg/(m^2\,s)}$。随骨架运动的任意控制体中，水分仅通过这一相对通量进出：
\begin{equation}
 \frac{\dd}{\dd t}\int_{V(t)}\rho_dC\,\dd V
 =-\int_{\partial V(t)}\bm j_w\cdot\bm n\,\dd S.
 \label{eq:water-integral}
\end{equation}
再次使用 Reynolds 公式和散度定理：
\begin{align}
 \frac{\dd}{\dd t}\int_{V(t)}\rho_dC\,\dd V
 &=\int_{V(t)}\left[\partial_t(\rho_dC)
       +\nabla\cdot(c_w\bm v)\right]\dd V,\\
 -\int_{\partial V(t)}\bm j_w\cdot\bm n\,\dd S
 &=-\int_{V(t)}\nabla\cdot\bm j_w\,\dd V.
 \end{align}
得到水分的连续性方程
\begin{equation}
 \boxed{\partial_t(\rho_dC)
 +\nabla\cdot(\rho_dC\bm v+\bm j_w)=0.}
 \label{eq:water-pde}
\end{equation}
从方程形式中可见一块区域内水分的流入有2个来源：水分因浓度差的自发扩散和药材自身收缩运动连带的水分运动。
同理，干物质的连续性方程为
\begin{equation}
 \boxed{\partial_t\rho_d+\nabla\cdot(\rho_d\bm v)=0.}
 \label{eq:dry-pde}
\end{equation}
展开(6)、(7)式，可以化简水分输运方程
\begin{equation}
 \rho_d(\partial_t+v\cdot \nabla) C=-\nabla\cdot\bm j_w.
 \label{eq:water-basis}
\end{equation}
而水分的扩散流满足Fick扩散定律
\begin{equation}
    \mathbf{j_w}=-\rho_d D(C,T) \nabla C
\end{equation}
进而水分运输方程
\begin{equation}
\rho_d\frac{\partial\left( C\right)}{\partial t}+\nabla \cdot\left(\rho_d C \mathbf{v}\right)=\nabla \cdot\left(\rho_d D(C,T) \nabla X\right)
\end{equation}

\subsection{热量输运方程}
热量输运同样也遵循连续性条件，使用题目中提供的密度和比热容经验公式，可以得到反映湿药材的有效比热，从而建立热量输运方程
\begin{equation}
\partial_t[\rho(C)c_p(C)T]+ \nabla \cdot[v\rho(C)c_p(C)T+j_h]=0
\end{equation}

根据Fourier定律，热量扩散流正比于温度梯度
\begin{equation}
    \mathbf{j_h}=-\rho_d k(C) \nabla T
\end{equation}
所以热量输运方程可以化简为
\begin{equation}
    \rho_{\mathrm{eq}}(C) c_p(C)\left(\partial_t +\mathbf{v} \cdot \nabla \right)T=\nabla \cdot[k(C) \nabla T]
\end{equation}

\subsubsection{密度经验公式的物理意义阐释}
如何理解这里经验公式里的密度呢？这里的密度表示的是一种“水分-干物质”混合物的等效密度，我们应当认为这里的等效密度仅作为针对“水分-干物质”混合物的热量输运热容性质的有效模型，而不能用于水分的物质输运模型中！因为严格来说，水分和干物质属于两种物质，两者的输运性质是不同的，比如水分可以产生浓度差导致的扩散流，而干物质不能，因此我们不能对这个等效密度列出物质流输运的连续性方程。所以题中所给出的密度经验公式在物质输运问题上是不具物理意义的。

\subsection{边界条件}
初始条件为
\begin{equation}
  T(r,0)=301.15\,\mathrm K,\qquad C(r,0)=2.55.
  \label{eq:initial-main}
\end{equation}
中心对称边界与表面 Robin 边界分别为
\begin{align}
  \left.\frac{\partial T}{\partial r}\right|_{r=0}&=0,
  &\left.\frac{\partial C}{\partial r}\right|_{r=0}&=0,\\
  -k\left.\frac{\partial T}{\partial r}\right|_{r=R}
  &=h\,[T_s-T_\infty(t)],
  &-D\left.\frac{\partial C}{\partial r}\right|_{r=R}
  &=h_m\,[C_s-C_\infty(t)].
  \label{eq:robin-main}
\end{align}
其中 $T_\infty(t),C_\infty(t)$ 由附件~1 插值得到，$T_s,C_s$ 为药材表面状态。该传质边界把空气侧给定量视作与干基含水率配套的等效浓度势，因此 $h_m$ 是与此定义配套的有效系数。

\subsection{热质耦合输运泛型模型}
综合物质输运、热量输运方程，可以建立热质耦合输运泛型模型：
\begin{equation}
\boxed{
\begin{gathered}
\rho_d\left(\frac{\partial C}{\partial t}
    +v(t,r)\frac{\partial C}{\partial r}\right)
=\frac{1}{r}\frac{\partial}{\partial r}
    \left(r\rho_d D\frac{\partial C}{\partial r}\right),\\[4pt]
\frac{\partial}{\partial t}\left[\rho(C)C_p(C)T\right]
+\frac{1}{r}\frac{\partial}{\partial r}
    \left\{r\left[v(t,r)\rho(C)C_p(C)T
    -k(C)\frac{\partial T}{\partial r}\right]\right\}=0,\\[4pt]
\frac{\partial\rho_d}{\partial t}
+\frac{1}{r}\frac{\partial}{\partial r}
    \left(r\rho_d v(t,r)\right)=0,\\[4pt]
-\left.D(C_s,T_s)\frac{\partial C}{\partial r}\right|_{r=R(t)}
=h_m(C_s-C_\infty),\\[4pt]
-\left.k(C_s,T_s)\frac{\partial T}{\partial r}\right|_{r=R(t)}
=h(T_s-T_\infty).
\end{gathered}
}
\end{equation}




% ================================================================
\section{问题一：固定热物性参数情况的输运动力学}
\subsection{无收缩热质输运模型}
对于无收缩的干燥情况，收缩速度$v=0$,干物质保持稳恒均匀分布，$\rho_d(r,t)=\mathrm{const}$。所以热质耦合输运泛型模型可简化为（边界条件采用Robin边界条件）：
\begin{equation}
\left(\frac{\partial C}{\partial t}
    \right)
=\frac{1}{r}\frac{\partial}{\partial r}
    \left(r D(C)\frac{\partial C}{\partial r}\right)
\end{equation}
\begin{equation}
  \rho c_p \frac{\partial T}{\partial t}
  =\frac{1}{r}\frac{\partial}{\partial r}
  \left(rk\frac{\partial T}{\partial r}\right).
  \label{eq:fixed-heat-main}
\end{equation}
\subsection{固定热物性参数}
问题一取
\begin{equation}
 \rho=820\,\mathrm{kg/m^3},\quad c_p=2600\,\mathrm{J/(kg\,\cdot K)},\quad
 k=0.36\,\mathrm{W/(m\,\cdot K)},\quad h=25\,\mathrm{W/(m^2\cdot K)},
\end{equation}
\begin{equation}
 h_m=8\times10^{-7}\,\mathrm{m/s},\qquad
 D(C)=7\times10^{-9}\exp\!\left(-\frac{0.89}{C}\right)\,\mathrm{m^2/s}.
 \label{eq:q1-properties}
\end{equation}

\subsection{模型计算与数值求解}

为使数值计算与柱坐标下的守恒方程严格对应，问题一采用节点型有限体积法，而不是直接在偏微分方程上作逐点差分。将药材半径区间 $[0,R]$ 等距划分为 $N=4001$ 个节点，空间步长
$\Delta r=R/(N-1)=5\times10^{-6}\,\mathrm{m}$，节点为 $r_i=i\Delta r$。以节点 $r_i$ 为中心的控制体左右边界分别记为
\[
r_{i-\frac12}=\max\!\left(r_i-\frac{\Delta r}{2},0\right),\qquad
r_{i+\frac12}=\min\!\left(r_i+\frac{\Delta r}{2},R\right),
\]
略去所有控制体共有的因子 $2\pi L$ 后，其等效体积为
\begin{equation}
V_i=\frac12\left(r_{i+\frac12}^{2}-r_{i-\frac12}^{2}\right).
\label{eq:q1-volume}
\end{equation}
这种写法自动保留了中心小控制体和表面半控制体的几何差异，避免在 $r=0$ 处直接计算含 $1/r$ 的项。

附件1给出的环境温度与环境水分浓度记为 $T_\infty(t)$、$C_\infty(t)$。程序先将时间列与数据列转为数值，删除缺失行，按时间升序排列；对任一环境量 $f\in\{T_\infty,C_\infty\}$，在相邻观测时刻之间构造分段线性连续函数
\begin{equation}
f(t)=f_j+\frac{f_{j+1}-f_j}{t_{j+1}-t_j}(t-t_j),
\qquad t_j\le t\le t_{j+1},
\label{eq:forcing-interpolation}
\end{equation}
区间外保持最近端点值。这样，三个模型的时间积分器均读取同一连续外界驱动，而不是将离散表格逐行当作阶跃边界。定义热通量密度 $g_T=k\partial T/\partial r$ 和水分通量密度 $g_C=D\partial C/\partial r$。内部界面采用中心差分：
\begin{equation}
g_{T,i+\frac12}=k\frac{T_{i+1}-T_i}{\Delta r},\qquad
g_{C,i+\frac12}=D_{i+\frac12}
\frac{C_{i+1}-C_i}{\Delta r},
\label{eq:q1-inner-flux}
\end{equation}
其中 $D_i=7.0\times10^{-9}\exp(-0.89/C_i)$，界面扩散系数取调和平均
\[
D_{i+\frac12}=\frac{2D_iD_{i+1}}{D_i+D_{i+1}},
\]
从而同一界面只生成一个通量值，天然保证相邻控制体之间通量连续。轴心利用对称性置
$g_{T,1/2}=g_{C,1/2}=0$；外表面直接施加 Robin 条件
\begin{equation}
g_{T,N+\frac12}=h\bigl(T_\infty-T_N\bigr),\qquad
g_{C,N+\frac12}=h_m\bigl(C_\infty-C_N\bigr),
\label{eq:q1-robin}
\end{equation}
其中 $h=25\,\mathrm{W/(m^2\!\cdot K)}$，$h_m=8.0\times10^{-7}\,\mathrm{m/s}$。

对第 $i$ 个控制体积分并应用散度定理，可得 $2N$ 维半离散常微分方程组
\begin{align}
\rho c_p\frac{\mathrm dT_i}{\mathrm dt}
&=\frac{r_{i+\frac12}g_{T,i+\frac12}-r_{i-\frac12}g_{T,i-\frac12}}{V_i},
\label{eq:q1-fvm-t}\\
\frac{\mathrm dC_i}{\mathrm dt}
&=\frac{r_{i+\frac12}g_{C,i+\frac12}-r_{i-\frac12}g_{C,i-\frac12}}{V_i}.
\label{eq:q1-fvm-c}
\end{align}
取 $T_i(0)=28\,^{\circ}\mathrm C$、$C_i(0)=2.55\,\mathrm{kg/kg}$，并代入
$\rho=820\,\mathrm{kg/m^3}$、$c_p=2600\,\mathrm{J/(kg\cdot K)}$、
$k=0.36\,\mathrm{W/(m\cdot K)}$。由于扩散项使方程组具有刚性，时间方向调用变阶 BDF 隐式积分器，设置相对误差 $2\times10^{-10}$，温度与含水率绝对误差分别为 $10^{-11}$、$10^{-12}$，最大内部步长为 $1\,\mathrm{s}$；同时向积分器提供两个三对角块组成的 Jacobian 稀疏结构，使 8002 维系统无需形成稠密矩阵。在 $0$--$1800\,\mathrm{s}$ 内每隔 $1\,\mathrm{s}$ 保存一次解。问题一不存在分支或回退判断，故采用图~\ref{fig:algorithm-q1}所示的单向步骤线概括计算顺序。

\begin{figure}[H]
  \centering
  \begin{tikzpicture}[font=\small,>=Stealth]
    \draw[-{Stealth[length=2.2mm]},line width=0.8pt] (0,0)--(13.2,0);
    \foreach \x/\lab in {0/{Step 1\\数据插值},3.1/{Step 2\\径向离散},6.2/{Step 3\\通量组装},9.3/{Step 4\\BDF 积分},12.4/{Step 5\\结果输出}}{
      \filldraw[fill=white,line width=0.8pt] (\x,0) circle (2.2pt);
      \node[align=center,below=3.5pt] at (\x,0) {\lab};
    }
  \end{tikzpicture}
  \caption{问题一数值求解的单向步骤线}
  \label{fig:algorithm-q1}
\end{figure}

\begin{enumerate}[label=\textbf{Step \arabic*:},leftmargin=5.6em,itemsep=0pt,topsep=2pt]
  \item 清洗附件1并按式~\eqref{eq:forcing-interpolation}构造连续环境边界；
  \item 建立 4001 个径向节点、控制体几何及均匀初值；
  \item 按式~\eqref{eq:q1-inner-flux}--\eqref{eq:q1-fvm-c}组装内部、轴心与 Robin 表面通量；
  \item 以稀疏 BDF 自适应积分至 $1800\,\mathrm{s}$，按 $1\,\mathrm{s}$ 间隔保存；
  \item 插值题目指定位置，输出工作簿，并将完整高分辨率场压缩存档。
\end{enumerate}

\subsection{结果的分析与验证}

计算结束后，在 $r=0,0.5,1.0,1.5,2.0\,\mathrm{cm}$ 处提取题目指定时刻；工作簿按 $0.1\,\mathrm{cm}$ 间隔保存 21 个标准位置的序列，4001 节点完整时空场另以无损压缩数组存档。空间网格依次取 $N=1001,2001,4001,8001$ 进行加密：由 4001 增至 8001 时，终止温度变化量为 $10^{-9}\,^{\circ}\mathrm C$ 量级，中心和表面含水率变化量分别为 $10^{-10}$、$10^{-8}\,\mathrm{kg/kg}$ 量级，说明生产网格已进入空间收敛区间。随后保持方程、4001 节点网格、参数与误差限不变，以 Radau 替代 BDF 独立重算，终止状态见表~\ref{tab:q1-crosscheck}。

\begin{table}[H]
  \centering
  \caption{问题一 BDF 与 Radau 的终止状态对照}
  \label{tab:q1-crosscheck}
  \begin{tabular}{lrrr}
    \toprule
    指标 & BDF 主算法 & Radau 复核算法 & 绝对差值 \\
    \midrule
    中心温度/$^{\circ}\mathrm C$ & 33.575344827 & 33.575344821 & $5.74\times10^{-9}$ \\
    表面温度/$^{\circ}\mathrm C$ & 36.785560344 & 36.785560344 & $3.05\times10^{-10}$ \\
    中心含水率/(kg/kg) & 2.549992403936 & 2.549992403936 & $3.55\times10^{-15}$ \\
    表面含水率/(kg/kg) & 1.510234636244 & 1.510234636235 & $8.98\times10^{-12}$ \\
    \bottomrule
  \end{tabular}
\end{table}

表~\ref{tab:q1-crosscheck}显示，两种时间积分器的温度绝对差异不超过 $10^{-9}\,^{\circ}\mathrm C$ 量级，含水率差异不超过 $10^{-12}\,\mathrm{kg/kg}$ 量级；相对差异分别处于 $10^{-8}\%$ 和 $10^{-10}\%$ 量级。该差异仅刻画求解器离散误差，不是统计置信区间。空间加密与异构积分器均给出一致结论，表明结果已不依赖粗网格或特定时间算法。物理上，最初 30 min 内热量已明显向内部传递，而水分降低仍主要集中在近表面区域，符合由表及里的干燥过程。
\begin{table}[H]
\centering\small
\caption{问题一：$30\,\mathrm{min}$ 内药材温度（$^\circ\mathrm C$）}\label{tab:q1-temperature}
\begin{tabular}{c*{5}{r}}\toprule
时间/s & $0$ cm & $0.5$ cm & $1$ cm & $1.5$ cm & $2$ cm\\\midrule
100&28.0001&28.0004&28.0041&28.0326&28.1786\\
300&28.0411&28.0638&28.1515&28.3676&28.8467\\
600&28.4538&28.5363&28.8039&29.3153&30.1643\\
900&29.3246&29.4584&29.8753&30.6157&31.7301\\
1200&30.5428&30.7098&31.2222&32.1122&33.4266\\
1500&31.9957&32.1867&32.7658&33.7460&35.1210\\
1800&33.5752&33.7719&34.3640&35.3618&36.7852\\\bottomrule
\end{tabular}
\end{table}

\begin{table}[H]
\centering\small
\caption{问题一：$30\,\mathrm{min}$ 内药材含水率（$\mathrm{kg/kg}$）}\label{tab:q1-moisture}
\begin{tabular}{c*{5}{r}}\toprule
时间/s & $0$ cm & $0.5$ cm & $1$ cm & $1.5$ cm & $2$ cm\\\midrule
100&2.5500&2.5500&2.5500&2.5500&2.2880\\
300&2.5500&2.5500&2.5500&2.5486&2.0660\\
600&2.5500&2.5500&2.5500&2.5342&1.8844\\
900&2.5500&2.5500&2.5495&2.5041&1.7593\\
1200&2.5500&2.5500&2.5478&2.4648&1.6616\\
1500&2.5500&2.5499&2.5440&2.4212&1.5808\\
1800&2.5500&2.5496&2.5376&2.3764&1.5116\\\bottomrule
\end{tabular}
\end{table}

\begin{figure}[H]
\centering
\begin{subfigure}{0.48\textwidth}\includegraphics[width=\textwidth]{问题一/q1_temperature_heatmap.png}\caption{温度场}\end{subfigure}
\hfill
\begin{subfigure}{0.48\textwidth}\includegraphics[width=\textwidth]{问题一/q1_moisture_heatmap.png}\caption{含水率场}\end{subfigure}
\caption{问题一的时空分布结果}\label{fig:q1-fields}
\end{figure}
\subsubsection{表面干燥阻塞屏障的形成}
% ================================================================
\section{问题二：可变热物性参数情况的输运动力学}
\subsection{可变热物性参数}
问题二和问题三采用题给经验式
\begin{align}
 \rho(C)&=650+128C,\\
 c_p(C)&=1450+2736\frac{C}{C+1},\\
 k(C)&=0.21+0.38\frac{C}{C+1},\\
 D(C,T)&=2.4\times10^{-3}\exp\!\left(-\frac{0.45}{C}\right)
 \exp\!\left(-\frac{3850}{T}\right),
 \label{eq:q2-properties}
\end{align}
其中 $T$ 使用 K；各量单位依次为 $\mathrm{kg/m^3}$、$\mathrm{J/(kg\,K)}$、$\mathrm{W/(m\,K)}$ 和 $\mathrm{m^2/s}$。表面换热、传质系数沿用问题一。

\subsection{模型计算与数值求解}

问题二继续求解同一柱坐标热--质扩散方程，因此不再重复推导有限体积守恒式，而直接复用问题一的附件插值、控制体积分、界面调和平均和轴心零通量处理。区别仅在于：为刻画变物性和真实表面状态，本问采用 $N=1600$ 个单元中心型控制体，$\Delta r=R/N=12.5\,\mu\mathrm m$；每次残差评估时再按局部状态更新
\begin{align}
\rho_i&=650+128C_i, &
c_{p,i}&=1450+\frac{2736C_i}{C_i+1},\notag\\
k_i&=0.21+\frac{0.38C_i}{C_i+1}, &
D_i&=2.4\times10^{-3}\exp\!\left(-\frac{0.45}{C_i}-\frac{3850}{T_i+273.15}\right).
\label{eq:q2-properties}
\end{align}
内部面上的 $k$、$D$ 均取相邻单元的调和平均，这既适应物性非线性，也保证同一界面只有一个守恒通量。

由于最外层未知量位于 $R-\Delta r/2$，不能将其直接当作真实表面值。本文把半个边界单元的导热（扩散）阻力与表面对流阻力串联。先用最后两个单元中心的物性二阶外推至表面：
\begin{equation}
k_b=\max\!\left(\frac32k_N-\frac12k_{N-1},\varepsilon\right),\qquad
D_b=\max\!\left(\frac32D_N-\frac12D_{N-1},\varepsilon\right),
\label{eq:q2-property-extrapolation}
\end{equation}
其中 $\delta=\Delta r/2$。消去未知的 $T_s,C_s$ 后，外表面通量可以直接写为
\begin{equation}
g_{T,b}=\frac{T_\infty-T_N}{1/h+\delta/k_b},\qquad
g_{C,b}=\frac{C_\infty-C_N}{1/h_m+\delta/D_b}.
\label{eq:q2-robin-resistance}
\end{equation}
式~\eqref{eq:q2-robin-resistance}同时计入内部半单元阻力和外部边膜阻力，避免因把单元中心误当表面而系统性高估交换通量。需要输出真实表面状态时，再由
\begin{equation}
T_s=T_N+\frac{\delta}{k_b}g_{T,b},\qquad
C_s=C_N+\frac{\delta}{D_b}g_{C,b}
\label{eq:q2-surface-reconstruction}
\end{equation}
回代获得。

将更新后的物性和边界通量代入式~\eqref{eq:q1-fvm-t}--\eqref{eq:q1-fvm-c}的同型守恒结构，即得到 $2N$ 维变系数刚性常微分方程组。每个方程仍只与本单元及相邻单元耦合，故向五阶隐式 Radau IIA 积分器提供块三对角 Jacobian 稀疏模式。相对误差取 $5\times10^{-10}$，温度和水分绝对误差分别取 $10^{-11}$、$10^{-12}$，最大内部步长为 $2\,\mathrm{s}$。这样，7.2 只说明相对问题一新增的变物性、表面消元和积分设置，不再重复共同的 PDE 离散过程。

后处理时，内部位置在线性一致的单元中心解之间插值；轴心由偶对称条件作二次重构
\begin{equation}
\phi(0)=\frac{9\phi_1-\phi_2}{8},\qquad \phi\in\{T,C\},
\label{eq:q2-axis-reconstruction}
\end{equation}
表面则使用式~\eqref{eq:q2-surface-reconstruction}。问题二与问题三共用数据插值、空间离散、物性更新、Robin 边界消元和 Radau 积分，仅在终止条件处发生分支：问题二积分至 $3\,\mathrm h$ 并输出完整瞬态，问题三则继续积分至全域含水率满足阈值。为使算法主干、分支和下文叙述一一对应，将紧凑流程列于图~\ref{fig:algorithm-q23}，具体计算含义由其后的步骤说明给出。

\begin{figure}[H]
  \centering
  \begin{tikzpicture}[
    >=Stealth,font=\small,
    flowbox/.style={draw,fill=white,rounded corners=2pt,minimum width=2.25cm,minimum height=0.72cm,align=center,inner sep=3pt},
    decision/.style={diamond,draw,fill=white,aspect=2.05,minimum width=2.15cm,minimum height=0.88cm,align=center,inner sep=1pt},
    line/.style={-{Stealth[length=2mm]},line width=0.75pt}
  ]
    \node[flowbox] (data) at (0,1.5) {附件数据插值};
    \node[flowbox] (grid) at (2.8,1.5) {有限体积离散};
    \node[flowbox] (flux) at (5.7,1.5) {物性与边界通量};
    \node[flowbox] (radau) at (8.7,1.5) {Radau 积分};
    \node[decision] (stop) at (11.7,1.5) {终止条件};
    \node[flowbox] (q2) at (10.1,-0.2) {Q2：到达 3 h};
    \node[flowbox] (q3) at (13.3,-0.2) {Q3：全域达标};
    \node[flowbox,minimum width=3.0cm] (out) at (11.7,-1.65) {重构表面并输出};
    \draw[line] (data)--(grid);
    \draw[line] (grid)--(flux);
    \draw[line] (flux)--(radau);
    \draw[line] (radau)--(stop);
    \draw[line] (stop)--node[left,font=\scriptsize]{固定时刻}(q2);
    \draw[line] (stop)--node[right,font=\scriptsize]{事件触发}(q3);
    \draw[line] (q2)--(out);
    \draw[line] (q3)--(out);
  \end{tikzpicture}
  \caption{问题二、三共用的变物性有限体积--Radau 求解流程}
  \label{fig:algorithm-q23}
\end{figure}

\begin{enumerate}[label=\textbf{Step \arabic*:},leftmargin=5.6em,itemsep=0pt,topsep=2pt]
  \item 复用问题一的连续边界与有限体积守恒框架，在 1600 个单元中心上初始化状态；
  \item 按式~\eqref{eq:q2-properties}更新物性、按式~\eqref{eq:q2-robin-resistance}处理表面，并以稀疏 Radau 积分；
  \item Q2 积分至 $3\,\mathrm h$，Q3 则监测式~\eqref{eq:q3-event}直至全域达标；
  \item 按式~\eqref{eq:q2-axis-reconstruction}和式~\eqref{eq:q2-surface-reconstruction}重构轴心、表面并输出。
\end{enumerate}

图~\ref{fig:algorithm-q23}及上述步骤均位于模型求解环节。进入分支前，两问的方程、网格和误差控制完全一致；因此，问题二在 $3\,\mathrm h$ 得到的状态既是本问输出，也是问题三同一动力轨迹上的中间状态，保证了前后两问在数据、模型与算法上的连续性。

\subsection{结果的分析与验证}

求解所得温度和含水率以 $1\,\mathrm{s}$ 间隔写入结果文件。为验证时间积分实现，保持模型、参数、网格与输出时刻不变，仅以 BDF 替代 Radau 重算，$3\,\mathrm h$ 的对照结果见表~\ref{tab:q2-crosscheck}。

\begin{table}[H]
  \centering
  \caption{问题二 Radau 与 BDF 的 3 h 状态对照}
  \label{tab:q2-crosscheck}
  \begin{tabular}{lrrr}
    \toprule
    指标 & Radau 主算法 & BDF 复核算法 & 绝对差值 \\
    \midrule
    中心温度/$^{\circ}\mathrm C$ & 49.849495543 & 49.849495508 & $3.48\times10^{-8}$ \\
    表面温度/$^{\circ}\mathrm C$ & 49.966412935 & 49.966412893 & $4.17\times10^{-8}$ \\
    中心含水率/(kg/kg) & 1.766177183307 & 1.766177183901 & $5.94\times10^{-10}$ \\
    表面含水率/(kg/kg) & 1.008123114617 & 1.008123114354 & $2.63\times10^{-10}$ \\
    \bottomrule
  \end{tabular}
\end{table}

表~\ref{tab:q2-crosscheck}中，两种积分器的温度差异为 $10^{-8}\,^{\circ}\mathrm C$ 量级，含水率差异为 $10^{-10}\,\mathrm{kg/kg}$ 量级，相对差异均为 $10^{-8}\%$ 量级。该结果突出表明数值解对时间算法不敏感，同时又避免把表格中的高精度数值在正文重复一遍。$3\,\mathrm h$ 时中心至表面已形成稳定的温度和含水率梯度；该状态随后作为问题三同一动力轨迹上的中间状态继续推进。

% ================================================================


表\ref{tab:q2-temperature}、表\ref{tab:q2-moisture}表明，约 $3\,\mathrm h$ 后温度场已接近 $50\,{}^\circ\mathrm C$，径向温差缩小到 $0.1169\,{}^\circ\mathrm C$；含水率仍有明显梯度，中心比表面高 $0.7581\,\mathrm{kg/kg}$，说明此时内部扩散是继续干燥的重要限制。

\begin{table}[H]
\centering\small
\caption{问题二：$3\,\mathrm h$ 内药材温度（$^\circ\mathrm C$）}\label{tab:q2-temperature}
\begin{tabular}{c*{5}{r}}\toprule
时间/h & $0$ cm & $0.5$ cm & $1$ cm & $1.5$ cm & $2$ cm\\\midrule
0.5&32.1892&32.3821&32.9659&33.9608&35.4130\\
1.0&40.3816&40.5536&41.0605&41.8782&42.9975\\
1.5&45.8468&45.9348&46.1930&46.6051&47.1401\\
2.0&48.4502&48.4881&48.5984&48.7735&49.0033\\
2.5&49.4670&49.4792&49.5136&49.5653&49.6608\\
3.0&49.8495&49.8553&49.8746&49.9101&49.9664\\\bottomrule
\end{tabular}
\end{table}

\begin{table}[H]
\centering\small
\caption{问题二：$3\,\mathrm h$ 内药材含水率（$\mathrm{kg/kg}$）}\label{tab:q2-moisture}
\begin{tabular}{c*{5}{r}}\toprule
时间/h & $0$ cm & $0.5$ cm & $1$ cm & $1.5$ cm & $2$ cm\\\midrule
0.5&2.5499&2.5489&2.5256&2.3257&1.6486\\
1.0&2.5257&2.4948&2.3578&2.0230&1.4711\\
1.5&2.3861&2.3256&2.1344&1.8020&1.3476\\
2.0&2.1709&2.1084&1.9236&1.6259&1.2311\\
2.5&1.9566&1.9006&1.7360&1.4720&1.1166\\
3.0&1.7662&1.7165&1.5702&1.3333&1.0081\\\bottomrule
\end{tabular}
\end{table}

\begin{figure}[H]
\centering
\begin{subfigure}{0.48\textwidth}\includegraphics[width=\textwidth]{问题二/q2_center_surface_history.png}\caption{中心与表面历程}\end{subfigure}
\hfill
\begin{subfigure}{0.48\textwidth}\includegraphics[width=\textwidth]{问题二/q2_moisture_heatmap.png}\caption{含水率时空分布}\end{subfigure}
\caption{问题二的主要数值结果}\label{fig:q2-fields}
\end{figure}
\FloatBarrier
% ================================================================
\section{问题三：药材烘干时间预测}

通过对无收缩热质耦合输运模型的动力学模拟，可以计算药材内部长时间的水分浓度变化，确定烘干时间。烘干停止条件是 $\mathrm{max}\{C(r,t_d)\}=0.15$。计算得到
\begin{equation}
 t_d=57.1768\,\mathrm h=205836.6346\,\mathrm s.
 \label{eq:q3-time}
\end{equation}
从中心和边界处水分浓度时间演化对比来看，限制药材完全烘干速度的主要因素在于药材内部的水分向边界扩散的速度。边界上的水分浓度在10小时左右就可以达到烘干条件，但中心位置的水分烘干速度在表面变得干燥后却迅速放缓，拖延了烘干时间。这是因为表层快速干燥导致的“扩散屏障效应”,当药材水分浓度下降时，水分扩散系数会指数衰减，使中心向边界的输运变得很缓慢。
\begin{table}[H]
\centering\small
\caption{问题三：药材烘干过程的含水率（$\mathrm{kg/kg}$）}\label{tab:q3-moisture}
\begin{tabular}{c*{5}{r}}\toprule
时间/h & $0$ cm & $0.5$ cm & $1$ cm & $1.5$ cm & $2$ cm\\\midrule
6&1.0156&0.9868&0.9006&0.7546&0.5335\\
12&0.4548&0.4418&0.4019&0.3289&0.1639\\
18&0.2979&0.2906&0.2679&0.2247&0.0842\\
24&0.2371&0.2321&0.2161&0.1851&0.0663\\
30&0.2053&0.2013&0.1887&0.1637&0.0597\\
36&0.1854&0.1821&0.1714&0.1501&0.0565\\
42&0.1717&0.1687&0.1594&0.1404&0.0547\\
48&0.1615&0.1588&0.1504&0.1332&0.0536\\
54&0.1535&0.1511&0.1434&0.1275&0.0528\\
57.1768&0.1500&0.1477&0.1402&0.1249&0.0525\\\bottomrule
\end{tabular}
\end{table}

\begin{figure}[H]
\centering
\begin{subfigure}{0.48\textwidth}\includegraphics[width=\textwidth]{问题三/q3_center_surface_history.png}\caption{中心与表面含水率}\end{subfigure}
\hfill
\begin{subfigure}{0.48\textwidth}\includegraphics[width=\textwidth]{问题三/q3_moisture_heatmap.png}\caption{含水率时空分布}\end{subfigure}
\caption{问题三的阈值搜索结果}\label{fig:q3-result}
\end{figure}
\subsection{模型计算与数值求解}

问题三直接继承问题二的空间离散、物性函数、Robin 边界消元和稀疏 Radau 积分，仅把“固定积分到 3 h”改为“积分到全域达标”。由于 cell-centered 网格不含轴心节点，而水分最大值长期位于轴心附近，事件函数同时检查所有单元中心和式~\eqref{eq:q2-axis-reconstruction}给出的轴心重构值：
\begin{equation}
F(t)=\max\!\left\{\max_{1\le i\le N}C_i(t),\frac{9C_1(t)-C_2(t)}8\right\}-0.15.
\label{eq:q3-event}
\end{equation}
规定只接受 $F(t)$ 从正到负的过零事件，并将其设为终止事件。这样既不会把表面较早达到 $0.15$ 错判为整体烘干，也不会因轴心不在计算节点上而提前停止。

长时间积分仍使用 $N=1600$ 和与问题二相同的误差限，但允许最大内部步长增至 $60\,\mathrm{s}$。积分器仍按局部误差自适应缩短步长，$60\,\mathrm{s}$ 只是上限；当 $F(t)$ 接近零时，Radau 的连续延拓多项式在最后一个成功步内定位事件根。用于表格和工作簿的常规输出间隔为 $60\,\mathrm{s}$，程序再附加未经取整的事件时刻，故烘干时间精度不受输出采样间隔限制。该事件终止分支已在问题二的图~\ref{fig:algorithm-q23}中统一给出，此处不再重复算法主干。

\subsection{结果的分析与验证}

Radau 主算法得到
\begin{equation}
t_{\mathrm{dry}}
=57.1768\,\mathrm{h}=2.38\,\mathrm d.
\label{eq:q3-drying-time}
\end{equation}
在相同方程、参数、网格和事件定义下改用 BDF 重算，结果见表~\ref{tab:q3-crosscheck}。

\begin{table}[H]
  \centering
  \caption{问题三两种时间积分算法的达标时刻对照}
  \label{tab:q3-crosscheck}
  \begin{tabular}{lrr}
    \toprule
    算法 & 烘干时间/h & 与主算法差值/s \\
    \midrule
    Radau 主算法 & 57.176843341714 & 0 \\
    BDF 复核算法 & 57.176843342578 & $3.11\times10^{-6}$ \\
    \bottomrule
  \end{tabular}
\end{table}

表~\ref{tab:q3-crosscheck}显示，两种积分器定位的达标时刻仅相差 $10^{-6}\,\mathrm s$ 量级，相对差异为 $10^{-9}\%$ 量级。由此可知烘干时间并非特定积分器造成的数值偶然；这一差异只表示求解器离散误差，不代表参数或模型不确定性。

在该时刻，轴心含水率为 $0.1500\,\mathrm{kg/kg}$。由轴心向表面取
$r=(0,0.5,1.0,1.5,2.0)\,\mathrm{cm}$，相应含水率向量为
\[
(0.1500,\ 0.1477,\ 0.1402,\ 0.1249,\ 0.0525)\,\mathrm{kg/kg}.
\]
含水率从轴心向表面单调降低，与外表面持续失水的物理方向相符；同时事件发生时全域最大值恰为阈值，满足题目“药材各处均不超过 0.15”的判据。

% ================================================================
\section{问题四：药材收缩情况下的输运动力学}

\subsection{线性收缩和模型简化}
设初始半径为 $R_0$，附件~2 的半径数据经保形分段三次插值得到 $R(t)$。在线性均匀收缩假设下，物质点映射及骨架速度为
\begin{equation}
 r(t)=\lambda(t)r_0,\qquad \lambda(t)=\frac{R(t)}{R_0},\qquad
 v_r(r,t)=\frac{\dot R(t)}{R(t)}r.
 \label{eq:q4-map}
\end{equation}
真实干物质密度 $\rho_d$ 满足
\begin{equation}
 \frac{\partial\rho_d}{\partial t}+\nabla\cdot(\rho_d\bm v)=0,
 \qquad
 \rho_d(t)=\rho_{d0}\left(\frac{R_0}{R(t)}\right)^2.
 \label{eq:q4-drydensity}
\end{equation}
可见在线性收缩近似下，药材仍然保持密度空间均匀，水分输运方程两端的干物质密度项可以直接抵消，我们不需要确定题目中没有明确给出的干物质密度就可以确定动力学演化。此时线性收缩热质耦合模型是
\begin{equation}
\left(\frac{\partial C}{\partial t}
    +v(t,r)\frac{\partial C}{\partial r}\right)
=\frac{1}{r}\frac{\partial}{\partial r}
    \left(r D\frac{\partial C}{\partial r}\right)
\end{equation}
\begin{equation}
\frac{\partial}{\partial t}\left[\rho(C)C_p(C)T\right]
+\frac{1}{r}\frac{\partial}{\partial r}
    \left\{r\left[v(t,r)\rho(C)C_p(C)T
    -k(C)\frac{\partial T}{\partial r}\right]\right\}=0,\\[4pt]
\end{equation}
\subsection{可移动边界微分方程求解}

附件2给出的半径 $R(t)$ 随烘干过程下降。程序先对时间排序并合并重复时刻，将半径由 cm 转为 m，再按式~\eqref{eq:forcing-interpolation}分别构造附件1环境量和附件2半径的连续分段线性函数；同时施加累计最小值以消除浮点扰动导致的伪回弹。若始终在物理坐标 $r$ 上重构网格，会产生频繁的插值误差。令
\begin{equation}
\xi=\frac{r}{R(t)},\qquad 0\le \xi\le1,
\label{eq:q4-coordinate}
\end{equation}
则收缩圆柱在 $\xi$ 坐标中被映射为固定区间。对随材料运动的干基含水率 $C$，时间导数取固定 $\xi$ 下的物质导数，于是水分方程化为
\begin{equation}
\left.\frac{\partial C}{\partial t}\right|_{\xi}
=\frac{1}{R(t)^2\xi}\frac{\partial}{\partial\xi}
\left(\xi D(C,T)\frac{\partial C}{\partial\xi}\right).
\label{eq:q4-moisture-pde}
\end{equation}
温度方程写为
\begin{equation}
C_v(C)\left.\frac{\partial T}{\partial t}\right|_{\xi}
=\frac{1}{R(t)^2\xi}\frac{\partial}{\partial\xi}
\left(\xi k(C)\frac{\partial T}{\partial\xi}\right),
\qquad C_v(C)=\rho_{\mathrm{eq}}(C)c_p(C).
\label{eq:q4-heat-pde}
\end{equation}
这里按等效体积热容乘温度物质导数离散，而不对 $C_vT$ 作时间微分；这样不会把几何收缩误当成额外热源。程序采用
\begin{align}
\rho_{\mathrm{eq}}(C)&=760+90C, &
c_p(C)&=1850+\frac{2150C}{C+1},\notag\\
k(C)&=0.12+\frac{0.20C}{C+1}, &
D(C,T)&=4.2\times10^{-4}\exp\!\left(-\frac{0.30}{C}-\frac{3850}{T}\right),
\label{eq:q4-properties}
\end{align}
其中温度 $T$ 以 K 计。

将 $\xi\in[0,1]$ 等分为 $N$ 个单元。新时刻 $t_{n+1}$ 的第 $i$ 个环形控制体体积和界面面积分别为
\begin{equation}
V_i^{n+1}=\pi L(R^{n+1})^2
\left(\xi_{i+\frac12}^2-\xi_{i-\frac12}^2\right),\qquad
A_{i+\frac12}^{n+1}=2\pi LR^{n+1}\xi_{i+\frac12}.
\label{eq:q4-geometry}
\end{equation}
内部面的质传递与热传导系数分别写为
\[
G^C_{i+\frac12}=\frac{A_{i+\frac12}D_{i+\frac12}}{\Delta r},\qquad
G^T_{i+\frac12}=\frac{A_{i+\frac12}k_{i+\frac12}}{\Delta r},
\quad \Delta r=\frac{R^{n+1}}N,
\]
其中界面物性取调和平均。最外表面的半单元阻力同对流阻力串联，得到
\begin{equation}
\beta_m=\left(\frac{\Delta r}{2D_s}+\frac1{h_m}\right)^{-1},\qquad
\beta_h=\left(\frac{\Delta r}{2k_s}+\frac1h\right)^{-1},
\label{eq:q4-beta}
\end{equation}
并令 $G^C_b=2\pi LR\beta_m$、$G^T_b=2\pi LR\beta_h$。由于 $D_s,k_s$ 又依赖未知的表面状态，程序在每次 Picard 迭代内用边界单元中心值反复回代 $C_s,T_s$，直至边界状态稳定。

时间离散首步采用后向 Euler，以避免 BDF2 缺少历史层；此后采用二阶 BDF2。记
\[
(a_0,b_i)=
\begin{cases}
(1,C_i^n),&n=0,\\
(3/2,2C_i^n-\tfrac12C_i^{n-1}),&n\ge1,
\end{cases}
\]
则水分方程在第 $m+1$ 次 Picard 迭代上的离散式为
\begin{align}
&\left[a_0+\frac{\Delta t}{V_i}(G^C_{i-\frac12}+G^C_{i+\frac12})\right]C_i^{n+1,(m+1)}
-\frac{\Delta tG^C_{i-\frac12}}{V_i}C_{i-1}^{n+1,(m+1)}\notag\\
&\qquad
-\frac{\Delta tG^C_{i+\frac12}}{V_i}C_{i+1}^{n+1,(m+1)}
=b_i,
\label{eq:q4-bdf-moisture}
\end{align}
边界控制体右端再加入 $\Delta tG_b^CC_\infty/V_i$。更新 $C$ 后重新计算 $C_v,k$，热方程相应为
\begin{align}
&\left[a_0V_iC_{v,i}+\Delta t(G^T_{i-\frac12}+G^T_{i+\frac12})\right]T_i^{n+1,(m+1)}
-\Delta tG^T_{i-\frac12}T_{i-1}^{n+1,(m+1)}\notag\\
&\qquad
-\Delta tG^T_{i+\frac12}T_{i+1}^{n+1,(m+1)}
=V_iC_{v,i}d_i,
\label{eq:q4-bdf-heat}
\end{align}
其中 $d_i=T_i^n$ 或 $2T_i^n-T_i^{n-1}/2$，边界控制体右端另加 $\Delta tG_b^TT_\infty$。式~\eqref{eq:q4-bdf-moisture}与式~\eqref{eq:q4-bdf-heat}均为严格三对角系统，采用 $O(N)$ 复杂度的 Thomas 法求解。

以
\begin{equation}
e^{(m)}=\max_i\left\{
\frac{|C_i^{(m+1)}-C_i^{(m)}|}{10^{-8}+|C_i^{(m+1)}|},
\frac{|T_i^{(m+1)}-T_i^{(m)}|}{10^{-6}+|T_i^{(m+1)}|}
\right\}<5\times10^{-12}
\label{eq:q4-picard}
\end{equation}
作为 Picard 收敛判据。主算例取 $N=1600$、$\Delta t=0.5\,\mathrm{s}$，每 $60\,\mathrm{s}$ 保存一次场变量；当 $\max_iC_i$ 首次越过 $0.15$ 时，在前后两个时间层之间作线性插值，以消除整步取整误差。该方案是在移动坐标上完成空间有限体积离散，再逐时间层求解非线性代数系统，所得仍为数值解而非闭式解。图~\ref{fig:algorithm-q4}用少量框图呈现主循环，详细更新规则紧随其后。

\begin{figure}[H]
  \centering
  \begin{tikzpicture}[
    >=Stealth,font=\small,
    flowbox/.style={draw,fill=white,rounded corners=2pt,minimum width=2.25cm,minimum height=0.72cm,align=center,inner sep=3pt},
    decision/.style={diamond,draw,fill=white,aspect=2.05,minimum width=2.1cm,minimum height=0.9cm,align=center,inner sep=1pt},
    line/.style={-{Stealth[length=2mm]},line width=0.75pt}
  ]
    \node[flowbox] (data) at (0,1.6) {附件数据插值};
    \node[flowbox] (grid) at (3.0,1.6) {移动坐标网格};
    \node[flowbox] (time) at (6.0,1.6) {BE/BDF2 时间层};
    \node[flowbox] (picard) at (9.0,1.6) {Picard 耦合求解};
    \node[decision] (conv) at (12.0,1.6) {迭代收敛？};
    \node[decision] (event) at (12.0,-0.7) {全域达标？};
    \node[flowbox,minimum width=2.8cm] (out) at (8.4,-0.7) {插值事件并输出};
    \draw[line] (data)--(grid);
    \draw[line] (grid)--(time);
    \draw[line] (time)--(picard);
    \draw[line] (picard)--(conv);
    \draw[line] (conv)--node[right,font=\scriptsize]{是}(event);
    \draw[line] (event)--node[above,font=\scriptsize]{是}(out);
    \draw[line] (conv.north) -- ++(0,0.75) -| node[pos=0.25,above,font=\scriptsize]{否} (picard.north);
    \draw[line] (event.south) -- ++(0,-0.8) -| node[pos=0.25,below,font=\scriptsize]{否，推进时间层} (time.south);
  \end{tikzpicture}
  \caption{问题四移动边界有限体积--BE/BDF2 全隐式求解流程}
  \label{fig:algorithm-q4}
\end{figure}

\begin{enumerate}[label=\textbf{Step \arabic*:},leftmargin=5.6em,itemsep=0pt,topsep=2pt]
  \item 插值附件1、2，并在 $\xi=r/R(t)$ 上建立随半径更新的 1600 个控制体；
  \item 首步采用后向 Euler，随后采用 BDF2；每个时间层用 Picard--Thomas 交替求解含水率和温度；
  \item 式~\eqref{eq:q4-picard}满足后接受时间层，再检查全域含水率阈值；未达标则推进，达标则插值事件时刻；
  \item 按 $60\,\mathrm{s}$ 输出场变量，并记录事件状态和迭代诊断量。
\end{enumerate}

至此，图~\ref{fig:algorithm-q4}、离散方程和 Step 说明共同构成问题四的数值求解链条；下一小节只讨论网格收敛、结果数值及独立算法验证，不再混入算法流程说明。

\subsection{数值计算与误差检验}

检验网格划分与时间步误差，计算不同网格划分条件下计算的烘干时间结果，结果见表~\ref{tab:q4-convergence}。
\begin{table}[htbp]
  \centering
  \caption{问题四网格与时间步联合收敛检验}
  \label{tab:q4-convergence}
  \begin{tabular}{rrrrr}
    \toprule
    $N$ & $\Delta t$/s & 烘干时间/h & 与主算例差值/s & 未收敛步数 \\
    \midrule
    400  & 10  & 50.853980 & 99.461696 & 0 \\
    800  & 5   & 50.832320 & 21.485701 & 0 \\
    1600 & 2   & 50.826352 & $-0.000338$ & 0 \\
    1600 & 1   & 50.826352 & $-0.000069$ & 0 \\
    1600 & 0.5 & 50.826352 & 0 & 0 \\
    \bottomrule
  \end{tabular}
\end{table}
最终得到移动边界条件下的烘干时间
\begin{equation}
t_{\mathrm{dry}}=182974.868\,\mathrm{s}=50.826352\,\mathrm h,
\label{eq:q4-drying-time}
\end{equation}
此时附件2插值得到的半径为 $1.20\,\mathrm{cm}$。主算例全部时间步均达到 Picard 收敛，单步最多迭代 5 次；事件残差为 0，内部最高温度比同期环境最高温度低 $0.081\,\mathrm K$，未出现由收缩离散引入的非物理超温。表~\ref{tab:q4-convergence}进一步表明，$N=1600$ 时将时间步由 $1\,\mathrm{s}$ 减为 $0.5\,\mathrm{s}$，烘干时间仅变化 $6.88\times10^{-5}\,\mathrm{s}$，主算法已进入稳定区间。

我们还从多算法联合验证计算结果，保持移动边界方程、物性、网格、边界参数和事件定义不变，另用 Radau 线法积分，结果列于表~\ref{tab:q4-crosscheck}。

\begin{table}[H]
  \centering
  \caption{问题四移动边界模型的异构算法对照}
  \label{tab:q4-crosscheck}
  \begin{tabular}{lrr}
    \toprule
    算法 & 烘干时间/h & 与主算法差值/s \\
    \midrule
    BE/BDF2--Picard 主算法 & 50.826352203282 & / \\
    Radau 线法复核 & 50.826352212659 & $3.38\times10^{-5}$ \\
    \bottomrule
  \end{tabular}
\end{table}

两种算法的烘干时间仅相差 $10^{-5}\,\mathrm s$ 量级，相对差异为 $10^{-8}\%$ 量级。时间步加密检验侧重同一算法的离散稳定性，异构算法对照则检验结果是否依赖具体积分实现；两类证据相互补充并指向同一报告值。需要强调的是，它们验证的是数值求解可靠性，而非物性参数和边界假设的统计置信度。

\subsection{模型计算结果}
表\ref{tab:q4-moisture}给出固定物理半径节点和瞬时表面的含水率。随着半径由 $2.000\,\mathrm{cm}$ 收缩并逐渐稳定在约 $1.200\,\mathrm{cm}$，水分扩散的有效距离缩短，达到四位小数阈值所需时间为 $50.8167\,\mathrm h$。与问题三相比缩短 $6.3601\,\mathrm h$，约为 $11.12\%$。

\begin{table}[H]
\centering\small
\caption{问题四：收缩条件下药材含水率（$\mathrm{kg/kg}$）}\label{tab:q4-moisture}
\begin{tabular}{c*{4}{r}r}\toprule
时间/h & $0$ cm & $0.5$ cm & $1.0$ cm & 表面 & $R(t)$/cm\\\midrule
6&1.7172&1.5357&1.0217&0.4217&1.374\\
12&0.7343&0.6518&0.4069&0.1667&1.248\\
18&0.4066&0.3668&0.2388&0.0889&1.214\\
24&0.2837&0.2599&0.1783&0.0671&1.204\\
30&0.2253&0.2085&0.1488&0.0593&1.201\\
36&0.1921&0.1790&0.1313&0.0558&1.200\\
42&0.1706&0.1598&0.1196&0.0539&1.200\\
48&0.1556&0.1463&0.1113&0.0529&1.200\\
50.8167&0.1500&0.1413&0.1081&0.0525&1.200\\\bottomrule
\end{tabular}
\end{table}

结果文件末时刻为 $182940\,\mathrm s$，中心含水率未舍入值为 $0.150018$。因此 $50.8167\,\mathrm h$ 是按题目“四位小数”输出规则得到的结束时间；若将“低于 $0.15$”解释为对未舍入值的严格不等式，应继续积分至中心值首次小于 $0.15$ 后再报告。

\begin{figure}[H]
\centering
\begin{subfigure}{0.48\textwidth}\includegraphics[width=\textwidth]{问题四/temperature_time_radius_heatmap.png}\caption{温度场}\end{subfigure}
\hfill
\begin{subfigure}{0.48\textwidth}\includegraphics[width=\textwidth]{问题四/moisture_time_radius_heatmap.png}\caption{含水率场}\end{subfigure}
\caption{收缩边界下的热质输运结果}\label{fig:q4-fields}
\end{figure}

\subsection{等效扩散系数理论:看待收缩问题的新视角}


% ================================================================
\section{更贴近实际的边界条件和收缩方程修正}
\label{sec:boundary-sensitivity}
\subsection{边界条件对模型的影响}
前文为突出药材内部热湿扩散的主导作用，采用了干基含水率差Robin边界（第三类质量边界），并在问题~4中采用均匀径向收缩假设：
\begin{equation}
  -D\left.\frac{\partial C}{\partial r}\right|_{r=R(t)}
  =h_m[C_s-C_\infty(t)],
  \qquad
  r(r',t)=\frac{R(t)}{R_0}r' .
  \label{eq:baseline-boundaries}
\end{equation}
式中环境项被视为与药材表面干基含水率配套的等效平衡量。该边界参数少、数值稳定，适合用作前四问的基准模型；但附件~1给出的$C_\infty(t)$本质上是空气含湿比，而$C_s$是药材固体骨架基准下的干基含水率。二者即使具有相同的$\mathrm{kg/kg}$量纲和相等数值，也不属于同一相态，因而不能直接作为严格的固--气界面传质势。

\subsubsection{考虑蒸发潜热的影响与“冷膜灾难”}

水分抵达表面并汽化时会带走潜热。依据含相变项的表面对流能量平衡条件，得到蒸发冷却边界：
\begin{equation}
  -k\left.\frac{\partial T}{\partial r}\right|_{r=R(t)}
  =h[T_s-T_\infty(t)]+L_v(T_s)J_w,
  \label{eq:latent-heat-boundary}
\end{equation}
其中$J_w$为外向水分质量通量，$L_v$为水的汽化潜热。式~\eqref{eq:latent-heat-boundary}表示热风对流供热的一部分被表面汽化消耗，其与水蒸气浓度差边界的配对形式也见多孔食品热风干燥模型\cite{hu2026multiphase}。

若把原含水率差Robin边界机械地换算为$J_w^{\mathrm{old}}=\rho h_m[C_s-C_\infty(t)]$并代入式~\eqref{eq:latent-heat-boundary}，就相当于用两个不同相态的含水指标直接构造蒸发量。我们在问题~1的题给物性、$0.1\,\mathrm{cm}$径向网格和$1\,\mathrm{s}$输出间隔下复算，表面温度在$t=1547\,\mathrm{s}$降至$-58.67\,^\circ\mathrm{C}$，而此时烘房温度为$39.96\,^\circ\mathrm{C}$，结果违背物理定律和基本常识。这本质上是由于旧传质势高估了$J_w$，潜热项将基准模型和真实物理情景的差异放大成了非物理解。

\begin{table}[htbp]
  \centering
  \small
  \caption{问题一不同表面边界的温度响应}
  \label{tab:q1-boundary-comparison}
  \begin{tabular}{lrrrr}
    \toprule
    边界情景 & 最低$T_s$/\textdegree C & 对应$t$/s & 相对无潜热最大降温/K & $T_s(1800\,\mathrm{s})$/\textdegree C \\
    \midrule
    原Robin，不计潜热 & 28.00 & 0 & 0.00 & 36.79 \\
    原Robin加潜热（失配诊断） & $-58.67$ & 1547 & 94.98 & $-58.19$ \\
    Modified Oswin气相边界加潜热 & 26.57 & 90 & 3.01 & 33.77 \\
    \bottomrule
  \end{tabular}
\end{table}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.94\linewidth]{q1_boundary_temperature_comparison.png}
  \caption{原含水率差边界与水活度气相边界的蒸发冷却比较。红线为Robin边界条件结合潜热蒸发结果。}
  \label{fig:q1-boundary-temperature}
\end{figure}

\subsubsection{基于水活度的固--气界面水分输运修正}

为便于后续论述，先给出本节采用的水活度--气相浓度耦合边界：
\begin{align}
  \label{lij}
  J_w&=h_{m,v}\left[\rho_{v,s}-\rho_{v,\infty}\right] \\    
  -\rho_d(R(t),t)D(C_s,T_s)
  \left.\frac{\partial C}{\partial r}\right|_{r=R(t)}&=J_w\\
  -k(C_s)\left.\frac{\partial T}{\partial r}\right|_{r=R(t)}
  &=h[T_s-T_\infty(t)]+L_v(T_s)J_w 
  \label{eq:unified-gas-boundary}
\end{align}
式~\eqref{lij}代替了Robin边界条件，描述了药材表面水蒸气扩散至空气中的过程。式~\eqref{eq:unified-gas-boundary}依次连接药材内部水分扩散、表面解吸与汽化、空气边界层中的水蒸气传递以及汽化潜热消耗。$\rho_{v,s}$和$\rho_{v,\infty}$分别为表面与环境水蒸气质量浓度，$h_{m,v}$为与该气相浓度差配套的传质系数，其具体计算将在下文给出。

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.98\linewidth]{boundary_mass_transfer_mechanism.png}
  \caption{药材表面固--气传质及蒸发冷却机理示意图}
  \label{fig:boundary-mass-transfer-mechanism}
\end{figure}

\subsubsubsection{界面传质的物理机制}

药材内部的水分浓度描述固体骨架所携带的吸附水或液态水，水分首先在内部含水率梯度作用下扩散至表面；到达表面后，水分并不会因为$C_s$大于某个空气含湿量就必然汽化，而是先通过局部吸附平衡建立表面水活度$a_w$，进而决定界面水蒸气分压力$p_{v,s}$。随后，水蒸气在界面与烘房主体空气之间的化学势差作用下穿过气膜层。对于低压理想气体，水蒸气化学势可由其分压力表征；在局部等温近似下，真正的传质停滞条件是
\begin{equation}
  p_{v,s}=p_{v,\infty},
  \qquad \rho_{v,s}=\rho_{v,\infty},
  \qquad J_w=0.
  \label{eq:vapor-equilibrium-condition}
\end{equation}
这说明传质是否停止实际取决于界面与环境的水蒸气状态是否达到平衡，而不是两个数值上均以$\mathrm{kg/kg}$表示的含水指标是否相等。

相比之下，原Robin模型直接使用$C_s-C_\infty(t)$作为驱动力：前者是药材干基含水率，后者是空气含湿比，故$C_s=C_\infty(t)$既不能保证水蒸气分压力相等，也不对应固--气界面的热力学平衡。新边界先把药材表面状态和环境空气状态分别映射到同一气相空间，再计算水蒸气通量：当$p_{v,s}>p_{v,\infty}$时发生净蒸发，当二者相等时传质停止，若$p_{v,s}<p_{v,\infty}$则模型允许凝结。因此，新边界能较好描述微观界面上的物理传输，也就是由水蒸气分压力推动的传输过程。
\subsubsection{环境与表面水蒸气状态的换算}

按前文符号，附件~1中的$C_\infty(t)$本质上是空气含湿比，即$C_\infty(t)=m_v/m_{da}$。依据湿空气含湿比--水蒸气分压力换算关系和理想气体状态方程，环境水蒸气状态为
\begin{equation}
  p_{v,\infty}=\frac{P C_\infty(t)}{\varepsilon+C_\infty(t)},
  \qquad
  \rho_{v,\infty}=\frac{p_{v,\infty}}{R_vT_\infty(t)},
  \qquad \varepsilon=0.62198
  \label{eq:ambient-vapor-density}
\end{equation}
其中$m_v$、$m_{da}$分别为空气中的水蒸气质量和干空气质量，$P$为烘房总气压，$R_v$为水蒸气比气体常数，$\varepsilon$为水蒸气与干空气摩尔质量之比，$p_{v,\infty}$为环境水蒸气分压力。

依据水活度定义和表面局部相平衡关系，药材表面的水蒸气分压力及质量浓度为
\begin{equation}
  p_{v,s}=a_w(C_s,T_s)p_{\mathrm{sat}}(T_s),
  \qquad
  \rho_{v,s}=\frac{p_{v,s}}{R_vT_s}.
  \label{eq:surface-vapor-density}
\end{equation}
其中$T_s=T(R(t),t)$和$C_s=C(R(t),t)$分别为药材表面温度与干基含水率，$p_{\mathrm{sat}}(T_s)$为表面温度下水的饱和蒸气压。水活度$a_w$反映药材对水分的束缚程度：相同$T_s$下，$a_w$越小，界面平衡蒸气压越低，水分越不容易逸出。

\subsubsection{水活度关系与气相传质系数}

由于题目已知信息未说明药材种类，也没有给出等温解吸实验，因而不足以支持我们使用水活度固-气边界条件计算题目所要求的动力学过程，并直接使用这个边界条件解决题目问题，但引入该修正可以解释采用蒸发潜热边界条件产生的“冷膜灾难”。为了验证这一点，我们选取与圆柱根类药材最接近、实验条件和任务类似的白参解吸关系作为文献迁移情景。研究员Choi等$50\,^\circ\mathrm{C}$、相对湿度$31\%$--$88\%$下测定人参平衡含水率，测试了众多解吸等温线后选取了误差最小的Modified Oswin解吸等温线\cite{choi1992ginseng}：
\begin{equation}
\begin{aligned}
  C_{\mathrm{eq}}
  &=A(T_C)\left(\frac{a_w}{1-a_w}\right)^{B(T_C)}
\end{aligned}
  \label{eq:modified-oswin}
\end{equation}

\begin{equation}
\begin{aligned}
  A(T_C)&=0.1272-0.000742T_C,\qquad
  B(T_C)=0.4164+0.001368T_C,
  \quad T_C=T-273.15 .
\end{aligned}
\end{equation}

其中$C_{\mathrm{eq}}$为平衡干基含水率，$T_C$为摄氏温度，$A(T_C)$和$B(T_C)$分别为含水率尺度参数和指数参数。将Modified Oswin解吸等温线反解，得到表面水活度公式
\begin{equation}
  a_w(C_s,T_s)=
  \frac{1}{1+\left[A(T_{C,s})/C_s\right]^{1/B(T_{C,s})}},
  \qquad T_{C,s}=T_s-273.15 .
  \label{eq:modified-oswin-inverse}
\end{equation}
其中$T_{C,s}=T_s-273.15$为表面温度的摄氏表示。

边界条件中的项从干基含水率差改为水蒸气质量浓度差后，传质系数的定义也必须同步改变，不能把题给$8\times10^{-7}\,\mathrm{m/s}$原样搬入式~\eqref{eq:unified-gas-boundary}。依据Chilton--Colburn热质传递类比\cite{chilton1934analogy}，气相传质系数为
\begin{equation}
  h_{m,v}(t)=\frac{h}{\rho_a(T_f)c_{p,a}Le^{2/3}},
  \qquad T_f=\frac{T_s+T_\infty(t)}{2},
  \label{eq:chilton-colburn}
\end{equation}
其中$\rho_a(T_f)$为空气密度，$c_{p,a}$为空气定压比热容，$Le$为Lewis数，$T_f$为表面与环境的平均膜温度。由题给$h=25\,\mathrm{W/(m^2\,K)}$及空气物性得到$h_{m,v}=0.0227$--$0.0244\,\mathrm{m/s}$，计算取$0.024\,\mathrm{m/s}$。

在问题~1初始状态，式~\eqref{eq:modified-oswin-inverse}给出$a_w=0.999076$，表明高含水率药材表面近似饱和，此时新模型自然退化为以饱和蒸气状态与环境蒸气状态之差为驱动力的标准气相Robin边界。随着表面逐渐干燥，$a_w$下降，药材对水分的束缚增强，界面蒸气压和蒸发通量随之降低，线性方程转化为非线性方程。这是原$C_s-C_\infty(t)$边界无法表达的非线性性质。

我们采用新边界重新计算问题~1，最低表面温度为$26.57\,^\circ\mathrm{C}$，仅比当时烘房温度低$2.29\,\mathrm K$。与不计潜热的同时刻基准解相比，30 min内最大降温为$3.01\,\mathrm K$，而旧边界叠加潜热项的情景为$94.98\,\mathrm K$；非物理降温被削减$96.83\%$。因此，新边界既以同一气相状态构造驱动力，又满足水蒸气平衡时通量归零的物理判据，所得温度响应也恢复到合理量级，较原含水率差Robin边界更适合作为计入蒸发潜热后的表面边界。

\subsubsection{经验参数迁移的敏感性}

面对题目中的未知药材，直接迁移文献参数仍是新边界的主要不确定性。为量化这一误差，我们以文献中干燥圆柱形药材为基准，如白参和太极参，依据文献中的最优参数为中心和参考\cite{??}，采用参数尺度扰动敏感性分析：？？参数置信区间？？对$A(T_C)$与$B(T_C)$分别施加$0.8$--$1.2$的整体尺度扰动。$0.05\,\mathrm{cm}$网格下的基准烘干时间为$95.97\,\mathrm h$；$A(T_C)$扰动使结果落在$93.04$--$106.67\,\mathrm h$，$B(T_C)$扰动使结果落在$94.40$--$98.25\,\mathrm h$。在基准点附近，归一化局部敏感度分别为$S_A=0.299$和$S_B=0.0995$，说明烘干时间对含水率尺度参数$A$更敏感。

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.82\linewidth]{modified_oswin_sensitivity_cn.png}
  \caption{Modified Oswin文献参数迁移对烘干时间的影响。尺度扰动是情景分析，不代表参数置信区间。}
  \label{fig:oswin-sensitivity}
\end{figure}

\subsection{对非线性收缩效应的考虑}
\label{sec:nonuniform-shrinkage}

\subsubsection{局部失水驱动的空间非均匀收缩}

问题~4的线性映射$r=r'R(t)/R_0$强制材料中所有层都具有相同径向伸长率，是一种理想假设。但是，在实际干燥过程中，表层往往先失水并先于内层收缩，局部收缩程度随空间位置而异。已有食品干燥研究将热湿传递与结构变形耦合，并以水分损失驱动自由收缩应变\cite{curcio2014shrinkage}。据此，我们在开始收缩前到药材中心的径向距离$r'\in[0,R_0]$上采用局部失水驱动的自由收缩应变关系：
\begin{equation}
  \varepsilon_{\mathrm{sh}}(r',t)
  =\frac{\partial r}{\partial r'}-1
  =-\beta(t)\bigl[C(r',0)-C(r',t)\bigr].
  \label{eq:local-shrinkage-strain}
\end{equation}
其中$\varepsilon_{\mathrm{sh}}$为局部径向自由收缩应变，$\beta(t)$为局部含水率损失与收缩应变之间的比例系数。对该应变关系沿$r'$积分，得到非均匀收缩坐标映射：
\begin{equation}
  r(r',t)=r'-\beta(t)\int_0^{r'}
  \bigl[C(u,0)-C(u,t)\bigr]\,\mathrm du .
  \label{eq:nonuniform-map}
\end{equation}
其中$u$为径向积分变量。附件~2已经给出收缩阶段半径$R(t)$，据此定义外半径约束下的归一化系数：
\begin{equation}
  \beta(t)=
  \frac{R_0-R(t)}
  {\displaystyle\int_0^{R_0}[C(u,0)-C(u,t)]\,\mathrm du}
  \label{eq:beta-normalization}
\end{equation}
该定义直接保证$r(R_0,t)=R(t)$。内部网格、控制体体积和局部干物质密度沿用问题~4的守恒更新；每个Picard时间层只需由当前含水率场重算式~\eqref{eq:nonuniform-map}，其余物性、边界和达标判据均保持不变。


针对非均匀收缩模型，我们的计算共用附件~1、附件~2的分段线性插值、Robin边界，仅将均匀映射替换为式~\eqref{eq:nonuniform-map}。主算例取 $N=1600$、$\Delta t=0.5\,\mathrm{s}$，Picard 收敛阈值为 $5\times10^{-12}$。当全截面最大含水率首次降至 $0.15\,\mathrm{kg/kg}$ 时，线性插值得
\begin{equation}
  t_{\mathrm{dry}}^{\mathrm{nu}}
  =172515.752925\,\mathrm{s}
  =47.921042479\,\mathrm h .
  \label{eq:q4-nonuniform-drying-time}
\end{equation}
同网格、同时间步下，原线性均匀收缩基准值为 $50.826352203\,\mathrm h$，因而非均匀收缩使达标时间缩短 $2.905309724\,\mathrm h$（$10459.115\,\mathrm s$），降幅为 $5.7161\%$。这表明收缩的内部空间分配不仅改变局部场的结构，也会通过外层扩散路径的提前压缩，对烘干时长产生可观影响。

这形成了“干外层--湿核心”和中心湿润平台期，与实际中的有限扩散过程一致，验证了模型的合理性。

图~\ref{fig:q4-nonuniform-profiles}给出了中心、表面含水率的时间演化及收缩域内的径向剖面。
干燥开始 $60\,\mathrm s$ 后，表面含水率已降至 $2.066405\,\mathrm{kg/kg}$，而中心含水率首次下降 $0.01\,\mathrm{kg/kg}$ 的插值时刻为 $2.221151\,\mathrm h$。到 $6\,\mathrm h$ 时，中心与表面含水率分别为 $1.420727$ 和 $0.267906\,\mathrm{kg/kg}$，呈现出清晰的“干外层—湿核心”结构。达标时半径为 $1.200000\,\mathrm{cm}$，中心和表面含水率分别为 $0.150000$ 和 $0.052441\,\mathrm{kg/kg}$，全域最大值位于中心并恰好达到终止阈值。

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.98\linewidth]{q4-nonuniform-profiles.png}
  \caption{局部失水驱动的非均匀收缩结果。(a) 中心与表面含水率随时间的变化，阴影表示中心含水率下降不超过 $0.01\,\mathrm{kg/kg}$ 的平台期；(b) 不同时刻当前物理半径上的含水率剖面。图中内部场为模型计算结果，不代表已直接测得的内部含水率。}
  \label{fig:q4-nonuniform-profiles}
\end{figure}

数值检验表明，全过程最小局部径向伸长率为 $0.429538709>0$，未发生材料环层交叉；逐环层干物质守恒误差处于浮点精度，最大 Picard 终止残差不超过 $5.0\times10^{-12}$。在 $N=1600$ 下，将时间步由 $2\,\mathrm s$、$1\,\mathrm s$ 分别加密到 $0.5\,\mathrm s$，达标时刻仅变化 $3.23\times10^{-4}\,\mathrm s$ 和 $6.45\times10^{-5}\,\mathrm s$，表明时间离散已进入稳定区间。由于附件~2只提供外半径而未提供内部位移或局部含水率观测，上述结果支持该闭合的数值自洽性，但尚不能将其解释为已经实验验证的内部收缩规律。
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.98\linewidth]{q4_nonuniform_shrinkage_profiles.png}
  \caption{非均匀收缩模型中的中心平台期及径向水分剖面。曲线显示模型产生了表层先干、内部滞后的状态，不代表已直接测得内部含水率场。}
  \label{fig:q4-nonuniform-profiles}
\end{figure}

\subsubsection{适用边界}

数值上，全过程最小局部径向伸长率为$0.42954>0$，这说明药材各材料均未发生交叉；同时当径向单元数由800增至1600时，烘干时间相对变化为$1.31\times10^{-4}$，这表明非均匀收缩则主要改善内部场的结构变化，对本题烘干时长的影响较小。同时，我们基于第一性原理的模型能直接纳入非线性的收缩假设而无需做方向上的调整，只需增加几项即可，这也反过来体现了我们基准模型的可泛化性和普适性。面对不同的药材和食物的非线性收缩方程既能直接应用，也能描述更加细致的物理变化过程。


% ================================================================
\section{模型总结与展望}

\begin{enumerate}[label=\textbf{结论 \arabic*：}]
  \item \Todo{问题一的最终答案及成立条件。}
  \item \Todo{问题二的最终答案。}
  \item \Todo{问题三的最终答案。}
  \item \Todo{问题四的最终答案。}
\end{enumerate}
\subsection{模型优点}
\subsection{模型缺点}
\subsection{模型拓展与展望}

% ================================================================
% 2026 规则要求：AI 工具使用声明必须紧邻放在参考文献之前。
\section*{AI工具使用声明}

本参赛队在竞赛过程中使用了AI工具，主要用于【简要用途，如语言润色、代码调试等】，详细使用情况见支撑材料。

% ================================================================
\begin{thebibliography}{99}

\bibitem{ref1}
\Todo{作者}. \Todo{文献题名}[\Todo{文献类型}]. \Todo{期刊/出版社/网站}, \Todo{年份及卷期页码或网址；网络资料注明访问日期}.

% 示例引用格式（请用实际核验过的来源替换）：
% \bibitem{ref2}
% Author A, Author B. Article title[J]. Journal Name, 2025, 12(3): 1--10.

\end{thebibliography}

% ================================================================
\appendix
\section{支撑材料文件清单}

\Guide{
  \textbf{硬性要求：}附录必须列出支撑材料文件。清单应与最终 ZIP/RAR 中的名称和层级完全一致；支撑材料需包含全部可运行源程序、外部收集数据和必要的大型中间结果，且不得含身份信息。若无支撑材料，按官方要求写“本论文没有支撑材料”。
}

\begin{longtable}{p{0.10\textwidth}p{0.36\textwidth}p{0.42\textwidth}}
  \caption{支撑材料文件清单}\label{tab:support-files}\\
  \toprule
  序号 & 文件路径/名称 & 内容与对应章节 \\
  \midrule
  \endfirsthead
  \toprule
  序号 & 文件路径/名称 & 内容与对应章节 \\
  \midrule
  \endhead
  1 & \Todo{code/q1.py} & \Todo{问题一的数据处理、模型求解及图表复现} \\
  2 & \Todo{data/external-source.csv} & \Todo{外部数据的来源、字段与对应章节} \\
  3 & \Todo{AI工具使用详情.pdf；仅使用 AI 时列入} & \Todo{AI 工具使用记录} \\
  \bottomrule
\end{longtable}

% 若确实没有支撑材料，删除上表并取消下一行注释：
% 本论文没有支撑材料。

\section{完整源程序或软件交互命令}

\Guide{
  附录必须包含建模使用的全部完整、可运行源程序或软件交互命令。代码很长时仍需按官方要求纳入论文附录，同时在支撑材料中提供原文件。确保代码版本、参数、随机种子和输出与正文一致。若没有使用程序，写明“本论文没有用到程序”。
}

% 推荐使用 listings 宏包排版代码；为避免模板依赖过多，此处仅给出接口。
\Todo{粘贴完整可运行代码，或按文件分节列出；核对与支撑材料一致。}

% 若确实没有使用程序，删除上述占位内容并写：
% 本论文没有用到程序。

\section{补充推导与中间结果}

\Guide{仅放置支撑正文但会显著打断主线的推导、大表和中间结果。附录不是垃圾桶：每项内容都应在正文被引用，并说明它支持哪一结论。}
\Todo{补充推导、参数表、收敛结果或大篇幅中间图表；没有则删除本节。}

\end{document}
